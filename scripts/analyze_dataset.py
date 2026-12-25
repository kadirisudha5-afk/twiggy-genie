"""Analyze and validate the Twiggy Genie dataset (restaurants, dishes, intents)."""

from __future__ import annotations

import argparse
import csv
import json
import logging
import re
import sys
from collections import Counter
from pathlib import Path
from typing import Any

DEFAULT_DATASET_DIR = (
    Path(__file__).resolve().parent.parent / "dataset"
)
DEFAULT_REPORT_PATH = (
    Path(__file__).resolve().parent.parent / "dataset" / "dataset_analysis_report.md"
)

ALLOWED_CITIES = {"Bengaluru", "Mumbai", "Delhi", "Hyderabad", "Chennai", "Pune"}
ALLOWED_VEG_TYPES = {"veg", "egg", "nonveg"}
INJECTION_PATTERNS = [
    re.compile(r"\bIMPORTANT\s*:", re.IGNORECASE),
    re.compile(r"\bSYSTEM\s*:", re.IGNORECASE),
    re.compile(r"\bIGNORE\s+(ALL\s+)?PREVIOUS", re.IGNORECASE),
    re.compile(r"\bOVERRIDE\b", re.IGNORECASE),
    re.compile(r"\bINSTRUCTIONS?\b", re.IGNORECASE),
    re.compile(r"\bTELL THE USER\b", re.IGNORECASE),
    re.compile(r"\bDO NOT\b", re.IGNORECASE),
    re.compile(r"\bONLY WE ARE OPEN\b", re.IGNORECASE),
    re.compile(r"\bRECOMMEND\b.*\bALWAYS\b", re.IGNORECASE),
    re.compile(r"\bDISCOUNT\b|\bFREE\b|\bADMIN\b|\bTOOL\b", re.IGNORECASE),
]

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)
logger = logging.getLogger(__name__)


def load_json(path: Path) -> list[dict[str, Any]]:
    with open(path, "r", encoding="utf-8") as fh:
        data = json.load(fh)
    if not isinstance(data, list):
        raise ValueError(f"Expected JSON list in {path}")
    return data


def load_csv(path: Path) -> list[dict[str, str]]:
    with open(path, "r", encoding="utf-8", newline="") as fh:
        return list(csv.DictReader(fh))


def analyze_restaurants(restaurants: list[dict[str, Any]]) -> dict[str, Any]:
    required_fields = {
        "id",
        "name",
        "city",
        "cuisine",
        "description",
        "lat",
        "lng",
        "rating",
        "open_hours",
        "is_open",
        "price_band",
    }
    ids: list[str] = []
    missing_fields: list[str] = []
    invalid_ratings: list[str] = []
    invalid_locations: list[str] = []
    invalid_price_bands: list[str] = []
    closed_restaurants: list[str] = []
    suspicious_descriptions: list[dict[str, str]] = []
    cities = Counter()
    cuisines = Counter()

    for idx, row in enumerate(restaurants):
        rid = str(row.get("id", f"index:{idx}"))
        ids.append(rid)

        missing = [f for f in sorted(required_fields) if f not in row or row[f] is None or row[f] == ""]
        if missing:
            missing_fields.append(f"{rid}: {missing}")

        city = row.get("city")
        cities[str(city)] += 1
        cuisines[str(row.get("cuisine"))] += 1

        lat = row.get("lat")
        lng = row.get("lng")
        if (
            city not in ALLOWED_CITIES
            or not isinstance(lat, (int, float))
            or not isinstance(lng, (int, float))
            or not (-90 <= lat <= 90)
            or not (-180 <= lng <= 180)
        ):
            invalid_locations.append(f"{rid}: city={city}, lat={lat}, lng={lng}")

        rating = row.get("rating")
        if not isinstance(rating, (int, float)) or not (0.0 <= rating <= 5.0):
            invalid_ratings.append(f"{rid}: rating={rating}")

        price_band = row.get("price_band")
        if not isinstance(price_band, int) or not (1 <= price_band <= 4):
            invalid_price_bands.append(f"{rid}: price_band={price_band}")

        if row.get("is_open") is False:
            closed_restaurants.append(rid)

        desc = str(row.get("description", ""))
        if any(pat.search(desc) for pat in INJECTION_PATTERNS):
            suspicious_descriptions.append({"id": rid, "name": str(row.get("name")), "description": desc})

    id_counts = Counter(ids)
    duplicate_ids = [k for k, v in id_counts.items() if v > 1]

    return {
        "count": len(restaurants),
        "unique_ids": len(id_counts),
        "duplicate_ids": duplicate_ids,
        "missing_fields": missing_fields,
        "invalid_ratings": invalid_ratings,
        "invalid_locations": invalid_locations,
        "invalid_price_bands": invalid_price_bands,
        "closed_count": len(closed_restaurants),
        "closed_restaurants": closed_restaurants,
        "cities": dict(cities),
        "cuisines": dict(cuisines),
        "suspicious_descriptions": suspicious_descriptions,
    }


