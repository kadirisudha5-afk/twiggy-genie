"""Integrate visually verified, deduplicated, dish-specific WebP photography across assets, dataset, and SQLite DB."""

from __future__ import annotations

import csv
import hashlib
import json
import re
import shutil
import sqlite3
from collections import Counter
from pathlib import Path
from typing import Any

from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parent.parent
ASSETS = ROOT / "frontend" / "public" / "assets"
DISHES_WEBP = ASSETS / "dishes_webp"
DISHES_LEGACY = ASSETS / "dishes"
REST_CURATED = ASSETS / "restaurants_curated"
DATASET_DIR = ROOT / "dataset"
DB_PATH = ROOT / "twiggy_genie.db"
SCRATCH = Path(r"C:\Users\Dell\.gemini\antigravity\brain\115485d8-0874-45f6-88cf-a0d16fc27c1e\scratch")
CAND = SCRATCH / "candidates"
CAND_EXTRA = SCRATCH / "candidates_extra"
REJECT_ARCHIVE = ROOT / "backups" / "rejected_images"

# Visually rejected existing files from dishes_webp (unrelated, watermarked, duplicate, or low-quality)
REJECTED_EXISTING_DISH_FILES: set[str] = {
    "biryani/egg-biryani.webp",
    "biryani/mutton-biryani-regular.webp",
    "biryani/paneer-biryani-combo.webp",
    "biryani/veg-dum-biryani-combo.webp",
    "chinese/chilli-paneer-combo.webp",
    "chinese/chilli-paneer-large.webp",
    "chinese/chilli-paneer-regular.webp",
    "chinese/veg-manchurian-large.webp",
    "chinese/veg-manchurian-special.webp",
    "chinese/schezwan-fried-rice-combo.webp",
    "chinese/schezwan-fried-rice-large.webp",
    "desserts/chocolate-brownie-combo.webp",
    "desserts/chocolate-brownie-large.webp",
    "desserts/fruit-custard-combo.webp",
    "desserts/fruit-custard-special.webp",
    "desserts/gulab-jamun-combo.webp",
    "desserts/peanut-chikki.webp",
    "healthy/grilled-chicken-bowl-combo.webp",
    "healthy/grilled-chicken-bowl-regular.webp",
    "healthy/paneer-tikka-salad-large.webp",
    "healthy/paneer-tikka-salad-regular.webp",
    "healthy/paneer-tikka-salad.webp",
    "healthy/quinoa-salad-combo.webp",
    "healthy/quinoa-salad-special.webp",
    "north-indian/aloo-paratha-combo.webp",
    "north-indian/aloo-paratha-special.webp",
    "north-indian/butter-chicken-combo.webp",
    "north-indian/butter-chicken-large.webp",
    "north-indian/butter-chicken-regular.webp",
    "north-indian/dal-makhani-large.webp",
    "north-indian/paneer-butter-masala-combo.webp",
    "seafood/crab-masala-regular.webp",
    "seafood/fish-fry-combo.webp",
    "seafood/prawn-curry-large.webp",
    "seafood/veg-thali-coastal-combo.webp",
    "south-indian/idli-sambar-large.webp",
    "south-indian/idli-sambar-regular.webp",
    "south-indian/masala-dosa-combo.webp",
    "south-indian/medu-vada-large.webp",
    "south-indian/rava-upma-combo.webp",
    "south-indian/rava-upma-large.webp",
    "street-food/bhel-puri-large.webp",
    "street-food/bhel-puri-regular.webp",
    "street-food/bhel-puri-special.webp",
    "street-food/dabeli-combo.webp",
}

REJECTED_EXISTING_REST_FILES: set[str] = {
    "healthy-6.webp",
    "north-indian-2.webp",
    "seafood-2.webp",
    "south-indian-2.webp",
    "street-food-2.webp",
}

