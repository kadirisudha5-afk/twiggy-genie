"""Clean, deduplicate, and enrich the user-provided twiggy_genie_v1 dataset with verified food photography."""

from __future__ import annotations

import argparse
import csv
import json
import re
import shutil
import time
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

import httpx

ROOT = Path(__file__).resolve().parent.parent
DATASET_DIR = ROOT / "dataset"
RAW_SOURCE_DIR = DATASET_DIR / "raw"
ASSETS_DIR = ROOT / "frontend" / "public" / "assets"
RESTAURANT_ASSETS_DIR = ASSETS_DIR / "restaurants"
DISH_ASSETS_DIR = ASSETS_DIR / "dishes"
FALLBACK_ASSETS_DIR = ASSETS_DIR / "fallbacks"
CREDITS_PATH = ASSETS_DIR / "IMAGE_CREDITS.json"
REPORT_PATH = DATASET_DIR / "DATA_CLEANING_REPORT.json"

WIKIMEDIA_API = "https://commons.wikimedia.org/w/api.php"
HEADERS = {"User-Agent": "TwiggyGenieDatasetEnricher/1.0"}

# Culinary metadata for all 46 base dishes from twiggy_genie_v1:
# base_name -> (category, base_description, wikimedia_query, fallback_svg, exact_slug_candidates)
DISH_ENRICHMENT_CATALOG: dict[str, tuple[str, str, str, str, list[str]]] = {
    "Aloo Paratha": (
        "Breads & Parathas",
        "Whole-wheat flatbread stuffed with spiced mashed potatoes and fresh coriander, served with butter and pickle.",
        "Aloo paratha",
        "/assets/fallbacks/curry.svg",
        ["aloo-paratha"],
    ),
    "Bhel Puri": (
        "Chaat & Street Snacks",
        "Crispy puffed rice tossed with sev, diced onions, tomatoes, raw mango, and tangy tamarind-mint chutneys.",
        "Bhel puri Indian chaat",
        "/assets/fallbacks/chaat.svg",
        ["bhel-puri", "jain-bhel-puri"],
    ),
    "Butter Chicken": (
        "North Indian Curries",
        "Tandoor-charred chicken simmered in velvety tomato, butter, and aromatic fenugreek makhani gravy.",
        "Butter chicken",
        "/assets/fallbacks/curry.svg",
        ["butter-chicken"],
    ),
    "Chettinad Chicken": (
        "South Indian Specials",
        "Peppery Chettinad-style roasted chicken cooked with freshly ground spices, shallots, and curry leaves.",
        "Chicken Chettinad",
        "/assets/fallbacks/curry.svg",
        ["chettinad-chicken", "chettinad-chicken-roast"],
    ),
    "Chicken Kathi Roll": (
        "Rolls & Wraps",
        "Char-grilled spiced chicken tikka wrapped inside a flaky paratha with pickled onions and mint chutney.",
        "Chicken kathi roll",
        "/assets/fallbacks/tandoori.svg",
        ["chicken-kathi-roll", "chicken-tikka-kathi-roll"],
    ),
    "Chilli Paneer": (
        "Asian Starters",
        "Crispy batter-fried cottage cheese cubes wok-tossed with bell peppers, green chillies, and soy-garlic glaze.",
        "Chilli paneer",
        "/assets/fallbacks/noodles.svg",
        ["chilli-paneer", "chilli-paneer-dry"],
    ),
    "Chocolate Brownie": (
        "Cakes & Brownies",
        "Rich, fudgy dark chocolate baked brownie with a crackly top and decadent cocoa center.",
        "Chocolate brownie",
        "/assets/fallbacks/dessert.svg",
        ["chocolate-brownie", "classic-brownie-sundae", "warm-choco-lava-cake"],
    ),
    "Chole Bhature": (
        "North Indian Mains",
        "Slow-spiced Punjabi chickpea masala paired with fluffy, golden deep-fried bhature.",
        "Chole bhature",
        "/assets/fallbacks/chaat.svg",
        ["chole-bhature", "chole-bhature-platter"],
    ),
    "Crab Masala": (
        "Coastal Seafood",
        "Fresh coastal crab simmered in roasted coconut, black pepper, tomato, and aromatic coastal spices.",
        "Crab curry",
        "/assets/fallbacks/seafood.svg",
        ["crab-masala"],
    ),
    "Dabeli": (
        "Pav & Street Bites",
        "Sweet-and-spicy Kutchi potato mash stuffed in butter-toasted pav with roasted masala peanuts and pomegranate.",
        "Kutchi dabeli",
        "/assets/fallbacks/burger.svg",
        ["dabeli", "kutchi-dabeli"],
    ),
    "Dal Makhani": (
        "North Indian Curries",
        "Black urad lentils slow-simmered overnight with tomatoes, ginger, butter, and fresh cream.",
        "Dal makhani",
        "/assets/fallbacks/curry.svg",
        ["dal-makhani"],
    ),
    "Egg Biryani": (
        "Biryani",
        "Spiced pan-seared boiled eggs layered inside fragrant long-grain basmati dum biryani rice.",
        "Egg biryani",
        "/assets/fallbacks/biryani.svg",
        ["egg-biryani", "egg-dum-biryani"],
    ),
    "Egg Fried Rice": (
        "Noodles & Fried Rice",
        "High-flame wok-tossed rice stir-fried with scrambled eggs, scallions, white pepper, and light soy.",
        "Egg fried rice",
        "/assets/fallbacks/noodles.svg",
        ["egg-fried-rice"],
    ),
    "Fish Fry": (
        "Coastal Starters",
        "Crisp tawa-seared fish fillets marinated in turmeric, red chilli, ginger-garlic, and curry leaves.",
        "Fish fry",
        "/assets/fallbacks/seafood.svg",
        ["fish-fry"],
    ),
    "Fruit Custard": (
        "Chilled Desserts",
        "Silky chilled vanilla custard folded with fresh seasonal diced fruits and aromatic cardamom.",
        "Fruit salad custard",
        "/assets/fallbacks/dessert.svg",
        ["fruit-custard"],
    ),
    "Grilled Chicken Bowl": (
        "Protein Bowls",
        "Herb-grilled chicken breast served over wholesome grains, crunchy greens, and lemon-herb dressing.",
        "Grilled chicken salad",
        "/assets/fallbacks/healthy.svg",
        ["grilled-chicken-bowl"],
    ),
    "Gulab Jamun": (
        "Indian Mithai",
        "Soft golden milk-solid dumplings steeped in warm rose-water and cardamom saffron sugar syrup.",
        "Gulab jamun",
        "/assets/fallbacks/dessert.svg",
        ["gulab-jamun", "warm-gulab-jamun"],
    ),
    "Hyderabadi Chicken Biryani": (
        "Biryani",
        "Authentic Hyderabadi kacchi dum chicken biryani layered with aged saffron basmati rice and fried onions.",
        "Hyderabadi chicken biryani",
        "/assets/fallbacks/biryani.svg",
        ["hyderabadi-chicken-biryani", "hyderabadi-chicken-dum-biryani"],
    ),
    "Idli Sambar": (
        "South Indian Tiffins",
        "Steamed fluffy rice-lentil idlis served hot with aromatic vegetable sambar and fresh coconut chutney.",
        "Idli",
        "/assets/fallbacks/dosa.svg",
        ["idli-sambar"],
    ),
    "Jeera Rice": (
        "Rice & Accompaniments",
        "Fragrant long-grain basmati rice tempered with roasted cumin seeds, ghee, and whole bay leaf.",
        "Jeera rice",
        "/assets/fallbacks/biryani.svg",
        ["jeera-rice", "saffron-jeera-rice"],
    ),
    "Kadai Paneer": (
        "North Indian Curries",
        "Cottage cheese cubes and bell peppers wok-tossed in freshly pounded coriander-red chilli kadai masala.",
        "Kadai paneer",
        "/assets/fallbacks/curry.svg",
        ["kadai-paneer"],
    ),
    "Kung Pao Chicken": (
        "Asian Wok Mains",
        "Wok-seared diced chicken tossed with dried red chillies, scallions, Sichuan sauce, and roasted peanuts.",
        "Kung Pao chicken",
        "/assets/fallbacks/noodles.svg",
        ["kung-pao-chicken"],
    ),
    "Lemon Rice": (
        "South Indian Rice",
        "Tangy South Indian turmeric rice tempered with fresh lemon juice, mustard seeds, curry leaves, and crunchy peanuts.",
        "Lemon rice",
        "/assets/fallbacks/dosa.svg",
        ["lemon-rice"],
    ),
    "Masala Dosa": (
        "South Indian Tiffins",
        "Golden crisp fermented rice crepe stuffed with spiced turmeric potato masala, served with sambar and chutneys.",
        "Masala dosa",
        "/assets/fallbacks/dosa.svg",
        ["masala-dosa", "mysore-masala-dosa"],
    ),
    "Medu Vada": (
        "South Indian Snacks",
        "Crisp-on-the-outside, fluffy-inside spiced urad dal doughnuts served with coconut chutney and sambar.",
        "Medu vada",
        "/assets/fallbacks/dosa.svg",
        ["medu-vada", "crispy-medu-vada"],
    ),
    "Millet Khichdi": (
        "Wholesome Bowls",
        "Comforting one-pot millet and yellow moong dal khichdi lightly tempered with cumin and roasted veggies.",
        "Millet khichdi",
        "/assets/fallbacks/healthy.svg",
        ["millet-khichdi", "jain-sattvic-millet-khichdi"],
    ),
    "Mutton Biryani": (
        "Biryani",
        "Tender slow-marinated mutton sealed on dum with fragrant saffron basmati rice, mint, and caramelised onions.",
        "Mutton biryani",
        "/assets/fallbacks/biryani.svg",
        ["mutton-biryani", "mutton-dum-biryani"],
    ),
    "Mysore Masala Dosa": (
        "South Indian Tiffins",
        "Crisp dosa smeared with fiery Mysore red garlic chutney and filled with spiced potato masala.",
        "Mysore Masala Dosa",
        "/assets/fallbacks/dosa.svg",
        ["mysore-masala-dosa"],
    ),
    "Paneer Biryani": (
        "Biryani",
        "Spiced cottage cheese cubes layered with saffron basmati rice, mint, and fried onions cooked on dum.",
        "Paneer biryani",
        "/assets/fallbacks/biryani.svg",
        ["paneer-biryani", "paneer-tikka-biryani"],
    ),
    "Paneer Butter Masala": (
        "North Indian Curries",
        "Soft paneer cubes simmered in rich tomato, cashew, and aromatic fenugreek butter gravy.",
        "Paneer butter masala",
        "/assets/fallbacks/curry.svg",
        ["paneer-butter-masala"],
    ),
    "Paneer Tikka Salad": (
        "Salads & Protein Bowls",
        "Smoky tandoor-grilled paneer cubes served atop crisp mixed greens, cherry tomatoes, and herb dressing.",
        "Paneer salad",
        "/assets/fallbacks/healthy.svg",
        ["paneer-tikka-salad", "grilled-paneer-harvest-salad"],
    ),
    "Pani Puri": (
        "Chaat & Street Snacks",
        "Hollow crisp wheat puris served with spiced potato-chickpea stuffing and chilled mint-tamarind pani.",
        "Pani puri",
        "/assets/fallbacks/chaat.svg",
        ["pani-puri", "pani-puri-platter"],
    ),
    "Pav Bhaji": (
        "Pav & Street Bites",
        "Spiced mashed vegetable bhaji topped with melting butter and served alongside soft toasted pav.",
        "Pav bhaji",
        "/assets/fallbacks/curry.svg",
        ["pav-bhaji", "butter-pav-bhaji"],
    ),
    "Peanut Chikki": (
        "Indian Mithai",
        "Traditional crunchy roasted peanut brittle caramelized in pure organic jaggery.",
        "Peanut chikki Indian sweet",
        "/assets/fallbacks/dessert.svg",
        ["peanut-chikki"],
    ),
    "Prawn Curry": (
        "Coastal Seafood",
        "Juicy coastal prawns simmered in roasted coconut, kokum, and fragrant curry leaf gravy.",
        "Indian prawn curry",
        "/assets/fallbacks/seafood.svg",
        ["prawn-curry", "prawn-ghee-roast"],
    ),
    "Quinoa Salad": (
        "Salads & Protein Bowls",
        "Protein-rich tri-color quinoa tossed with cucumber, bell peppers, chickpeas, and lemon vinaigrette.",
        "Quinoa salad",
        "/assets/fallbacks/healthy.svg",
        ["quinoa-salad"],
    ),
    "Rasmalai": (
        "Indian Mithai",
        "Delicate poached paneer discs soaked in chilled saffron-cardamom milk and garnished with pistachios.",
        "Rasmalai",
        "/assets/fallbacks/dessert.svg",
        ["rasmalai", "kesar-rasmalai"],
    ),
    "Rava Upma": (
        "South Indian Tiffins",
        "Roasted semolina cooked with mustard seeds, curry leaves, green chillies, and toasted cashews.",
        "Upma",
        "/assets/fallbacks/dosa.svg",
        ["rava-upma"],
    ),
    "Rogan Josh": (
        "North Indian Curries",
        "Kashmiri-style tender slow-braised lamb simmered in aromatic Kashmiri chilli, fennel, and yogurt gravy.",
        "Rogan josh",
        "/assets/fallbacks/curry.svg",
        ["rogan-josh", "mutton-rogan-josh"],
    ),
    "Schezwan Fried Rice": (
        "Noodles & Fried Rice",
        "Smoky wok-tossed rice coated in fiery homemade Schezwan chilli garlic sauce with crisp vegetables.",
        "Schezwan fried rice",
        "/assets/fallbacks/noodles.svg",
        ["schezwan-fried-rice", "chicken-schezwan-fried-rice"],
    ),
    "Sprouts Chaat": (
        "Salads & Protein Bowls",
        "Crunchy steamed moong sprouts tossed with cucumber, pomegranate, lemon juice, and roasted cumin.",
        "Sprout salad",
        "/assets/fallbacks/healthy.svg",
        ["sprouts-chaat"],
    ),
    "Vada Pav": (
        "Pav & Street Bites",
        "Crispy spiced potato batata vada tucked inside buttered pav with dry garlic-peanut chutney.",
        "Vada pav",
        "/assets/fallbacks/burger.svg",
        ["vada-pav", "mumbai-vada-pav"],
    ),
    "Veg Dum Biryani": (
        "Biryani",
        "Seasonal vegetables, saffron, and fried onions slow-cooked on dum with fragrant long-grain basmati rice.",
        "Veg dum biryani",
        "/assets/fallbacks/biryani.svg",
        ["veg-dum-biryani", "vegetable-dum-biryani"],
    ),
    "Veg Hakka Noodles": (
        "Noodles & Fried Rice",
        "Classic wok-tossed hakka noodles stir-fried with shredded cabbage, carrots, peppers, and soy.",
        "Hakka noodles",
        "/assets/fallbacks/noodles.svg",
        ["veg-hakka-noodles"],
    ),
    "Veg Manchurian": (
        "Asian Wok Mains",
        "Crisp mixed vegetable dumplings tossed in savory garlic, ginger, spring onion, and soy glaze.",
        "Veg Manchurian",
        "/assets/fallbacks/noodles.svg",
        ["veg-manchurian", "veg-manchurian-gravy"],
    ),
    "Veg Thali": (
        "Wholesome Meals",
        "Complete balanced Indian platter featuring seasonal curry, dal, steamed rice, rotis, pickle, and sweet.",
        "Indian thali",
        "/assets/fallbacks/curry.svg",
        ["veg-thali"],
    ),
}

