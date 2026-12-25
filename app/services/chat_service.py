"""Conversation persistence and AI agent streaming/non-streaming service."""

from __future__ import annotations

import json
from collections.abc import AsyncIterator
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.agent.orchestrator import run_agent_turn_stream
from app.models.conversation import ChatMessage, ChatSession
from app.models.user import User
from app.schemas.chat import ChatHistoryResponse, ChatMessageOut, ChatResponse, ToolTraceOut
from app.services.exceptions import NotFoundError


def get_or_create_chat_session(
    session: Session,
    user: User,
    session_id: str | None = None,
) -> ChatSession:
    if session_id:
        chat_sess = session.scalar(
            select(ChatSession)
            .options(joinedload(ChatSession.messages))
            .where(ChatSession.id == session_id, ChatSession.user_id == user.id)
        )
        if chat_sess is None:
            raise NotFoundError(f"Chat session '{session_id}' not found.")
        return chat_sess

    chat_sess = ChatSession(user_id=user.id, title="Twiggy Genie Order Chat", memory_state={})
    session.add(chat_sess)
    session.commit()
    session.refresh(chat_sess)
    return chat_sess


def serialize_chat_message(msg: ChatMessage) -> ChatMessageOut:
    payload = msg.ui_payload or {}
    return ChatMessageOut(
        id=msg.id,
        role=msg.role,
        content=msg.content,
        toolTraces=[ToolTraceOut(**t) for t in (msg.tool_traces or [])],
        restaurants=payload.get("restaurants"),
        dishes=payload.get("dishes"),
        menu=payload.get("menu"),
        orderPreview=payload.get("orderPreview"),
        order=payload.get("order"),
        created_at=msg.created_at,
    )


def get_chat_history(session: Session, user: User, session_id: str) -> ChatHistoryResponse:
    chat_sess = get_or_create_chat_session(session, user, session_id)
    return ChatHistoryResponse(
        session_id=chat_sess.id,
        title=chat_sess.title,
        messages=[serialize_chat_message(m) for m in chat_sess.messages],
        memory_state=chat_sess.memory_state or {},
    )


async def execute_chat_turn(
    db: Session,
    *,
    user: User,
    bearer_token: str,
    message_text: str,
    session_id: str | None = None,
    asgi_app: Any | None = None,
) -> ChatResponse:
    """Non-streaming execution returning persisted assistant message and traces."""
    chat_sess = get_or_create_chat_session(db, user, session_id)
    history = [{"role": m.role, "content": m.content} for m in chat_sess.messages]
    memory = dict(chat_sess.memory_state or {})

    user_msg = ChatMessage(
        session_id=chat_sess.id,
        role="user",
        content=message_text,
        tool_traces=[],
        ui_payload={},
    )
    db.add(user_msg)
    db.commit()

    final_data: dict[str, Any] = {}
    async for evt in run_agent_turn_stream(
        user=user,
        bearer_token=bearer_token,
        user_message=message_text,
        history=history,
        memory_state=memory,
        asgi_app=asgi_app,
    ):
        if evt["event"] == "complete":
            final_data = evt["data"]

    assistant_msg = ChatMessage(
        session_id=chat_sess.id,
        role="assistant",
        content=final_data.get("content", ""),
        tool_traces=final_data.get("tool_traces", []),
        ui_payload=final_data.get("ui_payload", {}),
    )
    db.add(assistant_msg)
    chat_sess.memory_state = final_data.get("memory_state", memory)
    db.commit()
    db.refresh(assistant_msg)

    return ChatResponse(
        session_id=chat_sess.id,
        message=serialize_chat_message(assistant_msg),
        memory_state=chat_sess.memory_state,
        provider=final_data.get("provider", "local"),
    )


async def stream_chat_turn_sse(
    db: Session,
    *,
    user: User,
    bearer_token: str,
    message_text: str,
    session_id: str | None = None,
    asgi_app: Any | None = None,
) -> AsyncIterator[str]:
    """SSE stream yielding live tool_call, tool_result, token, state, and done events."""
    chat_sess = get_or_create_chat_session(db, user, session_id)
    history = [{"role": m.role, "content": m.content} for m in chat_sess.messages]
    memory = dict(chat_sess.memory_state or {})

    user_msg = ChatMessage(
        session_id=chat_sess.id,
        role="user",
        content=message_text,
        tool_traces=[],
        ui_payload={},
    )
    db.add(user_msg)
    db.commit()

    yield f"event: session\ndata: {json.dumps({'session_id': chat_sess.id})}\n\n"

    final_data: dict[str, Any] = {}
    async for evt in run_agent_turn_stream(
        user=user,
        bearer_token=bearer_token,
        user_message=message_text,
        history=history,
        memory_state=memory,
        asgi_app=asgi_app,
    ):
        if evt["event"] == "complete":
            final_data = evt["data"]
        else:
            yield f"event: {evt['event']}\ndata: {json.dumps(evt['data'])}\n\n"

    assistant_msg = ChatMessage(
        session_id=chat_sess.id,
        role="assistant",
        content=final_data.get("content", ""),
        tool_traces=final_data.get("tool_traces", []),
        ui_payload=final_data.get("ui_payload", {}),
    )
    db.add(assistant_msg)
    chat_sess.memory_state = final_data.get("memory_state", memory)
    db.commit()
    db.refresh(assistant_msg)

    ui_payload = final_data.get("ui_payload", {})
    if ui_payload:
        yield f"event: state\ndata: {json.dumps(ui_payload)}\n\n"

    yield (
        "event: done\n"
        f"data: {json.dumps({'session_id': chat_sess.id, 'message_id': assistant_msg.id, 'provider': final_data.get('provider', 'local')})}\n\n"
    )
