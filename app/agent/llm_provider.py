"""Pluggable external LLM provider interface (OpenAI, Gemini, OpenAI-compatible) + local planner config."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import httpx

from app.core.config import get_settings


@dataclass
class LLMToolCall:
    id: str
    name: str
    arguments: dict[str, Any]


@dataclass
class LLMResponse:
    content: str
    tool_calls: list[LLMToolCall] = field(default_factory=list)
    prompt_tokens: int = 0
    completion_tokens: int = 0
    estimated_cost_usd: float = 0.0


class LLMConfigurationError(RuntimeError):
    """Raised when an external LLM provider is selected without valid credentials."""


async def call_external_llm(
    *,
    messages: list[dict[str, Any]],
    tools: list[dict[str, Any]],
) -> LLMResponse:
    """Call configured external LLM provider (OpenAI / OpenAI-compatible / Gemini) with MCP tool schemas."""
    settings = get_settings()
    provider = settings.llm_provider
    api_key = settings.llm_api_key

    if provider == "local":
        raise LLMConfigurationError("Local deterministic MCP planner selected.")

    if not api_key:
        raise LLMConfigurationError(
            f"LLM_PROVIDER='{provider}' requires LLM_API_KEY to be configured in .env."
        )

    if provider in {"openai", "openai_compatible"}:
        base_url = (settings.llm_base_url or "https://api.openai.com/v1").rstrip("/")
        openai_tools = [
            {
                "type": "function",
                "function": {
                    "name": t["name"],
                    "description": t["description"],
                    "parameters": t["inputSchema"],
                },
            }
            for t in tools
        ]
        async with httpx.AsyncClient(timeout=45.0) as client:
            resp = await client.post(
                f"{base_url}/chat/completions",
                headers={
                    "Authorization": f"Bearer {api_key}",
                    "Content-Type": "application/json",
                },
                json={
                    "model": settings.llm_model,
                    "messages": messages,
                    "tools": openai_tools,
                    "tool_choice": "auto",
                    "temperature": 0.1,
                },
            )
            resp.raise_for_status()
            payload = resp.json()

        choice = payload["choices"][0]["message"]
        usage = payload.get("usage", {})
        parsed_calls: list[LLMToolCall] = []
        for tc in choice.get("tool_calls", []) or []:
            fn = tc.get("function", {})
            import json
            raw_args = fn.get("arguments") or "{}"
            args = json.loads(raw_args) if isinstance(raw_args, str) else raw_args
            parsed_calls.append(
                LLMToolCall(
                    id=tc.get("id", fn.get("name", "call")),
                    name=fn["name"],
                    arguments=args,
                )
            )
        p_tok = int(usage.get("prompt_tokens", 0))
        c_tok = int(usage.get("completion_tokens", 0))
        return LLMResponse(
            content=choice.get("content") or "",
            tool_calls=parsed_calls,
            prompt_tokens=p_tok,
            completion_tokens=c_tok,
            estimated_cost_usd=round((p_tok * 0.15 + c_tok * 0.60) / 1_000_000, 6),
        )

    if provider == "gemini":
        model = settings.llm_model or "gemini-2.5-flash"
        url = (
            f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
            f"?key={api_key}"
        )
        declarations = [
            {
                "name": t["name"],
                "description": t["description"],
                "parameters": t["inputSchema"],
            }
            for t in tools
        ]
        contents = []
        system_instruction = None
        for m in messages:
            if m["role"] == "system":
                system_instruction = {"parts": [{"text": m["content"]}]}
            elif m["role"] in {"user", "assistant"}:
                contents.append(
                    {
                        "role": "model" if m["role"] == "assistant" else "user",
                        "parts": [{"text": m["content"] or ""}],
                    }
                )
        body: dict[str, Any] = {
            "contents": contents,
            "tools": [{"functionDeclarations": declarations}],
        }
        if system_instruction:
            body["systemInstruction"] = system_instruction

        async with httpx.AsyncClient(timeout=45.0) as client:
            resp = await client.post(url, json=body)
            resp.raise_for_status()
            payload = resp.json()

        cand = payload["candidates"][0]["content"]["parts"]
        text_parts: list[str] = []
        parsed_calls = []
        for idx, part in enumerate(cand):
            if "text" in part:
                text_parts.append(part["text"])
            if "functionCall" in part:
                fc = part["functionCall"]
                parsed_calls.append(
                    LLMToolCall(
                        id=f"gemini_{idx}",
                        name=fc["name"],
                        arguments=dict(fc.get("args") or {}),
                    )
                )
        meta = payload.get("usageMetadata", {})
        p_tok = int(meta.get("promptTokenCount", 0))
        c_tok = int(meta.get("candidatesTokenCount", 0))
        return LLMResponse(
            content="\n".join(text_parts),
            tool_calls=parsed_calls,
            prompt_tokens=p_tok,
            completion_tokens=c_tok,
            estimated_cost_usd=round((p_tok * 0.10 + c_tok * 0.40) / 1_000_000, 6),
        )

    raise LLMConfigurationError(f"Unsupported LLM_PROVIDER: {provider}")
