"""Workflow D: Institutional Reporting."""

from __future__ import annotations

from typing import Any

from sqlalchemy.orm import Session

from app.models import Report, User
from app.orchestration.graph import WorkflowEngine
from app.schemas import InstitutionalReportRequest
from app.services.audit import record_audit
from app.services.reports import generate_report
from app.workflows.common import begin_run, finish_run


def run_institutional_reporting(
    db: Session, actor: User | None, request: InstitutionalReportRequest
) -> dict[str, Any]:
    if actor is None:
        raise PermissionError("Reporting workflow requires an authenticated user")
    payload = request.model_dump(exclude={"idempotency_key"})
    run, replayed = begin_run(
        db, "institutional_reporting", payload, actor, request.idempotency_key
    )
    if replayed:
        report_id = run.output.get("report_id")
        report = db.get(Report, report_id) if report_id else None
        return {
            "workflow": "institutional_reporting",
            "run_id": run.id,
            "idempotent_replay": True,
            "status": run.status,
            "thread_id": run.output.get("thread_id"),
            "case": None,
            "report": report,
            "result": run.output,
        }
    try:
        engine = WorkflowEngine(db, actor)
        result = engine.run(
            request=(
                "Generate an institutional summary: overall indicators, module comparisons "
                f"and an executive summary for a {request.report_type} report."
            ),
            mode="chat",
            thread_id=run.id,
        )
        report = generate_report(
            db,
            actor,
            report_type=request.report_type,
            fmt=request.format,
            parameters={},
            title=request.title,
        )
        output = {
            "thread_id": run.id,
            "report_id": report.id,
            "final_answer": result["final_answer"],
            "executive_summary": result["agent_outputs"].get("reporting", {}).get(
                "executive_summary"
            ),
        }
        finish_run(db, run, "completed", output)
        record_audit(
            db, actor, "workflow.institutional_reporting", "workflow_run", run.id,
            {"report_id": report.id, "format": request.format},
        )
        return {
            "workflow": "institutional_reporting",
            "run_id": run.id,
            "idempotent_replay": False,
            "status": run.status,
            "thread_id": run.id,
            "case": None,
            "report": report,
            "result": output,
        }
    except Exception as exc:
        finish_run(db, run, "failed", {}, str(exc))
        raise
