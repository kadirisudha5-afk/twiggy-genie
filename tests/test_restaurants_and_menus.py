"""Tests for restaurant discovery, menu browsing, dish filtering, and ETA calculation."""

from __future__ import annotations

from app.services.geo import estimate_travel_minutes, haversine_km


def test_health_and_readiness(client) -> None:
    assert client.get("/health").status_code == 200
    ready = client.get("/ready")
    assert ready.status_code == 200
    assert ready.json()["database"] == "ok"


def test_search_restaurants_filters_and_closed_handling(client) -> None:
    resp = client.get("/api/v1/restaurants", params={"limit": 100})
    assert resp.status_code == 200
    restaurants = resp.json()
    assert len(restaurants) > 0
    assert all(r["is_open"] is True for r in restaurants)

    all_resp = client.get("/api/v1/restaurants", params={"only_open": False, "limit": 100})
    ids = {r["id"] for r in all_resp.json()}
    assert "R013" in ids

    cuisine_resp = client.get(
        "/api/v1/restaurants",
        params={"city": "Bengaluru", "cuisine": "South Indian", "min_rating": 4.0},
    )
    assert cuisine_resp.status_code == 200
    for r in cuisine_resp.json():
        assert r["city"] == "Bengaluru"
        assert r["cuisine"] == "South Indian"
        assert r["rating"] >= 4.0


def test_get_restaurant_and_dish_details(client) -> None:
    r_resp = client.get("/api/v1/restaurants/R001")
    assert r_resp.status_code == 200
    assert r_resp.json()["id"] == "R001"

    d_resp = client.get("/api/v1/dishes/D0001")
    assert d_resp.status_code == 200
    assert d_resp.json()["id"] == "D0001"
    assert d_resp.json()["restaurant_id"] == "R001"

    assert client.get("/api/v1/restaurants/R999").status_code == 404
    assert client.get("/api/v1/dishes/D9999").status_code == 404


def test_get_menu_r001_and_profile_filtering(client, register_and_login) -> None:
    raw_menu = client.get("/api/v1/restaurants/R001/menu", params={"respect_user_profile": False})
    assert raw_menu.status_code == 200
    data = raw_menu.json()
    assert data["restaurant"]["id"] == "R001"
    assert data["total_dishes"] == 19
    assert data["total_dishes"] == len(data["dishes"])

    _, _, headers = register_and_login(
        email="menu.filter@example.com",
        diet="veg",
        allergens=["peanut"],
        city="Bengaluru",
    )
    filtered_menu = client.get("/api/v1/restaurants/R001/menu", headers=headers)
    assert filtered_menu.status_code == 200
    dishes = filtered_menu.json()["dishes"]
    assert len(dishes) > 0
    assert all(d["veg_type"] == "veg" for d in dishes)
    assert all("peanut" not in (d["allergens"] or []) for d in dishes)


def test_dish_search_spicy_under_300_within_30_minutes(client, register_and_login) -> None:
    _, _, headers = register_and_login(
        email="spicy.user@example.com",
        diet="veg",
        allergens=["peanut"],
        city="Bengaluru",
    )
    resp = client.get(
        "/api/v1/dishes",
        headers=headers,
        params={
            "min_spice_level": 3,
            "max_price": 300,
            "max_eta_minutes": 30,
        },
    )
    assert resp.status_code == 200
    dishes = resp.json()
    assert len(dishes) > 0
    for dish in dishes:
        assert dish["veg_type"] == "veg"
        assert "peanut" not in (dish["allergens"] or [])
        assert dish["spice_level"] >= 3
        assert dish["price"] <= 300
        assert dish["estimated_eta_minutes"] <= 30


def test_haversine_and_eta_fallback() -> None:
    dist = haversine_km(12.9716, 77.5946, 13.04221, 77.61355)
    assert 7.0 < dist < 9.5

    eta_known = estimate_travel_minutes(
        restaurant_lat=13.04221,
        restaurant_lng=77.61355,
        restaurant_city="Bengaluru",
        user_lat=12.9716,
        user_lng=77.5946,
        user_city="Bengaluru",
    )
    assert eta_known >= 4

    eta_fallback = estimate_travel_minutes(
        restaurant_lat=None,
        restaurant_lng=None,
        restaurant_city="UnknownCity",
    )
    assert eta_fallback == 12
