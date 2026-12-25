"""Conversational AI Agent REST and SSE streaming endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Request
from fastapi.responses import StreamingResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.chat import ChatHistoryResponse, ChatRequest, ChatResponse
from app.services.chat_service import execute_chat_turn, get_chat_history, stream_chat_turn_sse

router = APIRouter(prefix="/api/v1/chat", tags=["AI Agent Chat"])
_bearer_scheme = HTTPBearer(auto_error=False)


@router.post("", response_model=ChatResponse)
async def chat_turn(
    payload: ChatRequest,
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer_scheme),
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_db),
) -> ChatResponse:
    token = credentials.credentials if credentials else ""
    return await execute_chat_turn(
        session,
        user=current_user,
        bearer_token=token,
        message_text=payload.message,
        session_id=payload.session_id,
        asgi_app=request.app,
    )


@router.post("/stream")
async def chat_turn_stream(
    payload: ChatRequest,
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer_scheme),
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_db),
) -> StreamingResponse:
    token = credentials.credentials if credentials else ""
    generator = stream_chat_turn_sse(
        session,
        user=current_user,
        bearer_token=token,
        message_text=payload.message,
        session_id=payload.session_id,
        asgi_app=request.app,
    )
    return StreamingResponse(generator, media_type="text/event-stream")


@router.get("/sessions/{session_id}", response_model=ChatHistoryResponse)
def get_session_history(
    session_id: str,
    current_user: User = Depends(get_current_user),
    session: Session = Depends(get_db),
) -> ChatHistoryResponse:
    return get_chat_history(session, current_user, session_id)
