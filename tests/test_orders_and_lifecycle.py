"""Tests for two-step confirmation security, budget/high-value guardrails, and lifecycle simulator."""

from __future__ import annotations

import time
from datetime import datetime, timedelta, timezone

from sqlalchemy import select

from app.db.session import get_session_factory
from app.models.confirmation import Confirmation


VALID_TEST_ADDRESS = {
    "full_name": "Order Lifecycle User",
    "mobile_number": "+91 9876543210",
    "house_number": "Flat 301",
    "street_name": "100 Feet Road",
    "locality": "Indiranagar",
    "landmark": "Near KFC Signal",
    "city": "Bengaluru",
    "district": "Bengaluru Urban",
    "state": "Karnataka",
    "pin_code": "560038",
}


def test_order_preview_confirmation_security_and_high_value_guardrail(client, register_and_login) -> None:
    _, _, headers = register_and_login(
        email="order.flow@example.com",
        diet="veg",
        allergens=[],
        city="Bengaluru",
        default_budget_inr=1000.0,
    )
    _, _, other_headers = register_and_login(
        email="order.other@example.com",
        diet="veg",
        allergens=[],
        city="Bengaluru",
    )

    add_resp = client.post(
        "/api/v1/cart/items",
        headers=headers,
        json={"dish_id": "D0001", "quantity": 10},
    )
    assert add_resp.status_code == 200

    preview_resp = client.post("/api/v1/orders/preview", headers=headers, json={})
    assert preview_resp.status_code == 200
    preview = preview_resp.json()
    conf_id = preview["confirmation_id"]
    assert conf_id.startswith("conf_")
    assert preview["subtotal_inr"] == 3430.0
    assert preview["total_inr"] > 2000.0
    assert preview["requires_confirmation"] is True
    assert preview["requires_high_value_reconfirmation"] is True
    assert preview["within_budget"] is False
    assert preview["estimated_eta_minutes"] > preview["estimated_prep_minutes"]

    # Missing confirmation_id -> 422
    missing_conf = client.post("/api/v1/orders/place", headers=headers, json={})
    assert missing_conf.status_code == 422

    # Invalid confirmation_id -> 422
    invalid_conf = client.post(
        "/api/v1/orders/place",
        headers=headers,
        json={
            "confirmation_id": "conf_nonexistent",
            "confirm_high_value": True,
            "confirm_budget_override": True,
            "delivery_address_details": VALID_TEST_ADDRESS,
        },
    )
    assert invalid_conf.status_code == 422
    assert invalid_conf.json()["error"] == "confirmation_invalid"

    # Cross-user confirmation -> 403
    client.post("/api/v1/cart/items", headers=other_headers, json={"dish_id": "D0001", "quantity": 1})
    cross_user = client.post(
        "/api/v1/orders/place",
        headers=other_headers,
        json={"confirmation_id": conf_id, "delivery_address_details": VALID_TEST_ADDRESS},
    )
    assert cross_user.status_code == 403

    # High value without confirm_high_value=True -> 422
    no_hv = client.post(
        "/api/v1/orders/place",
        headers=headers,
        json={
            "confirmation_id": conf_id,
            "confirm_high_value": False,
            "delivery_address_details": VALID_TEST_ADDRESS,
        },
    )
    assert no_hv.status_code == 422
    assert no_hv.json()["error"] == "high_value_confirmation_required"

    # Budget exceeded without confirm_budget_override=True -> 422
    no_budget_override = client.post(
        "/api/v1/orders/place",
        headers=headers,
        json={
            "confirmation_id": conf_id,
            "confirm_high_value": True,
            "confirm_budget_override": False,
            "delivery_address_details": VALID_TEST_ADDRESS,
        },
    )
    assert no_budget_override.status_code == 422
    assert no_budget_override.json()["error"] == "budget_exceeded"

    # Valid placement with both explicit confirmations
    placed = client.post(
        "/api/v1/orders/place",
        headers=headers,
        json={
            "confirmation_id": conf_id,
            "confirm_high_value": True,
            "confirm_budget_override": True,
            "delivery_address_details": VALID_TEST_ADDRESS,
            "idempotency_key": "idem-high-value-001",
        },
    )
    assert placed.status_code == 201
    order = placed.json()
    assert order["status"] == "PLACED"
    assert order["order_number"].startswith("TWG-")
    assert order["confirmation_id"] == conf_id
    assert order["high_value_confirmed"] is True
    assert client.get("/api/v1/cart", headers=headers).json()["item_count"] == 0

    # Idempotent retry returns the same order
    retry = client.post(
        "/api/v1/orders/place",
        headers=headers,
        json={
            "confirmation_id": conf_id,
            "confirm_high_value": True,
            "confirm_budget_override": True,
            "idempotency_key": "idem-high-value-001",
        },
    )
    assert retry.status_code == 201
    assert retry.json()["id"] == order["id"]

    # Reused confirmation_id without idempotency_key is rejected once cart has items again
    client.post("/api/v1/cart/items", headers=headers, json={"dish_id": "D0001", "quantity": 1})
    reused = client.post(
        "/api/v1/orders/place",
        headers=headers,
        json={
            "confirmation_id": conf_id,
            "confirm_budget_override": True,
            "delivery_address_details": VALID_TEST_ADDRESS,
        },
    )
    assert reused.status_code == 409


