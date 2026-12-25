"""Dataset import, relational integrity, and duplicate-prevention tests."""

from __future__ import annotations

from pathlib import Path

from app.db.session import get_session_factory
from app.models.dish import Dish
from app.models.restaurant import Restaurant
from app.seed.import_dataset import import_dataset, verify_dataset_counts

DATASET_DIR = Path(__file__).resolve().parent.parent / "dataset"


def test_dataset_counts_relationships_and_idempotency(seeded_database) -> None:
    session = get_session_factory()()
    try:
        counts = verify_dataset_counts(session)
        assert counts["restaurants"] == 120
        assert counts["dishes"] == 2118
        assert counts["orphan_dishes"] == 0
        assert counts["duplicate_dishes_within_restaurant"] == 0
        assert counts["valid"] is True

        r001 = session.get(Restaurant, "R001")
        d0001 = session.get(Dish, "D0001")
        assert r001 is not None
        assert r001.image_url is not None
        assert d0001 is not None
        assert d0001.restaurant_id == "R001"
        assert d0001.veg_type == "veg"
        assert d0001.category
        assert d0001.cuisine
        assert d0001.image_url

        # Repeated import must update cleanly with zero duplicates or rejections
        report = import_dataset(session, DATASET_DIR)
        assert report.restaurants_inserted == 0
        assert report.restaurants_rejected == 0
        assert report.dishes_inserted == 0
        assert report.dishes_rejected == 0

        after = verify_dataset_counts(session)
        assert after["restaurants"] == 120
        assert after["dishes"] == counts["dishes"]
        assert after["duplicate_dishes_within_restaurant"] == 0
    finally:
        session.close()
