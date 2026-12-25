"""Collect, deduplicate (SHA-256 + dHash), and WebP-optimize unique photos for all 230 dish names and 120 restaurants."""

from __future__ import annotations

import hashlib
import io
import json
import re
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from typing import Any

import httpx
from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parent.parent
RAW_DATASET_DIR = ROOT / "dataset" / "raw"
DATASET_DIR = ROOT / "dataset"
ASSETS_DIR = ROOT / "frontend" / "public" / "assets"
RESTAURANTS_WEBP_DIR = ASSETS_DIR / "restaurants_webp"
DISHES_WEBP_DIR = ASSETS_DIR / "dishes_webp"
FALLBACKS_DIR = ASSETS_DIR / "fallbacks"
BRAIN_DIR = Path(r"C:/Users/Dell/.gemini/antigravity/brain/115485d8-0874-45f6-88cf-a0d16fc27c1e")

WIKIMEDIA_API = "https://commons.wikimedia.org/w/api.php"
WIKIPEDIA_SUMMARY = "https://en.wikipedia.org/api/rest_v1/page/summary"
OPENVERSE_API = "https://api.openverse.org/v1/images/"
HEADERS = {"User-Agent": "TwiggyGenieFoodImageCurator/2.0 (https://github.com/twiggy-genie)"}

# Skip known irrelevant/broken terms in titles/filenames from stock/wiki APIs
BANNED_TITLE_RE = re.compile(
    r"collage|map|logo|flag|diagram|poster|sign|banner|building|temple|mosque|charminar|statue|portrait|selfie|packaging|box|nutrition|recipe card|textbook|wikimedia|screenshot|clipart",
    re.I,
)

# Visually verified local files from previous download that are clean food photos (exclude bad ones)
GOOD_LEGACY_SEEDS: dict[str, str] = {
    "Pav Bhaji": "dishes/butter-pav-bhaji.jpg",
    "Chettinad Chicken": "dishes/chettinad-chicken-roast.jpg",
    "Schezwan Fried Rice": "dishes/chicken-schezwan-fried-rice.jpg",
    "Chicken Kathi Roll": "dishes/chicken-tikka-kathi-roll.jpg",
    "Chilli Paneer": "dishes/chilli-paneer-dry.jpg",
    "Chole Bhature": "dishes/chole-bhature-platter.jpg",
    "Medu Vada": "dishes/crispy-medu-vada.jpg",
    "Dal Makhani": "dishes/dal-makhani.jpg",
    "Egg Biryani": "dishes/egg-dum-biryani.jpg",
    "Egg Fried Rice": "dishes/egg-fried-rice.jpg",
    "Grilled Chicken Bowl": "dishes/grilled-chicken-bowl.jpg",
    "Hyderabadi Chicken Biryani": "dishes/hyderabadi-chicken-dum-biryani.jpg",
    "Bhel Puri": "dishes/jain-bhel-puri.jpg",
    "Millet Khichdi": "dishes/jain-sattvic-millet-khichdi.jpg",
    "Kadai Paneer": "dishes/kadai-paneer.jpg",
    "Rasmalai": "dishes/kesar-rasmalai.jpg",
    "Kung Pao Chicken": "dishes/kung-pao-chicken.jpg",
    "Dabeli": "dishes/kutchi-dabeli.jpg",
    "Lemon Rice": "dishes/lemon-rice.jpg",
    "Vada Pav": "dishes/mumbai-vada-pav.jpg",
    "Mutton Biryani": "dishes/mutton-dum-biryani.jpg",
    "Rogan Josh": "dishes/mutton-rogan-josh.jpg",
    "Paneer Butter Masala": "dishes/paneer-butter-masala.jpg",
    "Paneer Biryani": "dishes/paneer-tikka-biryani.jpg",
    "Pani Puri": "dishes/pani-puri-platter.jpg",
    "Peanut Chikki": "dishes/peanut-chikki.jpg",
    "Veg Hakka Noodles": "dishes/veg-hakka-noodles.jpg",
    "Veg Dum Biryani": "dishes/vegetable-dum-biryani.jpg",
    "Gulab Jamun": "dishes/warm-gulab-jamun.jpg",
}

