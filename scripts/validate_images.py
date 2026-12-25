"""Validate all restaurant and food images in dataset, DB, and frontend public/assets."""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

PUBLIC_DIR = ROOT / "frontend" / "public"
DATASET_DIR = ROOT / "dataset"


def _is_valid_asset(url: str | None) -> tuple[bool, str]:
    if not url or not url.strip():
        return False, "Missing image_url"
    if not url.startswith("/"):
        return False, f"Non-local URL '{url}'"
    file_path = PUBLIC_DIR / url.lstrip("/")
    if not file_path.exists():
        return False, f"File does not exist: {file_path}"
    data = file_path.read_bytes()
    if len(data) < 256:
        return False, f"File too small / corrupted: {file_path}"
    is_raster = (
        data.startswith(b"\xff\xd8\xff")
        or data.startswith(b"\x89PNG\r\n\x1a\n")
        or (data[:4] == b"RIFF" and data[8:12] == b"WEBP")
    )
    is_svg = b"<svg" in data[:512]
    if not (is_raster or is_svg):
        return False, f"Unsupported image format: {file_path}"
    return True, "photo" if is_raster else "fallback_svg"


def validate_images() -> dict[str, Any]:
    restaurants = json.loads((DATASET_DIR / "restaurants.json").read_text(encoding="utf-8"))
    dishes = json.loads((DATASET_DIR / "dishes.json").read_text(encoding="utf-8"))

    errors: list[str] = []
    rest_photos = 0
    rest_fallbacks = 0
    dish_photos = 0
    dish_fallbacks = 0
    unique_rest_imgs: set[str] = set()
    unique_dish_imgs: set[str] = set()

    for r in restaurants:
        ok, kind = _is_valid_asset(r.get("image_url"))
        if not ok:
            errors.append(f"Restaurant {r['id']} ({r['name']}): {kind}")
        else:
            unique_rest_imgs.add(r["image_url"])
            if kind == "photo":
                rest_photos += 1
            else:
                rest_fallbacks += 1

    for d in dishes:
        ok, kind = _is_valid_asset(d.get("image_url"))
        if not ok:
            errors.append(f"Dish {d['id']} ({d['name']}): {kind}")
        else:
            img_lower = d["image_url"].lower()
            cat_lower = (d.get("category") or "").lower()
            if "dessert" in cat_lower and "biryani" in img_lower:
                errors.append(f"Category mismatch on {d['id']} ({d['name']}): {d['image_url']}")
            if "pizza" in cat_lower and "burger" in img_lower:
                errors.append(f"Category mismatch on {d['id']} ({d['name']}): {d['image_url']}")
            unique_dish_imgs.add(d["image_url"])
            if kind == "photo":
                dish_photos += 1
            else:
                dish_fallbacks += 1

    # Also verify database records match disk assets
    from sqlalchemy import select
    from app.db.session import get_session_factory
    from app.models.dish import Dish
    from app.models.restaurant import Restaurant

    session = get_session_factory()()
    db_rest_count = 0
    db_dish_count = 0
    try:
        db_restaurants = session.scalars(select(Restaurant)).all()
        db_dishes = session.scalars(select(Dish)).all()
        db_rest_count = len(db_restaurants)
        db_dish_count = len(db_dishes)
        for r in db_restaurants:
            ok, kind = _is_valid_asset(r.image_url)
            if not ok:
                errors.append(f"DB Restaurant {r.id}: {kind}")
        for d in db_dishes:
            ok, kind = _is_valid_asset(d.image_url)
            if not ok:
                errors.append(f"DB Dish {d.id}: {kind}")
    finally:
        session.close()

    return {
        "valid": len(errors) == 0,
        "restaurants_checked": len(restaurants),
        "db_restaurants_checked": db_rest_count,
        "restaurant_photos": rest_photos,
        "restaurant_fallbacks": rest_fallbacks,
        "unique_restaurant_images": len(unique_rest_imgs),
        "dishes_checked": len(dishes),
        "db_dishes_checked": db_dish_count,
        "dish_photos": dish_photos,
        "dish_fallbacks": dish_fallbacks,
        "unique_dish_images": len(unique_dish_imgs),
        "error_count": len(errors),
        "errors": errors[:25],
    }


if __name__ == "__main__":
    report = validate_images()
    print(json.dumps(report, indent=2))
    raise SystemExit(0 if report["valid"] else 1)
