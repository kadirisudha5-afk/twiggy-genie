"""Download real, CC-licensed food & restaurant photography into frontend/public/assets/."""

from __future__ import annotations

import json
import re
import shutil
import time
from pathlib import Path
from typing import Any

import httpx

ROOT = Path(__file__).resolve().parent.parent
ASSETS_DIR = ROOT / "frontend" / "public" / "assets"
RESTAURANT_ASSETS_DIR = ASSETS_DIR / "restaurants"
DISH_ASSETS_DIR = ASSETS_DIR / "dishes"
FALLBACK_ASSETS_DIR = ASSETS_DIR / "fallbacks"
LEGACY_FOOD_SVGS = ROOT / "frontend" / "public" / "images" / "food"
MANIFEST_PATH = ASSETS_DIR / "image_manifest.json"
CREDITS_PATH = ASSETS_DIR / "IMAGE_CREDITS.json"

WIKIMEDIA_API = "https://commons.wikimedia.org/w/api.php"
HEADERS = {"User-Agent": "TwiggyGenieFoodCatalog/1.0 (https://github.com/twiggy-genie)"}

# Cuisine -> list of 3 distinct Wikimedia search queries for restaurant hero images
RESTAURANT_CUISINE_QUERIES: dict[str, list[str]] = {
    "Biryani": ["Hyderabadi Biryani", "Chicken Biryani", "Mutton Biryani"],
    "South Indian": ["Masala Dosa", "Idli", "Medu vada"],
    "North Indian": ["North Indian thali", "Paneer Butter Masala", "Tandoori chicken"],
    "Andhra": ["Andhra meals", "Chicken curry", "Pulao"],
    "Chinese": ["Hakka noodles", "Dim sum", "Fried rice"],
    "Italian": ["Margherita pizza", "Pasta", "Pizza"],
    "Burgers": ["Cheeseburger", "Burger", "Chicken burger"],
    "Healthy": ["Quinoa salad", "Grain bowl", "Salad bowl"],
    "Street Food": ["Pani puri", "Pav bhaji", "Vada pav"],
    "Seafood": ["Prawn curry", "Fish curry", "Fried fish"],
    "Desserts": ["Gulab Jamun", "Chocolate cake", "Tiramisu"],
}

