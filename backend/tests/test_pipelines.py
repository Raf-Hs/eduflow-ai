"""Unit tests for pipeline validation helpers."""

from __future__ import annotations

import pandas as pd
from pipelines.validation import (
    QualityReport,
    check_foreign_key,
    check_primary_key,
    check_required_columns,
    missing_value_summary,
)


def test_primary_key_detects_duplicates():
    frame = pd.DataFrame({"id": [1, 1, 2]})
    report = QualityReport("t")
    check_primary_key(frame, ["id"], report)
    assert not report.passed
    assert report.checks[0]["detail"] == "duplicate_keys=1"


def test_foreign_key_detects_orphans():
    child = pd.DataFrame({"key": [1, 3]})
    parent = pd.DataFrame({"key": [1, 2]})
    report = QualityReport("t")
    check_foreign_key(child, ["key"], parent, ["key"], report)
    assert not report.passed
    assert "orphan_keys=1" in report.checks[0]["detail"]


def test_foreign_key_accepts_valid_relation():
    child = pd.DataFrame({"key": [1, 2]})
    parent = pd.DataFrame({"key": [1, 2, 3]})
    report = QualityReport("t")
    check_foreign_key(child, ["key"], parent, ["key"], report)
    assert report.passed


def test_required_columns_and_missing_summary():
    frame = pd.DataFrame({"a": [1, None], "b": ["x", "y"]})
    report = QualityReport("t")
    check_required_columns(frame, ["a", "b", "c"], report)
    assert not report.passed
    assert "c" in report.checks[0]["detail"]
    assert missing_value_summary(frame) == {"a": 1}