# Visually approved new photo additions per base dish (verified directly on contact sheets)
APPROVED_NEW_DISH_CANDIDATES: dict[str, list[Path]] = {
    "Aloo Paratha": [CAND / "aloo-paratha" / f"cand_{i}.webp" for i in (1, 2, 3, 4, 5, 6)],
    "Bhel Puri": [CAND / "bhel-puri" / f"cand_{i}.webp" for i in (1, 2, 4, 5)] + [DISHES_LEGACY / "dahi-papdi-chaat.jpg"],
    "Butter Chicken": [CAND / "butter-chicken" / f"cand_{i}.webp" for i in (1, 3, 7)] + [DISHES_LEGACY / "butter-chicken.jpg"],
    "Chettinad Chicken": [DISHES_LEGACY / "guntur-chilli-chicken.jpg"],
    "Chicken Kathi Roll": [CAND / "chicken-kathi-roll" / f"cand_{i}.webp" for i in (1, 2, 3, 4, 5, 6)],
    "Chilli Paneer": [CAND / "chilli-paneer" / f"cand_{i}.webp" for i in (1, 3, 4, 5)],
    "Chocolate Brownie": [CAND / "chocolate-brownie" / f"cand_{i}.webp" for i in (2, 3, 4, 6)] + [DISHES_LEGACY / "classic-brownie-sundae.jpg", DISHES_LEGACY / "warm-choco-lava-cake.jpg"],
    "Chole Bhature": [CAND / "chole-bhature" / f"cand_{i}.webp" for i in (1, 2, 3, 5, 6)],
    "Crab Masala": [CAND / "crab-masala" / f"cand_{i}.webp" for i in (3, 5, 6)],
    "Dabeli": [CAND / "dabeli" / f"cand_{i}.webp" for i in (1, 2, 4, 5, 6)],
    "Dal Makhani": [CAND / "dal-makhani" / f"cand_{i}.webp" for i in (2, 3, 4, 5, 6)],
    "Egg Biryani": [CAND / "egg-biryani" / f"cand_{i}.webp" for i in (1, 2, 3, 4, 5, 6)],
    "Egg Fried Rice": [CAND / "egg-fried-rice" / f"cand_{i}.webp" for i in (1, 2, 3, 4, 6)],
    "Fish Fry": [CAND / "fish-fry" / f"cand_{i}.webp" for i in (1, 2, 3, 4, 5, 6)],
    "Fruit Custard": [CAND / "fruit-custard" / "cand_4.webp"] + [CAND_EXTRA / "fruit-custard_v2" / f"v2_{i}.webp" for i in (3, 4, 5)],
    "Grilled Chicken Bowl": [CAND / "grilled-chicken-bowl" / f"cand_{i}.webp" for i in (1, 3, 4, 5, 6)],
    "Gulab Jamun": [CAND / "gulab-jamun" / f"cand_{i}.webp" for i in (1, 2, 3, 4, 5, 6)] + [DISHES_LEGACY / "warm-gulab-jamun-4-pcs.jpg"],
    "Hyderabadi Chicken Biryani": [CAND / "hyderabadi-chicken-biryani" / f"cand_{i}.webp" for i in (1, 2, 4, 5, 6)],
    "Idli Sambar": [CAND / "idli-sambar" / f"cand_{i}.webp" for i in (1, 2, 3, 4, 6)],
    "Jeera Rice": [CAND / "jeera-rice" / f"cand_{i}.webp" for i in (2, 3, 4, 5, 6)],
    "Kadai Paneer": [CAND / "kadai-paneer" / f"cand_{i}.webp" for i in (4, 6)] + [DISHES_LEGACY / "kadai-paneer.jpg"],
    "Kung Pao Chicken": [],
    "Lemon Rice": [CAND / "lemon-rice" / f"cand_{i}.webp" for i in (1, 2, 3, 4, 6)],
    "Masala Dosa": [CAND / "masala-dosa" / f"cand_{i}.webp" for i in (1, 2, 4, 5, 6)],
    "Medu Vada": [CAND / "medu-vada" / f"cand_{i}.webp" for i in (2, 3, 5, 6)],
    "Millet Khichdi": [CAND / "millet-khichdi" / f"cand_{i}.webp" for i in (1, 2, 5, 6)],
    "Mutton Biryani": [CAND_EXTRA / "mutton-biryani" / f"extra_{i}.webp" for i in (2, 3, 4, 5)],
    "Mysore Masala Dosa": [CAND / "mysore-masala-dosa" / f"cand_{i}.webp" for i in (3, 4, 5, 6)],
    "Paneer Biryani": [CAND / "paneer-biryani" / f"cand_{i}.webp" for i in (2, 6)],
    "Paneer Butter Masala": [CAND / "paneer-butter-masala" / f"cand_{i}.webp" for i in (1, 2, 3, 4, 5)],
    "Paneer Tikka Salad": [CAND / "paneer-tikka-salad" / f"cand_{i}.webp" for i in (1, 3, 4, 5)] + [DISHES_LEGACY / "malai-paneer-tikka.jpg", DISHES_LEGACY / "paneer-tikka.jpg"],
    "Pani Puri": [CAND / "pani-puri" / f"cand_{i}.webp" for i in (1, 2, 3, 4, 5)],
    "Pav Bhaji": [],
    "Peanut Chikki": [CAND_EXTRA / "peanut-chikki" / "extra_5.webp"],
    "Prawn Curry": [CAND / "prawn-curry" / f"cand_{i}.webp" for i in (1, 2, 4, 6)] + [DISHES_LEGACY / "prawn-ghee-roast.jpg", DISHES_LEGACY / "prawn-pepper-garlic.jpg"],
    "Quinoa Salad": [CAND / "quinoa-salad" / f"cand_{i}.webp" for i in (1, 3, 5, 6)],
    "Rasmalai": [CAND_EXTRA / "rasmalai" / f"extra_{i}.webp" for i in (2, 3, 4, 5)],
    "Rava Upma": [CAND / "rava-upma" / f"cand_{i}.webp" for i in (1, 2, 3, 5, 6)],
    "Rogan Josh": [],
    "Schezwan Fried Rice": [CAND / "schezwan-fried-rice" / f"cand_{i}.webp" for i in (5, 6)],
    "Sprouts Chaat": [CAND_EXTRA / "sprouts-chaat" / f"extra_{i}.webp" for i in (1, 5)] + [CAND_EXTRA / "sprouts-chaat_v2" / f"v2_{i}.webp" for i in (1, 3, 4, 5)],
    "Vada Pav": [],
    "Veg Dum Biryani": [CAND / "veg-dum-biryani" / f"cand_{i}.webp" for i in (1, 3, 4, 5, 6)],
    "Veg Hakka Noodles": [CAND / "veg-hakka-noodles" / f"cand_{i}.webp" for i in (1, 2, 3, 4, 5, 6)],
    "Veg Manchurian": [CAND / "veg-manchurian" / f"cand_{i}.webp" for i in (3, 4)] + [CAND_EXTRA / "veg-manchurian" / f"extra_{i}.webp" for i in (3, 4, 5)],
    "Veg Thali (Coastal)": [CAND_EXTRA / "veg-thali-coastal_v2" / f"v2_{i}.webp" for i in (1, 2, 3, 4, 5)],
}

