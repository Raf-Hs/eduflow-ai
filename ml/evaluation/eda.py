"""Exploratory data analysis for the early-warning feature table.

Produces machine-readable summaries and distribution plots under
ml/evaluation/. Run after the data pipeline:

    python -m ml.evaluation.eda
"""

from __future__ import annotations

import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402
from pipelines.paths import GOLD_DIR, REPO_ROOT  # noqa: E402

from ml.features.build_features import feature_columns_from  # noqa: E402

OUTPUT = REPO_ROOT / "ml" / "evaluation"


def run_eda() -> dict[str, object]:
    frame = pd.read_parquet(GOLD_DIR / "student_early_features.parquet")
    features = feature_columns_from(frame)
    OUTPUT.mkdir(parents=True, exist_ok=True)

    missing = (
        frame[features].isna().mean().sort_values(ascending=False).head(15)
    )
    summary: dict[str, object] = {
        "rows": int(len(frame)),
        "unique_students": int(frame["id_student"].nunique()),
        "withdrawn": int(frame["withdrawn"].sum()),
        "withdrawn_rate": round(float(frame["withdrawn"].mean()), 4),
        "cutoff_day": int(frame["cutoff_day"].iloc[0]),
        "feature_count": len(features),
        "presentations": sorted(frame["code_presentation"].unique().tolist()),
        "train_rows": int((frame["split"] == "train").sum()),
        "test_rows": int((frame["split"] == "test").sum()),
        "top_missing_features": {
            key: round(float(value), 4) for key, value in missing.items()
        },
        "feature_ranges": {
            column: {
                "min": None if pd.isna(frame[column].min()) else round(float(frame[column].min()), 4),
                "max": None if pd.isna(frame[column].max()) else round(float(frame[column].max()), 4),
                "mean": None if pd.isna(frame[column].mean()) else round(float(frame[column].mean()), 4),
            }
            for column in features
        },
    }
    (OUTPUT / "eda_summary.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

    figure, axes = plt.subplots(1, 3, figsize=(15, 4))
    for label, group in frame.groupby("withdrawn"):
        name = "Withdrawn" if label == 1 else "Not withdrawn"
        axes[0].hist(
            group["early_clicks_total"].clip(upper=group["early_clicks_total"].quantile(0.99)),
            bins=40,
            alpha=0.6,
            label=name,
        )
        axes[1].hist(
            group["early_mean_score"].dropna(), bins=30, alpha=0.6, label=name
        )
    axes[0].set_title("Early VLE clicks (day 0-60)")
    axes[0].set_xlabel("clicks")
    axes[0].legend()
    axes[1].set_title("Mean early assessment score")
    axes[1].set_xlabel("score")
    axes[1].legend()
    by_presentation = frame.groupby("code_presentation")["withdrawn"].mean()
    axes[2].bar(by_presentation.index.astype(str), by_presentation.values, color="#1e3a8a")
    axes[2].set_title("Withdrawal rate by presentation")
    axes[2].set_ylim(0, 0.5)
    figure.tight_layout()
    figure.savefig(OUTPUT / "eda_distributions.png", dpi=140)
    plt.close(figure)
    print(f"EDA summary: {OUTPUT / 'eda_summary.json'}")
    print(f"EDA plot:    {OUTPUT / 'eda_distributions.png'}")
    return summary


if __name__ == "__main__":
    run_eda()
