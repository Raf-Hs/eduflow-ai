"""Student directory and profile endpoints."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query

from app.api.deps import require_permission
from app.models import User
from app.schemas import PaginatedStudents
from app.services.data_catalog import DataCatalog
from app.services.prediction import PredictionService

router = APIRouter(prefix="/students", tags=["students"])


@router.get("", response_model=PaginatedStudents)
def list_students(
    search: str | None = Query(default=None, max_length=100),
    module: str | None = None,
    presentation: str | None = None,
    risk_band: str | None = Query(default=None, pattern="^(low|medium|high)$"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=25, ge=1, le=100),
    _: User = Depends(require_permission("students:read")),
) -> dict[str, Any]:
    return DataCatalog().list_students(
        search=search,
        module=module,
        presentation=presentation,
        risk_band=risk_band,
        page=page,
        page_size=page_size,
    )


@router.get("/at-risk")
def at_risk(
    limit: int = Query(default=20, ge=1, le=100),
    _: User = Depends(require_permission("students:read")),
) -> dict[str, Any]:
    catalog = DataCatalog()
    predictions = PredictionService()
    return {
        "rule_based": catalog.students_at_risk(limit=limit),
        "ml_scored": predictions.scored_students(limit=limit, risk_band="high")
        if predictions.available
        else [],
        "note": "Rule-based and ML indicators are separate decision-support signals.",
    }


@router.get("/{student_id}")
def student_detail(
    student_id: int, _: User = Depends(require_permission("students:read"))
) -> dict[str, Any]:
    detail = DataCatalog().student_detail(student_id)
    if detail is None:
        raise HTTPException(status_code=404, detail=f"Student {student_id} not found")
    return detail


@router.get("/{student_id}/performance")
def student_performance(
    student_id: int, _: User = Depends(require_permission("students:read"))
) -> dict[str, Any]:
    detail = DataCatalog().student_performance(student_id)
    if detail is None:
        raise HTTPException(status_code=404, detail=f"Student {student_id} not found")
    return detail


@router.get("/{student_id}/risk")
def student_risk(
    student_id: int, _: User = Depends(require_permission("students:read"))
) -> dict[str, Any]:
    catalog = DataCatalog()
    detail = catalog.student_detail(student_id)
    if detail is None:
        raise HTTPException(status_code=404, detail=f"Student {student_id} not found")
    predictions = PredictionService()
    ml = predictions.predict_student(student_id) if predictions.available else []
    return {
        "student_id": student_id,
        "ml_predictions": ml,
        "ml_available": predictions.available,
        "rule_based_indicators": detail["dropout_indicators"],
        "historical_note": (
            "historical_final_result describes OULAD's recorded past outcome; "
            "ml_predictions are prospective day-60 estimates."
        ),
    }
