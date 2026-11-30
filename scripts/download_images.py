#!/usr/bin/env python3
"""Download the 800 COCO 2017 images listed in data_manifest.csv locally.
Images are saved under data_images/ (gitignored via *.jpg) and verified by SHA-256 if present.
"""
import csv
import hashlib
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
import requests

ROOT = Path(__file__).resolve().parent.parent
MANIFEST_PATH = ROOT / "data_manifest.csv"
IMG_DIR = ROOT / "data_images"
IMG_DIR.mkdir(parents=True, exist_ok=True)


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def download_one(row: dict) -> tuple[str, str]:
    sample_id = row["sample_id"]
    url = row["source_url"]
    expected = row.get("checksum", "").strip().lower()
    dest = IMG_DIR / f"{sample_id}.jpg"

    if dest.exists() and dest.stat().st_size > 0:
        if not expected or sha256_file(dest) == expected:
            return sample_id, "cached"

    for attempt in range(3):
        try:
            r = requests.get(url, timeout=20)
            r.raise_for_status()
            dest.write_bytes(r.content)
            if expected and sha256_file(dest) != expected:
                return sample_id, "checksum_mismatch"
            return sample_id, "downloaded"
        except Exception as e:
            if attempt == 2:
                return sample_id, f"error: {e}"
    return sample_id, "error"


def main():
    with MANIFEST_PATH.open(encoding="utf-8") as f:
        rows = [r for r in csv.DictReader(f) if r.get("role") == "pool"]

    print(f"Downloading {len(rows)} images to {IMG_DIR} ...", flush=True)
    stats = {"cached": 0, "downloaded": 0, "checksum_mismatch": 0, "error": 0}
    errors = []

    with ThreadPoolExecutor(max_workers=20) as ex:
        futures = [ex.submit(download_one, row) for row in rows]
        for i, fut in enumerate(as_completed(futures), 1):
            sid, status = fut.result()
            if status in stats:
                stats[status] += 1
            else:
                stats["error"] += 1
                errors.append((sid, status))
            if i % 100 == 0 or i == len(rows):
                print(f"Progress: {i}/{len(rows)} | {stats}", flush=True)

    if errors:
        print("Errors:", errors[:10], flush=True)
    print("Done:", stats, flush=True)


if __name__ == "__main__":
    main()