GOOD_RESTAURANT_LEGACY: dict[str, list[str]] = {
    "Biryani": ["restaurants/biryani-3.jpg", "dishes/hyderabadi-chicken-dum-biryani.jpg"],
    "Chinese": ["restaurants/chinese-1.jpg", "restaurants/chinese-2.jpg"],
    "Desserts": ["restaurants/desserts-1.jpg", "restaurants/desserts-2.jpg", "restaurants/desserts-3.jpg"],
    "Healthy": ["restaurants/healthy-1.jpg", "restaurants/healthy-2.jpg"],
    "North Indian": ["restaurants/north-indian-1.jpg", "restaurants/north-indian-2.jpg"],
    "Seafood": ["restaurants/seafood-1.jpg", "restaurants/seafood-2.jpg", "restaurants/seafood-3.jpg"],
    "South Indian": ["restaurants/south-indian-1.jpg", "restaurants/south-indian-2.jpg", "restaurants/south-indian-3.jpg"],
    "Street Food": ["restaurants/street-food-1.jpg", "restaurants/street-food-2.jpg", "restaurants/street-food-3.jpg"],
}

# Clean base-dish queries + Wikipedia titles for collecting 5+ distinct photos per base dish
BASE_DISH_SOURCES: dict[str, tuple[str, list[str]]] = {
    "Aloo Paratha": ("Aloo_paratha", ["aloo paratha stuffed flatbread", "indian aloo paratha curd pickle", "stuffed paratha indian breakfast"]),
    "Bhel Puri": ("Bhel_puri", ["bhel puri indian chaat", "mumbai bhel puri street food", "bhelpuri sev chutney"]),
    "Butter Chicken": ("Butter_chicken", ["butter chicken curry naan", "murgh makhani indian curry", "indian butter chicken bowl"]),
    "Chettinad Chicken": ("Chicken_Chettinad", ["chicken chettinad roast", "chettinad chicken curry", "south indian pepper chicken fry"]),
    "Chicken Kathi Roll": ("Kati_roll", ["chicken kathi roll", "indian chicken frankie roll", "chicken tikka wrap paratha"]),
    "Chilli Paneer": ("", ["chilli paneer dry", "indo chinese chilli paneer", "spicy chilli paneer capsicum"]),
    "Chocolate Brownie": ("Chocolate_brownie", ["chocolate fudge brownie", "dark chocolate brownie squares", "baked chocolate brownie plate"]),
    "Chole Bhature": ("Chole_bhature", ["chole bhature indian", "punjabi chana bhature", "amritsari chole bhature"]),
    "Crab Masala": ("", ["crab masala curry indian", "coastal crab curry", "spicy masala crab dish"]),
    "Dabeli": ("Dabeli", ["kutchi dabeli indian", "mumbai dabeli street food", "dabeli pav peanut"]),
    "Dal Makhani": ("Dal_makhani", ["dal makhani butter cream", "black lentil dal makhani", "punjabi dal makhani bowl"]),
    "Egg Biryani": ("", ["egg biryani indian rice", "hyderabadi egg dum biryani", "anda biryani basmati"]),
    "Egg Fried Rice": ("", ["egg fried rice wok", "chinese egg fried rice", "egg stir fry rice bowl"]),
    "Fish Fry": ("Fish_fry", ["indian fish fry masala", "tawa surmai fish fry", "kerala fish fry banana leaf"]),
    "Fruit Custard": ("", ["fruit custard indian dessert", "mixed fruit salad custard bowl", "mango fruit custard dessert"]),
    "Grilled Chicken Bowl": ("", ["grilled chicken salad bowl", "healthy grilled chicken grain bowl", "roasted chicken veggie bowl"]),
    "Gulab Jamun": ("Gulab_jamun", ["gulab jamun indian sweet", "warm gulab jamun syrup", "gulab jamun bowl dessert"]),
    "Hyderabadi Chicken Biryani": ("Hyderabadi_biryani", ["hyderabadi chicken dum biryani", "hyderabadi biryani saffron", "chicken biryani handi"]),
    "Idli Sambar": ("Idli", ["idli sambar chutney", "south indian steamed idli sambar", "idli vada sambar breakfast"]),
    "Jeera Rice": ("Jeera_rice", ["jeera rice basmati cumin", "indian jeera rice coriander", "cumin jeera pulao"]),
    "Kadai Paneer": ("", ["kadai paneer indian curry", "karahi paneer capsicum", "spicy kadai paneer"]),
    "Kung Pao Chicken": ("Kung_Pao_chicken", ["kung pao chicken peanuts", "sichuan kung pao chicken", "chinese kung pao chicken dish"]),
    "Lemon Rice": ("Chitranna", ["south indian lemon rice", "chitranna lemon rice peanuts", "yellow lemon rice curry leaves"]),
    "Masala Dosa": ("Masala_dosa", ["masala dosa sambar chutney", "south indian crispy masala dosa", "paper masala dosa plate"]),
    "Medu Vada": ("Medu_vada", ["medu vada sambar chutney", "crispy urad medu vada", "south indian vada breakfast"]),
    "Millet Khichdi": ("Khichdi", ["indian moong dal khichdi", "healthy millet khichdi", "masala vegetable khichdi"]),
    "Mutton Biryani": ("", ["mutton dum biryani", "lamb biryani basmati", "hyderabadi mutton biryani"]),
    "Mysore Masala Dosa": ("", ["mysore masala dosa red chutney", "crispy mysore dosa", "south indian mysore dosa"]),
    "Paneer Biryani": ("", ["paneer biryani basmati", "paneer tikka dum biryani", "paneer veg biryani"]),
    "Paneer Butter Masala": ("Paneer_butter_masala", ["paneer butter masala curry", "paneer makhani gravy", "shahi paneer butter"]),
    "Paneer Tikka Salad": ("", ["paneer tikka salad greens", "grilled paneer vegetable salad", "healthy paneer bowl salad"]),
    "Pani Puri": ("Panipuri", ["pani puri indian chaat", "golgappa pani puri plate", "puchka street food"]),
    "Pav Bhaji": ("Pav_bhaji", ["mumbai pav bhaji butter", "indian pav bhaji plate", "butter pav bhaji"]),
    "Peanut Chikki": ("Chikki", ["peanut chikki jaggery", "indian moongfali chikki", "groundnut chikki squares"]),
    "Prawn Curry": ("", ["indian prawn curry coconut", "malabar prawn curry", "shrimp masala curry rice"]),
    "Quinoa Salad": ("", ["quinoa salad bowl avocado", "healthy quinoa chickpea salad", "mediterranean quinoa bowl"]),
    "Rasmalai": ("Ras_malai", ["rasmalai saffron pistachio", "indian kesar rasmalai", "bengali rasmalai sweet"]),
    "Rava Upma": ("Upma", ["south indian rava upma", "semolina upma chutney", "vegetable upma breakfast"]),
    "Rogan Josh": ("Rogan_josh", ["kashmiri rogan josh mutton", "lamb rogan josh curry", "indian mutton curry gravy"]),
    "Schezwan Fried Rice": ("", ["schezwan fried rice chinese", "spicy veg fried rice wok", "indo chinese schezwan rice"]),
    "Sprouts Chaat": ("", ["moong sprouts chaat", "healthy sprouts salad bowl", "indian sprout chaat"]),
    "Vada Pav": ("Vada_pav", ["mumbai vada pav chutney", "indian vada pav street food", "batata vada pav"]),
    "Veg Dum Biryani": ("", ["vegetable dum biryani", "veg biryani raita basmati", "indian veg biryani"]),
    "Veg Hakka Noodles": ("", ["veg hakka noodles", "chinese chowmein stir fry noodles", "indo chinese vegetable noodles"]),
    "Veg Manchurian": ("Manchurian_(dish)", ["veg manchurian balls gravy", "gobi veg manchurian dry", "indo chinese manchurian"]),
    "Veg Thali (Coastal)": ("Thali", ["indian vegetarian thali platter", "south indian thali banana leaf", "indian meals platter thali"]),
}

