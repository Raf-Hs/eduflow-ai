"""Reusable data-quality checks shared by pipeline stages and tests."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from typing import Any

import pandas as pd


@dataclass
class QualityReport:
    table: str
    row_count: int = 0
    column_count: int = 0
    checks: list[dict[str, Any]] = field(default_factory=list)

    def add(self, name: str, passed: bool, detail: str = "") -> None:
        self.checks.append({"check": name, "passed": bool(passed), "detail": detail})

    @property
    def passed(self) -> bool:
        return all(check["passed"] for check in self.checks)

    def to_dict(self) -> dict[str, Any]:
        return {
            "table": self.table,
            "row_count": self.row_count,
            "column_count": self.column_count,
            "passed": self.passed,
            "checks": self.checks,
        }


def check_required_columns(
    df: pd.DataFrame, required: list[str], report: QualityReport
) -> None:
    missing = sorted(set(required) - set(df.columns))
    report.add(
        "required_columns", not missing, f"missing={missing}" if missing else "all present"
    )


def check_primary_key(df: pd.DataFrame, columns: list[str], report: QualityReport) -> None:
    duplicates = int(df.duplicated(subset=columns).sum())
    report.add("primary_key_unique", duplicates == 0, f"duplicate_keys={duplicates}")


def check_foreign_key(
    child: pd.DataFrame,
    child_columns: list[str],
    parent: pd.DataFrame,
    parent_columns: list[str],
    report: QualityReport,
    name: str | None = None,
) -> None:
    child_keys = child[child_columns].dropna().drop_duplicates()
    parent_keys = parent[parent_columns].dropna().drop_duplicates()
    merged = child_keys.merge(parent_keys, on=child_columns, how="left", indicator=True)
    orphans = int((merged["_merge"] == "left_only").sum())
    report.add(
        name or f"fk_{'_'.join(child_columns)}",
        orphans == 0,
        f"orphan_keys={orphans}",
    )


def missing_value_summary(df: pd.DataFrame) -> dict[str, int]:
    return {col: int(count) for col, count in df.isna().sum().items() if count > 0}


def write_report(reports: list[QualityReport], path) -> None:
    payload = {
        "passed": all(r.passed for r in reports),
        "tables": [r.to_dict() for r in reports],
    }
    path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
