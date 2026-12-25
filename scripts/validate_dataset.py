"""Dataset quality & integrity validation script (detects duplicates, mismatches, missing fields)."""

from __future__ import annotations

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

DATASET_DIR = Path(__file__).resolve().parent.parent / "dataset"


def validate_dataset_files(dataset_dir: Path = DATASET_DIR) -> dict[str, object]:
    restaurants = json.loads((dataset_dir / "restaurants.json").read_text(encoding="utf-8"))
    dishes = json.loads((dataset_dir / "dishes.json").read_text(encoding="utf-8"))

    rest_by_id = {r["id"]: r for r in restaurants}
    errors: list[str] = []

    if len(restaurants) != len(rest_by_id):
        errors.append("Duplicate restaurant IDs detected")

    # Check restaurant completeness
    for r in restaurants:
        for req in ("id", "name", "city", "cuisine", "description", "image_url"):
            if not str(r.get(req) or "").strip():
                errors.append(f"Restaurant {r.get('id')} missing {req}")

    # Check dishes uniqueness per restaurant, relationships, descriptions, categories, prices
    seen_dish_ids: set[str] = set()
    names_by_rest: dict[str, list[str]] = defaultdict(list)

    for d in dishes:
        did = d.get("id")
        if not did or did in seen_dish_ids:
            errors.append(f"Duplicate or missing dish id: {did}")
            continue
        seen_dish_ids.add(did)

        rid = d.get("restaurant_id")
        if rid not in rest_by_id:
            errors.append(f"Dish {did} references unknown restaurant_id '{rid}'")
            continue

        rest = rest_by_id[rid]
        if d.get("cuisine") != rest.get("cuisine"):
            errors.append(
                f"Dish {did} ({d.get('name')}) cuisine '{d.get('cuisine')}' mismatches restaurant {rid} '{rest.get('cuisine')}'"
            )

        for req in ("name", "description", "category", "cuisine", "veg_type", "image_url"):
            if not str(d.get(req) or "").strip():
                errors.append(f"Dish {did} missing {req}")

        if not isinstance(d.get("price"), (int, float)) or d["price"] <= 0:
            errors.append(f"Dish {did} invalid price: {d.get('price')}")

        if d.get("veg_type") not in {"veg", "egg", "nonveg"}:
            errors.append(f"Dish {did} invalid veg_type: {d.get('veg_type')}")

        if not isinstance(d.get("allergens"), list):
            errors.append(f"Dish {did} invalid allergens field")

        norm_name = " ".join(str(d["name"]).strip().lower().split())
        names_by_rest[rid].append(norm_name)

    duplicate_dishes_within_rest: list[str] = []
    for rid, names in names_by_rest.items():
        counts = Counter(names)
        for name, cnt in counts.items():
            if cnt > 1:
                duplicate_dishes_within_rest.append(f"{rid}: '{name}' x{cnt}")

    if duplicate_dishes_within_rest:
        errors.append(
            f"Duplicate food names within restaurant(s): {duplicate_dishes_within_rest[:10]}"
        )

    return {
        "valid": len(errors) == 0,
        "restaurant_count": len(restaurants),
        "dish_count": len(dishes),
        "duplicate_dishes_within_restaurant": len(duplicate_dishes_within_rest),
        "error_count": len(errors),
        "errors": errors[:20],
    }


def main() -> int:
    report = validate_dataset_files()
    print(json.dumps(report, indent=2))
    return 0 if report["valid"] else 1


if __name__ == "__main__":
    sys.exit(main())
