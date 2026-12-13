"""Bronze layer: preserve raw OULAD files, validate, and store as Parquet.

The bronze layer is intentionally close to the source. Values are read as
strings so nothing is silently coerced or lost; type normalization happens in
the silver layer.
"""

from __future__ import annotations

from datetime import datetime, UTC
import hashlib
import json
from pathlib import Path

import pandas as pd

from pipelines.paths import BRONZE_DIR, OULAD_TABLES
from pipelines.validation import QualityReport, check_required_columns, write_report
from scripts.download_oulad import download_oulad, oulad_csv_dir, sha256

EXPECTED_COLUMNS: dict[str, list[str]] = {
    "courses": ["code_module", "code_presentation", "module_presentation_length"],
    "studentInfo": [
        "code_module",
        "code_presentation",
        "id_student",
        "gender",
        "region",
        "highest_education",
        "imd_band",
        "age_band",
        "num_of_prev_attempts",
        "studied_credits",
        "disability",
        "final_result",
    ],
    "studentRegistration": [
        "code_module",
        "code_presentation",
        "id_student",
        "date_registration",
        "date_unregistration",
    ],
    "assessments": [
        "code_module",
        "code_presentation",
        "id_assessment",
        "assessment_type",
        "date",
        "weight",
    ],
    "studentAssessment": [
        "id_assessment",
        "id_student",
        "date_submitted",
        "is_banked",
        "score",
    ],
    "studentVle": [
        "code_module",
        "code_presentation",
        "id_student",
        "id_site",
        "date",
        "sum_click",
    ],
    "vle": [
        "id_site",
        "code_module",
        "code_presentation",
        "activity_type",
        "week_from",
        "week_to",
    ],
}


def build_bronze(force_download: bool = False) -> dict[str, object]:
    download_oulad(force=force_download) if force_download else download_oulad()
    source_dir = oulad_csv_dir()
    BRONZE_DIR.mkdir(parents=True, exist_ok=True)

    reports: list[QualityReport] = []
    manifest: dict[str, object] = {
        "source": "Open University Learning Analytics Dataset (OULAD), CC BY 4.0",
        "source_page": "https://analyse.kmi.open.ac.uk/open_dataset",
        "ingested_at": datetime.now(UTC).isoformat(),
        "tables": {},
    }

    for table in OULAD_TABLES:
        csv_path = source_dir / f"{table}.csv"
        df = pd.read_csv(csv_path, dtype=str, keep_default_na=False, na_values=[""])
        report = QualityReport(table=table, row_count=len(df), column_count=df.shape[1])
        check_required_columns(df, EXPECTED_COLUMNS[table], report)
        reports.append(report)

        out_path = BRONZE_DIR / f"{table}.parquet"
        df.to_parquet(out_path, index=False)
        manifest["tables"][table] = {  # type: ignore[index]
            "rows": len(df),
            "columns": list(df.columns),
            "source_sha256": sha256(csv_path),
            "parquet_sha256": sha256(out_path),
            "source_file": csv_path.name,
        }
        print(f"[bronze] {table:<20} rows={len(df):>9,} cols={df.shape[1]}")

    write_report(reports, BRONZE_DIR / "quality_report.json")
    (BRONZE_DIR / "manifest.json").write_text(
        json.dumps(manifest, indent=2), encoding="utf-8"
    )
    if not all(r.passed for r in reports):
        raise RuntimeError("Bronze validation failed; see data/bronze/quality_report.json")
    return manifest


if __name__ == "__main__":
    build_bronze()