# Explicit high-precision queries for all dish concepts so every dish looks authentic
DISH_QUERY_OVERRIDES: dict[str, str] = {
    "Mysore Masala Dosa": "Mysore Masala Dosa",
    "Chettinad Chicken Roast": "Chicken Chettinad roast",
    "Jain Steamed Idli Sambar": "Idli Sambar",
    "Peanut Chutney Pesarattu": "Pesarattu dosa",
    "Crispy Medu Vada": "Medu vada",
    "Ghee Roast Rava Dosa": "Rava dosa",
    "Bisi Bele Bath": "Bisi Bele Bath",
    "Egg Veechu Parotta": "Kothu parotta OR Egg parotta",
    "Madurai Mutton Pepper Fry": "Mutton pepper fry",
    "Curd Rice with Pomegranate": "Curd rice Indian",
    "Ghee Podi Button Idli": "Mini idli ghee podi",
    "Appam with Vegetable Stew": "Appam stew Kerala",
    "Rava Kesari": "Rava kesari",
    "Madras Filter Coffee": "Indian filter coffee",
    "Hyderabadi Chicken Dum Biryani": "Hyderabadi Chicken Biryani",
    "Chicken Dum Biryani": "Chicken Biryani",
    "Mutton Dum Biryani": "Mutton Biryani",
    "Boneless Chicken Biryani": "Chicken Biryani boneless",
    "Paneer Tikka Biryani": "Paneer Biryani",
    "Vegetable Dum Biryani": "Vegetable Biryani",
    "Jain Paneer Pulao": "Veg Pulao basmati",
    "Egg Dum Biryani": "Egg Biryani",
    "Chicken 65": "Chicken 65",
    "Chicken Lollipop": "Chicken lollipop",
    "Tandoori Chicken Half": "Tandoori chicken",
    "Paneer Tikka": "Paneer tikka",
    "Mirchi Ka Salan": "Mirchi ka salan",
    "Burhani Raita": "Indian raita yogurt",
    "Double Ka Meetha": "Double ka meetha",
    "Warm Gulab Jamun": "Gulab jamun",
    "Warm Gulab Jamun (4 pcs)": "Gulab jamun",
    "Paneer Butter Masala": "Paneer butter masala",
    "Kadai Paneer": "Kadai paneer",
    "Dal Makhani": "Dal makhani",
    "Butter Chicken": "Butter chicken Indian",
    "Mutton Rogan Josh": "Rogan josh",
    "Jain Aloo Jeera & Dal Tadka": "Dal tadka Indian",
    "Malai Paneer Tikka": "Paneer tikka skewer",
    "Chicken Seekh Kebab": "Seekh kebab chicken",
    "Egg Bhurji Masala": "Egg bhurji",
    "Garlic Naan": "Garlic naan",
    "Jain Tandoori Roti": "Tandoori roti",
    "Saffron Jeera Rice": "Jeera rice",
    "Chole Bhature Platter": "Chole bhature",
    "Kesar Rasmalai": "Rasmalai",
    "Kesar Pista Rasmalai": "Rasmalai saffron pistachio",
    "Andhra Kodi Pulao": "Chicken pulao biryani",
    "Guntur Chilli Chicken": "Chilli chicken Indian",
    "Gongura Mutton Curry": "Mutton curry Indian",
    "Gutti Vankaya Curry": "Brinjal curry Indian",
    "Andhra Paneer Fry": "Paneer fry masala",
    "Pappu Charu & Steamed Rice": "Dal rice Indian",
    "Ulavacharu Veg Pulao": "Veg pulao",
    "Boiled Egg Masala Fry": "Egg masala curry",
    "Royyala Iguru": "Prawn masala Indian",
    "Jain Avakai Veg Rice": "Lemon rice Indian",
    "Ragi Sangati & Veg Korma": "Ragi mudde",
    "Pootharekulu Roll": "Pootharekulu",
    "Veg Hakka Noodles": "Hakka noodles",
    "Chicken Schezwan Fried Rice": "Schezwan fried rice",
    "Chilli Paneer Dry": "Chilli paneer",
    "Crispy Honey Chilli Potato": "Honey chilli potato",
    "Egg Fried Rice": "Egg fried rice",
    "Kung Pao Chicken": "Kung Pao chicken",
    "Veg Manchurian Gravy": "Veg Manchurian",
    "Steamed Veg Momos": "Veg momos dumplings",
    "Chicken Burnt Garlic Noodles": "Garlic noodles stir fry",
    "Jain Vegetable Stir-Fry Rice": "Fried rice",
    "Sweet Corn & Asparagus Soup": "Corn soup",
    "Prawn Pepper Garlic": "Garlic prawns stir fry",
    "Caramelised Date Pancake": "Pancake ice cream",
    "Margherita Woodfired Pizza": "Margherita pizza",
    "Farmhouse Veggie Pizza": "Vegetarian pizza",
    "Peri Peri Paneer Pizza": "Paneer pizza",
    "Smoked BBQ Chicken Pizza": "BBQ chicken pizza",
    "Pepperoni & Jalapeno Pizza": "Pepperoni pizza",
    "Penne Arrabbiata": "Penne arrabbiata",
    "Creamy Alfredo Pasta": "Fettuccine Alfredo",
    "Pesto Basil Spaghetti": "Spaghetti pesto",
    "Jain Classic Margherita": "Pizza Margherita basil",
    "Cheesy Garlic Breadsticks": "Garlic bread pizza",
    "Bruschetta Pomodoro": "Bruschetta",
    "Classic Tiramisu": "Tiramisu",
    "Warm Choco Lava Cake": "Chocolate lava cake",
    "Classic Crispy Veg Burger": "Vegetarian burger",
    "Double Smash Chicken Burger": "Chicken burger cheese",
    "Nashville Hot Chicken Burger": "Fried chicken sandwich burger",
    "Peri Peri Paneer Burger": "Paneer burger",
    "Truffle Mushroom Swiss Burger": "Cheeseburger mushroom",
    "Jain Herb Potato Burger": "Aloo tikki",
    "Egg & Cheese Brioche Melt": "Egg cheese breakfast sandwich",
    "Peri Peri Crinkle Fries": "French fries",
    "Loaded Cheese Jalapeno Fries": "Cheese fries jalapeno",
    "Crispy Chicken Tenders": "Chicken tenders",
    "Belgian Chocolate Thick Shake": "Chocolate milkshake",
    "Classic Brownie Sundae": "Brownie ice cream sundae",
    "Quinoa Chickpea Power Bowl": "Quinoa salad",
    "Grilled Paneer Harvest Salad": "Paneer vegetable salad",
    "Avocado & Hummus Multigrain Wrap": "Hummus wrap",
    "Jain Sattvic Millet Khichdi": "Khichdi Indian",
    "Roasted Sweet Potato & Kale Bowl": "Buddha bowl",
    "Mediterranean Falafel Plate": "Falafel hummus plate",
    "Teriyaki Tofu Rice Bowl": "Teriyaki tofu bowl",
    "Peanut Sesame Noodle Salad": "Sesame noodle salad",
    "Warm Lentil & Spinach Soup": "Lentil spinach soup",
    "Greek Yogurt Berry Parfait": "Parfait yogurt",
    "Cold-Pressed Green Detox": "Green smoothie",
    "Dark Chocolate Oat Bites": "Chocolate energy balls",
    "Pani Puri Platter": "Pani puri",
    "Dahi Papdi Chaat": "Papdi chaat",
    "Mumbai Vada Pav": "Vada pav",
    "Butter Pav Bhaji": "Pav bhaji",
    "Aloo Tikki Chole Chaat": "Aloo tikki chaat",
    "Paneer Tikka Kathi Roll": "Paneer kathi roll",
    "Chicken Tikka Kathi Roll": "Chicken kathi roll",
    "Egg Keema Pav": "Keema pav",
    "Jain Bhel Puri": "Bhel puri",
    "Kutchi Dabeli": "Kutchi dabeli",
    "Smoked Masala Chaas": "Masala chaas buttermilk",
    "Crisp Jalebi with Rabri": "Jalebi rabri",
    "Malabar Prawn Curry": "Prawn curry",
    "Goan Fish Curry & Steamed Rice": "Fish curry",
    "Tawa Surmai Fry": "Fish fry",
    "Prawn Ghee Roast": "Prawn roast Indian",
    "Crispy Calamari Rings": "Fried calamari rings",
    "Kerala Fish Moilee": "Kerala fish curry",
    "Egg Roast with Malabar Parotta": "Parotta curry",
    "Coastal Veg Coconut Stew": "Vegetable coconut stew",
    "Neer Dosa Platter": "Neer dosa",
    "Steamed Appam Pair": "Appam",
    "Jain Raw Banana Coconut Fry": "Raw banana fry",
    "Tender Coconut Payasam": "Payasam kheer",
    "Belgian Dark Chocolate Truffle Cake": "Chocolate truffle cake",
    "Red Velvet Cream Cheese Pastry": "Red velvet cake",
    "Salted Caramel Fudge Brownie": "Chocolate brownie",
    "Jain Kesar Kaju Katli": "Kaju katli",
    "Nutella Hazelnut Waffle": "Belgian waffle chocolate",
    "Mango Cheesecake Jar": "Mango cheesecake",
    "Vanilla Bean Gelato Tub": "Vanilla ice cream gelato",
    "Jain Warm Badam Halwa": "Badam halwa",
    "Dairy-Free Dark Sorbet Cup": "Chocolate sorbet ice cream",
    "Iced Hazelnut Cold Brew": "Iced coffee cold brew",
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


def search_and_download_wikimedia(
    client: httpx.Client,
    query: str,
    dest_stem: Path,
) -> tuple[str | None, dict[str, Any] | None]:
    """Search Wikimedia Commons for a CC-licensed bitmap photo and save locally."""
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
                time.sleep(1.5 * (attempt + 1))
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


def main() -> None:
    import argparse

    parser = argparse.ArgumentParser(description="Fetch or index local food images.")
    parser.add_argument(
        "--local-only",
        action="store_true",
        help="Build image_manifest.json from already downloaded local photos without network requests.",
    )
    args = parser.parse_args()

    RESTAURANT_ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    DISH_ASSETS_DIR.mkdir(parents=True, exist_ok=True)
    FALLBACK_ASSETS_DIR.mkdir(parents=True, exist_ok=True)

    # Copy deterministic vector fallbacks into /assets/fallbacks/
    if LEGACY_FOOD_SVGS.exists():
        for svg in LEGACY_FOOD_SVGS.glob("*.svg"):
            shutil.copy2(svg, FALLBACK_ASSETS_DIR / svg.name)

    dishes_raw = json.loads((ROOT / "dataset" / "dishes.json").read_text(encoding="utf-8"))
    unique_dish_names = sorted({d["name"] for d in dishes_raw})

    manifest: dict[str, Any] = {
        "restaurants_by_cuisine": {},
        "dishes_by_name": {},
    }
    credits: list[dict[str, Any]] = (
        json.loads(CREDITS_PATH.read_text(encoding="utf-8"))
        if CREDITS_PATH.exists()
        else []
    )
    known_paths = {c.get("local_path") for c in credits if c.get("local_path")}

    with httpx.Client(headers=HEADERS) as client:
        for cuisine, queries in RESTAURANT_CUISINE_QUERIES.items():
            cuisine_paths: list[str] = []
            for idx, q in enumerate(queries, start=1):
                stem = RESTAURANT_ASSETS_DIR / f"{slugify(cuisine)}-{idx}"
                existing = next(
                    (
                        stem.with_suffix(ext)
                        for ext in (".jpg", ".png", ".webp")
                        if stem.with_suffix(ext).exists()
                    ),
                    None,
                )
                if existing:
                    cuisine_paths.append(
                        f"/assets/{existing.relative_to(ASSETS_DIR).as_posix()}"
                    )
                    continue
                if args.local_only:
                    continue
                local_path, credit = search_and_download_wikimedia(client, q, stem)
                if local_path:
                    cuisine_paths.append(local_path)
                    if credit and local_path not in known_paths:
                        credits.append(credit)
                        known_paths.add(local_path)
                time.sleep(1.0)
            manifest["restaurants_by_cuisine"][cuisine] = cuisine_paths
            print(f"[Restaurant {cuisine}] {len(cuisine_paths)} photos ready", flush=True)

        for name in unique_dish_names:
            stem = DISH_ASSETS_DIR / slugify(name)
            existing = next(
                (
                    stem.with_suffix(ext)
                    for ext in (".jpg", ".png", ".webp")
                    if stem.with_suffix(ext).exists()
                ),
                None,
            )
            if existing:
                manifest["dishes_by_name"][name] = (
                    f"/assets/{existing.relative_to(ASSETS_DIR).as_posix()}"
                )
                continue
            if args.local_only:
                continue
            query = DISH_QUERY_OVERRIDES.get(name, name)
            local_path, credit = search_and_download_wikimedia(client, query, stem)
            if local_path:
                manifest["dishes_by_name"][name] = local_path
                if credit and local_path not in known_paths:
                    credits.append(credit)
                    known_paths.add(local_path)
            else:
                print(f"[WARN] No photo found for '{name}' (query='{query}')", flush=True)
            time.sleep(1.0)

    # Ensure Street Food / every cuisine has multiple authentic local photos
    sf_photos = manifest["restaurants_by_cuisine"].get("Street Food") or []
    for extra in ("Pani Puri Platter", "Butter Pav Bhaji", "Mumbai Vada Pav"):
        p = manifest["dishes_by_name"].get(extra)
        if p and p not in sf_photos and len(sf_photos) < 3:
            sf_photos.append(p)
    manifest["restaurants_by_cuisine"]["Street Food"] = sf_photos

    # Map culinary twin dishes so every one of the 142 unique dishes displays real photography
    twin_fallbacks = {
        "Kesar Pista Rasmalai": "Kesar Rasmalai",
        "Warm Gulab Jamun": "Warm Gulab Jamun (4 pcs)",
        "Jain Steamed Idli Sambar": "Steamed Appam Pair",
        "Ghee Podi Button Idli": "Neer Dosa Platter",
        "Ulavacharu Veg Pulao": "Vegetable Dum Biryani",
        "Jain Paneer Pulao": "Paneer Tikka Biryani",
        "Jain Avakai Veg Rice": "Saffron Jeera Rice",
        "Jain Vegetable Stir-Fry Rice": "Egg Fried Rice",
        "Pepperoni & Jalapeno Pizza": "Farmhouse Veggie Pizza",
        "Classic Crispy Veg Burger": "Peri Peri Paneer Burger",
        "Jain Herb Potato Burger": "Egg & Cheese Brioche Melt",
        "Truffle Mushroom Swiss Burger": "Double Smash Chicken Burger",
        "Goan Fish Curry & Steamed Rice": "Kerala Fish Moilee",
        "Malabar Prawn Curry": "Prawn Ghee Roast",
        "Tawa Surmai Fry": "Crispy Calamari Rings",
        "Egg Roast with Malabar Parotta": "Egg Bhurji Masala",
        "Roasted Sweet Potato & Kale Bowl": "Teriyaki Tofu Rice Bowl",
        "Quinoa Chickpea Power Bowl": "Grilled Paneer Harvest Salad",
        "Avocado & Hummus Multigrain Wrap": "Mediterranean Falafel Plate",
        "Greek Yogurt Berry Parfait": "Mango Cheesecake Jar",
        "Cold-Pressed Green Detox": "Smoked Masala Chaas",
        "Salted Caramel Fudge Brownie": "Classic Brownie Sundae",
        "Caramelised Date Pancake": "Nutella Hazelnut Waffle",
        "Tandoori Chicken Half": "Chicken Seekh Kebab",
        "Chicken 65": "Chicken Lollipop",
        "Madurai Mutton Pepper Fry": "Gongura Mutton Curry",
        "Bisi Bele Bath": "Pappu Charu & Steamed Rice",
        "Sweet Corn & Asparagus Soup": "Warm Lentil & Spinach Soup",
        "Bruschetta Pomodoro": "Cheesy Garlic Breadsticks",
    }
    for dish_name, twin in twin_fallbacks.items():
        if dish_name not in manifest["dishes_by_name"] and twin in manifest["dishes_by_name"]:
            manifest["dishes_by_name"][dish_name] = manifest["dishes_by_name"][twin]

    MANIFEST_PATH.write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    CREDITS_PATH.write_text(json.dumps(credits, indent=2), encoding="utf-8")
    print(
        f"Done! {sum(len(v) for v in manifest['restaurants_by_cuisine'].values())} restaurant photos, "
        f"{len(manifest['dishes_by_name'])}/{len(unique_dish_names)} dish photos cached locally."
    )


if __name__ == "__main__":
    main()
