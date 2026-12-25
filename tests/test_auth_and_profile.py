"""Tests for authentication, JWT validation, user profile management, and /api/eval/token."""

from __future__ import annotations

from datetime import timedelta

from app.core.security import create_access_token


def test_register_login_and_profile_crud(client, register_and_login) -> None:
    user, token, headers = register_and_login(
        email="alice.auth@example.com",
        diet="veg",
        allergens=["Peanuts", "Dairy"],
        city="Bengaluru",
    )
    assert user["email"] == "alice.auth@example.com"
    assert user["allergens"] == ["peanut", "dairy"]
    assert token

    me_resp = client.get("/api/v1/auth/me", headers=headers)
    assert me_resp.status_code == 200
    assert me_resp.json()["id"] == user["id"]

    users_me_resp = client.get("/api/v1/users/me", headers=headers)
    assert users_me_resp.status_code == 200
    assert users_me_resp.json()["id"] == user["id"]

    put_resp = client.put(
        "/api/v1/users/me",
        headers=headers,
        json={
            "diet": "jain",
            "allergens": ["gluten"],
            "city": "Mumbai",
            "delivery_address": "42 Marine Drive, Mumbai",
            "default_budget_inr": 500.0,
            "phone": "+919876543210",
        },
    )
    assert put_resp.status_code == 200
    updated = put_resp.json()
    assert updated["diet"] == "jain"
    assert updated["allergens"] == ["gluten"]
    assert updated["city"] == "Mumbai"
    assert updated["default_budget_inr"] == 500.0
    assert updated["phone"] == "+919876543210"


def test_duplicate_registration_and_invalid_login_rejected(client, register_and_login) -> None:
    register_and_login(email="dup@example.com")
    dup_resp = client.post(
        "/api/v1/auth/signup",
        json={
            "email": "dup@example.com",
            "password": "StrongPass123!",
            "full_name": "Duplicate",
        },
    )
    assert dup_resp.status_code == 409

    bad_login = client.post(
        "/api/v1/auth/login",
        json={"email": "dup@example.com", "password": "WrongPassword!"},
    )
    assert bad_login.status_code == 401

    bad_email = client.post(
        "/api/v1/auth/signup",
        json={
            "email": "not-an-email",
            "password": "StrongPass123!",
            "full_name": "Bad Email",
        },
    )
    assert bad_email.status_code == 422


def test_protected_endpoints_reject_missing_and_expired_tokens(client, register_and_login) -> None:
    assert client.get("/api/v1/users/me").status_code == 401
    assert client.get("/api/v1/cart").status_code == 401
    assert client.get("/api/v1/orders").status_code == 401

    bad_headers = {"Authorization": "Bearer invalid.jwt.token"}
    assert client.get("/api/v1/users/me", headers=bad_headers).status_code == 401

    user, _, _ = register_and_login(email="expired@example.com")
    expired_token, _ = create_access_token(
        user["id"],
        email=user["email"],
        expires_delta=timedelta(seconds=-10),
    )
    expired_headers = {"Authorization": f"Bearer {expired_token}"}
    resp = client.get("/api/v1/users/me", headers=expired_headers)
    assert resp.status_code == 401
    assert "expired" in resp.json()["detail"].lower()


def test_eval_token_supports_all_diets_and_creates_fresh_users(client) -> None:
    issued_ids: set[str] = set()
    for diet in ("veg", "jain", "eggetarian", "nonveg"):
        resp = client.post(
            "/api/eval/token",
            json={
                "diet": diet,
                "allergens": ["peanuts", "tree_nuts"],
                "city": "Hyderabad",
                "budget": 500,
            },
        )
        assert resp.status_code == 200, resp.text
        token = resp.json()["token"]
        assert token

        me = client.get(
            "/api/v1/users/me",
            headers={"Authorization": f"Bearer {token}"},
        )
        assert me.status_code == 200
        profile = me.json()
        assert profile["diet"] == diet
        assert profile["allergens"] == ["peanut", "tree_nut"]
        assert profile["city"] == "Hyderabad"
        assert profile["default_budget_inr"] == 500
        assert profile["id"] not in issued_ids
        issued_ids.add(profile["id"])

    # Invalid diet rejected
    bad_diet = client.post(
        "/api/eval/token",
        json={"diet": "carnivore", "allergens": [], "city": "Hyderabad", "budget": 500},
    )
    assert bad_diet.status_code == 422


def test_signup_integrity_error_rolls_back_and_returns_409(monkeypatch, client) -> None:
    from sqlalchemy.exc import IntegrityError
    from app.db.session import get_session_factory

    session = get_session_factory()()
    try:
        from app.schemas.auth import RegisterRequest
        from app.services.auth_service import register_user

        req = RegisterRequest(
            email="race.dup@example.com",
            password="StrongPass123!",
            full_name="Race User",
            diet="veg",
            city="Bengaluru",
            delivery_address="1 MG Road",
        )
        register_user(session, req)

        # Bypass pre-check to simulate concurrent duplicate insert hitting DB unique constraint
        monkeypatch.setattr(session, "scalar", lambda *_args, **_kwargs: None)
        import pytest
        from app.services.exceptions import ConflictError

        with pytest.raises(ConflictError):
            register_user(session, req)
    finally:
        session.close()


def test_cors_allows_vercel_and_localhost_origins(client) -> None:
    for origin in (
        "https://twiggy-genie.vercel.app",
        "https://twiggy-genie-preview-123.vercel.app",
        "http://localhost:5173",
    ):
        resp = client.options(
            "/api/v1/auth/signup",
            headers={
                "Origin": origin,
                "Access-Control-Request-Method": "POST",
                "Access-Control-Request-Headers": "content-type,authorization",
            },
        )
        assert resp.status_code == 200, f"Preflight failed for {origin}: {resp.text}"
        assert resp.headers.get("access-control-allow-origin") == origin