def test_expired_and_modified_cart_confirmations_rejected(client, register_and_login) -> None:
    _, _, headers = register_and_login(
        email="order.expiry@example.com",
        diet="veg",
        allergens=[],
        city="Bengaluru",
    )
    client.post("/api/v1/cart/items", headers=headers, json={"dish_id": "D0001", "quantity": 1})
    conf_1 = client.post("/api/v1/orders/preview", headers=headers, json={}).json()["confirmation_id"]

    # Modify cart after preview -> conflict
    client.post("/api/v1/cart/items", headers=headers, json={"dish_id": "D0001", "quantity": 1})
    modified_resp = client.post(
        "/api/v1/orders/place",
        headers=headers,
        json={"confirmation_id": conf_1, "delivery_address_details": VALID_TEST_ADDRESS},
    )
    assert modified_resp.status_code == 409

    # Fresh preview, then expire it in DB
    conf_2 = client.post("/api/v1/orders/preview", headers=headers, json={}).json()["confirmation_id"]
    session = get_session_factory()()
    try:
        row = session.scalar(select(Confirmation).where(Confirmation.confirmation_id == conf_2))
        assert row is not None
        row.expires_at = datetime.now(timezone.utc) - timedelta(minutes=1)
        session.commit()
    finally:
        session.close()

    expired_resp = client.post(
        "/api/v1/orders/place",
        headers=headers,
        json={"confirmation_id": conf_2, "delivery_address_details": VALID_TEST_ADDRESS},
    )
    assert expired_resp.status_code == 422
    assert expired_resp.json()["error"] == "confirmation_invalid"


def test_order_lifecycle_simulator_tracking_and_cancellation(client, register_and_login) -> None:
    _, _, headers = register_and_login(
        email="lifecycle@example.com",
        diet="veg",
        allergens=[],
        city="Bengaluru",
    )
    client.post("/api/v1/cart/items", headers=headers, json={"dish_id": "D0001", "quantity": 1})
    conf_id = client.post("/api/v1/orders/preview", headers=headers, json={}).json()["confirmation_id"]
    placed = client.post(
        "/api/v1/orders/place",
        headers=headers,
        json={"confirmation_id": conf_id, "delivery_address_details": VALID_TEST_ADDRESS},
    )
    assert placed.status_code == 201
    order_id = placed.json()["id"]

    deadline = time.time() + 3.0
    final_status = "PLACED"
    events_count = 1
    while time.time() < deadline:
        track_resp = client.get(f"/api/v1/orders/{order_id}/track", headers=headers)
        assert track_resp.status_code == 200
        body = track_resp.json()
        final_status = body["status"]
        events_count = len(body["events"])
        if final_status == "DELIVERED":
            break
        time.sleep(0.08)

    assert final_status == "DELIVERED"
    assert events_count == 5
    statuses = [e["status"] for e in track_resp.json()["events"]]
    assert statuses == ["PLACED", "ACCEPTED", "PREPARING", "OUT_FOR_DELIVERY", "DELIVERED"]

    # Cannot cancel or advance terminal DELIVERED order
    assert client.post(f"/api/v1/orders/{order_id}/cancel", headers=headers).status_code == 409
    assert client.post(f"/api/v1/orders/{order_id}/advance", headers=headers).status_code == 409

    # Test immediate cancellation while PLACED
    client.post("/api/v1/cart/items", headers=headers, json={"dish_id": "D0001", "quantity": 1})
    conf_cancel = client.post("/api/v1/orders/preview", headers=headers, json={}).json()["confirmation_id"]
    order_to_cancel = client.post(
        "/api/v1/orders/place",
        headers=headers,
        json={"confirmation_id": conf_cancel, "delivery_address_details": VALID_TEST_ADDRESS},
    ).json()["id"]
    cancelled = client.post(f"/api/v1/orders/{order_to_cancel}/cancel", headers=headers)
    assert cancelled.status_code == 200
    assert cancelled.json()["status"] == "CANCELLED"
