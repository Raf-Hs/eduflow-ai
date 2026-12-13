"""Read-only analytical access to the Gold layer.

The Gold Parquet tables are the analytical source of truth. They are loaded
lazily and cached per process. If the data pipeline has not been run, the API
returns a clear 503 rather than fabricated numbers.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from typing import Any

import pandas as pd

from app.core.config import settings
from app.core.serialization import records, scalar


class DataUnavailable(RuntimeError):
    """Raised when the Gold layer has not been built."""


GOLD_TABLES = [
    "student_academic_profile",
    "student_performance",
    "assessment_performance",
    "engagement_metrics",
    "dropout_indicators",
    "academic_risk",
    "course_performance",
    "student_success",
]


@lru_cache(maxsize=32)
def load_gold(name: str) -> pd.DataFrame:
    path = settings.gold_dir / f"{name}.parquet"
    if not path.exists():
        raise DataUnavailable(
            f"Gold table '{name}' not found. Run: python -m pipelines.run_pipeline"
        )
    return pd.read_parquet(path)


def data_available() -> bool:
    return all((settings.gold_dir / f"{name}.parquet").exists() for name in GOLD_TABLES)


class DataCatalog:
    """Query helpers used by the API, agents and reports."""

    # ------------------------------------------------------------------ basics
    @property
    def profile(self) -> pd.DataFrame:
        return load_gold("student_academic_profile")

    @property
    def courses(self) -> pd.DataFrame:
        return load_gold("course_performance")

    def overview(self) -> dict[str, Any]:
        profile = self.profile
        courses = self.courses
        risk = load_gold("academic_risk")

        by_presentation = (
            profile.groupby(["code_module", "code_presentation"], observed=True)
            .agg(
                enrollments=("id_student", "size"),
                mean_score=("weighted_score", "mean"),
                mean_early_clicks=("clicks_first_60", "mean"),
                withdrawal_rate=(
                    "historical_final_result", lambda s: float((s == "Withdrawn").mean())
                ),
                high_risk=("rule_risk_band", lambda s: int((s == "high").sum())),
            )
            .reset_index()
            .sort_values(["code_module", "code_presentation"])
        )
        performance_trend = (
            profile.groupby("code_presentation", observed=True)
            .agg(
                enrollments=("id_student", "size"),
                mean_score=("weighted_score", "mean"),
                withdrawal_rate=(
                    "historical_final_result", lambda s: float((s == "Withdrawn").mean())
                ),
            )
            .reset_index()
            .sort_values("code_presentation")
        )

        return {
            "totals": {
                "enrollments": int(len(profile)),
                "unique_students": int(profile["id_student"].nunique()),
                "modules": int(profile["code_module"].nunique()),
                "presentations": int(
                    profile[["code_module", "code_presentation"]].drop_duplicates().shape[0]
                ),
            },
            "students_requiring_attention": int((risk["rule_risk_band"] == "high").sum()),
            "risk_distribution": {
                str(k): int(v)
                for k, v in risk["rule_risk_band"].value_counts().items()
            },
            "success_distribution": {
                str(k): int(v)
                for k, v in profile["success_band"].value_counts().items()
            },
            "average_academic_performance": scalar(profile["weighted_score"].mean()),
            "average_early_engagement_clicks": scalar(profile["clicks_first_60"].mean()),
            "average_active_days": scalar(profile["active_days_first_60"].mean()),
            "historical_withdrawal_rate": scalar(
                float((profile["historical_final_result"] == "Withdrawn").mean())
            ),
            "note": (
                "Historical outcomes are OULAD's recorded results, not live "
                "institutional data. Risk bands are decision-support indicators."
            ),
            "by_presentation": records(by_presentation),
            "performance_trend": records(performance_trend),
            "courses": records(
                courses.sort_values("enrollments", ascending=False).head(12)
            ),
        }

    # ---------------------------------------------------------------- students
    def list_students(
        self,
        search: str | None = None,
        module: str | None = None,
        presentation: str | None = None,
        risk_band: str | None = None,
        page: int = 1,
        page_size: int = 25,
    ) -> dict[str, Any]:
        profile = self.profile
        frame = profile.copy()
        if search:
            text = search.strip()
            frame = frame[
                frame["enrollment_id"].str.contains(text, case=False, na=False)
                | frame["id_student"].astype(str).str.contains(text)
            ]
        if module:
            frame = frame[frame["code_module"] == module]
        if presentation:
            frame = frame[frame["code_presentation"] == presentation]
        if risk_band:
            frame = frame[frame["rule_risk_band"] == risk_band]

        frame = frame.sort_values(
            ["rule_risk_score", "weighted_score"], ascending=[False, True]
        )
        total = len(frame)
        start = max(page - 1, 0) * page_size
        page_frame = frame.iloc[start : start + page_size]
        columns = [
            "enrollment_id", "id_student", "code_module", "code_presentation",
            "gender", "age_band", "highest_education", "studied_credits",
            "weighted_score", "early_assessments_submitted", "clicks_first_60",
            "active_days_first_60", "rule_risk_score", "rule_risk_band",
            "success_band", "historical_final_result",
        ]
        return {
            "items": records(page_frame[columns]),
            "page": page,
            "page_size": page_size,
            "total": total,
            "pages": max((total + page_size - 1) // page_size, 1),
            "filters": {
                "modules": sorted(profile["code_module"].dropna().unique().tolist()),
                "presentations": sorted(
                    profile["code_presentation"].dropna().unique().tolist()
                ),
                "risk_bands": ["low", "medium", "high"],
            },
        }

    def student_enrollments(self, student_id: int) -> list[dict[str, Any]]:
        frame = self.profile[self.profile["id_student"] == student_id]
        if frame.empty:
            return []
        return records(frame.sort_values("code_module"))

    def student_detail(self, student_id: int) -> dict[str, Any] | None:
        enrollments = self.student_enrollments(student_id)
        if not enrollments:
            return None
        profile = self.profile[self.profile["id_student"] == student_id]
        performance = load_gold("student_performance")
        perf = performance[performance["id_student"] == student_id]
        engagement = load_gold("engagement_metrics")
        eng = engagement[engagement["id_student"] == student_id]
        dropout = load_gold("dropout_indicators")
        drop = dropout[dropout["id_student"] == student_id]
        return {
            "student_id": student_id,
            "enrollments": enrollments,
            "performance": records(perf),
            "engagement": records(eng),
            "dropout_indicators": records(drop),
        }

    def student_performance(self, student_id: int) -> dict[str, Any] | None:
        performance = load_gold("student_performance")
        frame = performance[performance["id_student"] == student_id]
        if frame.empty:
            return None
        assessments = load_gold("assessment_performance")
        profile = self.profile[self.profile["id_student"] == student_id]
        course_keys = profile[["code_module", "code_presentation"]].drop_duplicates()
        relevant = assessments.merge(
            course_keys, on=["code_module", "code_presentation"], how="inner"
        )
        return {
            "student_id": student_id,
            "performance": records(frame),
            "assessment_level": records(relevant),
        }

    # --------------------------------------------------------------- analytics
    def academic_performance(self) -> dict[str, Any]:
        profile = self.profile
        by_course = (
            profile.groupby(["code_module", "code_presentation"], observed=True)
            .agg(
                enrollments=("id_student", "size"),
                mean_weighted_score=("weighted_score", "mean"),
                median_score=("weighted_score", "median"),
                pass_rate=("pass_rate", "mean"),
                mean_assessments=("assessments_submitted", "mean"),
                fail_rate=(
                    "historical_final_result", lambda s: float((s == "Fail").mean())
                ),
            )
            .reset_index()
        )
        module_summary = (
            by_course.groupby("code_module", observed=True)
            .agg(
                presentations=("code_presentation", "nunique"),
                enrollments=("enrollments", "sum"),
                mean_weighted_score=("mean_weighted_score", "mean"),
                pass_rate=("pass_rate", "mean"),
            )
            .reset_index()
            .sort_values("enrollments", ascending=False)
        )
        distribution = profile["weighted_score"].dropna()
        histogram = pd.cut(distribution, bins=[0, 20, 40, 50, 60, 70, 80, 90, 100], include_lowest=True)
        return {
            "by_course": records(by_course),
            "by_module": records(module_summary),
            "score_distribution": {
                str(k): int(v) for k, v in histogram.value_counts().sort_index().items()
            },
            "mean_score": scalar(profile["weighted_score"].mean()),
            "median_score": scalar(profile["weighted_score"].median()),
        }

    def engagement(self) -> dict[str, Any]:
        engagement = load_gold("engagement_metrics")
        profile = self.profile
        merged = engagement.merge(
            profile[["code_module", "code_presentation", "id_student", "historical_final_result"]],
            on=["code_module", "code_presentation", "id_student"],
            how="left",
        )
        by_outcome = (
            merged.groupby("historical_final_result", observed=True)
            .agg(
                students=("id_student", "size"),
                mean_clicks=("clicks_first_60", "mean"),
                mean_active_days=("active_days_first_60", "mean"),
                mean_activities=("distinct_activity_types", "mean"),
            )
            .reset_index()
        )
        weekly = (
            merged.groupby("code_presentation", observed=True)["clicks_first_60"]
            .mean()
            .reset_index()
        )
        return {
            "by_historical_outcome": records(by_outcome),
            "by_presentation": records(weekly),
            "average_clicks_60d": scalar(merged["clicks_first_60"].mean()),
            "average_active_days_60d": scalar(merged["active_days_first_60"].mean()),
            "inactive_students": int((~merged["has_vle_activity"]).sum()),
        }

    def dropout_risk(self) -> dict[str, Any]:
        dropout = load_gold("dropout_indicators")
        by_outcome = (
            dropout.groupby("historical_final_result", observed=True)
            .agg(
                enrollments=("id_student", "size"),
                mean_early_clicks=("clicks_first_60", "mean"),
                mean_risk_score=("rule_risk_score", "mean"),
                unregistered_rate=("unregistered_historically", "mean"),
            )
            .reset_index()
        )
        rule_vs_actual = {
            "high_risk_withdrawn_rate": scalar(
                dropout[dropout["rule_risk_band"] == "high"]["historical_withdrawn"].mean()
            ),
            "low_risk_withdrawn_rate": scalar(
                dropout[dropout["rule_risk_band"] == "low"]["historical_withdrawn"].mean()
            ),
        }
        return {
            "by_historical_outcome": records(by_outcome),
            "risk_band_validation": rule_vs_actual,
            "early_engagement_deciles": records(
                dropout.groupby("early_engagement_decile", observed=True)
                .agg(
                    enrollments=("id_student", "size"),
                    withdrawn_rate=("historical_withdrawn", "mean"),
                )
                .reset_index()
            ),
            "note": (
                "early_engagement_decile 1 = highest early engagement. The "
                "withdrawn_rate is a historical validation statistic, not a live prediction."
            ),
        }

    def course_stats(self, module: str | None = None) -> list[dict[str, Any]]:
        courses = self.courses
        if module:
            courses = courses[courses["code_module"] == module]
        return records(courses)

    def students_at_risk(self, limit: int = 10) -> list[dict[str, Any]]:
        risk = load_gold("academic_risk").sort_values("rule_risk_score", ascending=False)
        high = risk[risk["rule_risk_band"] == "high"].head(limit)
        profile = self.profile[
            ["enrollment_id", "id_student", "code_module", "code_presentation",
             "weighted_score", "clicks_first_60", "early_assessments_submitted",
             "historical_final_result", "success_band"]
        ]
        return records(high.merge(profile, on="enrollment_id", how="left"))