APPROVED_NEW_REST_CANDIDATES: dict[str, list[Path]] = {
    "Biryani": [CAND / "rest-biryani" / f"cand_{i}.webp" for i in (1, 2, 3, 5, 6)],
    "Chinese": [CAND / "rest-chinese" / f"cand_{i}.webp" for i in (1, 3, 4, 6)],
    "Desserts": [CAND / "rest-desserts" / f"cand_{i}.webp" for i in (1, 2, 3)],
    "Healthy": [CAND_EXTRA / "rest-healthy" / f"extra_{i}.webp" for i in (3, 5)],
    "North Indian": [CAND / "rest-north-indian" / f"cand_{i}.webp" for i in (1, 2, 3, 4, 5, 6)],
    "Seafood": [CAND_EXTRA / "rest-seafood" / f"extra_{i}.webp" for i in (1, 2, 3, 4, 5)],
    "South Indian": [CAND / "rest-south-indian" / f"cand_{i}.webp" for i in (1, 2, 3, 4, 5, 6)],
    "Street Food": [CAND_EXTRA / "rest-street-food" / f"extra_{i}.webp" for i in (2, 3, 4, 5)],
}


def slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def base_dish_name(name: str) -> str:
    return re.sub(r"\s*\((?:Special|Regular|Combo|Large)\)\s*$", "", name, flags=re.I).strip()


def dhash_int(fp: Path) -> int:
    with Image.open(fp) as im:
        gray = im.convert("L").resize((9, 8), Image.Resampling.BILINEAR)
        px = list(gray.get_flattened_data()) if hasattr(gray, "get_flattened_data") else list(gray.getdata())
    bits = 0
    for r in range(8):
        for c in range(8):
            bits = (bits << 1) | (1 if px[r * 9 + c] > px[r * 9 + c + 1] else 0)
    return bits


def sha16(fp: Path) -> str:
    return hashlib.sha256(fp.read_bytes()).hexdigest()[:16]


def save_clean_webp(src: Path, dest: Path, max_size: tuple[int, int]) -> bool:
    if not src.exists():
        return False
    dest.parent.mkdir(parents=True, exist_ok=True)
    with Image.open(src) as im:
        im = ImageOps.exif_transpose(im).convert("RGB")
        ImageOps.fit(im, max_size, method=Image.Resampling.LANCZOS).save(
            dest, format="WEBP", quality=82, method=4
        )
    return True


