"""JWT Bearer authentication context and ASGI wrapper for the Remote MCP server."""

from __future__ import annotations

import contextvars
import logging

from starlette.datastructures import Headers
from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Receive, Scope, Send

from app.core.config import get_settings
from app.core.security import TokenValidationError, decode_access_token
from app.db.session import get_session_factory
from app.models.user import User

logger = logging.getLogger(__name__)

_mcp_user_id_var: contextvars.ContextVar[str | None] = contextvars.ContextVar(
    "mcp_user_id", default=None
)


def get_current_mcp_user_id() -> str | None:
    """Return the authenticated user ID for the current MCP request, if any."""
    return _mcp_user_id_var.get()


class MCPBearerAuthASGIApp:
    """ASGI wrapper extracting and validating JWT bearer tokens for MCP requests."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        headers = Headers(scope=scope)
        auth_header = headers.get("authorization")
        user_id: str | None = None

        if auth_header:
            scheme, _, token = auth_header.partition(" ")
            if scheme.lower() != "bearer" or not token.strip():
                resp = JSONResponse(
                    {"error": "invalid_token", "detail": "Expected Authorization: Bearer <token>."},
                    status_code=401,
                    headers={"WWW-Authenticate": "Bearer"},
                )
                await resp(scope, receive, send)
                return

            try:
                payload = decode_access_token(token.strip())
            except TokenValidationError as exc:
                resp = JSONResponse(
                    {"error": "invalid_token", "detail": str(exc)},
                    status_code=401,
                    headers={"WWW-Authenticate": "Bearer"},
                )
                await resp(scope, receive, send)
                return

            session = get_session_factory()()
            try:
                user = session.get(User, payload["sub"])
                if user is None or not user.is_active:
                    resp = JSONResponse(
                        {"error": "invalid_token", "detail": "User not found or inactive."},
                        status_code=401,
                        headers={"WWW-Authenticate": "Bearer"},
                    )
                    await resp(scope, receive, send)
                    return
                user_id = user.id
            finally:
                session.close()
        elif get_settings().mcp_require_auth:
            resp = JSONResponse(
                {"error": "unauthorized", "detail": "Bearer token required for MCP server."},
                status_code=401,
                headers={"WWW-Authenticate": "Bearer"},
            )
            await resp(scope, receive, send)
            return

        ctx_token = _mcp_user_id_var.set(user_id)
        try:
            await self.app(scope, receive, send)
        finally:
            _mcp_user_id_var.reset(ctx_token)
