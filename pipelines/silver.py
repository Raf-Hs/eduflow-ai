"""Silver layer: normalize schemas, types, keys and missing values.

Rules are explicit and logged in the quality report. Nothing is imputed here:
missing values stay missing. The only aggregation is VLE click roll-up to a
student/site/day grain, which is a lossless sum of clicks.
"""

from __future__ import annotations

import pandas as pd

from pipelines.paths import BRONZE_DIR, SILVER_DIR
from pipelines.validation import (
    QualityReport,
    check_foreign_key,
    check_primary_key,
    check_required_columns,
    missing_value_summary,
    write_report,
)


def _read(table: str) -> pd.DataFrame:
    return pd.read_parquet(BRONZE_DIR / f"{table}.parquet")


def _clean_str(series: pd.Series) -> pd.Series:
    return series.replace({"?": None, "": None}).astype("string")


def build_silver() -> dict[str, pd.DataFrame]:
    SILVER_DIR.mkdir(parents=True, exist_ok=True)
    reports: list[QualityReport] = []

    # ---------------------------------------------------------------- courses
    courses = _read("courses")
    courses["code_module"] = _clean_str(courses["code_module"])
    courses["code_presentation"] = _clean_str(courses["code_presentation"])
    courses["module_presentation_length"] = courses[
        "module_presentation_length"
    ].astype("int64")
    report = QualityReport("courses", len(courses), courses.shape[1])
    check_primary_key(courses, ["code_module", "code_presentation"], report)
    reports.append(report)
    courses.to_parquet(SILVER_DIR / "courses.parquet", index=False)

    # ------------------------------------------------------------ studentInfo
    info = _read("studentInfo")
    info["id_student"] = info["id_student"].astype("int64")
    info["num_of_prev_attempts"] = info["num_of_prev_attempts"].astype("int16")
    info["studied_credits"] = info["studied_credits"].astype("int32")
    for col in ["code_module", "code_presentation", "gender", "region", "highest_education",
                "imd_band", "age_band", "disability", "final_result"]:
        info[col] = _clean_str(info[col])

    # ---------------------------------------------------- studentRegistration
    registration = _read("studentRegistration")
    registration["id_student"] = registration["id_student"].astype("int64")
    for col in ["date_registration", "date_unregistration"]:
        registration[col] = pd.to_numeric(registration[col], errors="coerce").astype(
            "Int64"
        )
    registration = registration.drop_duplicates(
        subset=["code_module", "code_presentation", "id_student"], keep="last"
    )

    students = info.merge(
        registration,
        on=["code_module", "code_presentation", "id_student"],
        how="left",
        validate="one_to_one",
    )
    students["enrolled"] = True
    report = QualityReport("students", len(students), students.shape[1])
    check_primary_key(
        students, ["code_module", "code_presentation", "id_student"], report
    )
    check_foreign_key(
        students,
        ["code_module", "code_presentation"],
        courses,
        ["code_module", "code_presentation"],
        report,
        name="fk_students_course",
    )
    check_required_columns(
        students, ["final_result", "gender", "highest_education", "studied_credits"], report
    )
    reports.append(report)
    students.to_parquet(SILVER_DIR / "students.parquet", index=False)

    # ------------------------------------------------------------ assessments
    assessments = _read("assessments")
    assessments["id_assessment"] = assessments["id_assessment"].astype("int64")
    assessments["date"] = pd.to_numeric(assessments["date"], errors="coerce").astype("Int64")
    assessments["weight"] = pd.to_numeric(assessments["weight"], errors="coerce")
    assessments["assessment_type"] = _clean_str(assessments["assessment_type"])
    assessments["code_module"] = _clean_str(assessments["code_module"])
    assessments["code_presentation"] = _clean_str(assessments["code_presentation"])
    report = QualityReport("assessments", len(assessments), assessments.shape[1])
    check_primary_key(assessments, ["id_assessment"], report)
    check_foreign_key(
        assessments,
        ["code_module", "code_presentation"],
        courses,
        ["code_module", "code_presentation"],
        report,
        name="fk_assessments_course",
    )
    reports.append(report)
    assessments.to_parquet(SILVER_DIR / "assessments.parquet", index=False)

    # ------------------------------------------------------ studentAssessment
    student_assessment = _read("studentAssessment")
    student_assessment["id_assessment"] = student_assessment["id_assessment"].astype(
        "int64"
    )
    student_assessment["id_student"] = student_assessment["id_student"].astype("int64")
    student_assessment["date_submitted"] = student_assessment["date_submitted"].astype(
        "int32"
    )
    student_assessment["is_banked"] = student_assessment["is_banked"].astype("int8")
    student_assessment["score"] = pd.to_numeric(
        student_assessment["score"], errors="coerce"
    )  # missing scores are preserved as NaN, never imputed

    duplicates = int(
        student_assessment.duplicated(subset=["id_assessment", "id_student"]).sum()
    )
    if duplicates:
        student_assessment = student_assessment.sort_values("date_submitted").drop_duplicates(
            subset=["id_assessment", "id_student"], keep="last"
        )
    report = QualityReport(
        "studentAssessment", len(student_assessment), student_assessment.shape[1]
    )
    check_primary_key(student_assessment, ["id_assessment", "id_student"], report)
    check_foreign_key(
        student_assessment,
        ["id_assessment"],
        assessments,
        ["id_assessment"],
        report,
        name="fk_sa_assessment",
    )
    check_foreign_key(
        student_assessment,
        ["id_student"],
        info[["id_student"]].drop_duplicates(),
        ["id_student"],
        report,
        name="fk_sa_student",
    )
    report.add(
        "missing_scores_preserved",
        True,
        f"missing_scores={int(student_assessment['score'].isna().sum())} "
        f"duplicates_resolved={duplicates}",
    )
    reports.append(report)
    student_assessment.to_parquet(SILVER_DIR / "student_assessments.parquet", index=False)

    # --------------------------------------------------------------- vle meta
    vle = _read("vle")
    vle["id_site"] = vle["id_site"].astype("int64")
    for col in ["week_from", "week_to"]:
        vle[col] = pd.to_numeric(vle[col], errors="coerce").astype("Int64")
    vle["activity_type"] = _clean_str(vle["activity_type"])
    vle["code_module"] = _clean_str(vle["code_module"])
    vle["code_presentation"] = _clean_str(vle["code_presentation"])
    report = QualityReport("vle", len(vle), vle.shape[1])
    check_primary_key(vle, ["id_site", "code_module", "code_presentation"], report)
    reports.append(report)
    vle.to_parquet(SILVER_DIR / "vle_resources.parquet", index=False)

    # ------------------------------------------------------------ vle clicks
    clicks = _read("studentVle")
    clicks["id_student"] = clicks["id_student"].astype("int64")
    clicks["id_site"] = clicks["id_site"].astype("int64")
    clicks["date"] = clicks["date"].astype("int32")
    clicks["sum_click"] = clicks["sum_click"].astype("int32")
    clicks = clicks[clicks["sum_click"] >= 0]
    raw_rows = len(clicks)
    vle_daily = (
        clicks.groupby(
            ["code_module", "code_presentation", "id_student", "id_site", "date"],
            as_index=False,
            observed=True,
        )["sum_click"]
        .sum()
        .merge(
            vle[["id_site", "code_module", "code_presentation", "activity_type"]],
            on=["id_site", "code_module", "code_presentation"],
            how="left",
        )
    )
    report = QualityReport("studentVle", len(vle_daily), vle_daily.shape[1])
    report.add(
        "click_rollup_lossless",
        int(vle_daily["sum_click"].sum()) == int(clicks["sum_click"].sum()),
        f"raw_rows={raw_rows} aggregated_rows={len(vle_daily)}",
    )
    check_foreign_key(
        vle_daily,
        ["id_student"],
        info[["id_student"]].drop_duplicates(),
        ["id_student"],
        report,
        name="fk_vle_student",
    )
    check_foreign_key(
        vle_daily,
        ["id_site"],
        vle[["id_site"]].drop_duplicates(),
        ["id_site"],
        report,
        name="fk_vle_site",
    )
    reports.append(report)
    vle_daily.to_parquet(SILVER_DIR / "vle_daily.parquet", index=False)

    write_report(reports, SILVER_DIR / "quality_report.json")
    (SILVER_DIR / "missing_values.json").write_text(
        __import__("json").dumps(
            {
                "students": missing_value_summary(students),
                "assessments": missing_value_summary(assessments),
                "student_assessments": missing_value_summary(student_assessment),
                "vle_resources": missing_value_summary(vle),
            },
            indent=2,
        ),
        encoding="utf-8",
    )
    if not all(r.passed for r in reports):
        raise RuntimeError("Silver validation failed; see data/silver/quality_report.json")

    return {
        "courses": courses,
        "students": students,
        "assessments": assessments,
        "student_assessments": student_assessment,
        "vle_resources": vle,
        "vle_daily": vle_daily,
    }


if __name__ == "__main__":
    build_silver()
