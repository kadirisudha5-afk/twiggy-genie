"""Comprehensive tests for mandatory structured delivery address validation at checkout."""

from __future__ import annotations

import httpx
import httpx2
import pytest
from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client

from app.main import create_app


VALID_ADDRESS = {
    "full_name": "Aarav Sharma",
    "mobile_number": "+91 9876543210",
    "house_number": "Flat 402, Sunshine Residency",
    "street_name": "12th Main Road",
    "locality": "Indiranagar",
    "landmark": "Near Metro Station",
    "city": "Bengaluru",
    "district": "Bengaluru Urban",
    "state": "Karnataka",
    "pin_code": "560038",
}


async def _setup_user_and_preview(client: httpx.AsyncClient, city: str = "Bengaluru"):
    eval_resp = await client.post(
        "/api/eval/token",
        json={"diet": "veg", "allergens": [], "city": city, "budget": 1000},
    )
    assert eval_resp.status_code == 200
    token = eval_resp.json()["token"]
    headers = {"Authorization": f"Bearer {token}"}

    add_resp = await client.post(
        "/api/v1/cart/items",
        headers=headers,
        json={"dish_id": "D0001", "quantity": 1},
    )
    assert add_resp.status_code == 200

    prev_resp = await client.post("/api/v1/orders/preview", headers=headers, json={})
    assert prev_resp.status_code == 200
    confirmation_id = prev_resp.json()["confirmation_id"]
    return token, headers, confirmation_id


@pytest.mark.asyncio
async def test_checkout_address_validation_negative_and_positive_cases(seeded_database) -> None:
    app = create_app()
    async with app.router.lifespan_context(app):
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app),
            base_url="http://testserver",
        ) as client:
            token, headers, confirmation_id = await _setup_user_and_preview(client)
            _, other_headers, _ = await _setup_user_and_preview(client)

            # 1. Attempt checkout without an address -> must fail (422)
            no_addr = await client.post(
                "/api/v1/orders/place",
                headers=headers,
                json={"confirmation_id": confirmation_id},
            )
            assert no_addr.status_code == 422

            # Legacy flat string alone without structured address -> must fail (422)
            flat_only = await client.post(
                "/api/v1/orders/place",
                headers=headers,
                json={
                    "confirmation_id": confirmation_id,
                    "delivery_address": "12 MG Road, Bengaluru",
                },
            )
            assert flat_only.status_code == 422

            # 2. Enter only house number -> must fail (422)
            only_house = await client.post(
                "/api/v1/orders/place",
                headers=headers,
                json={
                    "confirmation_id": confirmation_id,
                    "delivery_address_details": {"house_number": "Flat 402"},
                },
            )
            assert only_house.status_code == 422

            # 3. Leave district empty or whitespace-only -> must fail (422)
            for bad_district in ("", "   "):
                missing_dist = await client.post(
                    "/api/v1/orders/place",
                    headers=headers,
                    json={
                        "confirmation_id": confirmation_id,
                        "delivery_address_details": {**VALID_ADDRESS, "district": bad_district},
                    },
                )
                assert missing_dist.status_code == 422

            # 4. Enter invalid mobile numbers -> must fail (422)
            for bad_mobile in ("12345", "5123456789", "+449876543210", "abcdefghij", "   "):
                bad_mob_resp = await client.post(
                    "/api/v1/orders/place",
                    headers=headers,
                    json={
                        "confirmation_id": confirmation_id,
                        "delivery_address_details": {**VALID_ADDRESS, "mobile_number": bad_mobile},
                    },
                )
                assert bad_mob_resp.status_code == 422

            # 5. Enter invalid PIN codes -> must fail (422)
            for bad_pin in ("12345", "012345", "56001A", "1234567", "   "):
                bad_pin_resp = await client.post(
                    "/api/v1/orders/place",
                    headers=headers,
                    json={
                        "confirmation_id": confirmation_id,
                        "delivery_address_details": {**VALID_ADDRESS, "pin_code": bad_pin},
                    },
                )
                assert bad_pin_resp.status_code == 422

            # Invalid / unrecognized Indian state -> must fail (422)
            bad_state = await client.post(
                "/api/v1/orders/place",
                headers=headers,
                json={
                    "confirmation_id": confirmation_id,
                    "delivery_address_details": {**VALID_ADDRESS, "state": "California"},
                },
            )
            assert bad_state.status_code == 422

            # Whitespace-only mandatory street_name / locality / full_name -> must fail (422)
            for field in ("full_name", "house_number", "street_name", "locality", "city"):
                ws_resp = await client.post(
                    "/api/v1/orders/place",
                    headers=headers,
                    json={
                        "confirmation_id": confirmation_id,
                        "delivery_address_details": {**VALID_ADDRESS, field: "   "},
                    },
                )
                assert ws_resp.status_code == 422

            # 6 & 7 & 8. Complete valid address with special instructions left empty -> succeeds cleanly
            # Also confirms prior invalid attempts did NOT consume confirmation_id
            complete_no_landmark = {
                "full_name": "Aarav Sharma",
                "mobile_number": "9876543210",  # 10-digit without +91 prefix allowed
                "house_number": "Flat 402",
                "street_name": "12th Main Road",
                "locality": "Indiranagar",
                "landmark": "",
                "city": "Bengaluru",
                "district": "Bengaluru Urban",
                "state": "Karnataka",
                "pin_code": "560038",
            }
            placed = await client.post(
                "/api/v1/orders/place",
                headers=headers,
                json={
                    "confirmation_id": confirmation_id,
                    "delivery_address_details": complete_no_landmark,
                    "special_instructions": None,
                },
            )
            assert placed.status_code == 201, placed.text
            order_data = placed.json()
            order_id = order_data["id"]
            assert order_data["special_instructions"] is None

            # 9. Verify the complete address appears in saved order & tracking
            assert "Flat 402" in order_data["delivery_address"]
            assert "12th Main Road" in order_data["delivery_address"]
            assert "Bengaluru Urban" in order_data["delivery_address"]
            assert "Karnataka - 560038" in order_data["delivery_address"]
            assert order_data["delivery_address_details"]["district"] == "Bengaluru Urban"
            assert order_data["delivery_address_details"]["pin_code"] == "560038"
            assert order_data["delivery_address_details"]["mobile_number"] == "+91 9876543210"

            fetched = await client.get(f"/api/v1/orders/{order_id}", headers=headers)
            assert fetched.status_code == 200
            assert fetched.json()["delivery_address_details"] == order_data["delivery_address_details"]

            tracked = await client.get(f"/api/v1/orders/{order_id}/track", headers=headers)
            assert tracked.status_code == 200
            assert tracked.json()["delivery_address_details"]["state"] == "Karnataka"

            # 10. Verify saved address remains associated with the correct customer & isolated from others
            me_resp = await client.get("/api/v1/users/me", headers=headers)
            assert me_resp.status_code == 200
            assert me_resp.json()["saved_address_details"]["pin_code"] == "560038"

            other_me = await client.get("/api/v1/users/me", headers=other_headers)
            assert other_me.status_code == 200
            assert other_me.json()["saved_address_details"] is None

            other_order = await client.get(f"/api/v1/orders/{order_id}", headers=other_headers)
            assert other_order.status_code == 404


