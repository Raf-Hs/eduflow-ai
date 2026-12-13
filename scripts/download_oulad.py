"""Dataset download utility.

Downloads OULAD from the UCI ML repository (CC BY 4.0) if the raw CSV files
are not already present. Raw data is never committed to the repository.
"""

from __future__ import annotations

import argparse
import hashlib
import shutil
import tempfile
import urllib.request
import zipfile
from pathlib import Path

from pipelines.paths import OULAD_SOURCE_URL, OULAD_TABLES, RAW_DIR


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def oulad_csv_dir(raw_dir: Path = RAW_DIR) -> Path:
    """Return the directory holding the seven OULAD CSV files."""
    direct = raw_dir / "oulad_extract"
    if all((direct / f"{name}.csv").exists() for name in OULAD_TABLES):
        return direct
    if all((raw_dir / f"{name}.csv").exists() for name in OULAD_TABLES):
        return raw_dir
    return direct


def download_oulad(force: bool = False, raw_dir: Path = RAW_DIR) -> Path:
    raw_dir.mkdir(parents=True, exist_ok=True)
    target = raw_dir / "oulad_extract"
    if not force and all((target / f"{name}.csv").exists() for name in OULAD_TABLES):
        return target

    archive = raw_dir / "oulad.zip"
    if force or not archive.exists():
        print(f"Downloading OULAD from {OULAD_SOURCE_URL} ...")
        with urllib.request.urlopen(OULAD_SOURCE_URL, timeout=120) as response, archive.open(
            "wb"
        ) as out:
            shutil.copyfileobj(response, out)

    print(f"Extracting {archive} ({archive.stat().st_size / 1e6:.1f} MB) ...")
    with tempfile.TemporaryDirectory() as tmp:
        with zipfile.ZipFile(archive) as zf:
            zf.extractall(tmp)
        target.mkdir(parents=True, exist_ok=True)
        for csv in Path(tmp).rglob("*.csv"):
            shutil.copy2(csv, target / csv.name)
        names = Path(tmp) / "OULAD.names"
        if names.exists():
            shutil.copy2(names, target / "OULAD.names")

    missing = [name for name in OULAD_TABLES if not (target / f"{name}.csv").exists()]
    if missing:
        raise RuntimeError(f"OULAD archive missing tables: {missing}")
    print(f"OULAD ready in {target} (sha256={sha256(archive)[:16]}...)")
    return target


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Download the OULAD dataset")
    parser.add_argument("--force", action="store_true", help="re-download even if present")
    args = parser.parse_args()
    download_oulad(force=args.force)
