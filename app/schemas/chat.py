"""Schemas for conversational AI agent chat sessions and streaming traces."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=2000)
    session_id: str | None = Field(default=None, max_length=36)


class ToolTraceOut(BaseModel):
    id: str
    toolName: str
    status: str
    args: dict[str, Any] = Field(default_factory=dict)
    durationMs: int | None = None
    summary: str
    errorDetail: str | None = None
    timestamp: str


class ChatMessageOut(BaseModel):
    id: str
    role: str
    content: str
    toolTraces: list[ToolTraceOut] = Field(default_factory=list)
    restaurants: list[dict[str, Any]] | None = None
    dishes: list[dict[str, Any]] | None = None
    menu: dict[str, Any] | None = None
    orderPreview: dict[str, Any] | None = None
    order: dict[str, Any] | None = None
    created_at: datetime


class ChatResponse(BaseModel):
    session_id: str
    message: ChatMessageOut
    memory_state: dict[str, Any] = Field(default_factory=dict)
    provider: str


class ChatHistoryResponse(BaseModel):
    session_id: str
    title: str
    messages: list[ChatMessageOut] = Field(default_factory=list)
    memory_state: dict[str, Any] = Field(default_factory=dict)