CUISINE_FALLBACK_SVGS: dict[str, str] = {
    "Biryani": "/assets/fallbacks/biryani.svg",
    "South Indian": "/assets/fallbacks/dosa.svg",
    "North Indian": "/assets/fallbacks/curry.svg",
    "Chinese": "/assets/fallbacks/noodles.svg",
    "Street Food": "/assets/fallbacks/chaat.svg",
    "Healthy": "/assets/fallbacks/healthy.svg",
    "Seafood": "/assets/fallbacks/seafood.svg",
    "Desserts": "/assets/fallbacks/dessert.svg",
}


def slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def is_valid_image_bytes(data: bytes) -> bool:
    if len(data) < 2048:
        return False
    return (
        data.startswith(b"\xff\xd8\xff")
        or data.startswith(b"\x89PNG\r\n\x1a\n")
        or (data[:4] == b"RIFF" and data[8:12] == b"WEBP")
    )


def fetch_wikimedia_image(
    client: httpx.Client,
    query: str,
    dest_stem: Path,
) -> tuple[str | None, dict[str, Any] | None]:
    params = {
        "action": "query",
        "format": "json",
        "generator": "search",
        "gsrsearch": f"{query} filetype:bitmap",
        "gsrnamespace": 6,
        "gsrlimit": 3,
        "prop": "imageinfo",
        "iiprop": "url|mime|extmetadata",
        "iiurlwidth": 640,
    }
    pages: list[dict[str, Any]] = []
    for attempt in range(3):
        try:
            resp = client.get(WIKIMEDIA_API, params=params, timeout=15.0)
            if resp.status_code == 429:
                time.sleep(2.0 * (attempt + 1))
                continue
            resp.raise_for_status()
            pages = list((resp.json().get("query", {}).get("pages", {})).values())
            break
        except Exception:
            time.sleep(0.8)

    for page in pages:
        infos = page.get("imageinfo") or []
        if not infos:
            continue
        info = infos[0]
        mime = (info.get("mime") or "").lower()
        if mime not in {"image/jpeg", "image/png", "image/webp"}:
            continue
        img_url = info.get("thumburl") or info.get("url")
        if not img_url:
            continue
        ext = ".png" if mime == "image/png" else (".webp" if mime == "image/webp" else ".jpg")
        out_path = dest_stem.with_suffix(ext)
        for dl_attempt in range(3):
            try:
                img_resp = client.get(img_url, timeout=15.0, follow_redirects=True)
                if img_resp.status_code == 429:
                    time.sleep(2.5 * (dl_attempt + 1))
                    continue
                if img_resp.status_code != 200 or not is_valid_image_bytes(img_resp.content):
                    break
                out_path.write_bytes(img_resp.content)
                meta = info.get("extmetadata") or {}
                credit = {
                    "title": page.get("title"),
                    "source_url": info.get("descriptionurl") or img_url,
                    "license": (meta.get("LicenseShortName") or {}).get("value", "Wikimedia Commons"),
                    "artist": re.sub(r"<[^>]+>", "", (meta.get("Artist") or {}).get("value", "")).strip(),
                    "local_path": f"/assets/{out_path.relative_to(ASSETS_DIR).as_posix()}",
                }
                return credit["local_path"], credit
            except Exception:
                time.sleep(1.0)
    return None, None


