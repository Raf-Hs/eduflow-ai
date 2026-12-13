"""Workflow helpers: idempotency, audit and support-case creation."""

from __future__ import annotations

import hashlib
import json
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import SupportCase, User, WorkflowRun
from app.services.audit import record_audit


def idempotency_key(workflow: str, payload: dict[str, Any]) -> str:
    canonical = json.dumps({"workflow": workflow, "payload": payload}, sort_keys=True, default=str)
    return hashlib.sha256(canonical.encode("utf-8")).hexdigest()


def begin_run(
    db: Session,
    workflow: str,
    payload: dict[str, Any],
    actor: User | None,
    key: str | None = None,
) -> tuple[WorkflowRun, bool]:
    """Return (run, replayed). Replayed runs are returned untouched."""
    key = key or idempotency_key(workflow, payload)
    existing = db.scalar(select(WorkflowRun).where(WorkflowRun.idempotency_key == key))
    if existing is not None:
        return existing, True
    run = WorkflowRun(
        workflow=workflow,
        idempotency_key=key,
        status="running",
        input=payload,
        created_by=actor.id if actor else None,
    )
    db.add(run)
    db.commit()
    db.refresh(run)
    return run, False


def finish_run(
    db: Session,
    run: WorkflowRun,
    status: str,
    output: dict[str, Any],
    error: str | None = None,
) -> WorkflowRun:
    run.status = status
    run.output = output
    run.error = error
    run.finished_at = datetime.now(UTC)
    db.commit()
    db.refresh(run)
    return run


def create_case_from_pending(
    db: Session,
    actor: User | None,
    result: dict[str, Any],
    thread_id: str,
) -> SupportCase | None:
    pending = result.get("pending_action")
    if not pending:
        return None
    outputs = result.get("agent_outputs", {})
    risk = outputs.get("dropout_risk", {})
    advisor = outputs.get("academic_advisor", {})
    success = outputs.get("student_success", {})
    band = risk.get("risk_band") or advisor.get("risk_band") or success.get("risk_band") or "medium"
    probability = float(risk.get("highest_probability") or 0.0)
    priority = "high" if band == "high" else "medium" if band == "medium" else "low"

    case = SupportCase(
        student_id=int(pending["student_id"]),
        module=str(pending.get("module", "unknown")).split(" ")[0],
        presentation=str(pending.get("module", "unknown")).split(" ")[-1],
        risk_score=round(probability, 4),
        risk_band=band,
        priority=priority,
        status="pending_review",
        summary=advisor.get("summary") or success.get("summary") or "Academic support case",
        evidence={
            "thread_id": thread_id,
            "agent_outputs": outputs,
            "citations": result.get("citations", []),
            "draft_approved": False,
            "risk_source": risk.get("source", "rule_based"),
        },
        recommendation="\n".join(
            f"- [{r['priority']}] {r['action']} ({r['rationale']})"
            for r in pending.get("recommendations", [])
        ),
        communication_draft=pending.get("draft", ""),
        created_by=actor.id if actor else None,
        assigned_to=actor.id if actor else None,
    )
    db.add(case)
    db.commit()
    db.refresh(case)
    record_audit(
        db,
        actor,
        "case.created",
        "support_case",
        case.id,
        {"student_id": case.student_id, "priority": priority, "thread_id": thread_id},
    )
    return case
