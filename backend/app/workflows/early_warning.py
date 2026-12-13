"""Workflow A: Early Warning Detection.

Updated ML predictions -> Student Success + Dropout Risk + Advisor agents ->
reviewable support case -> mandatory human approval before communication.
"""

from __future__ import annotations

from typing import Any

from sqlalchemy.orm import Session

from app.models import SupportCase, User
from app.orchestration.graph import WorkflowEngine
from app.schemas import EarlyWarningRequest
from app.services.audit import record_audit
from app.services.data_catalog import DataCatalog
from app.services.prediction import PredictionService
from app.workflows.common import begin_run, create_case_from_pending, finish_run


def run_early_warning(
    db: Session, actor: User | None, request: EarlyWarningRequest
) -> dict[str, Any]:
    payload = request.model_dump(exclude={"idempotency_key"}, exclude_none=True)
    run, replayed = begin_run(db, "early_warning", payload, actor, request.idempotency_key)
    if replayed:
        case_id = run.output.get("case_id")
        case = db.get(SupportCase, case_id) if case_id else None
        return {
            "workflow": "early_warning",
            "run_id": run.id,
            "idempotent_replay": True,
            "status": run.status,
            "thread_id": run.output.get("thread_id"),
            "case": case,
            "report": None,
            "result": run.output,
        }

    try:
        student_id = request.student_id
        selection: dict[str, Any] = {"source": "explicit_request"}
        if student_id is None:
            predictions = PredictionService()
            if predictions.available:
                candidates = predictions.highest_risk(limit=request.limit)
                candidates = [c for c in candidates if c.get("probability_withdrawn") is not None]
                if candidates:
                    student_id = int(candidates[0]["student_id"])
                    selection = {
                        "source": "ml_highest_risk",
                        "enrollment_id": candidates[0]["enrollment_id"],
                        "probability": candidates[0]["probability_withdrawn"],
                        "candidates_considered": len(candidates),
                    }
            if student_id is None:
                fallback = DataCatalog().students_at_risk(limit=1)
                if fallback:
                    student_id = int(fallback[0]["id_student"])
                    selection = {"source": "rule_based_highest_risk"}
        if student_id is None:
            finish_run(db, run, "failed", {}, "No students available for early-warning review")
            return {
                "workflow": "early_warning",
                "run_id": run.id,
                "idempotent_replay": False,
                "status": "failed",
                "thread_id": None,
                "case": None,
                "report": None,
                "result": {"error": "No students available"},
            }

        engine = WorkflowEngine(db, actor)
        result = engine.run(
            request=(
                f"Early warning review for student {student_id}. Analyze withdrawal risk "
                "and student success indicators, then prepare an advisor intervention."
            ),
            student_id=student_id,
            mode="workflow",
            thread_id=run.id,
        )
        case = None
        if result["status"] == "pending_approval":
            case = create_case_from_pending(db, actor, result, run.id)

        output = {
            "thread_id": run.id,
            "status": result["status"],
            "intent": result["intent"],
            "selection": selection,
            "case_id": case.id if case else None,
            "final_answer": result["final_answer"],
            "requires_human_review": result["requires_human_review"],
        }
        finish_run(db, run, "completed", output)
        record_audit(
            db, actor, "workflow.early_warning", "workflow_run", run.id,
            {"student_id": student_id, "case_id": case.id if case else None},
        )
        return {
            "workflow": "early_warning",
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
