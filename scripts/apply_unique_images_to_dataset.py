"""Apply deduplicated unique WebP food and restaurant images to dataset and database."""

from __future__ import annotations

import csv
import json
import shutil
import sys
from collections import Counter
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

DATASET_DIR = ROOT / "dataset"
BACKUP_V1_DIR = DATASET_DIR / "backup_v1"
ASSETS_DIR = ROOT / "frontend" / "public" / "assets"
MANIFEST_PATH = ASSETS_DIR / "unique_image_manifest.json"
DISH_ENRICHED_PATH = DATASET_DIR / "dishes_enriched.json"
REST_ENRICHED_PATH = DATASET_DIR / "restaurants_enriched.json"


def main() -> None:
    manifest = json.loads(MANIFEST_PATH.read_text(encoding="utf-8"))
    rest_pools: dict[str, list[str]] = manifest.get("restaurants_by_cuisine", {})
    dish_map: dict[str, str] = manifest.get("dishes_by_name", {})

    restaurants: list[dict[str, Any]] = json.loads(
        (DATASET_DIR / "restaurants.json").read_text(encoding="utf-8")
    )
    dishes: list[dict[str, Any]] = json.loads(
        (DATASET_DIR / "dishes.json").read_text(encoding="utf-8")
    )

    # Preserve pre-existing processed version as backup_v1 if not already saved
    if not BACKUP_V1_DIR.exists():
        BACKUP_V1_DIR.mkdir(parents=True, exist_ok=True)
        for fname in ("restaurants.json", "dishes.json", "restaurants.csv", "dishes.csv"):
            src = DATASET_DIR / fname
            if src.exists():
                shutil.copy2(src, BACKUP_V1_DIR / fname)

    rest_counters: Counter[str] = Counter()
    rest_replaced = 0
    for r in restaurants:
        cuisine = r["cuisine"]
        pool = rest_pools.get(cuisine) or []
        if pool:
            new_img = pool[rest_counters[cuisine] % len(pool)]
            rest_counters[cuisine] += 1
            if r.get("image_url") != new_img:
                rest_replaced += 1
            r["image_url"] = new_img

    dish_replaced = 0
    for d in dishes:
        new_img = dish_map.get(d["name"])
        if new_img:
            if d.get("image_url") != new_img:
                dish_replaced += 1
            d["image_url"] = new_img

    # Write separate enriched files + update canonical dataset JSON/CSV
    REST_ENRICHED_PATH.write_text(
        json.dumps(restaurants, indent=1, ensure_ascii=False), encoding="utf-8"
    )
    DISH_ENRICHED_PATH.write_text(
        json.dumps(dishes, indent=1, ensure_ascii=False), encoding="utf-8"
    )
    (DATASET_DIR / "restaurants.json").write_text(
        json.dumps(restaurants, indent=1, ensure_ascii=False), encoding="utf-8"
    )
    (DATASET_DIR / "dishes.json").write_text(
        json.dumps(dishes, indent=1, ensure_ascii=False), encoding="utf-8"
    )

    with open(DATASET_DIR / "restaurants.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(restaurants[0].keys()))
        w.writeheader()
        w.writerows(restaurants)

    with open(DATASET_DIR / "dishes.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=list(dishes[0].keys()))
        w.writeheader()
        for row in dishes:
            c = dict(row)
            c["allergens"] = ";".join(row["allergens"]) if row.get("allergens") is not None else ""
            w.writerow(c)

    print(
        json.dumps(
            {
                "restaurants_updated": len(restaurants),
                "restaurant_images_replaced": rest_replaced,
                "dishes_updated": len(dishes),
                "dish_images_replaced": dish_replaced,
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
