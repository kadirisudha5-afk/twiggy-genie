"""Download and safely extract the Twiggy Genie dataset into dataset/original/."""

from __future__ import annotations

import argparse
import hashlib
import logging
import sys
import urllib.request
import zipfile
from pathlib import Path

DATASET_URL = "https://d2ufls9ug2ki79.cloudfront.net/uploaded/1797832421911-twiggy_genie_v1.zip"
DEFAULT_OUTPUT_DIR = Path(__file__).resolve().parent.parent / "dataset" / "original"
ZIP_FILENAME = "twiggy_genie_v1.zip"

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(message)s",
)
logger = logging.getLogger(__name__)


def safe_extract_zip(zip_path: Path, target_dir: Path) -> list[Path]:
    """Extract a zip archive while guarding against path-traversal attacks."""
    extracted_files: list[Path] = []
    target_root = target_dir.resolve()

    with zipfile.ZipFile(zip_path, "r") as zf:
        for member in zf.infolist():
            member_path = (target_root / member.filename).resolve()
            if not str(member_path).startswith(str(target_root)):
                raise ValueError(f"Unsafe zip entry detected: {member.filename}")

            if member.is_dir():
                member_path.mkdir(parents=True, exist_ok=True)
                continue

            member_path.parent.mkdir(parents=True, exist_ok=True)
            with zf.open(member, "r") as src, open(member_path, "wb") as dst:
                dst.write(src.read())
            extracted_files.append(member_path)

    return extracted_files


def sha256_file(path: Path) -> str:
    """Compute SHA-256 hex digest of a file."""
    digest = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def download_dataset(url: str, output_dir: Path, force: bool = False) -> Path:
    """Download the dataset zip to output_dir and extract it safely."""
    output_dir.mkdir(parents=True, exist_ok=True)
    zip_path = output_dir / ZIP_FILENAME

    if zip_path.exists() and not force:
        logger.info("Archive already exists at %s; skipping download.", zip_path)
    else:
        logger.info("Downloading dataset from %s ...", url)
        req = urllib.request.Request(
            url,
            headers={"User-Agent": "TwiggyGenieDatasetDownloader/1.0"},
        )
        with urllib.request.urlopen(req, timeout=60) as resp:
            if resp.status != 200:
                raise RuntimeError(f"Unexpected HTTP status {resp.status} for {url}")
            data = resp.read()
        zip_path.write_bytes(data)
        logger.info("Saved %d bytes to %s (sha256=%s)", len(data), zip_path, sha256_file(zip_path))

    extracted = safe_extract_zip(zip_path, output_dir)
    logger.info("Safely extracted %d files into %s", len(extracted), output_dir)
    for path in sorted(extracted):
        logger.info("  - %s (%d bytes)", path.relative_to(output_dir), path.stat().st_size)

    return zip_path


def main() -> int:
    parser = argparse.ArgumentParser(description="Download Twiggy Genie dataset.")
    parser.add_argument("--url", default=DATASET_URL, help="Dataset archive URL.")
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=DEFAULT_OUTPUT_DIR,
        help="Destination directory for dataset/original.",
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Re-download even if the archive already exists.",
    )
    args = parser.parse_args()

    try:
        download_dataset(args.url, args.output_dir, force=args.force)
        return 0
    except Exception as exc:
        logger.error("Dataset download failed: %s", exc)
        return 1


if __name__ == "__main__":
    sys.exit(main())
