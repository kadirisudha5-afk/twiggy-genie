"""Verify seeded database integrity and expected dataset invariants."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from sqlalchemy import func, select

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from app.core.config import get_settings  # noqa: E402
from app.db.session import configure_database, get_session_factory  # noqa: E402
from app.models.dish import Dish  # noqa: E402
from app.models.restaurant import Restaurant  # noqa: E402


def verify_database() -> dict[str, object]:
    """Run integrity checks against the seeded database and return summary."""
    session = get_session_factory()()
    try:
        restaurant_count = session.scalar(select(func.count()).select_from(Restaurant)) or 0
        dish_count = session.scalar(select(func.count()).select_from(Dish)) or 0
        closed_count = (
            session.scalar(
                select(func.count()).select_from(Restaurant).where(Restaurant.is_open.is_(False))
            )
            or 0
        )
        invalid_prices = (
            session.scalar(select(func.count()).select_from(Dish).where(Dish.price <= 0)) or 0
        )
        invalid_ratings = (
            session.scalar(
                select(func.count())
                .select_from(Dish)
                .where((Dish.rating < 0) | (Dish.rating > 5))
            )
            or 0
        )
        orphan_dishes = (
            session.scalar(
                select(func.count())
                .select_from(Dish)
                .outerjoin(Restaurant, Dish.restaurant_id == Restaurant.id)
                .where(Restaurant.id.is_(None))
            )
            or 0
        )

        r001 = session.get(Restaurant, "R001")
        d0001 = session.get(Dish, "D0001")

        city_rows = session.execute(
            select(Restaurant.city, func.count()).group_by(Restaurant.city)
        ).all()
        cities = {city: count for city, count in city_rows}

        dup_rows = session.execute(
            select(Dish.restaurant_id, func.lower(func.trim(Dish.name)), func.count())
            .group_by(Dish.restaurant_id, func.lower(func.trim(Dish.name)))
            .having(func.count() > 1)
        ).all()
        duplicate_dishes = len(dup_rows)

        checks_passed = (
            restaurant_count == 120
            and dish_count >= 1200
            and invalid_prices == 0
            and invalid_ratings == 0
            and orphan_dishes == 0
            and duplicate_dishes == 0
            and r001 is not None
            and d0001 is not None
        )

        return {
            "checks_passed": checks_passed,
            "restaurant_count": restaurant_count,
            "dish_count": dish_count,
            "closed_restaurants": closed_count,
            "invalid_prices": invalid_prices,
            "invalid_ratings": invalid_ratings,
            "orphan_dishes": orphan_dishes,
            "duplicate_dishes_within_restaurant": duplicate_dishes,
            "sample_r001_exists": r001 is not None,
            "sample_d0001_exists": d0001 is not None,
            "restaurants_by_city": cities,
        }
    finally:
        session.close()


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify Twiggy Genie database.")
    parser.add_argument("--database-url", type=str, default=None)
    args = parser.parse_args()

    configure_database(args.database_url or get_settings().database_url)
    report = verify_database()
    print(json.dumps(report, indent=2))
    return 0 if report["checks_passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