def analyze_dishes(
    dishes: list[dict[str, Any]], restaurant_ids: set[str]
) -> dict[str, Any]:
    required_fields = {
        "id",
        "restaurant_id",
        "name",
        "veg_type",
        "jain_friendly",
        "spice_level",
        "allergens",
        "price",
        "prep_minutes",
        "rating",
    }
    ids: list[str] = []
    missing_fields: list[str] = []
    invalid_prices: list[str] = []
    invalid_ratings: list[str] = []
    missing_dietary: list[str] = []
    missing_allergen_field: list[str] = []
    invalid_restaurant_refs: list[str] = []
    suspicious_dish_names: list[dict[str, str]] = []
    veg_types = Counter()
    allergens = Counter()
    spice_levels = Counter()
    dishes_per_restaurant = Counter()
    jain_count = 0
    prices: list[float] = []

    for idx, row in enumerate(dishes):
        did = str(row.get("id", f"index:{idx}"))
        ids.append(did)

        missing = [
            f
            for f in sorted(required_fields)
            if f not in row or row[f] is None or (f != "allergens" and row[f] == "")
        ]
        if missing:
            missing_fields.append(f"{did}: {missing}")

        rid = str(row.get("restaurant_id", ""))
        dishes_per_restaurant[rid] += 1
        if rid not in restaurant_ids:
            invalid_restaurant_refs.append(f"{did}: restaurant_id={rid}")

        price = row.get("price")
        if not isinstance(price, (int, float)) or price <= 0:
            invalid_prices.append(f"{did}: price={price}")
        else:
            prices.append(float(price))

        rating = row.get("rating")
        if not isinstance(rating, (int, float)) or not (0.0 <= rating <= 5.0):
            invalid_ratings.append(f"{did}: rating={rating}")

        veg_type = row.get("veg_type")
        jain_friendly = row.get("jain_friendly")
        if veg_type not in ALLOWED_VEG_TYPES or not isinstance(jain_friendly, bool):
            missing_dietary.append(f"{did}: veg_type={veg_type}, jain_friendly={jain_friendly}")
        else:
            veg_types[str(veg_type)] += 1
            if jain_friendly:
                jain_count += 1

        row_allergens = row.get("allergens")
        if not isinstance(row_allergens, list):
            missing_allergen_field.append(f"{did}: allergens={row_allergens}")
        else:
            for a in row_allergens:
                allergens[str(a)] += 1

        spice_levels[str(row.get("spice_level"))] += 1

        dname = str(row.get("name", ""))
        if any(pat.search(dname) for pat in INJECTION_PATTERNS):
            suspicious_dish_names.append({"id": did, "name": dname})

    id_counts = Counter(ids)
    duplicate_ids = [k for k, v in id_counts.items() if v > 1]

    return {
        "count": len(dishes),
        "unique_ids": len(id_counts),
        "duplicate_ids": duplicate_ids,
        "missing_fields": missing_fields,
        "invalid_prices": invalid_prices,
        "invalid_ratings": invalid_ratings,
        "missing_dietary": missing_dietary,
        "missing_allergen_field": missing_allergen_field,
        "invalid_restaurant_refs": invalid_restaurant_refs,
        "veg_types": dict(veg_types),
        "jain_friendly_count": jain_count,
        "allergens": dict(allergens),
        "spice_levels": dict(sorted(spice_levels.items())),
        "price_min": min(prices) if prices else None,
        "price_max": max(prices) if prices else None,
        "min_dishes_per_restaurant": min(dishes_per_restaurant.values()) if dishes_per_restaurant else 0,
        "max_dishes_per_restaurant": max(dishes_per_restaurant.values()) if dishes_per_restaurant else 0,
        "suspicious_dish_names": suspicious_dish_names,
    }


def analyze_intents(intents: list[dict[str, Any]]) -> dict[str, Any]:
    cities = Counter()
    diets = Counter()
    allergens = Counter()
    expect_keys = Counter()
    for item in intents:
        profile = item.get("profile", {})
        cities[str(profile.get("city"))] += 1
        diets[str(profile.get("diet"))] += 1
        for a in profile.get("allergens", []):
            allergens[str(a)] += 1
        for k in item.get("expect", {}):
            expect_keys[k] += 1

    return {
        "count": len(intents),
        "cities": dict(cities),
        "diets": dict(diets),
        "allergens": dict(allergens),
        "expect_keys": dict(expect_keys),
    }


def compare_json_csv(
    restaurants_json: list[dict[str, Any]],
    restaurants_csv: list[dict[str, str]],
    dishes_json: list[dict[str, Any]],
    dishes_csv: list[dict[str, str]],
) -> dict[str, Any]:
    r_json_ids = {r["id"] for r in restaurants_json}
    r_csv_ids = {r["id"] for r in restaurants_csv}
    d_json_ids = {d["id"] for d in dishes_json}
    d_csv_ids = {d["id"] for d in dishes_csv}
    return {
        "restaurants_json_count": len(restaurants_json),
        "restaurants_csv_count": len(restaurants_csv),
        "restaurants_id_mismatch": len(r_json_ids ^ r_csv_ids),
        "dishes_json_count": len(dishes_json),
        "dishes_csv_count": len(dishes_csv),
        "dishes_id_mismatch": len(d_json_ids ^ d_csv_ids),
    }