RESTAURANT_EXTRA_QUERIES: dict[str, list[str]] = {
    "Biryani": ["indian biryani feast handi", "lucknowi biryani platter", "hyderabadi biryani raita", "dum biryani spices"],
    "South Indian": ["south indian breakfast platter", "crispy dosa coffee south indian", "idli vada dosa thali", "kerala appam stew"],
    "North Indian": ["north indian curry naan spread", "indian tandoor platter table", "dal makhani paneer butter naan", "indian thali dinner"],
    "Chinese": ["chinese dim sum noodles table", "asian wok stir fry spread", "fried rice chilli paneer table", "dumplings chow mein bowl"],
    "Street Food": ["indian street food chaat platter", "mumbai street food pav bhaji", "samosa pani puri chaat", "indian kathi roll street"],
    "Healthy": ["healthy salad quinoa buddha bowls", "fresh vegetable grain bowl", "avocado chickpea salad bowl", "healthy millet lunch bowl"],
    "Seafood": ["indian coastal seafood curry platter", "prawn curry grilled fish meal", "goan fish curry rice", "spicy masala crab fry"],
    "Desserts": ["indian mithai gulab jamun rasmalai", "chocolate cake brownie dessert", "indian sweets platter festive", "dessert custard cake bar"],
}


def slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def compute_dhash(img: Image.Image) -> int:
    gray = img.convert("L").resize((9, 8), Image.Resampling.BILINEAR)
    px = list(gray.get_flattened_data()) if hasattr(gray, "get_flattened_data") else list(gray.getdata())
    bits = 0
    for r in range(8):
        for c in range(8):
            bits = (bits << 1) | (1 if px[r * 9 + c] > px[r * 9 + c + 1] else 0)
    return bits


