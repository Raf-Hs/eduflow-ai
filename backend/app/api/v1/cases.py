"""Support case listing and human review endpoints."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import desc, func, select
from sqlalchemy.orm import Session

from app.api.deps import require_permission
from app.core.database import get_db
from app.models import SupportCase, User
from app.orchestration.graph import WorkflowEngine
from app.schemas import CaseOut, CaseReviewRequest
from app.services.audit import record_audit

router = APIRouter(prefix="/cases", tags=["cases"])


@router.get("")
def list_cases(
    status: str | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
    _: User = Depends(require_permission("cases:read")),
) -> dict[str, Any]:
    query = select(SupportCase)
    count_query = select(func.count()).select_from(SupportCase)
    if status:
        query = query.where(SupportCase.status == status)
        count_query = count_query.where(SupportCase.status == status)
    total = int(db.scalar(count_query) or 0)
    cases = db.scalars(
        query.order_by(desc(SupportCase.created_at))
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    return {
        "items": [CaseOut.model_validate(case) for case in cases],
        "page": page,
        "page_size": page_size,
        "total": total,
        "pages": max((total + page_size - 1) // page_size, 1),
    }


@router.get("/{case_id}", response_model=CaseOut)
def get_case(
    case_id: str,
    db: Session = Depends(get_db),
    _: User = Depends(require_permission("cases:read")),
) -> SupportCase:
    case = db.get(SupportCase, case_id)
    if case is None:
        raise HTTPException(status_code=404, detail="Case not found")
    return case


@router.post("/{case_id}/review")
def review_case(
    case_id: str,
    payload: CaseReviewRequest,
    db: Session = Depends(get_db),
    user: User = Depends(require_permission("cases:review")),
) -> dict[str, Any]:
    case = db.get(SupportCase, case_id)
    if case is None:
        raise HTTPException(status_code=404, detail="Case not found")
    if case.status not in {"pending_review", "open", "in_review"}:
        raise HTTPException(
            status_code=409, detail=f"Case in status '{case.status}' cannot be reviewed"
        )

    case.decision = payload.decision
    case.status = "approved" if payload.decision == "approved" else "rejected"
    case.decision_notes = payload.notes
    case.reviewed_by = user.id
    case.reviewed_at = datetime.now(UTC)
    case.evidence = {
        **(case.evidence or {}),
        "draft_approved": payload.decision == "approved",
        "review_notes": payload.notes,
        "reviewer": user.email,
        "reviewed_at": datetime.now(UTC).isoformat(),
        "communication_sent": False,
    }
    db.commit()
    db.refresh(case)
    record_audit(
        db, user, f"case.{payload.decision}", "support_case", case.id,
        {"notes": payload.notes, "draft_approved": payload.decision == "approved"},
    )

    resume_result: dict[str, Any] | None = None
    thread_id = (case.evidence or {}).get("thread_id")
    if thread_id:
        try:
            resume_result = WorkflowEngine(db, user).resume(
                thread_id,
                {
                    "approved": payload.decision == "approved",
                    "notes": payload.notes,
                    "reviewer": user.email,
                },
            )
        except Exception as exc:
            resume_result = {"error": f"Graph resume unavailable: {exc}"}

    return {
        "case": CaseOut.model_validate(case),
        "resume": resume_result,
        "note": (
            "Draft approved for human follow-up. EduFlow AI never sends "
            "communications automatically."
            if payload.decision == "approved"
            else "Draft rejected; no communication will be sent."
        ),
    }
