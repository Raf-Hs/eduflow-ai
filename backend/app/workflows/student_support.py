"""Workflow C: Student Support with human approval."""

from __future__ import annotations

from typing import Any

from sqlalchemy.orm import Session

from app.models import SupportCase, User
from app.orchestration.graph import WorkflowEngine
from app.schemas import StudentSupportRequest
from app.services.audit import record_audit
from app.workflows.common import begin_run, create_case_from_pending, finish_run


def run_student_support(
    db: Session, actor: User | None, request: StudentSupportRequest
) -> dict[str, Any]:
    payload = request.model_dump(exclude={"idempotency_key"})
    run, replayed = begin_run(db, "student_support", payload, actor, request.idempotency_key)
    if replayed:
        case_id = run.output.get("case_id")
        case = db.get(SupportCase, case_id) if case_id else None
        return {
            "workflow": "student_support",
            "run_id": run.id,
            "idempotent_replay": True,
            "status": run.status,
            "thread_id": run.output.get("thread_id"),
            "case": case,
            "report": None,
            "result": run.output,
        }
    try:
        engine = WorkflowEngine(db, actor)
        result = engine.run(
            request=(
                f"Support follow-up for student {request.student_id}: {request.reason}. "
                "Assess the available academic context and draft an intervention for approval."
            ),
            student_id=request.student_id,
            mode="workflow",
            thread_id=run.id,
        )
        case = None
        if result["status"] == "pending_approval":
            case = create_case_from_pending(db, actor, result, run.id)
        output = {
            "thread_id": run.id,
            "status": result["status"],
            "case_id": case.id if case else None,
            "final_answer": result["final_answer"],
        }
        finish_run(db, run, "completed", output)
        record_audit(
            db, actor, "workflow.student_support", "workflow_run", run.id,
            {"student_id": request.student_id, "case_id": case.id if case else None},
        )
        return {
            "workflow": "student_support",
            "run_id": run.id,
            "idempotent_replay": False,
            "status": run.status,
            "thread_id": run.id,
            "case": case,
            "report": None,
            "result": output,
        }
    except Exception as exc:
        finish_run(db, run, "failed", {}, str(exc))
        raise