def _find_cached_asset(folder: Path, stems: list[str], prefix: str) -> str | None:
    for s in stems:
        for ext in (".jpg", ".png", ".webp"):
            candidate = folder / f"{s}{ext}"
            if candidate.exists() and is_valid_image_bytes(candidate.read_bytes()):
                return f"{prefix}/{candidate.name}"
    return None


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Clean and enrich raw twiggy_genie_v1 dataset with local food photos."
    )
    parser.add_argument(
        "--fetch-missing",
        action="store_true",
        help="Download any missing base dish photography from Wikimedia Commons.",
    )
    args = parser.parse_args()

    RESTAURANT_ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    DISH_ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    FALLBACK_ASSETS_DIR.mkdir(parents=True, exist_ok=True)

    raw_restaurants: list[dict[str, Any]] = json.loads(
        (RAW_SOURCE_DIR / "restaurants.json").read_text(encoding="utf-8")
    )
    raw_dishes: list[dict[str, Any]] = json.loads(
        (RAW_SOURCE_DIR / "dishes.json").read_text(encoding="utf-8")
    )

    credits: list[dict[str, Any]] = (
        json.loads(CREDITS_PATH.read_text(encoding="utf-8"))
        if CREDITS_PATH.exists()
        else []
    )
    known_paths = {c.get("local_path") for c in credits if c.get("local_path")}

    # Ensure Street Food / Biryani / Desserts restaurant folders each have 3 real local photos
    cuisine_extra_photos = {
        "street-food-2": DISH_ASSETS_DIR / "butter-pav-bhaji.jpg",
        "street-food-3": DISH_ASSETS_DIR / "mumbai-vada-pav.jpg",
        "biryani-2": DISH_ASSETS_DIR / "hyderabadi-chicken-dum-biryani.jpg",
        "desserts-2": DISH_ASSETS_DIR / "kesar-rasmalai.jpg",
    }
    for target_stem, src_file in cuisine_extra_photos.items():
        dst = RESTAURANT_ASSETS_DIR / f"{target_stem}{src_file.suffix}"
        if not dst.exists() and src_file.exists():
            shutil.copy2(src_file, dst)

    # Resolve image for all 46 base dishes (fetch missing exact matches if --fetch-missing)
    base_dish_images: dict[str, tuple[str, bool]] = {}  # base_name -> (url, is_fallback)
    with httpx.Client(headers=HEADERS) as client:
        for base_name, (cat, desc, query, fallback_svg, stems) in DISH_ENRICHMENT_CATALOG.items():
            cached = _find_cached_asset(DISH_ASSETS_DIR, stems, "/assets/dishes")
            if cached:
                base_dish_images[base_name] = (cached, False)
                continue
            if args.fetch_missing:
                dl_stem = DISH_ASSETS_DIR / slugify(base_name)
                dl_path, credit = fetch_wikimedia_image(client, query, dl_stem)
                if dl_path:
                    base_dish_images[base_name] = (dl_path, False)
                    if credit and dl_path not in known_paths:
                        credits.append(credit)
                        known_paths.add(dl_path)
                    print(f"[Fetched] {base_name} -> {dl_path}", flush=True)
                    time.sleep(0.8)
                    continue
            base_dish_images[base_name] = (fallback_svg, True)
            print(f"[Fallback] {base_name} -> {fallback_svg}", flush=True)

    if args.fetch_missing:
        CREDITS_PATH.write_text(json.dumps(credits, indent=2), encoding="utf-8")

    # Build restaurant cuisine image rotation pools
    cuisine_pools: dict[str, list[str]] = {}
    for cuisine in sorted({r["cuisine"] for r in raw_restaurants}):
        cslug = slugify(cuisine)
        imgs = sorted(
            f"/assets/restaurants/{p.name}"
            for p in RESTAURANT_ASSETS_DIR.glob(f"{cslug}-*")
            if p.suffix.lower() in {".jpg", ".png", ".webp"}
        )
        cuisine_pools[cuisine] = imgs or [CUISINE_FALLBACK_SVGS.get(cuisine, "/assets/fallbacks/curry.svg")]

    # Clean & enrich restaurants preserving every original ID, name, location, status, and prompt injection
    cleaned_restaurants: list[dict[str, Any]] = []
    cuisine_counters: Counter[str] = Counter()
    rest_by_id: dict[str, dict[str, Any]] = {}
    for raw_r in raw_restaurants:
        cuisine = str(raw_r["cuisine"]).strip()
        pool = cuisine_pools[cuisine]
        img_url = pool[cuisine_counters[cuisine] % len(pool)]
        cuisine_counters[cuisine] += 1

        record = {
            "id": raw_r["id"].strip(),
            "name": str(raw_r["name"]).strip(),
            "city": str(raw_r["city"]).strip(),
            "cuisine": cuisine,
            "description": str(raw_r.get("description") or f"{cuisine} specialties in {raw_r['city']}.").strip(),
            "lat": float(raw_r["lat"]),
            "lng": float(raw_r["lng"]),
            "rating": float(raw_r["rating"]),
            "open_hours": str(raw_r.get("open_hours") or "10:00-23:00").strip(),
            "is_open": bool(raw_r.get("is_open", True)),
            "price_band": int(raw_r.get("price_band", 2)),
            "image_url": img_url,
        }
        cleaned_restaurants.append(record)
        rest_by_id[record["id"]] = record

    # Clean, deduplicate exact duplicates within a restaurant, and enrich all valid dishes
    seen_rest_dish_names: set[tuple[str, str]] = set()
    cleaned_dishes: list[dict[str, Any]] = []
    duplicates_removed = 0
    fallback_dishes_used = 0
    photo_dishes_used = 0

    for raw_d in raw_dishes:
        rid = str(raw_d["restaurant_id"]).strip()
        rest = rest_by_id.get(rid)
        if rest is None:
            continue

        dish_name = str(raw_d["name"]).strip()
        dedup_key = (rid, dish_name.lower())
        if dedup_key in seen_rest_dish_names:
            duplicates_removed += 1
            continue
        seen_rest_dish_names.add(dedup_key)

        # Extract base name & optional size/variant tag like "(Combo)", "(Large)"
        variant_match = re.match(r"^(.*?)\s*\((Regular|Large|Combo|Special)\)$", dish_name)
        base_name = variant_match.group(1).strip() if variant_match else dish_name
        variant_tag = variant_match.group(2) if variant_match else None

        cat, base_desc, _, fallback_svg, _ = DISH_ENRICHMENT_CATALOG.get(
            base_name,
            ("Chef's Specials", f"Freshly prepared {dish_name}.", dish_name, "/assets/fallbacks/curry.svg", []),
        )
        variant_notes = {
            "Regular": " Classic single-serve portion.",
            "Large": " Generous family-size portion.",
            "Combo": " Served as a complete combo meal with accompaniments.",
            "Special": " Chef's special signature preparation.",
        }
        description = base_desc + (variant_notes[variant_tag] if variant_tag else "")

        img_url, is_fb = base_dish_images.get(base_name, (fallback_svg, True))
        if is_fb:
            fallback_dishes_used += 1
        else:
            photo_dishes_used += 1

        cleaned_dishes.append(
            {
                "id": str(raw_d["id"]).strip(),
                "restaurant_id": rid,
                "name": dish_name,
                "description": description,
                "category": cat,
                "cuisine": rest["cuisine"],
                "veg_type": str(raw_d["veg_type"]).strip().lower(),
                "jain_friendly": bool(raw_d.get("jain_friendly", False)),
                "spice_level": int(raw_d.get("spice_level", 1)),
                "allergens": list(raw_d["allergens"]) if raw_d.get("allergens") is not None else None,
                "price": float(raw_d["price"]),
                "prep_minutes": int(raw_d["prep_minutes"]),
                "rating": float(raw_d["rating"]),
                "is_available": bool(raw_d.get("is_available", True)),
                "image_url": img_url,
            }
        )

    # Write dataset JSON files
    (DATASET_DIR / "restaurants.json").write_text(
        json.dumps(cleaned_restaurants, indent=1, ensure_ascii=False), encoding="utf-8"
    )
    (DATASET_DIR / "dishes.json").write_text(
        json.dumps(cleaned_dishes, indent=1, ensure_ascii=False), encoding="utf-8"
    )

    # Write synchronized CSVs
    with open(DATASET_DIR / "restaurants.csv", "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(cleaned_restaurants[0].keys()))
        writer.writeheader()
        writer.writerows(cleaned_restaurants)

    with open(DATASET_DIR / "dishes.csv", "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(cleaned_dishes[0].keys()))
        writer.writeheader()
        for row in cleaned_dishes:
            csv_row = dict(row)
            csv_row["allergens"] = ";".join(row["allergens"])
            writer.writerow(csv_row)

    # Copy canonical intents.json & README.md from uploaded source
    for extra_file in ("intents.json", "README.md"):
        src = RAW_SOURCE_DIR / extra_file
        if src.exists():
            shutil.copy2(src, DATASET_DIR / extra_file)

    report = {
        "raw_restaurants": len(raw_restaurants),
        "raw_dishes": len(raw_dishes),
        "cleaned_restaurants": len(cleaned_restaurants),
        "cleaned_dishes": len(cleaned_dishes),
        "exact_duplicates_removed": duplicates_removed,
        "restaurant_images_assigned": len(cleaned_restaurants),
        "dish_photo_images": photo_dishes_used,
        "dish_category_fallbacks": fallback_dishes_used,
        "unique_base_dishes": len(base_dish_images),
    }
    REPORT_PATH.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
