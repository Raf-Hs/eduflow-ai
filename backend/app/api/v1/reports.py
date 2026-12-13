"""Report generation, listing and download endpoints."""

from __future__ import annotations

import csv
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import FileResponse
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.api.deps import require_permission
from app.core.database import get_db
from app.models import Report, User
from app.schemas import ReportGenerateRequest, ReportOut
from app.services.audit import record_audit
from app.services.reports import generate_report

router = APIRouter(prefix="/reports", tags=["reports"])

MEDIA_TYPES = {"csv": "text/csv", "pdf": "application/pdf"}


@router.get("", response_model=list[ReportOut])
def list_reports(
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
    _: User = Depends(require_permission("reports:read")),
) -> list[Report]:
    return list(
        db.scalars(select(Report).order_by(desc(Report.created_at)).limit(limit)).all()
    )


@router.post("/generate", response_model=ReportOut)
def create_report(
    payload: ReportGenerateRequest,
    db: Session = Depends(get_db),
    user: User = Depends(require_permission("reports:generate")),
) -> Report:
    try:
        report = generate_report(
            db,
            user,
            report_type=payload.report_type,
            fmt=payload.format,
            parameters=payload.parameters,
            title=payload.title,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    record_audit(
        db, user, "report.generated", "report", report.id,
        {"type": report.report_type, "format": report.format},
    )
    return report


@router.get("/{report_id}", response_model=ReportOut)
def get_report(
    report_id: str,
    db: Session = Depends(get_db),
    _: User = Depends(require_permission("reports:read")),
) -> Report:
    report = db.get(Report, report_id)
    if report is None:
        raise HTTPException(status_code=404, detail="Report not found")
    return report


@router.get("/{report_id}/preview")
def preview_report(
    report_id: str,
    db: Session = Depends(get_db),
    _: User = Depends(require_permission("reports:read")),
) -> dict[str, Any]:
    report = db.get(Report, report_id)
    if report is None:
        raise HTTPException(status_code=404, detail="Report not found")
    payload: dict[str, Any] = {
        "report": ReportOut.model_validate(report),
        "summary": report.summary,
        "rows": [],
    }
    if report.format == "csv" and report.content_path:
        path = Path(report.content_path)
        if path.exists():
            with path.open(encoding="utf-8", newline="") as handle:
                payload["rows"] = list(csv.DictReader(handle))[:25]
    else:
        payload["note"] = "PDF previews are available through the download endpoint."
    return payload


@router.get("/{report_id}/download")
def download_report(
    report_id: str,
    db: Session = Depends(get_db),
    _: User = Depends(require_permission("reports:read")),
) -> FileResponse:
    report = db.get(Report, report_id)
    if report is None or not report.content_path:
        raise HTTPException(status_code=404, detail="Report not found")
    path = Path(report.content_path)
    if not path.exists():
        raise HTTPException(status_code=404, detail="Report file no longer exists")
    return FileResponse(
        path,
        media_type=MEDIA_TYPES.get(report.format, "application/octet-stream"),
        filename=f"eduflow-{report.report_type}-{report.id}.{report.format}",
    )