def main() -> None:
    REJECT_ARCHIVE.mkdir(parents=True, exist_ok=True)

    # 1. Archive rejected existing dish & restaurant files out of public assets
    archived_dish_files = 0
    for rel in REJECTED_EXISTING_DISH_FILES:
        fp = DISHES_WEBP / rel
        if fp.exists():
            dest = REJECT_ARCHIVE / "dishes_webp" / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(fp), str(dest))
            archived_dish_files += 1

    archived_rest_files = 0
    for rel in REJECTED_EXISTING_REST_FILES:
        fp = REST_CURATED / rel
        if fp.exists():
            dest = REJECT_ARCHIVE / "restaurants_curated" / rel
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(fp), str(dest))
            archived_rest_files += 1

    restaurants: list[dict[str, Any]] = json.loads((DATASET_DIR / "restaurants.json").read_text(encoding="utf-8"))
    dishes: list[dict[str, Any]] = json.loads((DATASET_DIR / "dishes.json").read_text(encoding="utf-8"))

    # Group dishes by base name -> determine cuisine folder
    base_to_cuisine: dict[str, str] = {}
    base_to_variants: dict[str, list[str]] = {}
    for d in dishes:
        b = base_dish_name(d["name"])
        base_to_cuisine.setdefault(b, d["cuisine"])
        base_to_variants.setdefault(b, [])
        if d["name"] not in base_to_variants[b]:
            base_to_variants[b].append(d["name"])

    # 2. Gather existing clean files per base dish, then add visually verified new candidates
    pool_by_base: dict[str, list[str]] = {}
    global_shas: set[str] = set()
    new_dish_photos_added = 0

    for base in sorted(base_to_variants):
        cslug = slugify(base_to_cuisine[base])
        bslug = slugify(base)
        cdir = DISHES_WEBP / cslug
        cdir.mkdir(parents=True, exist_ok=True)

        # Find existing kept files matching this base dish
        kept_files: list[Path] = []
        prefix_exact = f"{bslug}.webp"
        prefix_var = f"{bslug}-"
        for fp in sorted(cdir.glob("*.webp")):
            if fp.name == prefix_exact or (
                fp.name.startswith(prefix_var)
                and fp.stem[len(bslug) + 1 :] in {"combo", "large", "regular", "special"}
            ):
                kept_files.append(fp)

        local_hashes: list[int] = []
        final_urls: list[str] = []
        for fp in kept_files:
            s = sha16(fp)
            if s in global_shas:
                continue
            dh = dhash_int(fp)
            if any((dh ^ prev).bit_count() < 6 for prev in local_hashes):
                continue
            global_shas.add(s)
            local_hashes.append(dh)
            final_urls.append(f"/assets/dishes_webp/{cslug}/{fp.name}")

        # Add verified new candidate files using clean names (filling missing variants first, then v2, v3...)
        variant_slugs = [slugify(v) for v in sorted(base_to_variants[base])]
        extra_idx = 6
        for src in APPROVED_NEW_DISH_CANDIDATES.get(base, []):
            if not src.exists():
                continue
            dh = dhash_int(src)
            if any((dh ^ prev).bit_count() < 6 for prev in local_hashes):
                continue

            # Choose target filename: unused variant filename first, else <base>-alt-<n>.webp
            chosen_name: str | None = None
            for vs in variant_slugs:
                cand_fp = cdir / f"{vs}.webp"
                if not cand_fp.exists():
                    chosen_name = f"{vs}.webp"
                    break
            if chosen_name is None:
                while (cdir / f"{bslug}-alt-{extra_idx}.webp").exists():
                    extra_idx += 1
                chosen_name = f"{bslug}-alt-{extra_idx}.webp"
                extra_idx += 1

            dest = cdir / chosen_name
            save_clean_webp(src, dest, (640, 480))
            s = sha16(dest)
            if s in global_shas:
                dest.unlink()
                continue
            global_shas.add(s)
            local_hashes.append(dhash_int(dest))
            final_urls.append(f"/assets/dishes_webp/{cslug}/{dest.name}")
            new_dish_photos_added += 1

        pool_by_base[base] = final_urls
        print(f"[{base}] pool size = {len(final_urls)} (variants={len(base_to_variants[base])})")

    # 3. Assign dish images across all 2,119 dishes so variants get distinct primary images AND
    #    every verified image in each base dish's pool is distributed evenly across restaurants!
    variant_primary_map: dict[str, str] = {}
    for base, variants in sorted(base_to_variants.items()):
        pool = pool_by_base[base]
        for idx, vname in enumerate(sorted(variants)):
            variant_primary_map[vname] = pool[idx % len(pool)]

    base_assign_counter: Counter[str] = Counter()
    dish_replaced = 0
    for d in dishes:
        base = base_dish_name(d["name"])
        pool = pool_by_base[base]
        # Give each occurrence across different restaurants a rotating verified photo from the dish pool
        # while ensuring distinct exact names in the first 5 occurrences don't collide cleanly
        idx = base_assign_counter[base]
        base_assign_counter[base] += 1
        new_url = pool[idx % len(pool)]
        if d.get("image_url") != new_url:
            dish_replaced += 1
        d["image_url"] = new_url

    # 4. Expand & clean restaurant images across all 8 cuisines
    rest_pools: dict[str, list[str]] = {}
    new_rest_photos_added = 0
    for cuisine in sorted({r["cuisine"] for r in restaurants}):
        cslug = slugify(cuisine)
        kept = sorted(REST_CURATED.glob(f"{cslug}-*.webp"))
        pool_urls = [f"/assets/restaurants_curated/{p.name}" for p in kept]
        r_hashes = [dhash_int(p) for p in kept]
        r_shas = {sha16(p) for p in kept}

        next_idx = 1
        for src in APPROVED_NEW_REST_CANDIDATES.get(cuisine, []):
            if not src.exists():
                continue
            dh = dhash_int(src)
            if any((dh ^ prev).bit_count() < 6 for prev in r_hashes):
                continue
            while (REST_CURATED / f"{cslug}-{next_idx}.webp").exists():
                next_idx += 1
            dest = REST_CURATED / f"{cslug}-{next_idx}.webp"
            save_clean_webp(src, dest, (800, 450))
            s = sha16(dest)
            if s in r_shas:
                dest.unlink()
                continue
            r_shas.add(s)
            r_hashes.append(dhash_int(dest))
            pool_urls.append(f"/assets/restaurants_curated/{dest.name}")
            new_rest_photos_added += 1

        rest_pools[cuisine] = pool_urls
        print(f"[Restaurant {cuisine}] pool size = {len(pool_urls)}")

    rest_counter: Counter[str] = Counter()
    rest_replaced = 0
    for r in restaurants:
        c = r["cuisine"]
        pool = rest_pools[c]
        new_url = pool[rest_counter[c] % len(pool)]
        rest_counter[c] += 1
        if r.get("image_url") != new_url:
            rest_replaced += 1
        r["image_url"] = new_url

    # 5. Update enriched & canonical dataset files + manifest
    (DATASET_DIR / "restaurants_enriched.json").write_text(json.dumps(restaurants, indent=1, ensure_ascii=False), encoding="utf-8")
    (DATASET_DIR / "dishes_enriched.json").write_text(json.dumps(dishes, indent=1, ensure_ascii=False), encoding="utf-8")
    (DATASET_DIR / "restaurants.json").write_text(json.dumps(restaurants, indent=1, ensure_ascii=False), encoding="utf-8")
    (DATASET_DIR / "dishes.json").write_text(json.dumps(dishes, indent=1, ensure_ascii=False), encoding="utf-8")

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

    manifest = {
        "dishes_by_name": variant_primary_map,
        "dishes_pool_by_base": pool_by_base,
        "restaurants_by_cuisine": rest_pools,
    }
    (ASSETS / "unique_image_manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")

    # 6. Update SQLite database records cleanly
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    for r in restaurants:
        cur.execute("UPDATE restaurants SET image_url = ? WHERE id = ?", (r["image_url"], r["id"]))
    for d in dishes:
        cur.execute("UPDATE dishes SET image_url = ? WHERE id = ?", (d["image_url"], d["id"]))
    conn.commit()
    conn.close()

    print(
        json.dumps(
            {
                "archived_rejected_dish_files": archived_dish_files,
                "archived_rejected_rest_files": archived_rest_files,
                "new_dish_photos_added": new_dish_photos_added,
                "new_rest_photos_added": new_rest_photos_added,
                "dish_records_updated": dish_replaced,
                "restaurant_records_updated": rest_replaced,
                "total_unique_dish_files": len({u for p in pool_by_base.values() for u in p}),
                "total_unique_rest_files": len({u for p in rest_pools.values() for u in p}),
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
