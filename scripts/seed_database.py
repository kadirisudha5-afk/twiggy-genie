"""Idempotent dataset seeding script for Twiggy Genie."""

from __future__ import annotations

import argparse
import json
import logging
import sys
from pathlib import Path
from typing import Any

from pydantic import BaseModel, Field, field_validator
from sqlalchemy import select
from sqlalchemy.orm import Session

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.core.config import get_settings  # noqa: E402
from app.db.base import Base  # noqa: E402
from app.db.session import configure_database, get_engine, get_session_factory  # noqa: E402
from app.models.dish import Dish  # noqa: E402
from app.models.restaurant import Restaurant  # noqa: E402

DEFAULT_DATASET_DIR = PROJECT_ROOT / "dataset"

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)
logger = logging.getLogger(__name__)


class RestaurantSeedSchema(BaseModel):
    id: str = Field(min_length=2, max_length=16)
    name: str = Field(min_length=1, max_length=200)
    city: str = Field(min_length=1, max_length=64)
    cuisine: str = Field(min_length=1, max_length=64)
    description: str
    lat: float = Field(ge=-90.0, le=90.0)
    lng: float = Field(ge=-180.0, le=180.0)
    rating: float = Field(ge=0.0, le=5.0)
    open_hours: str = Field(min_length=1, max_length=32)
    is_open: bool
    price_band: int = Field(ge=1, le=4)
    image_url: str | None = Field(default=None, max_length=512)


class DishSeedSchema(BaseModel):
    id: str = Field(min_length=2, max_length=16)
    restaurant_id: str = Field(min_length=2, max_length=16)
    name: str = Field(min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=1000)
    category: str = Field(default="Mains", min_length=1, max_length=64)
    cuisine: str = Field(default="Indian", min_length=1, max_length=64)
    veg_type: str
    jain_friendly: bool
    spice_level: int = Field(ge=0, le=5)
    allergens: list[str]
    price: float = Field(gt=0.0)
    prep_minutes: int = Field(ge=1, le=180)
    rating: float = Field(ge=0.0, le=5.0)
    is_available: bool = True
    image_url: str | None = Field(default=None, max_length=512)

    @field_validator("veg_type")
    @classmethod
    def validate_veg_type(cls, value: str) -> str:
        if value not in {"veg", "egg", "nonveg"}:
            raise ValueError(f"Unsupported veg_type: {value}")
        return value


def seed_from_directory(session: Session, dataset_dir: Path) -> dict[str, int]:
    """Validate and idempotently seed restaurants and dishes into the database."""
    restaurants_raw: list[dict[str, Any]] = json.loads(
        (dataset_dir / "restaurants.json").read_text(encoding="utf-8")
    )
    dishes_raw: list[dict[str, Any]] = json.loads(
        (dataset_dir / "dishes.json").read_text(encoding="utf-8")
    )

    stats = {
        "restaurants_inserted": 0,
        "restaurants_updated": 0,
        "restaurants_skipped": 0,
        "dishes_inserted": 0,
        "dishes_updated": 0,
        "dishes_skipped": 0,
    }

    existing_restaurants = {
        row.id: row for row in session.scalars(select(Restaurant)).all()
    }
    valid_restaurant_ids: set[str] = set(existing_restaurants.keys())

    for item in restaurants_raw:
        try:
            validated = RestaurantSeedSchema.model_validate(item)
        except Exception as exc:
            logger.warning("Skipping invalid restaurant record %s: %s", item.get("id"), exc)
            stats["restaurants_skipped"] += 1
            continue

        valid_restaurant_ids.add(validated.id)
        existing = existing_restaurants.get(validated.id)
        if existing is None:
            session.add(Restaurant(**validated.model_dump()))
            stats["restaurants_inserted"] += 1
        else:
            changed = False
            for field, val in validated.model_dump().items():
                if getattr(existing, field) != val:
                    setattr(existing, field, val)
                    changed = True
            if changed:
                stats["restaurants_updated"] += 1

    session.flush()

    existing_dishes = {row.id: row for row in session.scalars(select(Dish)).all()}
    for item in dishes_raw:
        try:
            validated = DishSeedSchema.model_validate(item)
        except Exception as exc:
            logger.warning("Skipping invalid dish record %s: %s", item.get("id"), exc)
            stats["dishes_skipped"] += 1
            continue

        if validated.restaurant_id not in valid_restaurant_ids:
            logger.warning(
                "Skipping dish %s with unknown restaurant_id=%s",
                validated.id,
                validated.restaurant_id,
            )
            stats["dishes_skipped"] += 1
            continue

        existing = existing_dishes.get(validated.id)
        if existing is None:
            session.add(Dish(**validated.model_dump()))
            stats["dishes_inserted"] += 1
        else:
            changed = False
            for field, val in validated.model_dump().items():
                if getattr(existing, field) != val:
                    setattr(existing, field, val)
                    changed = True
            if changed:
                stats["dishes_updated"] += 1

    session.commit()
    return stats


def main() -> int:
    parser = argparse.ArgumentParser(description="Seed Twiggy Genie database.")
    parser.add_argument("--dataset-dir", type=Path, default=DEFAULT_DATASET_DIR)
    parser.add_argument("--database-url", type=str, default=None)
    parser.add_argument(
        "--create-tables",
        action="store_true",
        help="Ensure tables exist via SQLAlchemy metadata before seeding.",
    )
    args = parser.parse_args()

    if args.database_url:
        configure_database(args.database_url)
    else:
        configure_database(get_settings().database_url)

    if args.create_tables:
        Base.metadata.create_all(bind=get_engine())

    session = get_session_factory()()
    try:
        stats = seed_from_directory(session, args.dataset_dir)
    finally:
        session.close()

    logger.info("Seed completed: %s", json.dumps(stats))
    print(json.dumps(stats, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