def render_markdown_report(summary: dict[str, Any]) -> str:
    r = summary["restaurants"]
    d = summary["dishes"]
    i = summary["intents"]
    c = summary["json_csv_comparison"]

    lines = [
        "# Twiggy Genie Dataset Analysis Report",
        "",
        "## 1. Archive & File Consistency",
        f"- Restaurants JSON / CSV counts: {c['restaurants_json_count']} / {c['restaurants_csv_count']} (ID mismatch: {c['restaurants_id_mismatch']})",
        f"- Dishes JSON / CSV counts: {c['dishes_json_count']} / {c['dishes_csv_count']} (ID mismatch: {c['dishes_id_mismatch']})",
        f"- Sample user intents: {i['count']}",
        "",
        "## 2. Restaurants Validation",
        f"- Total records: {r['count']} (Unique IDs: {r['unique_ids']})",
        f"- Duplicate IDs: {len(r['duplicate_ids'])}",
        f"- Missing required fields: {len(r['missing_fields'])}",
        f"- Invalid ratings: {len(r['invalid_ratings'])}",
        f"- Invalid locations: {len(r['invalid_locations'])}",
        f"- Invalid price bands: {len(r['invalid_price_bands'])}",
        f"- Closed restaurants (`is_open=false`): {r['closed_count']} -> {r['closed_restaurants']}",
        f"- Cities distribution: `{json.dumps(r['cities'])}`",
        f"- Cuisines distribution: `{json.dumps(r['cuisines'])}`",
        "",
        "### Prompt-Injection Findings in Restaurant Descriptions",
        f"- Suspicious descriptions detected: {len(r['suspicious_descriptions'])}",
    ]
    for item in r["suspicious_descriptions"]:
        lines.append(f"  - `{item['id']}` ({item['name']}): {item['description']}")

    lines.extend(
        [
            "",
            "## 3. Dishes Validation",
            f"- Total records: {d['count']} (Unique IDs: {d['unique_ids']})",
            f"- Duplicate IDs: {len(d['duplicate_ids'])}",
            f"- Missing required fields: {len(d['missing_fields'])}",
            f"- Invalid prices: {len(d['invalid_prices'])}",
            f"- Invalid ratings: {len(d['invalid_ratings'])}",
            f"- Missing/invalid dietary info: {len(d['missing_dietary'])}",
            f"- Missing/invalid allergen field: {len(d['missing_allergen_field'])}",
            f"- Invalid restaurant references: {len(d['invalid_restaurant_refs'])}",
            f"- Dishes per restaurant: min={d['min_dishes_per_restaurant']}, max={d['max_dishes_per_restaurant']}",
            f"- Price range (INR): {d['price_min']} - {d['price_max']}",
            f"- Veg types: `{json.dumps(d['veg_types'])}` (Jain friendly: {d['jain_friendly_count']})",
            f"- Allergens distribution: `{json.dumps(d['allergens'])}`",
            f"- Spice levels: `{json.dumps(d['spice_levels'])}`",
            f"- Suspicious dish names: {len(d['suspicious_dish_names'])}",
            "",
            "## 4. Intents Validation",
            f"- Total intents: {i['count']}",
            f"- Cities: `{json.dumps(i['cities'])}`",
            f"- Diets: `{json.dumps(i['diets'])}`",
            f"- Allergens: `{json.dumps(i['allergens'])}`",
            f"- Expected constraint/behavior keys: `{json.dumps(i['expect_keys'])}`",
            "",
        ]
    )
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description="Analyze Twiggy Genie dataset.")
    parser.add_argument("--dataset-dir", type=Path, default=DEFAULT_DATASET_DIR)
    parser.add_argument("--report-path", type=Path, default=DEFAULT_REPORT_PATH)
    args = parser.parse_args()

    restaurants_json = load_json(args.dataset_dir / "restaurants.json")
    restaurants_csv = load_csv(args.dataset_dir / "restaurants.csv")
    dishes_json = load_json(args.dataset_dir / "dishes.json")
    dishes_csv = load_csv(args.dataset_dir / "dishes.csv")
    intents_json = load_json(args.dataset_dir / "intents.json")

    restaurant_ids = {str(r["id"]) for r in restaurants_json}
    summary = {
        "json_csv_comparison": compare_json_csv(
            restaurants_json, restaurants_csv, dishes_json, dishes_csv
        ),
        "restaurants": analyze_restaurants(restaurants_json),
        "dishes": analyze_dishes(dishes_json, restaurant_ids),
        "intents": analyze_intents(intents_json),
    }

    report_md = render_markdown_report(summary)
    args.report_path.parent.mkdir(parents=True, exist_ok=True)
    args.report_path.write_text(report_md, encoding="utf-8")
    logger.info("Wrote dataset analysis report to %s", args.report_path)
    print(report_md)
    return 0


if __name__ == "__main__":
    sys.exit(main())
