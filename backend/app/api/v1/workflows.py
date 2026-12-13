"""Academic operations workflow endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import require_permission
from app.core.database import get_db
from app.models import User
from app.schemas import (
    EarlyWarningRequest,
    InstitutionalReportRequest,
    PerformanceAnalysisRequest,
    StudentSupportRequest,
    WorkflowResponse,
)
from app.workflows.early_warning import run_early_warning
from app.workflows.institutional_reporting import run_institutional_reporting
from app.workflows.performance_analysis import run_performance_analysis
from app.workflows.student_support import run_student_support

router = APIRouter(prefix="/workflows", tags=["workflows"])


@router.post("/early-warning", response_model=WorkflowResponse)
def early_warning(
    payload: EarlyWarningRequest,
    db: Session = Depends(get_db),
    user: User = Depends(require_permission("workflows:run")),
) -> WorkflowResponse:
    return WorkflowResponse(**run_early_warning(db, user, payload))


@router.post("/performance-analysis", response_model=WorkflowResponse)
def performance_analysis(
    payload: PerformanceAnalysisRequest,
    db: Session = Depends(get_db),
    user: User = Depends(require_permission("workflows:run")),
) -> WorkflowResponse:
    return WorkflowResponse(**run_performance_analysis(db, user, payload))


@router.post("/student-support", response_model=WorkflowResponse)
def student_support(
    payload: StudentSupportRequest,
    db: Session = Depends(get_db),
    user: User = Depends(require_permission("workflows:run")),
) -> WorkflowResponse:
    return WorkflowResponse(**run_student_support(db, user, payload))


@router.post("/institutional-reporting", response_model=WorkflowResponse)
def institutional_reporting(
    payload: InstitutionalReportRequest,
    db: Session = Depends(get_db),
    user: User = Depends(require_permission("workflows:run")),
) -> WorkflowResponse:
    return WorkflowResponse(**run_institutional_reporting(db, user, payload))