@pytest.mark.asyncio
async def test_mcp_place_order_enforces_complete_delivery_address(seeded_database) -> None:
    app = create_app()
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app),
        base_url="http://testserver",
    ) as api_client:
        token = (
            await api_client.post(
                "/api/eval/token",
                json={"diet": "veg", "allergens": [], "city": "Delhi", "budget": 1000},
            )
        ).json()["token"]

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
                    await session.call_tool("add_to_cart", {"dish_id": "D0001", "quantity": 1})
                    prev = await session.call_tool("preview_order", {})
                    import json
                    conf_id = json.loads(prev.content[0].text)["confirmation_id"]

                    # Placing without structured address via MCP must fail
                    bad_mcp = await session.call_tool(
                        "place_order",
                        {"confirmation_id": conf_id},
                    )
                    assert bad_mcp.is_error is True

                    # Placing with Union Territory ("Delhi") and complete fields must succeed
                    ok_mcp = await session.call_tool(
                        "place_order",
                        {
                            "confirmation_id": conf_id,
                            "delivery_address_details": {
                                **VALID_ADDRESS,
                                "city": "New Delhi",
                                "district": "Central Delhi",
                                "state": "Delhi",
                                "pin_code": "110001",
                            },
                        },
                    )
                    assert ok_mcp.is_error is False
                    placed_json = json.loads(ok_mcp.content[0].text)
                    assert placed_json["delivery_address_details"]["state"] == "Delhi"
                    assert placed_json["delivery_address_details"]["pin_code"] == "110001"
