"""Data-quality assertions over Bronze/Silver/Gold artifacts."""

from __future__ import annotations

import json

import pandas as pd

from app.core.config import settings
from app.services.data_catalog import GOLD_TABLES
from tests.conftest import requires_data

pytestmark = requires_data


def test_all_gold_tables_exist():
    for name in GOLD_TABLES:
        assert (settings.gold_dir / f"{name}.parquet").exists(), name


def test_student_profile_invariants():
    profile = pd.read_parquet(settings.gold_dir / "student_academic_profile.parquet")
    assert len(profile) == 32593
    assert profile["enrollment_id"].is_unique
    assert profile["id_student"].nunique() == 28785
    assert profile["weighted_score"].dropna().between(0, 100).all()
    assert profile["clicks_first_60"].ge(0).all()
    assert profile["active_days_first_60"].ge(0).all()
    assert set(profile["rule_risk_band"].unique()) <= {"low", "medium", "high"}


def test_historical_withdrawal_matches_oulad():
    dropout = pd.read_parquet(settings.gold_dir / "dropout_indicators.parquet")
    assert abs(dropout["historical_withdrawn"].mean() - 0.3116) < 0.005


def test_course_performance_counts_every_enrollment_once():
    courses = pd.read_parquet(settings.gold_dir / "course_performance.parquet")
    assert int(courses["enrollments"].sum()) == 32593
    assert courses["withdrawal_rate"].between(0, 1).all()
    assert courses["pass_rate"].between(0, 1).all()


def test_silver_quality_report_passed():
    report = json.loads((settings.silver_dir / "quality_report.json").read_text(encoding="utf-8"))
    assert report["passed"] is True
    by_table = {entry["table"]: entry for entry in report["tables"]}
    for table in ("courses", "students", "assessments", "studentAssessment", "studentVle", "vle"):
        assert by_table[table]["passed"], table


def test_bronze_manifest_tracks_checksums():
    manifest = json.loads((settings.bronze_dir / "manifest.json").read_text(encoding="utf-8"))
    assert len(manifest["tables"]) == 7
    assert manifest["tables"]["studentVle"]["rows"] == 10655280
    assert all(len(entry["source_sha256"]) == 64 for entry in manifest["tables"].values())


def test_vle_rollup_is_lossless():
    report = json.loads((settings.silver_dir / "quality_report.json").read_text(encoding="utf-8"))
    vle = next(entry for entry in report["tables"] if entry["table"] == "studentVle")
    check = next(c for c in vle["checks"] if c["check"] == "click_rollup_lossless")
    assert check["passed"] is True
