"""FastAPI application entrypoint mounting REST commerce API and /mcp Streamable HTTP."""

from __future__ import annotations

import asyncio
import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import inspect
from starlette.routing import Route

from app.api.routes import health
from app.api.v1 import auth, carts, chat, eval as eval_api, orders, restaurants, users
from app.core.config import get_settings
from app.core.logging import configure_logging
from app.db.base import Base
from app.db.session import get_engine
import app.models  # noqa: F401
from app.mcp.server import create_mcp_asgi_handler, create_mcp_session_manager
from app.services.exceptions import DomainError
from app.services.order_service import order_simulator

logger = logging.getLogger(__name__)


def _ensure_database_schema() -> None:
    """Ensure database tables exist if server starts against an uninitialized database."""
    engine = get_engine()
    if inspect(engine).has_table("users"):
        return
    alembic_ini = Path(__file__).resolve().parent.parent / "alembic.ini"
    if alembic_ini.exists():
        from alembic import command
        from alembic.config import Config

        cfg = Config(str(alembic_ini))
        command.upgrade(cfg, "head")
    else:
        Base.metadata.create_all(bind=engine)


def create_app() -> FastAPI:
    """Create and configure the Twiggy Genie FastAPI application."""
    settings = get_settings()
    configure_logging(settings.log_level)

    mcp_session_manager = create_mcp_session_manager()
    mcp_asgi_handler = create_mcp_asgi_handler(mcp_session_manager)

    @asynccontextmanager
    async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
        if settings.app_env != "testing":
            _ensure_database_schema()
        order_simulator.set_loop(asyncio.get_running_loop())
        async with mcp_session_manager.run():
            try:
                yield
            finally:
                await order_simulator.shutdown()
                order_simulator.set_loop(None)

    application = FastAPI(
        title=settings.app_name,
        version="1.0.0",
        description="Twiggy Genie AI-Powered Food Commerce Platform Backend & Authenticated MCP Server",
        lifespan=lifespan,
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_origin_regex=settings.cors_origin_regex,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @application.exception_handler(DomainError)
    async def domain_error_handler(_request: Request, exc: DomainError) -> JSONResponse:
        headers = {"WWW-Authenticate": "Bearer"} if exc.status_code == 401 else None
        return JSONResponse(
            status_code=exc.status_code,
            content={
                "error": exc.error_code,
                "detail": exc.message,
                "details": exc.details,
            },
            headers=headers,
        )

    @application.exception_handler(Exception)
    async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
        logger.exception(
            "Unhandled server exception on %s %s",
            request.method,
            request.url.path,
        )
        return JSONResponse(
            status_code=500,
            content={
                "error": "internal_server_error",
                "detail": "An unexpected internal error occurred.",
                "details": {},
            },
        )

    application.include_router(health.router)
    application.include_router(auth.router)
    application.include_router(users.router)
    application.include_router(eval_api.router)
    application.include_router(restaurants.router)
    application.include_router(carts.router)
    application.include_router(orders.router)
    application.include_router(chat.router)

    # Serve Authenticated Remote MCP Streamable HTTP transport at MCP_PATH (default /mcp)
    application.router.routes.append(
        Route(settings.mcp_path, endpoint=mcp_asgi_handler, methods=["GET", "POST", "DELETE"])
    )

    return application


app = create_app()
