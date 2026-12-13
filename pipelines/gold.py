"""Gold layer: analytical models over Silver.

Every table is derived from OULAD. Historical outcomes (``final_result``) are
kept only for retrospective analytics and are explicitly labelled
``historical_*``. They are never used by the early-warning feature set.
"""

from __future__ import annotations

from datetime import UTC, datetime
import json

import numpy as np
import pandas as pd

from pipelines.paths import GOLD_DIR, SILVER_DIR

KEY = ["code_module", "code_presentation", "id_student"]


def _load(name: str) -> pd.DataFrame:
    return pd.read_parquet(SILVER_DIR / f"{name}.parquet")


def _entropy_from_counts(counts: pd.Series) -> float:
    total = counts.sum()
    if total <= 0:
        return 0.0
    p = counts / total
    return float(-(p * np.log(p)).sum())


def _engagement(vle_daily: pd.DataFrame, students: pd.DataFrame) -> pd.DataFrame:
    vle = vle_daily.copy()
    vle["week"] = (vle["date"] // 7).clip(lower=0)
    grouped = vle.groupby(KEY, observed=True)

    base = grouped.agg(
        total_clicks=("sum_click", "sum"),
        active_days=("date", "nunique"),
        distinct_sites=("id_site", "nunique"),
        first_activity_day=("date", "min"),
        last_activity_day=("date", "max"),
        weeks_active=("week", "nunique"),
    )
    base["clicks_per_active_day"] = (
        base["total_clicks"] / base["active_days"].replace(0, np.nan)
    )

    early30 = vle[vle["date"] <= 30].groupby(KEY, observed=True).agg(
        clicks_first_30=("sum_click", "sum"), active_days_first_30=("date", "nunique")
    )
    early60 = vle[vle["date"] <= 60].groupby(KEY, observed=True).agg(
        clicks_first_60=("sum_click", "sum"), active_days_first_60=("date", "nunique")
    )
    late14 = (
        vle[(vle["date"] > 46) & (vle["date"] <= 60)]
        .groupby(KEY, observed=True)["sum_click"]
        .sum()
        .rename("clicks_last_14_in_window")
    )

    activity = (
        vle.groupby(KEY + ["activity_type"], observed=True)["sum_click"]
        .sum()
        .reset_index()
    )
    activity_diversity = (
        activity.groupby(KEY, observed=True)
        .agg(
            distinct_activity_types=("activity_type", "nunique"),
            _entropy_counts=("sum_click", lambda s: _entropy_from_counts(s)),
        )
    )

    weekly = (
        vle.groupby(KEY + ["week"], observed=True)["sum_click"].sum().reset_index()
    )
    wk_group = weekly.groupby(KEY, observed=True)
    weekly["dx"] = weekly["week"] - wk_group["week"].transform("mean")
    weekly["dy"] = weekly["sum_click"] - wk_group["sum_click"].transform("mean")
    weekly["dxdy"] = weekly["dx"] * weekly["dy"]
    weekly["dx2"] = weekly["dx"] ** 2
    slope = weekly.groupby(KEY, observed=True)[["dxdy", "dx2"]].sum()
    slope["weekly_click_slope"] = np.where(
        slope["dx2"] > 0, slope["dxdy"] / slope["dx2"], 0.0
    )

    features = (
        students[KEY]
        .merge(base, on=KEY, how="left")
        .merge(early30, on=KEY, how="left")
        .merge(early60, on=KEY, how="left")
        .merge(late14, on=KEY, how="left")
        .merge(activity_diversity, on=KEY, how="left")
        .merge(slope[["weekly_click_slope"]], on=KEY, how="left")
    )
    count_cols = [
        "total_clicks",
        "active_days",
        "clicks_first_30",
        "active_days_first_30",
        "clicks_first_60",
        "active_days_first_60",
        "clicks_last_14_in_window",
        "distinct_activity_types",
        "weeks_active",
        "distinct_sites",
    ]
    features[count_cols] = features[count_cols].fillna(0)
    features["has_vle_activity"] = features["total_clicks"] > 0
    features["weekly_click_slope"] = features["weekly_click_slope"].fillna(0.0)
    features["activity_entropy"] = features["_entropy_counts"].fillna(0.0)
    return features.drop(columns=["_entropy_counts"])


def _assessment_work(sa: pd.DataFrame, assessments: pd.DataFrame) -> pd.DataFrame:
    merged = sa.merge(
        assessments[["id_assessment", "code_module", "code_presentation",
                     "assessment_type", "date", "weight"]],
        on="id_assessment",
        how="left",
    )
    merged["late_days"] = merged["date_submitted"] - merged["date"]
    merged["is_late"] = merged["late_days"] > 0
    merged["passed"] = merged["score"] >= 40
    # Banked assessments are prior credit; keep them out of current performance.
    current = merged[merged["is_banked"] == 0]
    return current


def _performance(current: pd.DataFrame, students: pd.DataFrame) -> pd.DataFrame:
    def weighted(group: pd.DataFrame) -> float:
        valid = group.dropna(subset=["score", "weight"])
        if valid.empty or valid["weight"].sum() == 0:
            return float("nan")
        return float((valid["score"] * valid["weight"]).sum() / valid["weight"].sum())

    grouped = current.groupby(KEY, observed=True)
    perf = grouped.agg(
        assessments_submitted=("score", "size"),
        mean_score=("score", "mean"),
        median_score=("score", "median"),
        std_score=("score", "std"),
        min_score=("score", "min"),
        max_score=("score", "max"),
        failed_assessments=("passed", lambda s: int((~s.fillna(False)).sum())),
        late_submissions=("is_late", "sum"),
        mean_late_days=("late_days", "mean"),
    )
    perf["weighted_score"] = grouped.apply(weighted, include_groups=False)
    perf["pass_rate"] = grouped["passed"].mean()

    early = current[current["date_submitted"] <= 60]
    early_grouped = early.groupby(KEY, observed=True)
    early_perf = early_grouped.agg(
        early_assessments_submitted=("score", "size"),
        early_mean_score=("score", "mean"),
        early_failed=("passed", lambda s: int((~s.fillna(False)).sum())),
    )
    early_perf["early_weighted_score"] = early_grouped.apply(weighted, include_groups=False)

    result = students[KEY].merge(perf, on=KEY, how="left")
    result = result.merge(early_perf, on=KEY, how="left")
    for col in ["assessments_submitted", "failed_assessments", "late_submissions",
                "early_assessments_submitted", "early_failed"]:
        result[col] = result[col].fillna(0).astype(int)
    return result


def _assessment_level(current: pd.DataFrame, assessments: pd.DataFrame) -> pd.DataFrame:
    per = current.groupby("id_assessment", observed=True).agg(
        submissions=("score", "size"),
        mean_score=("score", "mean"),
        median_score=("score", "median"),
        pass_rate=("passed", "mean"),
        late_count=("is_late", "sum"),
        missing_scores=("score", lambda s: int(s.isna().sum())),
    ).reset_index()
    return assessments[["id_assessment", "code_module", "code_presentation",
                         "assessment_type", "date", "weight"]].merge(per, on="id_assessment", how="left")


def _risk_and_success(
    students: pd.DataFrame,
    perf: pd.DataFrame,
    engagement: pd.DataFrame,
    courses: pd.DataFrame,
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    df = (
        students.merge(perf, on=KEY, how="left")
        .merge(engagement, on=KEY, how="left")
        .merge(courses, on=["code_module", "code_presentation"], how="left")
    )
    df["historical_final_result"] = df["final_result"]
    df["historical_withdrawn"] = (df["final_result"] == "Withdrawn").astype(int)
    df["historical_outcome_note"] = (
        "final_result is OULAD's recorded outcome and is for retrospective analytics only"
    )

    # Course-relative engagement percentile (early window only).
    df["early_engagement_percentile"] = df.groupby(
        ["code_module", "code_presentation"], observed=True
    )["clicks_first_60"].rank(pct=True)

    reasons: list[list[str]] = []
    risk_scores: list[float] = []
    success_scores: list[float] = []
    for row in df.itertuples(index=False):
        score = 0.0
        why: list[str] = []
        pct = row.early_engagement_percentile
        if pd.notna(pct) and pct < 0.25:
            score += 25
            why.append("early engagement in lowest course quartile")
        if row.early_assessments_submitted == 0:
            score += 20
            why.append("no assessments submitted by day 60")
        if pd.notna(row.early_mean_score) and row.early_mean_score < 50:
            score += 20
            why.append("mean early assessment score below 50")
        if row.early_failed > 0:
            score += 10
            why.append("failed at least one early assessment")
        if row.last_activity_day is not None and pd.notna(row.last_activity_day) and row.last_activity_day < 30:
            score += 15
            why.append("no VLE activity after day 30")
        if not bool(row.has_vle_activity):
            score += 10
            why.append("no VLE activity recorded")
        if row.studied_credits >= 120:
            score += 5
            why.append("high credit load")
        risk_scores.append(min(score, 100.0))
        reasons.append(why)

        performance_component = (
            float(row.weighted_score) if pd.notna(row.weighted_score) else 0.0
        )
        engagement_component = float(pct) * 100 if pd.notna(pct) else 0.0
        if row.assessments_submitted == 0:
            success = round(0.5 * engagement_component, 2)
        else:
            success = round(0.65 * performance_component + 0.35 * engagement_component, 2)
        success_scores.append(success)

    df["rule_risk_score"] = risk_scores
    df["rule_risk_band"] = pd.cut(
        df["rule_risk_score"], bins=[-1, 34.999, 59.999, 100], labels=["low", "medium", "high"]
    ).astype(str)
    df["risk_reasons"] = [json.dumps(r) for r in reasons]
    df["success_score"] = success_scores
    df["success_band"] = pd.cut(
        df["success_score"], bins=[-1, 39.999, 59.999, 74.999, 100],
        labels=["critical", "at_risk", "monitor", "on_track"],
    ).astype(str)

    dropout = df[KEY + [
        "historical_withdrawn", "historical_final_result", "historical_outcome_note",
        "date_unregistration", "early_engagement_percentile", "clicks_first_60",
        "active_days_first_60", "early_assessments_submitted", "early_mean_score",
        "rule_risk_score", "rule_risk_band", "risk_reasons",
    ]].copy()
    dropout["unregistered_historically"] = dropout["date_unregistration"].notna()
    dropout["early_engagement_decile"] = (
        10 - (dropout["early_engagement_percentile"] * 10).fillna(0).astype(int).clip(0, 9)
    )

    profile_cols = [
        "enrollment_id", *KEY, "gender", "region", "highest_education", "imd_band",
        "age_band", "disability", "num_of_prev_attempts", "studied_credits",
        "date_registration", "date_unregistration", "module_presentation_length",
        "historical_final_result", "historical_outcome_note", "assessments_submitted",
        "mean_score", "median_score", "std_score", "weighted_score", "pass_rate",
        "failed_assessments", "late_submissions", "early_assessments_submitted",
        "early_mean_score", "early_weighted_score", "total_clicks", "active_days",
        "clicks_first_30", "clicks_first_60", "active_days_first_60",
        "has_vle_activity", "weeks_active", "distinct_activity_types",
        "weekly_click_slope", "early_engagement_percentile", "rule_risk_score",
        "rule_risk_band", "success_score", "success_band", "risk_reasons",
    ]
    profile = df[profile_cols].copy()
    profile["registration_lead_days"] = -profile["date_registration"]

    engagement_cols = [
        *KEY, "total_clicks", "active_days", "clicks_per_active_day", "distinct_sites",
        "distinct_activity_types", "activity_entropy", "first_activity_day",
        "last_activity_day", "weeks_active", "weekly_click_slope", "clicks_first_30",
        "active_days_first_30", "clicks_first_60", "active_days_first_60",
        "clicks_last_14_in_window", "has_vle_activity",
    ]
    engagement_table = df[engagement_cols].copy()

    success_table = df[KEY + [
        "success_score", "success_band", "rule_risk_score", "rule_risk_band",
        "weighted_score", "early_engagement_percentile", "assessments_submitted",
        "historical_final_result",
    ]].copy()
    return profile, dropout, success_table, engagement_table


def _course_performance(profile: pd.DataFrame) -> pd.DataFrame:
    grouped = profile.groupby(
        ["code_module", "code_presentation"], observed=True
    )
    table = grouped.agg(
        enrolled_students=("id_student", "nunique"),
        enrollments=("enrollment_id", "size"),
        mean_weighted_score=("weighted_score", "mean"),
        mean_early_clicks=("clicks_first_60", "mean"),
        mean_active_days=("active_days", "mean"),
        high_risk_count=("rule_risk_band", lambda s: int((s == "high").sum())),
        avg_success_score=("success_score", "mean"),
    ).reset_index()
    outcomes = (
        profile.assign(
            withdrawn=(profile["historical_final_result"] == "Withdrawn"),
            passed=profile["historical_final_result"].isin(["Pass", "Distinction"]),
            distinction=(profile["historical_final_result"] == "Distinction"),
            failed=(profile["historical_final_result"] == "Fail"),
        )
        .groupby(["code_module", "code_presentation"], observed=True)
        .agg(
            withdrawal_rate=("withdrawn", "mean"),
            pass_rate=("passed", "mean"),
            distinction_rate=("distinction", "mean"),
            fail_rate=("failed", "mean"),
        )
        .reset_index()
    )
    table = table.merge(outcomes, on=["code_module", "code_presentation"], how="left")
    module = (
        table.groupby("code_module", observed=True)
        .agg(
            presentations=("code_presentation", "nunique"),
            enrollments=("enrollments", "sum"),
            module_withdrawal_rate=("withdrawal_rate", "mean"),
        )
        .reset_index()
    )
    return table.merge(module, on="code_module", how="left")


def build_gold() -> dict[str, int]:
    GOLD_DIR.mkdir(parents=True, exist_ok=True)
    students = _load("students")
    courses = _load("courses")
    assessments = _load("assessments")
    sa = _load("student_assessments")
    vle_daily = _load("vle_daily")

    students = students.copy()
    students["enrollment_id"] = (
        students["code_module"].astype(str)
        + "-"
        + students["code_presentation"].astype(str)
        + "-"
        + students["id_student"].astype(str)
    )

    engagement = _engagement(vle_daily, students)
    current = _assessment_work(sa, assessments)
    performance = _performance(current, students)
    assessment_perf = _assessment_level(current, assessments)
    profile, dropout, success, engagement_table = _risk_and_success(
        students, performance, engagement, courses
    )
    course_perf = _course_performance(profile)

    tables = {
        "student_academic_profile": profile,
        "student_performance": performance,
        "assessment_performance": assessment_perf,
        "engagement_metrics": engagement_table,
        "dropout_indicators": dropout,
        "academic_risk": profile[KEY + [
            "enrollment_id", "rule_risk_score", "rule_risk_band", "risk_reasons",
            "success_score", "success_band",
        ]],
        "course_performance": course_perf,
        "student_success": success,
    }

    row_counts: dict[str, int] = {}
    for name, table in tables.items():
        table.to_parquet(GOLD_DIR / f"{name}.parquet", index=False)
        row_counts[name] = len(table)
        print(f"[gold] {name:<28} rows={len(table):>8,} cols={table.shape[1]}")

    dictionary = {
        name: {
            "rows": len(table),
            "columns": {col: str(dtype) for col, dtype in table.dtypes.items()},
        }
        for name, table in tables.items()
    }
    (GOLD_DIR / "data_dictionary.json").write_text(
        json.dumps(dictionary, indent=2), encoding="utf-8"
    )
    (GOLD_DIR / "manifest.json").write_text(
        json.dumps(
            {
                "generated_at": datetime.now(UTC).isoformat(),
                "source": "OULAD (CC BY 4.0)",
                "tables": row_counts,
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    return row_counts


if __name__ == "__main__":
    build_gold()
