"""Audit all active DB food and restaurant images (SHA-256, dHash, existence, uniqueness, format)."""

from __future__ import annotations

import csv
import hashlib
import json
import sqlite3
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "twiggy_genie.db"
PUBLIC_DIR = ROOT / "frontend" / "public"
DOCS_DIR = ROOT / "docs"


def compute_hashes(file_path: Path) -> tuple[str, str]:
    """Return (sha256_prefix_16, avg_dhash_64bit_hex)."""
    data = file_path.read_bytes()
    sha = hashlib.sha256(data).hexdigest()[:16]
    if file_path.suffix.lower() == ".svg":
        return sha, f"svg:{sha}"
    try:
        from PIL import Image

        with Image.open(file_path) as im:
            gray = im.convert("L").resize((9, 8))
            pixels = list(gray.get_flattened_data()) if hasattr(gray, "get_flattened_data") else list(gray.getdata())
            bits = 0
            for row in range(8):
                for col in range(8):
                    left = pixels[row * 9 + col]
                    right = pixels[row * 9 + col + 1]
                    bits = (bits << 1) | (1 if left > right else 0)
            return sha, f"{bits:016x}"
    except Exception:
        return sha, f"raw:{sha}"


def run_audit(output_prefix: str = "IMAGE_AUDIT_REPORT") -> dict[str, Any]:
    DOCS_DIR.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(f"file:{DB_PATH.as_posix()}?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()

    rests = {r["id"]: dict(r) for r in cur.execute("SELECT * FROM restaurants ORDER BY id").fetchall()}
    dishes = [dict(d) for d in cur.execute("SELECT * FROM dishes WHERE is_available = 1 ORDER BY id").fetchall()]
    conn.close()

    file_hash_cache: dict[str, tuple[str, str]] = {}
    sha_to_paths: dict[str, set[str]] = defaultdict(set)
    path_counts: Counter[str] = Counter()

    rows: list[dict[str, Any]] = []
    missing_count = 0
    invalid_count = 0
    fallback_count = 0

    for d in dishes:
        img_path = d.get("image_url") or ""
        path_counts[img_path] += 1

    for d in dishes:
        rid = d["restaurant_id"]
        r = rests.get(rid, {})
        img_path = d.get("image_url") or ""
        rel = img_path.lstrip("/")
        fp = PUBLIC_DIR / rel if img_path.startswith("/") else None

        if not img_path or fp is None:
            status = "invalid_path"
            invalid_count += 1
            sha, phash = "", ""
        elif not fp.exists():
            status = "missing_file"
            missing_count += 1
            sha, phash = "", ""
        else:
            if img_path not in file_hash_cache:
                file_hash_cache[img_path] = compute_hashes(fp)
            sha, phash = file_hash_cache[img_path]
            sha_to_paths[sha].add(img_path)
            if fp.suffix.lower() == ".svg":
                status = "category_fallback"
                fallback_count += 1
            else:
                status = "loaded_ok"

        reuse_count = path_counts[img_path]
        if status in {"missing_file", "invalid_path"}:
            match_status = "broken"
        elif status == "category_fallback":
            match_status = "fallback_svg"
        elif reuse_count > 1:
            match_status = f"reused_x{reuse_count}"
        else:
            match_status = "unique_match"

        rows.append(
            {
                "food_id": d["id"],
                "food_name": d["name"],
                "restaurant_id": rid,
                "restaurant_name": r.get("name", ""),
                "cuisine": d.get("cuisine", ""),
                "category": d.get("category", ""),
                "image_path": img_path,
                "image_hash": phash or sha,
                "sha256": sha,
                "image_status": status,
                "match_status": match_status,
            }
        )

    exact_duplicate_files = {
        sha: sorted(paths) for sha, paths in sha_to_paths.items() if len(paths) > 1
    }
    unique_raster_files = len(
        {p for p in path_counts if p.startswith("/") and not p.endswith(".svg") and (PUBLIC_DIR / p.lstrip("/")).exists()}
    )

    csv_path = DOCS_DIR / f"{output_prefix}.csv"
    with open(csv_path, "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    summary = {
        "total_active_dishes": len(dishes),
        "unique_dish_names": len({d["name"] for d in dishes}),
        "total_unique_image_paths": len(path_counts),
        "unique_raster_image_files": unique_raster_files,
        "reused_photograph_paths": sum(1 for p, c in path_counts.items() if c > 1 and not p.endswith(".svg")),
        "exact_duplicate_file_groups": len(exact_duplicate_files),
        "exact_duplicate_files": exact_duplicate_files,
        "category_fallback_items": fallback_count,
        "missing_images": missing_count,
        "invalid_image_paths": invalid_count,
        "csv_report": str(csv_path),
    }
    json_path = DOCS_DIR / f"{output_prefix}.json"
    json_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    print(json.dumps(summary, indent=2))
    return summary


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--prefix", default="IMAGE_AUDIT_REPORT")
    args = parser.parse_args()
    run_audit(args.prefix)
