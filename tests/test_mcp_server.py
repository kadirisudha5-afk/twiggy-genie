"""End-to-end MCP protocol tests over Streamable HTTP transport."""

from __future__ import annotations

import json
from datetime import timedelta

import httpx
import httpx2
import pytest
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client

from app.core.security import create_access_token
from app.main import create_app
from app.mcp.server import build_standalone_mcp_app


@pytest.mark.asyncio
async def test_mcp_eight_tools_eval_token_and_authenticated_commerce_flow(seeded_database) -> None:
    app = create_app()

    # Use POST /api/eval/token directly to obtain a Bearer token usable on MCP
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app),
        base_url="http://testserver",
    ) as api_client:
        eval_resp = await api_client.post(
            "/api/eval/token",
            json={
                "diet": "veg",
                "allergens": ["peanuts"],
                "city": "Bengaluru",
                "budget": 1000,
            },
        )
        assert eval_resp.status_code == 200
        token = eval_resp.json()["token"]

        other_eval = await api_client.post(
            "/api/eval/token",
            json={"diet": "veg", "allergens": [], "city": "Bengaluru", "budget": 500},
        )
        other_token = other_eval.json()["token"]

    # Unauthenticated, invalid, and expired tokens must be rejected at /mcp with HTTP 401
    expired_token, _ = create_access_token("nonexistent-user", expires_delta=timedelta(seconds=-5))
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app),
        base_url="http://testserver",
    ) as raw_client:
        no_auth = await raw_client.post(
            "/mcp",
            headers={"Content-Type": "application/json"},
            json={"jsonrpc": "2.0", "id": 1, "method": "initialize"},
        )
        assert no_auth.status_code == 401

        bad_mcp = await raw_client.post(
            "/mcp",
            headers={"Authorization": "Bearer invalid-token", "Content-Type": "application/json"},
            json={"jsonrpc": "2.0", "id": 1, "method": "initialize"},
        )
        assert bad_mcp.status_code == 401

        exp_mcp = await raw_client.post(
            "/mcp",
            headers={"Authorization": f"Bearer {expired_token}", "Content-Type": "application/json"},
            json={"jsonrpc": "2.0", "id": 1, "method": "initialize"},
        )
        assert exp_mcp.status_code == 401

    transport = httpx2.ASGITransport(app=app)
    async with app.router.lifespan_context(app):
        async with httpx2.AsyncClient(
            transport=transport,
            base_url="http://testserver",
            headers={"Authorization": f"Bearer {token}"},
        ) as mcp_http_client:
            async with streamable_http_client(
                "http://testserver/mcp",
                http_client=mcp_http_client,
            ) as (read_stream, write_stream):
                async with ClientSession(read_stream, write_stream) as session:
                    await session.initialize()

                    tools_result = await session.list_tools()
                    tool_names = {t.name for t in tools_result.tools}
                    assert tool_names == {
                        "search_restaurants",
                        "get_menu",
                        "add_to_cart",
                        "view_cart",
                        "preview_order",
                        "place_order",
                        "track_order",
                        "cancel_order",
                    }
                    assert len(tools_result.tools) == 8

                    rest_res = await session.call_tool(
                        "search_restaurants",
                        {"city": "Bengaluru", "min_spice_level": 3, "max_price": 300},
                    )
                    assert not rest_res.is_error
                    rest_data = json.loads(rest_res.content[0].text)
                    assert rest_data["count"] > 0

                    menu_res = await session.call_tool("get_menu", {"restaurant_id": "R001"})
                    assert not menu_res.is_error
                    menu_data = json.loads(menu_res.content[0].text)
                    assert menu_data["restaurant"]["id"] == "R001"
                    assert all(d["veg_type"] == "veg" for d in menu_data["dishes"])
                    assert all("peanut" not in (d["allergens"] or []) for d in menu_data["dishes"])

                    # Non-veg dish D0002 rejected by backend guardrail
                    bad_add = await session.call_tool("add_to_cart", {"dish_id": "D0002", "quantity": 1})
                    assert bad_add.is_error is True

                    # Invalid quantity argument rejected
                    bad_qty = await session.call_tool("add_to_cart", {"dish_id": "D0001", "quantity": -1})
                    assert bad_qty.is_error is True

                    add_res = await session.call_tool("add_to_cart", {"dish_id": "D0001", "quantity": 1})
                    assert not add_res.is_error
                    cart_data = json.loads(add_res.content[0].text)
                    assert cart_data["item_count"] == 1

                    view_res = await session.call_tool("view_cart", {})
                    assert not view_res.is_error
                    assert json.loads(view_res.content[0].text)["restaurant_id"] == "R001"

                    prev_res = await session.call_tool("preview_order", {})
                    assert not prev_res.is_error
                    prev_data = json.loads(prev_res.content[0].text)
                    conf_id = prev_data["confirmation_id"]
                    assert conf_id.startswith("conf_")
                    assert prev_data["requires_confirmation"] is True
                    assert prev_data["estimated_eta_minutes"] > 0

                    valid_mcp_address = {
                        "full_name": "MCP Customer",
                        "mobile_number": "+91 9876543210",
                        "house_number": "No. 24",
                        "street_name": "Church Street",
                        "locality": "Ashok Nagar",
                        "city": "Bengaluru",
                        "district": "Bengaluru Urban",
                        "state": "Karnataka",
                        "pin_code": "560001",
                    }

                    # Invalid confirmation_id rejected
                    bad_place = await session.call_tool(
                        "place_order",
                        {
                            "confirmation_id": "conf_invalid",
                            "delivery_address_details": valid_mcp_address,
                        },
                    )
                    assert bad_place.is_error is True

                    place_res = await session.call_tool(
                        "place_order",
                        {
                            "confirmation_id": conf_id,
                            "delivery_address_details": valid_mcp_address,
                        },
                    )
                    assert not place_res.is_error
                    order_data = json.loads(place_res.content[0].text)
                    order_id = order_data["id"]
                    assert order_data["confirmation_id"] == conf_id

                    track_res = await session.call_tool("track_order", {"order_id": order_id})
                    assert not track_res.is_error
                    assert json.loads(track_res.content[0].text)["order_id"] == order_id

                    cancel_res = await session.call_tool("cancel_order", {"order_id": order_id})
                    assert not cancel_res.is_error
                    assert json.loads(cancel_res.content[0].text)["status"] == "CANCELLED"

        # Verify user isolation: another eval token cannot track User 1's order
        async with httpx2.AsyncClient(
            transport=transport,
            base_url="http://testserver",
            headers={"Authorization": f"Bearer {other_token}"},
        ) as other_http_client:
            async with streamable_http_client(
                "http://testserver/mcp",
                http_client=other_http_client,
            ) as (read_stream, write_stream):
                async with ClientSession(read_stream, write_stream) as other_session:
                    await other_session.initialize()
                    idor_track = await other_session.call_tool("track_order", {"order_id": order_id})
                    assert idor_track.is_error is True


@pytest.mark.asyncio
async def test_standalone_mcp_app_lists_eight_tools_with_auth(seeded_database) -> None:
    standalone = build_standalone_mcp_app()
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=create_app()),
        base_url="http://testserver",
    ) as api_client:
        token = (
            await api_client.post(
                "/api/eval/token",
                json={"diet": "nonveg", "allergens": [], "city": "Mumbai", "budget": 500},
            )
        ).json()["token"]

    transport = httpx2.ASGITransport(app=standalone)
    async with standalone.router.lifespan_context(standalone):
        async with httpx2.AsyncClient(
            transport=transport,
            base_url="http://testserver",
            headers={"Authorization": f"Bearer {token}"},
        ) as mcp_http_client:
            async with streamable_http_client(
                "http://testserver/mcp",
                http_client=mcp_http_client,
            ) as (read_stream, write_stream):
                async with ClientSession(read_stream, write_stream) as session:
                    await session.initialize()
                    tools_result = await session.list_tools()
                    assert len(tools_result.tools) == 8
