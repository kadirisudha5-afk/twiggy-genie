"""Authenticated MCP Client bridge connecting the AI agent to /mcp over Streamable HTTP."""

from __future__ import annotations

import json
import time
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass
from typing import Any

import httpx2
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client

from app.core.config import get_settings


@dataclass
class MCPToolResult:
    tool_name: str
    args: dict[str, Any]
    success: bool
    duration_ms: int
    data: dict[str, Any] | None = None
    error: str | None = None


class MCPAgentBridge:
    """Executes real MCP tool calls against Twiggy Genie's authenticated /mcp endpoint."""

    def __init__(
        self,
        *,
        bearer_token: str,
        mcp_url: str | None = None,
        asgi_app: Any | None = None,
    ) -> None:
        self.bearer_token = bearer_token
        self.mcp_url = mcp_url or get_settings().mcp_server_url
        self.asgi_app = asgi_app

    @asynccontextmanager
    async def session(self) -> AsyncIterator[ClientSession]:
        """Open an authenticated MCP ClientSession over Streamable HTTP."""
        headers = {"Authorization": f"Bearer {self.bearer_token}"}
        if self.asgi_app is not None:
            transport = httpx2.ASGITransport(app=self.asgi_app)
            async with httpx2.AsyncClient(
                transport=transport,
                base_url="http://testserver",
                headers=headers,
                timeout=30.0,
            ) as http_client:
                async with streamable_http_client(
                    "http://testserver/mcp",
                    http_client=http_client,
                    terminate_on_close=False,
                ) as (read_stream, write_stream):
                    async with ClientSession(read_stream, write_stream) as mcp_session:
                        await mcp_session.initialize()
                        yield mcp_session
        else:
            async with httpx2.AsyncClient(
                headers=headers,
                timeout=30.0,
            ) as http_client:
                async with streamable_http_client(
                    self.mcp_url,
                    http_client=http_client,
                ) as (read_stream, write_stream):
                    async with ClientSession(read_stream, write_stream) as mcp_session:
                        await mcp_session.initialize()
                        yield mcp_session

    async def list_tools(self, session: ClientSession) -> list[dict[str, Any]]:
        """Retrieve live tool definitions from the MCP server."""
        result = await session.list_tools()
        return [
            {
                "name": t.name,
                "description": t.description or "",
                "inputSchema": getattr(t, "input_schema", None) or {},
            }
            for t in result.tools
        ]

    async def call_tool(
        self,
        session: ClientSession,
        tool_name: str,
        args: dict[str, Any],
    ) -> MCPToolResult:
        """Invoke an MCP tool over the wire and parse its structured JSON response or error."""
        started = time.perf_counter()
        res = await session.call_tool(tool_name, args)
        duration_ms = int((time.perf_counter() - started) * 1000)

        text_parts: list[str] = []
        for item in res.content:
            txt = getattr(item, "text", None)
            if txt:
                text_parts.append(txt)
        raw_text = "\n".join(text_parts).strip()

        if res.is_error:
            return MCPToolResult(
                tool_name=tool_name,
                args=args,
                success=False,
                duration_ms=duration_ms,
                error=raw_text or f"Tool '{tool_name}' returned an error.",
            )

        parsed: dict[str, Any] = {}
        if raw_text:
            try:
                parsed = json.loads(raw_text)
            except json.JSONDecodeError:
                parsed = {"raw": raw_text}

        return MCPToolResult(
            tool_name=tool_name,
            args=args,
            success=True,
            duration_ms=duration_ms,
            data=parsed,
        )