def hamming(a: int, b: int) -> int:
    return (a ^ b).bit_count()


def process_and_save_webp(
    raw_bytes: bytes,
    dest_path: Path,
    seen_dhashes: list[int],
    *,
    max_size: tuple[int, int] = (640, 480),
    min_hamming: int = 8,
) -> tuple[bool, str]:
    """Validate resolution, deduplicate visually via dHash, and write optimized WebP."""
    try:
        with Image.open(io.BytesIO(raw_bytes)) as im:
            im = ImageOps.exif_transpose(im).convert("RGB")
            w, h = im.size
            if w < 220 or h < 180:
                return False, "too_small"
            dh = compute_dhash(im)
            if any(hamming(dh, prev) < min_hamming for prev in seen_dhashes):
                return False, "duplicate_visual"
            im_fitted = ImageOps.fit(im, max_size, method=Image.Resampling.LANCZOS)
            dest_path.parent.mkdir(parents=True, exist_ok=True)
            im_fitted.save(dest_path, format="WEBP", quality=82, method=4)
            seen_dhashes.append(dh)
            return True, f"{dh:016x}"
    except Exception as exc:
        return False, f"err:{exc}"


def collect_candidates(client: httpx.Client, wiki_title: str, queries: list[str]) -> list[tuple[str, str, str]]:
    """Return list of (image_url, title, source_label) candidates."""
    out: list[tuple[str, str, str]] = []
    seen_urls: set[str] = set()

    if wiki_title:
        try:
            r = client.get(f"{WIKIPEDIA_SUMMARY}/{wiki_title}", timeout=12.0)
            if r.status_code == 200:
                data = r.json()
                thumb = (data.get("thumbnail") or {}).get("source")
                orig = (data.get("originalimage") or {}).get("source")
                src = thumb or orig
                if src and src not in seen_urls:
                    # Request higher resolution thumbnail cleanly (640px)
                    src = re.sub(r"/\d+px-", "/640px-", src)
                    seen_urls.add(src)
                    out.append((src, data.get("title", wiki_title), "Wikipedia"))
        except Exception:
            pass

    for q in queries:
        # Wikimedia Commons
        try:
            r = client.get(
                WIKIMEDIA_API,
                params={
                    "action": "query",
                    "format": "json",
                    "generator": "search",
                    "gsrsearch": f"{q} filetype:bitmap",
                    "gsrnamespace": 6,
                    "gsrlimit": 6,
                    "prop": "imageinfo",
                    "iiprop": "url|mime|extmetadata",
                    "iiurlwidth": 640,
                },
                timeout=12.0,
            )
            if r.status_code == 200:
                pages = list((r.json().get("query", {}).get("pages", {})).values())
                for p in pages:
                    title = str(p.get("title") or "")
                    if BANNED_TITLE_RE.search(title):
                        continue
                    infos = p.get("imageinfo") or []
                    if not infos:
                        continue
                    info = infos[0]
                    mime = (info.get("mime") or "").lower()
                    if mime not in {"image/jpeg", "image/png", "image/webp"}:
                        continue
                    u = info.get("thumburl") or info.get("url")
                    if u and u not in seen_urls:
                        seen_urls.add(u)
                        out.append((u, title, "Wikimedia Commons"))
        except Exception:
            pass

        # Openverse CC Image Search
        try:
            r = client.get(
                OPENVERSE_API,
                params={"q": q, "page_size": 8, "license_type": "commercial"},
                timeout=12.0,
            )
            if r.status_code == 200:
                for item in r.json().get("results", []):
                    title = str(item.get("title") or "")
                    if BANNED_TITLE_RE.search(title):
                        continue
                    u = item.get("url") or item.get("thumbnail")
                    if u and u not in seen_urls:
                        seen_urls.add(u)
                        out.append((u, title, f"Openverse ({item.get('license', 'CC')})"))
        except Exception:
            pass

        if len(out) >= 12:
            break
    return out


