"""Workflow B: Academic Performance Analysis."""

from __future__ import annotations

from typing import Any

from sqlalchemy.orm import Session

from app.models import User
from app.orchestration.graph import WorkflowEngine
from app.schemas import PerformanceAnalysisRequest
from app.services.audit import record_audit
from app.workflows.common import begin_run, finish_run


def run_performance_analysis(
    db: Session, actor: User | None, request: PerformanceAnalysisRequest
) -> dict[str, Any]:
    payload = request.model_dump(exclude={"idempotency_key"})
    run, replayed = begin_run(
        db, "performance_analysis", payload, actor, request.idempotency_key
    )
    if replayed:
        return {
            "workflow": "performance_analysis",
            "run_id": run.id,
            "idempotent_replay": True,
            "status": run.status,
            "thread_id": run.output.get("thread_id"),
            "case": None,
            "report": None,
            "result": run.output,
        }
    try:
        engine = WorkflowEngine(db, actor)
        result = engine.run(
            request=(
                f"Analyze academic performance for student {request.student_id}. "
                f"Focus: {request.focus}. Compare against course statistics and identify trends."
            ),
            student_id=request.student_id,
            mode="chat",
            thread_id=run.id,
        )
        output = {
            "thread_id": run.id,
            "intent": result["intent"],
            "final_answer": result["final_answer"],
            "agent_outputs": {
                key: value
                for key, value in result["agent_outputs"].items()
                if key in {"orchestrator", "student_success", "academic_performance", "validator"}
            },
            "errors": result["errors"],
        }
        finish_run(db, run, "completed", output)
        record_audit(
            db, actor, "workflow.performance_analysis", "workflow_run", run.id,
            {"student_id": request.student_id},
        )
        return {
            "workflow": "performance_analysis",
            "run_id": run.id,
            "idempotent_replay": False,
            "status": run.status,
            "thread_id": run.id,
            "case": None,
            "report": None,
            "result": output,
        }
    except Exception as exc:
        finish_run(db, run, "failed", {}, str(exc))
        raise
