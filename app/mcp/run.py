"""Standalone Remote MCP Server runner (Streamable HTTP on MCP_HOST:MCP_PORT)."""

from __future__ import annotations

import uvicorn

from app.core.config import get_settings
from app.core.logging import configure_logging
from app.mcp.server import build_standalone_mcp_app

mcp_app = build_standalone_mcp_app()


def main() -> None:
    settings = get_settings()
    configure_logging(settings.log_level)
    uvicorn.run(
        mcp_app,
        host=settings.mcp_host,
        port=settings.mcp_port,
        log_level=settings.log_level.lower(),
    )


if __name__ == "__main__":
    main()