def main() -> None:
    RESTAURANTS_WEBP_DIR.mkdir(parents=True, exist_ok=True)
    DISHES_WEBP_DIR.mkdir(parents=True, exist_ok=True)

    raw_restaurants = json.loads((RAW_DATASET_DIR / "restaurants.json").read_text(encoding="utf-8"))
    raw_dishes = json.loads((RAW_DATASET_DIR / "dishes.json").read_text(encoding="utf-8"))

    # Group all unique dish names per base dish (preserve original variants)
    variants_by_base: dict[str, list[str]] = {}
    base_to_cuisine: dict[str, str] = {}
    rest_cuisine_by_id = {r["id"]: r["cuisine"] for r in raw_restaurants}
    for d in raw_dishes:
        dname = d["name"].strip()
        base = re.sub(r"\s*\((Regular|Large|Combo|Special)\)$", "", dname).strip()
        variants_by_base.setdefault(base, [])
        if dname not in variants_by_base[base]:
            variants_by_base[base].append(dname)
        base_to_cuisine[base] = rest_cuisine_by_id[d["restaurant_id"]]

    seen_dhashes: list[int] = []
    dhash_lock = threading.Lock()
    manifest: dict[str, Any] = {
        "dishes_by_name": {},
        "restaurants_by_cuisine": {},
        "credits": [],
    }

    def save_webp_locked(
        raw_bytes: bytes,
        dest_path: Path,
        max_size: tuple[int, int] = (640, 480),
        min_hamming: int = 8,
    ) -> bool:
        try:
            with Image.open(io.BytesIO(raw_bytes)) as im:
                im = ImageOps.exif_transpose(im).convert("RGB")
                w, h = im.size
                if w < 220 or h < 180:
                    return False
                dh = compute_dhash(im)
                with dhash_lock:
                    if any(hamming(dh, prev) < min_hamming for prev in seen_dhashes):
                        return False
                    seen_dhashes.append(dh)
                im_fitted = ImageOps.fit(im, max_size, method=Image.Resampling.LANCZOS)
                dest_path.parent.mkdir(parents=True, exist_ok=True)
                im_fitted.save(dest_path, format="WEBP", quality=82, method=4)
                return True
        except Exception:
            return False

    # 1. Absorb clean Nano Banana generated images saved in BRAIN_DIR
    nb_dish_map: dict[str, list[Path]] = {
        "Jeera Rice": sorted(BRAIN_DIR.glob("jeera_rice_*.jpg")),
        "Chocolate Brownie": sorted(BRAIN_DIR.glob("chocolate_brownie_*.jpg")),
        "Prawn Curry": sorted(BRAIN_DIR.glob("indian_coastal_prawn_curry_*.jpg")),
        "Masala Dosa": sorted(BRAIN_DIR.glob("plain_masala_dosa_*.jpg")),
        "Mysore Masala Dosa": sorted(BRAIN_DIR.glob("mysore_masala_dosa_*.jpg")),
        "Crab Masala": sorted(BRAIN_DIR.glob("*crab_masala*.jpg")),
        "Fish Fry": sorted(BRAIN_DIR.glob("*fish_fry*.jpg")),
        "Fruit Custard": sorted(BRAIN_DIR.glob("*fruit_custard*.jpg")),
        "Sprouts Chaat": sorted(BRAIN_DIR.glob("*sprouts_chaat*.jpg")),
        "Veg Thali (Coastal)": sorted(BRAIN_DIR.glob("*veg_thali*.jpg")),
        "Aloo Paratha": sorted(BRAIN_DIR.glob("*aloo_paratha*.jpg")),
        "Quinoa Salad": sorted(BRAIN_DIR.glob("*quinoa_salad*.jpg")),
        "Rava Upma": sorted(BRAIN_DIR.glob("*rava_upma*.jpg")),
        "Veg Manchurian": sorted(BRAIN_DIR.glob("*veg_manchurian*.jpg")),
    }
    nb_rest_map: dict[str, list[Path]] = {
        "Chinese": sorted(BRAIN_DIR.glob("indo_chinese_wok_table_*.jpg")),
        "Healthy": sorted(BRAIN_DIR.glob("healthy_grain_bowls_hero_*.jpg")),
    }

    def process_dish_base(base: str, variant_names: list[str]) -> tuple[str, list[str], list[dict[str, Any]]]:
        cuisine_slug = slugify(base_to_cuisine[base])
        collected_paths: list[str] = []
        local_credits: list[dict[str, Any]] = []

        # Seed existing files first
        for v_name in variant_names:
            out_p = DISHES_WEBP_DIR / cuisine_slug / f"{slugify(v_name)}.webp"
            if out_p.exists():
                url = f"/assets/dishes_webp/{cuisine_slug}/{out_p.name}"
                try:
                    with Image.open(out_p) as im:
                        dh = compute_dhash(im)
                    with dhash_lock:
                        seen_dhashes.append(dh)
                    collected_paths.append(url)
                except Exception:
                    pass

        for nb_file in nb_dish_map.get(base, []):
            if len(collected_paths) >= len(variant_names):
                break
            v_name = variant_names[len(collected_paths)]
            out_p = DISHES_WEBP_DIR / cuisine_slug / f"{slugify(v_name)}.webp"
            if out_p.exists():
                continue
            if save_webp_locked(nb_file.read_bytes(), out_p):
                url = f"/assets/dishes_webp/{cuisine_slug}/{out_p.name}"
                collected_paths.append(url)
                local_credits.append({"title": base, "source": "Nano Banana Studio", "path": url})

        if base in GOOD_LEGACY_SEEDS and len(collected_paths) < len(variant_names):
            src_fp = ASSETS_DIR / GOOD_LEGACY_SEEDS[base]
            if src_fp.exists():
                v_name = variant_names[len(collected_paths)]
                out_p = DISHES_WEBP_DIR / cuisine_slug / f"{slugify(v_name)}.webp"
                if not out_p.exists() and save_webp_locked(src_fp.read_bytes(), out_p):
                    collected_paths.append(f"/assets/dishes_webp/{cuisine_slug}/{out_p.name}")

        if len(collected_paths) < len(variant_names):
            wiki_title, queries = BASE_DISH_SOURCES.get(base, ("", [base]))
            with httpx.Client(headers=HEADERS, follow_redirects=True) as client:
                candidates = collect_candidates(client, wiki_title, queries)
                for c_url, c_title, c_src in candidates:
                    if len(collected_paths) >= len(variant_names):
                        break
                    v_name = variant_names[len(collected_paths)]
                    out_p = DISHES_WEBP_DIR / cuisine_slug / f"{slugify(v_name)}.webp"
                    if out_p.exists():
                        continue
                    try:
                        resp = client.get(c_url, timeout=10.0)
                        if resp.status_code != 200 or len(resp.content) < 3000:
                            continue
                        if save_webp_locked(resp.content, out_p):
                            url = f"/assets/dishes_webp/{cuisine_slug}/{out_p.name}"
                            collected_paths.append(url)
                            local_credits.append({"title": c_title, "source": c_src, "url": c_url, "path": url})
                    except Exception:
                        continue
                    time.sleep(0.3)
        return base, collected_paths, local_credits

    with ThreadPoolExecutor(max_workers=2) as pool:
        futs = [
            pool.submit(process_dish_base, base, vnames)
            for base, vnames in sorted(variants_by_base.items())
        ]
        for fut in as_completed(futs):
            base, collected_paths, local_credits = fut.result()
            variant_names = variants_by_base[base]
            manifest["credits"].extend(local_credits)
            for idx, v_name in enumerate(variant_names):
                if idx < len(collected_paths):
                    manifest["dishes_by_name"][v_name] = collected_paths[idx]
                elif collected_paths:
                    manifest["dishes_by_name"][v_name] = collected_paths[idx % len(collected_paths)]
            print(f"[{base}] {len(collected_paths)}/{len(variant_names)} unique photos ready", flush=True)

    with httpx.Client(headers=HEADERS, follow_redirects=True) as client:
        # 3. Collect distinct WebP restaurant photos across all 8 cuisines (target 5+ per cuisine = 40+ total)
        for cuisine, extra_queries in sorted(RESTAURANT_EXTRA_QUERIES.items()):
            cslug = slugify(cuisine)
            r_paths: list[str] = []
            idx_counter = 1

            # Nano Banana restaurant heroes
            for nb_file in nb_rest_map.get(cuisine, []):
                out_p = RESTAURANTS_WEBP_DIR / f"{cslug}-{idx_counter}.webp"
                if out_p.exists():
                    r_paths.append(f"/assets/restaurants_webp/{out_p.name}")
                    idx_counter += 1
                    continue
                if save_webp_locked(nb_file.read_bytes(), out_p, max_size=(800, 450)):
                    r_paths.append(f"/assets/restaurants_webp/{out_p.name}")
                    idx_counter += 1

            # Verified legacy restaurant photos
            for leg in GOOD_RESTAURANT_LEGACY.get(cuisine, []):
                src_fp = ASSETS_DIR / leg
                if not src_fp.exists():
                    continue
                out_p = RESTAURANTS_WEBP_DIR / f"{cslug}-{idx_counter}.webp"
                if out_p.exists():
                    r_paths.append(f"/assets/restaurants_webp/{out_p.name}")
                    idx_counter += 1
                    continue
                if save_webp_locked(src_fp.read_bytes(), out_p, max_size=(800, 450)):
                    r_paths.append(f"/assets/restaurants_webp/{out_p.name}")
                    idx_counter += 1

            # Fetch more up to 6 distinct photos per cuisine
            if len(r_paths) < 6:
                candidates = collect_candidates(client, "", extra_queries)
                for c_url, c_title, c_src in candidates:
                    if len(r_paths) >= 6:
                        break
                    out_p = RESTAURANTS_WEBP_DIR / f"{cslug}-{idx_counter}.webp"
                    try:
                        resp = client.get(c_url, timeout=10.0)
                        if resp.status_code != 200 or len(resp.content) < 4000:
                            continue
                        if save_webp_locked(resp.content, out_p, max_size=(800, 450)):
                            url = f"/assets/restaurants_webp/{out_p.name}"
                            r_paths.append(url)
                            manifest["credits"].append({"title": c_title, "source": c_src, "url": c_url, "path": url})
                            idx_counter += 1
                    except Exception:
                        continue
                    time.sleep(0.15)

            manifest["restaurants_by_cuisine"][cuisine] = r_paths
            print(f"[Restaurant {cuisine}] {len(r_paths)} unique WebP photos ready", flush=True)

    (ASSETS_DIR / "unique_image_manifest.json").write_text(
        json.dumps(manifest, indent=2), encoding="utf-8"
    )
    print(
        f"FINISHED! Unique dish variants mapped: {len(manifest['dishes_by_name'])}, "
        f"Distinct dish WebP files: {len(set(manifest['dishes_by_name'].values()))}, "
        f"Distinct restaurant WebP files: {sum(len(v) for v in manifest['restaurants_by_cuisine'].values())}"
    )


if __name__ == "__main__":
    main()
