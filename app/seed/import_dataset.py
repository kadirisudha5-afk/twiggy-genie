"""Idempotent dataset importer with validation and structured import reporting."""

from __future__ import annotations

import json
import logging
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.session import db_session_scope
from app.models.dish import Dish
from app.models.restaurant import Restaurant

logger = logging.getLogger(__name__)

ALLERGEN_ALIASES: dict[str, str] = {
    "peanuts": "peanut",
    "peanut": "peanut",
    "tree_nuts": "tree_nut",
    "tree_nut": "tree_nut",
    "treenut": "tree_nut",
    "treenuts": "tree_nut",
    "eggs": "egg",
    "egg": "egg",
    "shellfishes": "shellfish",
    "shellfish": "shellfish",
    "soybeans": "soy",
    "soya": "soy",
    "soy": "soy",
    "dairy": "dairy",
    "gluten": "gluten",
}

VALID_VEG_TYPES = {"veg", "egg", "nonveg"}


def normalize_allergen_list(raw: Any) -> list[str] | None:
    """Normalize allergen names while preserving None (unknown) conservatively."""
    if raw is None:
        return None
    if not isinstance(raw, list):
        return None
    result: list[str] = []
    seen: set[str] = set()
    for item in raw:
        if not isinstance(item, str):
            continue
        key = item.strip().lower().replace("-", "_").replace(" ", "_")
        if not key:
            continue
        canonical = ALLERGEN_ALIASES.get(key, key)
        if canonical not in seen:
            seen.add(canonical)
            result.append(canonical)
    return result


@dataclass
class ImportRejection:
    record_type: str
    record_id: str | None
    reason: str


@dataclass
class ImportReport:
    restaurants_total: int = 0
    restaurants_inserted: int = 0
    restaurants_updated: int = 0
    restaurants_rejected: int = 0
    dishes_total: int = 0
    dishes_inserted: int = 0
    dishes_updated: int = 0
    dishes_rejected: int = 0
    rejections: list[ImportRejection] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "restaurants": {
                "total": self.restaurants_total,
                "inserted": self.restaurants_inserted,
                "updated": self.restaurants_updated,
                "rejected": self.restaurants_rejected,
            },
            "dishes": {
                "total": self.dishes_total,
                "inserted": self.dishes_inserted,
                "updated": self.dishes_updated,
                "rejected": self.dishes_rejected,
            },
            "rejections": [
                {"type": r.record_type, "id": r.record_id, "reason": r.reason}
                for r in self.rejections
            ],
        }


def _validate_restaurant_record(raw: dict[str, Any]) -> tuple[dict[str, Any] | None, str | None]:
    rid = raw.get("id")
    if not rid or not isinstance(rid, str):
        return None, "Missing or invalid restaurant id"
    name = raw.get("name")
    city = raw.get("city")
    cuisine = raw.get("cuisine")
    if not name or not city or not cuisine:
        return None, "Missing required name, city, or cuisine"
    try:
        lat = float(raw["lat"])
        lng = float(raw["lng"])
        rating = float(raw.get("rating", 0.0))
        price_band = int(raw.get("price_band", 2))
    except (KeyError, TypeError, ValueError) as exc:
        return None, f"Invalid numeric field: {exc}"

    if not (-90.0 <= lat <= 90.0 and -180.0 <= lng <= 180.0):
        return None, "Coordinates out of range"

    return {
        "id": rid.strip(),
        "name": str(name).strip(),
        "city": str(city).strip(),
        "cuisine": str(cuisine).strip(),
        "description": str(raw.get("description") or "").strip(),
        "lat": lat,
        "lng": lng,
        "rating": rating,
        "open_hours": str(raw.get("open_hours") or "10:00-23:00").strip(),
        "is_open": bool(raw.get("is_open", True)),
        "price_band": price_band,
        "image_url": str(raw.get("image_url")).strip() if raw.get("image_url") else None,
    }, None


def _validate_dish_record(
    raw: dict[str, Any], valid_restaurant_ids: set[str]
) -> tuple[dict[str, Any] | None, str | None]:
    did = raw.get("id")
    rid = raw.get("restaurant_id")
    if not did or not isinstance(did, str):
        return None, "Missing or invalid dish id"
    if not rid or rid not in valid_restaurant_ids:
        return None, f"Unknown or missing restaurant_id '{rid}'"

    name = raw.get("name")
    if not name or not isinstance(name, str):
        return None, "Missing or invalid dish name"

    veg_type = str(raw.get("veg_type", "")).strip().lower()
    if veg_type not in VALID_VEG_TYPES:
        return None, f"Invalid veg_type '{veg_type}'"

    try:
        price = float(raw["price"])
        prep_minutes = int(raw["prep_minutes"])
        spice_level = int(raw.get("spice_level", 1))
        rating = float(raw.get("rating", 0.0))
    except (KeyError, TypeError, ValueError) as exc:
        return None, f"Invalid numeric field: {exc}"

    if price <= 0 or prep_minutes <= 0:
        return None, "Price and prep_minutes must be positive"
    if not (0 <= spice_level <= 5):
        return None, f"Invalid spice_level '{spice_level}'"

    allergens = normalize_allergen_list(raw.get("allergens"))

    return {
        "id": did.strip(),
        "restaurant_id": rid.strip(),
        "name": name.strip(),
        "description": str(raw["description"]).strip() if raw.get("description") else None,
        "category": str(raw.get("category") or "Mains").strip(),
        "cuisine": str(raw.get("cuisine") or "Indian").strip(),
        "veg_type": veg_type,
        "jain_friendly": bool(raw.get("jain_friendly", False)),
        "spice_level": spice_level,
        "allergens": allergens,
        "price": price,
        "prep_minutes": prep_minutes,
        "rating": rating,
        "is_available": bool(raw.get("is_available", raw.get("availability", True))),
        "image_url": str(raw.get("image_url")).strip() if raw.get("image_url") else None,
    }, None


