"""Report generation (CSV and PDF) from real analytical data."""

from __future__ import annotations

import csv
import io
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models import Report, User
from app.services.data_catalog import DataCatalog

REPORT_TYPES = ["institutional", "academic_performance", "dropout_risk", "student"]


def _rows_for(report_type: str, parameters: dict[str, Any]) -> tuple[str, str, list[dict[str, Any]]]:
    catalog = DataCatalog()
    if report_type == "institutional":
        overview = catalog.overview()
        rows = overview["by_presentation"]
        summary = (
            f"{overview['totals']['enrollments']:,} enrollments across "
            f"{overview['totals']['unique_students']:,} unique students and "
            f"{overview['totals']['modules']} modules. Historical withdrawal rate: "
            f"{overview['historical_withdrawal_rate']:.1%}."
        )
        return "Institutional overview", summary, rows
    if report_type == "academic_performance":
        data = catalog.academic_performance()
        return (
            "Academic performance",
            f"Mean weighted score {data['mean_score']:.1f}; median {data['median_score']:.1f}.",
            data["by_module"],
        )
    if report_type == "dropout_risk":
        data = catalog.dropout_risk()
        band = data["risk_band_validation"]
        summary = (
            "Risk-band historical validation: high-risk band withdrawal rate "
            f"{band['high_risk_withdrawn_rate']:.1%} vs low-risk "
            f"{band['low_risk_withdrawn_rate']:.1%}. This is retrospective validation."
        )
        return "Dropout risk analysis", summary, data["by_historical_outcome"]
    if report_type == "student":
        student_id = int(parameters.get("student_id", 0))
        detail = catalog.student_detail(student_id)
        if not detail:
            raise ValueError(f"Student {student_id} not found")
        rows = [
            {
                "module": e["code_module"],
                "presentation": e["code_presentation"],
                "weighted_score": e["weighted_score"],
                "risk_band": e["rule_risk_band"],
                "success_band": e["success_band"],
                "early_clicks": e["clicks_first_60"],
            }
            for e in detail["enrollments"]
        ]
        return f"Student {student_id} profile", "Per-enrollment academic summary.", rows
    raise ValueError(f"Unknown report type '{report_type}'")


def _write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=list(rows[0].keys()))
    writer.writeheader()
    writer.writerows(rows)
    path.write_text(buffer.getvalue(), encoding="utf-8")


def _write_pdf(
    path: Path, title: str, summary: str, rows: list[dict[str, Any]]
) -> None:
    document = SimpleDocTemplate(
        str(path),
        pagesize=landscape(A4),
        leftMargin=14 * mm,
        rightMargin=14 * mm,
        topMargin=14 * mm,
        bottomMargin=14 * mm,
        title=title,
        author="EduFlow AI",
    )
    styles = getSampleStyleSheet()
    elements: list[Any] = [
        Paragraph(f"EduFlow AI — {title}", styles["Title"]),
        Paragraph(
            f"Generated {datetime.now(UTC):%Y-%m-%d %H:%M UTC} · OULAD (CC BY 4.0) · "
            "decision-support only",
            styles["Italic"],
        ),
        Spacer(1, 6 * mm),
        Paragraph(summary, styles["BodyText"]),
        Spacer(1, 6 * mm),
    ]
    if rows:
        columns = list(rows[0].keys())[:8]
        table_data = [columns] + [
            [str(row.get(column, ""))[:48] for column in columns] for row in rows[:40]
        ]
        table = Table(table_data, repeatRows=1)
        table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1e293b")),
                    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                    ("FONTSIZE", (0, 0), (-1, -1), 7),
                    ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#cbd5e1")),
                    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f1f5f9")]),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ]
            )
        )
        elements.append(table)
        if len(rows) > 40:
            elements.append(Paragraph(f"Showing 40 of {len(rows)} rows.", styles["Italic"]))
    elements.append(Spacer(1, 4 * mm))
    elements.append(
        Paragraph(
            "Data attribution: The Open University Learning Analytics Dataset (OULAD), "
            "CC BY 4.0. The Open University does not endorse EduFlow AI. Risk indicators "
            "are statistical decision-support signals, not judgments about students.",
            styles["Italic"],
        )
    )
    document.build(elements)


def generate_report(
    db: Session,
    actor: User,
    report_type: str,
    fmt: str = "pdf",
    parameters: dict[str, Any] | None = None,
    title: str | None = None,
) -> Report:
    parameters = parameters or {}
    fmt = fmt.lower()
    if fmt not in {"csv", "pdf"}:
        raise ValueError("format must be 'csv' or 'pdf'")
    heading, summary, rows = _rows_for(report_type, parameters)

    report = Report(
        title=title or heading,
        report_type=report_type,
        format=fmt,
        parameters=parameters,
        summary=summary,
        created_by=actor.id,
        status="generating",
    )
    db.add(report)
    db.flush()

    settings.report_dir.mkdir(parents=True, exist_ok=True)
    path = settings.report_dir / f"{report.id}.{fmt}"
    if fmt == "csv":
        _write_csv(path, rows)
    else:
        _write_pdf(path, report.title, summary, rows)

    report.content_path = str(path)
    report.status = "completed"
    db.commit()
    db.refresh(report)
    return report
