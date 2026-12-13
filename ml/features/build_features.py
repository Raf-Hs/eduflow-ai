"""Feature engineering for the early-warning dropout model.

Prediction cutoff: day 60 of the module presentation (see
docs/ml/methodology.md). Only information observable on or before day 60 is
used. Protected demographic attributes are deliberately excluded from model
features; they are retained as metadata for subgroup fairness evaluation.

Output: data/gold/student_early_features.parquet
"""

from __future__ import annotations

import json

import numpy as np
import pandas as pd

from pipelines.paths import GOLD_DIR, SILVER_DIR

KEY = ["code_module", "code_presentation", "id_student"]
CUTOFF_DAY = 60
TARGET_COLUMN = "withdrawn"
TOP_ACTIVITY_TYPES = 8


def _load(name: str) -> pd.DataFrame:
    return pd.read_parquet(SILVER_DIR / f"{name}.parquet")


def _engagement_features(vle: pd.DataFrame, base: pd.DataFrame) -> pd.DataFrame:
    window = vle[vle["date"] <= CUTOFF_DAY].copy()
    window["week"] = (window["date"] // 7).clip(lower=0)
    grouped = window.groupby(KEY, observed=True)

    features = grouped.agg(
        early_clicks_total=("sum_click", "sum"),
        early_active_days=("date", "nunique"),
        early_distinct_sites=("id_site", "nunique"),
        early_distinct_activity_types=("activity_type", "nunique"),
        early_weeks_active=("week", "nunique"),
        first_activity_day=("date", "min"),
        last_activity_day=("date", "max"),
    )
    features["early_clicks_per_active_day"] = (
        features["early_clicks_total"] / features["early_active_days"].replace(0, np.nan)
    )
    features["days_since_last_activity"] = (
        CUTOFF_DAY - features["last_activity_day"]
    ).clip(lower=0)
    features["inactivity_flag"] = (
        features["days_since_last_activity"] >= 14
    ).astype(int)

    first14 = (
        window[window["date"] <= 14]
        .groupby(KEY, observed=True)["sum_click"]
        .sum()
        .rename("early_clicks_first_14")
    )
    first30 = (
        window[window["date"] <= 30]
        .groupby(KEY, observed=True)["sum_click"]
        .sum()
        .rename("early_clicks_first_30")
    )
    last30 = (
        window[(window["date"] > 30) & (window["date"] <= 60)]
        .groupby(KEY, observed=True)["sum_click"]
        .sum()
        .rename("early_clicks_last_30")
    )

    weekly = window.groupby(KEY + ["week"], observed=True)["sum_click"].sum().reset_index()
    wk = weekly.groupby(KEY, observed=True)
    weekly["dx"] = weekly["week"] - wk["week"].transform("mean")
    weekly["dy"] = weekly["sum_click"] - wk["sum_click"].transform("mean")
    weekly["dxdy"] = weekly["dx"] * weekly["dy"]
    weekly["dx2"] = weekly["dx"] ** 2
    slope = weekly.groupby(KEY, observed=True)[["dxdy", "dx2"]].sum()
    slope["early_weekly_click_slope"] = np.where(
        slope["dx2"] > 0, slope["dxdy"] / slope["dx2"], 0.0
    )

    activity = (
        window.groupby(KEY + ["activity_type"], observed=True)["sum_click"]
        .sum()
        .reset_index()
    )
    totals = activity.groupby(KEY, observed=True)["sum_click"].transform("sum")
    activity["share"] = activity["sum_click"] / totals.replace(0, np.nan)
    top_types = (
        activity.groupby("activity_type", observed=True)["sum_click"]
        .sum()
        .sort_values(ascending=False)
        .head(TOP_ACTIVITY_TYPES)
        .index.tolist()
    )
    shares = (
        activity[activity["activity_type"].isin(top_types)]
        .pivot_table(index=KEY, columns="activity_type", values="share", aggfunc="sum")
        .add_prefix("share_")
        .reset_index()
    )
    entropy = (
        activity.groupby(KEY, observed=True)["share"]
        .apply(lambda s: float(-(s * np.log(s)).sum()))
        .rename("activity_type_entropy")
        .reset_index()
    )

    result = (
        base[KEY].merge(features.reset_index(), on=KEY, how="left")
        .merge(first14, on=KEY, how="left")
        .merge(first30, on=KEY, how="left")
        .merge(last30, on=KEY, how="left")
        .merge(slope[["early_weekly_click_slope"]], on=KEY, how="left")
        .merge(shares, on=KEY, how="left")
        .merge(entropy, on=KEY, how="left")
    )
    share_cols = [c for c in result.columns if c.startswith("share_")]
    count_cols = [
        "early_clicks_total", "early_active_days", "early_distinct_sites",
        "early_distinct_activity_types", "early_weeks_active", "early_clicks_first_14",
        "early_clicks_first_30", "early_clicks_last_30",
    ]
    result[count_cols] = result[count_cols].fillna(0)
    result[share_cols] = result[share_cols].fillna(0.0)
    result["early_weekly_click_slope"] = result["early_weekly_click_slope"].fillna(0.0)
    result["activity_type_entropy"] = result["activity_type_entropy"].fillna(0.0)
    result["early_clicks_per_active_day"] = result[
        "early_clicks_per_active_day"
    ].fillna(0.0)
    result["days_since_last_activity"] = result["days_since_last_activity"].fillna(
        CUTOFF_DAY
    )
    result["inactivity_flag"] = result["inactivity_flag"].fillna(1).astype(int)
    result["clicks_trend_ratio"] = result["early_clicks_last_30"] / (
        result["early_clicks_first_30"] + 1.0
    )
    return result


def _assessment_features(
    student_assessments: pd.DataFrame, assessments: pd.DataFrame, base: pd.DataFrame
) -> pd.DataFrame:
    merged = student_assessments.merge(
        assessments[
            ["id_assessment", "code_module", "code_presentation", "assessment_type",
             "date", "weight"]
        ],
        on="id_assessment",
        how="left",
    )
    merged = merged[(merged["is_banked"] == 0) & (merged["date_submitted"] <= CUTOFF_DAY)]
    merged["days_before_due"] = merged["date"] - merged["date_submitted"]
    merged["late"] = (merged["days_before_due"] < 0).astype(int)
    merged["failed"] = (merged["score"] < 40).astype(int)

    def weighted(group: pd.DataFrame) -> float:
        valid = group.dropna(subset=["score", "weight"])
        if valid.empty or valid["weight"].sum() == 0:
            return float("nan")
        return float((valid["score"] * valid["weight"]).sum() / valid["weight"].sum())

    grouped = merged.groupby(KEY, observed=True)
    features = grouped.agg(
        early_assessments_submitted=("score", "size"),
        early_mean_score=("score", "mean"),
        early_min_score=("score", "min"),
        early_std_score=("score", "std"),
        early_failed_assessments=("failed", "sum"),
        early_late_submissions=("late", "sum"),
        early_mean_days_before_due=("days_before_due", "mean"),
    )
    features["early_weighted_score"] = grouped.apply(weighted, include_groups=False)
    ordered = merged.sort_values("date_submitted")
    first_score = ordered.groupby(KEY, observed=True)["score"].first().rename("first_score")
    last_score = ordered.groupby(KEY, observed=True)["score"].last().rename("last_score")

    due = assessments[
        assessments["date"].notna() & (assessments["date"] <= CUTOFF_DAY)
    ].groupby(["code_module", "code_presentation"], observed=True).size()
    due = due.rename("assessments_due_by_cutoff").reset_index()

    result = (
        base[KEY].merge(features.reset_index(), on=KEY, how="left")
        .merge(first_score, on=KEY, how="left")
        .merge(last_score, on=KEY, how="left")
        .merge(due, on=["code_module", "code_presentation"], how="left")
    )
    result["assessments_due_by_cutoff"] = (
        result["assessments_due_by_cutoff"].fillna(0).astype(int)
    )
    result["early_assessments_submitted"] = (
        result["early_assessments_submitted"].fillna(0).astype(int)
    )
    for col in [
        "early_failed_assessments", "early_late_submissions",
    ]:
        result[col] = result[col].fillna(0).astype(int)
    result["submission_ratio"] = np.where(
        result["assessments_due_by_cutoff"] > 0,
        result["early_assessments_submitted"] / result["assessments_due_by_cutoff"],
        0.0,
    )
    result["score_trend"] = result["last_score"] - result["first_score"]
    return result


def build_feature_table() -> pd.DataFrame:
    students = _load("students")
    courses = _load("courses")
    vle = _load("vle_daily")
    assessments = _load("assessments")
    student_assessments = _load("student_assessments")

    base = students[KEY + ["final_result", "gender", "disability", "imd_band",
                          "age_band", "highest_education"]].merge(
        courses, on=["code_module", "code_presentation"], how="left"
    )
    base["enrollment_id"] = (
        base["code_module"].astype(str) + "-" + base["code_presentation"].astype(str)
        + "-" + base["id_student"].astype(str)
    )

    static = students[KEY + ["studied_credits", "num_of_prev_attempts",
                             "date_registration"]].copy()
    static["registration_lead_days"] = -static["date_registration"]
    static = static.drop(columns=["date_registration"])
    static = static.merge(courses, on=["code_module", "code_presentation"], how="left")

    engagement = _engagement_features(vle, base)
    assessment = _assessment_features(student_assessments, assessments, base)

    features = (
        base.merge(static, on=KEY, how="left")
        .merge(engagement, on=KEY, how="left")
        .merge(assessment, on=KEY, how="left")
    )
    features[TARGET_COLUMN] = (features["final_result"] == "Withdrawn").astype(int)
    features["split"] = np.where(
        features["code_presentation"] == "2014J", "test", "train"
    )
    features["cutoff_day"] = CUTOFF_DAY
    features["enrollment_id"] = (
        features["code_module"].astype(str) + "-" + features["code_presentation"].astype(str)
        + "-" + features["id_student"].astype(str)
    )
    features["registration_lead_days"] = features["registration_lead_days"].fillna(0)

    # Explicit leakage guard: outcomes and post-cutoff fields must not be features.
    forbidden = {"final_result", "date_unregistration", "score", "withdrawn"}
    feature_columns = feature_columns_from(features)
    leaked = forbidden.intersection(feature_columns)
    if leaked:
        raise RuntimeError(f"Leakage guard tripped: {sorted(leaked)}")

    GOLD_DIR.mkdir(parents=True, exist_ok=True)
    features.to_parquet(GOLD_DIR / "student_early_features.parquet", index=False)
    (GOLD_DIR / "feature_dictionary.json").write_text(
        json.dumps(
            {
                "cutoff_day": CUTOFF_DAY,
                "target": "withdrawn (1 = OULAD final_result Withdrawn)",
                "features": feature_columns,
                "excluded_protected_attributes": [
                    "gender", "disability", "imd_band", "age_band", "region"
                ],
                "note": (
                    "Protected attributes are retained as metadata for subgroup "
                    "fairness evaluation only; they are not model inputs."
                ),
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    print(
        f"[features] rows={len(features):,} features={len(feature_columns)} "
        f"withdrawn_rate={features[TARGET_COLUMN].mean():.3f}"
    )
    return features


META_COLUMNS = {
    "enrollment_id", "code_module", "code_presentation", "id_student",
    "final_result", "withdrawn", "split", "cutoff_day", "gender", "disability",
    "imd_band", "age_band", "highest_education",
}


def feature_columns_from(df: pd.DataFrame) -> list[str]:
    return [c for c in df.columns if c not in META_COLUMNS]


if __name__ == "__main__":
    build_feature_table()
