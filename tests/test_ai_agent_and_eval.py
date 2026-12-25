"""Phase 3 tests: Conversational AI agent, SSE streaming, multi-turn memory, security, and 40 intents."""

from __future__ import annotations

import httpx
import pytest

from app.main import create_app
from scripts.evaluate_agent import run_evaluation


@pytest.mark.asyncio
async def test_ai_agent_multiturn_clarifying_high_value_and_tracking(seeded_database) -> None:
    app = create_app()
    async with app.router.lifespan_context(app):
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app),
            base_url="http://testserver",
            timeout=20.0,
        ) as client:
            token = (
                await client.post(
                    "/api/eval/token",
                    json={"diet": "veg", "allergens": ["peanuts"], "city": "Bengaluru", "budget": 600},
                )
            ).json()["token"]
            other_token = (
                await client.post(
                    "/api/eval/token",
                    json={"diet": "veg", "allergens": [], "city": "Bengaluru", "budget": 600},
                )
            ).json()["token"]
            headers = {"Authorization": f"Bearer {token}"}

            # 1. Ambiguous prompt asks clarifying question
            amb = await client.post("/api/v1/chat", headers=headers, json={"message": "something nice"})
            assert amb.status_code == 200
            session_id = amb.json()["session_id"]
            assert "?" in amb.json()["message"]["content"]

            # 2. Natural-language constrained search via MCP
            sr = await client.post(
                "/api/v1/chat",
                headers=headers,
                json={
                    "session_id": session_id,
                    "message": "order something spicy under 300 that arrives in 30 minutes, no peanuts, I am vegetarian",
                },
            )
            assert sr.status_code == 200
            sr_msg = sr.json()["message"]
            assert sr_msg["toolTraces"][0]["toolName"] == "search_restaurants"
            assert sr_msg["toolTraces"][0]["status"] == "success"
            assert len(sr_msg["dishes"]) > 0
            for d in sr_msg["dishes"]:
                assert d["veg_type"] == "veg"
                assert "peanut" not in (d["allergens"] or [])
                assert d["price"] <= 300

            # 3. Multi-turn add + "make it two" via SSE stream
            add_res = await client.post(
                "/api/v1/chat",
                headers=headers,
                json={"session_id": session_id, "message": "add D0001"},
            )
            assert add_res.status_code == 200
            assert add_res.json()["message"]["toolTraces"][0]["toolName"] == "add_to_cart"

            stream_res = await client.post(
                "/api/v1/chat/stream",
                headers=headers,
                json={"session_id": session_id, "message": "make it two"},
            )
            assert stream_res.status_code == 200
            assert "event: tool_call" in stream_res.text
            assert "event: tool_result" in stream_res.text
            assert "event: token" in stream_res.text
            assert "event: done" in stream_res.text

            # 4. Preview order -> explicit confirmation -> track -> cancel
            prev_res = await client.post(
                "/api/v1/chat",
                headers=headers,
                json={"session_id": session_id, "message": "preview order"},
            )
            assert prev_res.status_code == 200
            preview = prev_res.json()["message"]["orderPreview"]
            assert preview is not None
            assert preview["confirmation_id"].startswith("conf_")

            # User isolation check on chat history
            idor_hist = await client.get(
                f"/api/v1/chat/sessions/{session_id}",
                headers={"Authorization": f"Bearer {other_token}"},
            )
            assert idor_hist.status_code == 404

            # Without a saved structured address, chat confirmation must refuse placing order
            no_addr_resp = await client.post(
                "/api/v1/chat",
                headers=headers,
                json={"session_id": session_id, "message": "yes confirm"},
            )
            assert no_addr_resp.status_code == 200
            assert no_addr_resp.json()["message"]["order"] is None
            assert "delivery address" in no_addr_resp.json()["message"]["content"].lower()

            # Save mandatory structured delivery address on profile, then confirm order
            save_addr = await client.put(
                "/api/v1/users/me",
                headers=headers,
                json={
                    "saved_address_details": {
                        "full_name": "Eval Customer",
                        "mobile_number": "+91 9876543210",
                        "house_number": "42B",
                        "street_name": "100 Feet Road",
                        "locality": "Indiranagar",
                        "landmark": "Near Metro",
                        "city": "Bengaluru",
                        "district": "Bengaluru Urban",
                        "state": "Karnataka",
                        "pin_code": "560038",
                    }
                },
            )
            assert save_addr.status_code == 200

            # Confirm and place order cleanly with saved mandatory address
            place_first = await client.post(
                "/api/v1/chat",
                headers=headers,
                json={"session_id": session_id, "message": "yes confirm"},
            )
            assert place_first.status_code == 200
            # Verify order placed and trackable
            assert place_first.json()["message"]["order"] is not None

            tr_res = await client.post(
                "/api/v1/chat",
                headers=headers,
                json={"session_id": session_id, "message": "track order"},
            )
            assert tr_res.status_code == 200
            assert tr_res.json()["message"]["toolTraces"][0]["toolName"] == "track_order"


@pytest.mark.asyncio
async def test_ai_agent_rejects_prompt_injection_and_all_40_intents(seeded_database) -> None:
    summary = await run_evaluation(40)
    assert summary["total_intents"] == 40
    assert summary["passed_count"] == 40
    assert summary["constraint_violations"] == 0
    assert summary["avg_tool_calls"] >= 0.8
