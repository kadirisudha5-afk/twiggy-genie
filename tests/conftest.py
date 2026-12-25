"""Pytest configuration and shared fixtures for Twiggy Genie tests."""

from __future__ import annotations

import os
from collections.abc import Generator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

os.environ.setdefault("APP_ENV", "testing")
os.environ.setdefault("ORDER_SIMULATOR_INTERVAL_SECONDS", "0.08")
os.environ.setdefault("ORDER_SIMULATOR_ENABLED", "true")
os.environ.setdefault("MCP_REQUIRE_AUTH", "true")

from app.core.config import get_settings  # noqa: E402
from app.db.base import Base  # noqa: E402
from app.db.session import configure_database, get_engine, get_session_factory  # noqa: E402
from app.main import create_app  # noqa: E402
from app.seed.import_dataset import import_dataset  # noqa: E402

DATASET_DIR = Path(__file__).resolve().parent.parent / "dataset"


@pytest.fixture(scope="session")
def test_db_url(tmp_path_factory: pytest.TempPathFactory) -> str:
    db_file = tmp_path_factory.mktemp("db") / "test_twiggy.db"
    return f"sqlite:///{db_file.as_posix()}"


@pytest.fixture(scope="session", autouse=True)
def seeded_database(test_db_url: str) -> Generator[None, None, None]:
    os.environ["DATABASE_URL"] = test_db_url
    get_settings.cache_clear()
    configure_database(test_db_url)
    Base.metadata.create_all(bind=get_engine())

    session = get_session_factory()()
    try:
        import_dataset(session, DATASET_DIR)
    finally:
        session.close()

    yield


@pytest.fixture()
def client() -> Generator[TestClient, None, None]:
    app = create_app()
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture()
def register_and_login(client: TestClient):
    """Factory helper to register a user and return (user_dict, access_token, auth_headers)."""

    def _create(
        *,
        email: str,
        password: str = "StrongPass123!",
        full_name: str = "Test Customer",
        diet: str = "veg",
        allergens: list[str] | None = None,
        city: str = "Bengaluru",
        delivery_address: str = "12 MG Road, Bengaluru",
        default_budget_inr: float | None = None,
    ) -> tuple[dict, str, dict[str, str]]:
        reg_resp = client.post(
            "/api/v1/auth/signup",
            json={
                "email": email,
                "password": password,
                "full_name": full_name,
                "diet": diet,
                "allergens": allergens or [],
                "city": city,
                "delivery_address": delivery_address,
                "default_budget_inr": default_budget_inr,
            },
        )
        assert reg_resp.status_code == 201, reg_resp.text
        login_resp = client.post(
            "/api/v1/auth/login",
            json={"email": email, "password": password},
        )
        assert login_resp.status_code == 200, login_resp.text
        token = login_resp.json()["access_token"]
        return reg_resp.json(), token, {"Authorization": f"Bearer {token}"}

    return _create