def import_dataset(
    session: Session,
    dataset_dir: str | Path = "dataset",
) -> ImportReport:
    """Import restaurants and dishes idempotently from dataset JSON files."""
    base = Path(dataset_dir)
    restaurants_path = base / "restaurants.json"
    dishes_path = base / "dishes.json"

    if not restaurants_path.exists() or not dishes_path.exists():
        raise FileNotFoundError(
            f"Dataset JSON files not found in '{base.resolve()}'. "
            "Expected restaurants.json and dishes.json."
        )

    restaurants_raw = json.loads(restaurants_path.read_text(encoding="utf-8"))
    dishes_raw = json.loads(dishes_path.read_text(encoding="utf-8"))

    report = ImportReport(
        restaurants_total=len(restaurants_raw),
        dishes_total=len(dishes_raw),
    )

    existing_restaurants = {
        r.id: r for r in session.scalars(select(Restaurant)).all()
    }
    seen_restaurant_ids: set[str] = set()

    for item in restaurants_raw:
        rid = str(item.get("id") or "")
        if rid in seen_restaurant_ids:
            report.restaurants_rejected += 1
            report.rejections.append(
                ImportRejection("restaurant", rid, "Duplicate restaurant id in dataset")
            )
            continue

        cleaned, error = _validate_restaurant_record(item)
        if error or cleaned is None:
            report.restaurants_rejected += 1
            report.rejections.append(
                ImportRejection("restaurant", rid or None, error or "Validation failed")
            )
            continue

        seen_restaurant_ids.add(cleaned["id"])
        existing = existing_restaurants.get(cleaned["id"])
        if existing is None:
            obj = Restaurant(**cleaned)
            session.add(obj)
            existing_restaurants[cleaned["id"]] = obj
            report.restaurants_inserted += 1
        else:
            for k, v in cleaned.items():
                setattr(existing, k, v)
            report.restaurants_updated += 1

    session.flush()

    valid_restaurant_ids = set(existing_restaurants.keys())
    existing_dishes = {d.id: d for d in session.scalars(select(Dish)).all()}
    seen_dish_ids: set[str] = set()

    for item in dishes_raw:
        did = str(item.get("id") or "")
        if did in seen_dish_ids:
            report.dishes_rejected += 1
            report.rejections.append(
                ImportRejection("dish", did, "Duplicate dish id in dataset")
            )
            continue

        cleaned, error = _validate_dish_record(item, valid_restaurant_ids)
        if error or cleaned is None:
            report.dishes_rejected += 1
            report.rejections.append(
                ImportRejection("dish", did or None, error or "Validation failed")
            )
            continue

        seen_dish_ids.add(cleaned["id"])
        existing = existing_dishes.get(cleaned["id"])
        if existing is None:
            obj = Dish(**cleaned)
            session.add(obj)
            existing_dishes[cleaned["id"]] = obj
            report.dishes_inserted += 1
        else:
            for k, v in cleaned.items():
                setattr(existing, k, v)
            report.dishes_updated += 1

    # Remove stale dishes that are no longer in the dataset (if unreferenced by orders)
    stale_ids = [did for did in existing_dishes.keys() if did not in seen_dish_ids]
    if stale_ids:
        from app.models.cart import CartItem
        from app.models.order import OrderItem

        referenced_by_orders = set(
            session.scalars(
                select(OrderItem.dish_id).where(OrderItem.dish_id.in_(stale_ids))
            ).all()
        )
        deletable_ids = [did for did in stale_ids if did not in referenced_by_orders]
        if deletable_ids:
            session.query(CartItem).filter(CartItem.dish_id.in_(deletable_ids)).delete(
                synchronize_session=False
            )
            session.query(Dish).filter(Dish.id.in_(deletable_ids)).delete(
                synchronize_session=False
            )
        for did in referenced_by_orders:
            existing_dishes[did].is_available = False

    session.commit()
    logger.info(
        "Dataset import completed: %s",
        json.dumps(report.to_dict()),
        extra={"event": "dataset_imported"},
    )
    return report


def verify_dataset_counts(session: Session) -> dict[str, Any]:
    """Verify database record counts and relational integrity."""
    rest_count = session.scalar(select(func.count(Restaurant.id))) or 0
    dish_count = session.scalar(select(func.count(Dish.id))) or 0
    orphan_dishes = (
        session.scalar(
            select(func.count(Dish.id)).where(
                ~Dish.restaurant_id.in_(select(Restaurant.id))
            )
        )
        or 0
    )
    dup_rows = session.execute(
        select(Dish.restaurant_id, func.lower(func.trim(Dish.name)), func.count())
        .group_by(Dish.restaurant_id, func.lower(func.trim(Dish.name)))
        .having(func.count() > 1)
    ).all()
    duplicate_dishes = len(dup_rows)
    return {
        "restaurants": rest_count,
        "dishes": dish_count,
        "orphan_dishes": orphan_dishes,
        "duplicate_dishes_within_restaurant": duplicate_dishes,
        "valid": (
            rest_count == 120
            and dish_count >= 1200
            and orphan_dishes == 0
            and duplicate_dishes == 0
        ),
    }


def main() -> None:
    with db_session_scope() as session:
        report = import_dataset(session)
        verification = verify_dataset_counts(session)
        print(json.dumps({"report": report.to_dict(), "verification": verification}, indent=2))


if __name__ == "__main__":
    main()
