"""Shared paths and constants for the data pipeline."""

from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = REPO_ROOT / "data"
RAW_DIR = DATA_DIR / "raw"
BRONZE_DIR = DATA_DIR / "bronze"
SILVER_DIR = DATA_DIR / "silver"
GOLD_DIR = DATA_DIR / "gold"

OULAD_TABLES = [
    "courses",
    "studentInfo",
    "studentRegistration",
    "assessments",
    "studentAssessment",
    "studentVle",
    "vle",
]

OULAD_SOURCE_URL = (
    "https://archive.ics.uci.edu/static/public/349/"
    "open+university+learning+analytics+dataset.zip"
)
OULAD_OFFICIAL_PAGE = "https://analyse.kmi.open.ac.uk/open_dataset"

EXAM_CUTOFF_DAY = 60  # early-warning cutoff, documented in docs/ml/methodology.md


def ensure_data_dirs() -> None:
    for path in (RAW_DIR, BRONZE_DIR, SILVER_DIR, GOLD_DIR):
        path.mkdir(parents=True, exist_ok=True)
