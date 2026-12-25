"""Tests for cart management, user isolation, and independent backend guardrails."""

from __future__ import annotations

from sqlalchemy import select

from app.db.session import get_session_factory
from app.models.dish import Dish
from app.models.restaurant import Restaurant


def _find_dish_id(
    *,
    veg_type: str | None = None,
    allergen: str | None = None,
    restaurant_id: str | None = None,
    jain_friendly: bool | None = None,
    open_only: bool = False,
) -> str:
    session = get_session_factory()()
    try:
        stmt = select(Dish)
        if open_only:
            stmt = stmt.join(Restaurant, Dish.restaurant_id == Restaurant.id).where(
                Restaurant.is_open.is_(True)
            )
        dishes = session.scalars(stmt).all()
        for d in dishes:
            if veg_type and d.veg_type != veg_type:
                continue
            if jain_friendly is not None and d.jain_friendly != jain_friendly:
                continue
            if allergen and allergen not in (d.allergens or []):
                continue
            if restaurant_id and d.restaurant_id != restaurant_id:
                continue
            return d.id
        raise AssertionError("No matching dish found in dataset")
    finally:
        session.close()


def test_cart_rejects_closed_restaurant_diet_and_allergens(client, register_and_login) -> None:
    _, _, veg_peanut_headers = register_and_login(
        email="guardrail.veg@example.com",
        diet="veg",
        allergens=["peanuts"],
        city="Bengaluru",
    )

    closed_dish = _find_dish_id(restaurant_id="R013")
    resp_closed = client.post(
        "/api/v1/cart/items",
        headers=veg_peanut_headers,
        json={"dish_id": closed_dish, "quantity": 1},
    )
    assert resp_closed.status_code == 409
    assert resp_closed.json()["error"] == "restaurant_closed"

    resp_diet = client.post(
        "/api/v1/cart/items",
        headers=veg_peanut_headers,
        json={"dish_id": "D0002", "quantity": 1},
    )
    assert resp_diet.status_code == 422
    assert resp_diet.json()["error"] == "dietary_violation"

    peanut_veg_dish = _find_dish_id(veg_type="veg", allergen="peanut", restaurant_id="R001")
    resp_allergen = client.post(
        "/api/v1/cart/items",
        headers=veg_peanut_headers,
        json={"dish_id": peanut_veg_dish, "quantity": 1},
    )
    assert resp_allergen.status_code == 422
    assert resp_allergen.json()["error"] == "allergen_violation"

    ok_resp = client.post(
        "/api/v1/cart/items",
        headers=veg_peanut_headers,
        json={"dish_id": "D0001", "quantity": 2},
    )
    assert ok_resp.status_code == 200
    cart = ok_resp.json()
    assert cart["restaurant_id"] == "R001"
    assert cart["item_count"] == 2
    assert cart["subtotal_inr"] == 686.0
    item_id = cart["items"][0]["item_id"]

    # Update quantity by item_id
    upd_resp = client.put(
        f"/api/v1/cart/items/{item_id}",
        headers=veg_peanut_headers,
        json={"quantity": 3},
    )
    assert upd_resp.status_code == 200
    assert upd_resp.json()["item_count"] == 3
    assert upd_resp.json()["subtotal_inr"] == 1029.0

    # Delete item by item_id
    del_resp = client.delete(f"/api/v1/cart/items/{item_id}", headers=veg_peanut_headers)
    assert del_resp.status_code == 200
    assert del_resp.json()["item_count"] == 0


def test_eggetarian_jain_unknown_allergens_and_unavailable_dish(client, register_and_login) -> None:
    _, _, egg_headers = register_and_login(
        email="guardrail.egg@example.com",
        diet="eggetarian",
        allergens=[],
        city="Bengaluru",
    )
    egg_dish = _find_dish_id(veg_type="egg", open_only=True)
    nonveg_dish = _find_dish_id(veg_type="nonveg", open_only=True)

    assert client.post("/api/v1/cart/items", headers=egg_headers, json={"dish_id": egg_dish, "quantity": 1}).status_code == 200
    nonveg_resp = client.post("/api/v1/cart/items", headers=egg_headers, json={"dish_id": nonveg_dish, "quantity": 1})
    assert nonveg_resp.status_code == 422
    assert nonveg_resp.json()["error"] == "dietary_violation"

    # Unknown allergen metadata (allergens=None) and unavailable dish handling
    session = get_session_factory()()
    orig_allergens = None
    try:
        target = session.get(Dish, "D0005")
        assert target is not None
        orig_allergens = target.allergens
        target.allergens = None
        session.commit()

        _, _, allergic_headers = register_and_login(
            email="guardrail.unknown.allergen@example.com",
            diet="veg",
            allergens=["peanut"],
            city="Bengaluru",
        )
        unknown_resp = client.post(
            "/api/v1/cart/items",
            headers=allergic_headers,
            json={"dish_id": "D0005", "quantity": 1},
        )
        assert unknown_resp.status_code == 422
        assert unknown_resp.json()["error"] == "allergen_violation"

        # Mark unavailable
        target.allergens = orig_allergens
        target.is_available = False
        session.commit()

        unavail_resp = client.post(
            "/api/v1/cart/items",
            headers=allergic_headers,
            json={"dish_id": "D0005", "quantity": 1},
        )
        assert unavail_resp.status_code == 409
        assert unavail_resp.json()["error"] == "dish_unavailable"
    finally:
        target = session.get(Dish, "D0005")
        if target is not None:
            target.allergens = orig_allergens if orig_allergens is not None else []
            target.is_available = True
            session.commit()
        session.close()


def test_jain_guardrail_single_restaurant_and_user_isolation(client, register_and_login) -> None:
    _, _, jain_headers = register_and_login(
        email="guardrail.jain@example.com",
        diet="jain",
        allergens=[],
        city="Bengaluru",
    )
    _, _, other_headers = register_and_login(
        email="guardrail.other@example.com",
        diet="veg",
        allergens=[],
        city="Bengaluru",
    )

    resp_non_jain = client.post(
        "/api/v1/cart/items",
        headers=jain_headers,
        json={"dish_id": "D0001", "quantity": 1},
    )
    assert resp_non_jain.status_code == 422
    assert resp_non_jain.json()["error"] == "dietary_violation"

    resp_jain = client.post(
        "/api/v1/cart/items",
        headers=jain_headers,
        json={"dish_id": "D0003", "quantity": 1},
    )
    assert resp_jain.status_code == 200
    jain_item_id = resp_jain.json()["items"][0]["item_id"]

    # Other user has isolated empty cart and cannot mutate Jain user's cart item
    assert client.get("/api/v1/cart", headers=other_headers).json()["item_count"] == 0
    assert client.delete(f"/api/v1/cart/items/{jain_item_id}", headers=other_headers).status_code == 404

    r002_jain_dish = _find_dish_id(veg_type="veg", jain_friendly=True, restaurant_id="R002")
    resp_conflict = client.post(
        "/api/v1/cart/items",
        headers=jain_headers,
        json={"dish_id": r002_jain_dish, "quantity": 1},
    )
    assert resp_conflict.status_code == 409

    resp_replace = client.post(
        "/api/v1/cart/items",
        headers=jain_headers,
        json={"dish_id": r002_jain_dish, "quantity": 1, "replace_cart": True},
    )
    assert resp_replace.status_code == 200
    assert resp_replace.json()["restaurant_id"] == "R002"

    cleared = client.delete("/api/v1/cart", headers=jain_headers)
    assert cleared.status_code == 200
    assert cleared.json()["item_count"] == 0
