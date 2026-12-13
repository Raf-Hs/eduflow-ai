"""Generate docs/knowledge/data_dictionary.md from the Gold layer metadata."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from pipelines.paths import GOLD_DIR, REPO_ROOT  # noqa: E402


def main() -> None:
    gold_path = GOLD_DIR / "data_dictionary.json"
    if not gold_path.exists():
        raise SystemExit("Gold data dictionary missing. Run: python -m pipelines.run_pipeline")
    gold = json.loads(gold_path.read_text(encoding="utf-8"))
    features_path = GOLD_DIR / "feature_dictionary.json"
    features = json.loads(features_path.read_text(encoding="utf-8")) if features_path.exists() else None

    lines = [
        "# EduFlow Data Dictionary",
        "",
        "Generated from the Gold layer and the early-warning feature contract.",
        "All tables are derived from OULAD (CC BY 4.0).",
        "",
    ]
    for table, info in gold.items():
        lines.append(f"## {table}")
        lines.append("")
        lines.append(f"Rows: {info['rows']:,}")
        lines.append("")
        lines.append("| Column | Type |")
        lines.append("|---|---|")
        for column, dtype in info["columns"].items():
            lines.append(f"| `{column}` | {dtype} |")
        lines.append("")

    if features:
        lines.append("## Early-warning feature contract")
        lines.append("")
        lines.append(f"Prediction cutoff: day {features['cutoff_day']}")
        lines.append("")
        lines.append(f"Target: {features['target']}")
        lines.append("")
        lines.append("| Feature |")
        lines.append("|---|")
        for feature in features["features"]:
            lines.append(f"| `{feature}` |")
        lines.append("")
        lines.append("Excluded protected attributes (fairness evaluation only): "
                     + ", ".join(features["excluded_protected_attributes"]))
        lines.append("")

    target = REPO_ROOT / "docs" / "knowledge" / "data_dictionary.md"
    target.write_text("\n".join(lines), encoding="utf-8")
    print(f"Wrote {target}")


if __name__ == "__main__":
    main()
