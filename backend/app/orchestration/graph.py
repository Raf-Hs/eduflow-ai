"""LangGraph orchestration: plan -> dispatch agents -> validate -> human review -> finalize."""

from __future__ import annotations

import uuid
from typing import Any

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, StateGraph
from langgraph.types import Command, interrupt
from sqlalchemy.orm import Session

from app.agents.academic_advisor import AcademicAdvisorAgent
from app.agents.academic_performance import AcademicPerformanceAgent
from app.agents.dropout_risk import DropoutRiskAgent
from app.agents.orchestrator import OrchestratorAgent
from app.agents.reporting import ReportingAgent
from app.agents.student_success import StudentSuccessAgent
from app.models import User
from app.orchestration.llm import get_llm
from app.orchestration.state import AgentState
from app.tools.academic_tools import AcademicTools

# Shared across requests in this process so interrupted workflows can resume.
# A production multi-worker deployment should use a shared checkpointer.
CHECKPOINTER = InMemorySaver()

AGENT_ORDER = [
    "orchestrator",
    "student_success",
    "academic_performance",
    "dropout_risk",
    "academic_advisor",
    "reporting",
    "knowledge",
    "validator",
]

LABELS = {
    "orchestrator": "Orchestration",
    "student_success": "Student success",
    "academic_performance": "Academic performance",
    "dropout_risk": "Dropout risk",
    "academic_advisor": "Advisor recommendations",
    "reporting": "Institutional reporting",
    "knowledge": "Knowledge base",
    "validator": "Validation",
}


class WorkflowEngine:
    def __init__(self, db: Session, actor: User | None = None) -> None:
        self.db = db
        self.actor = actor
        self.tools = AcademicTools(db, actor)
        self.llm = get_llm()
        self.agents = {
            "student_success": StudentSuccessAgent(self.tools, self.llm),
            "academic_performance": AcademicPerformanceAgent(self.tools, self.llm),
            "dropout_risk": DropoutRiskAgent(self.tools, self.llm),
            "academic_advisor": AcademicAdvisorAgent(self.tools, self.llm),
            "reporting": ReportingAgent(self.tools, self.llm),
        }
        self.orchestrator = OrchestratorAgent(self.tools, self.llm)
        self.graph = self._build()

    # ------------------------------------------------------------------ nodes
    def _build(self) -> Any:
        builder = StateGraph(AgentState)
        builder.add_node("plan", self._plan)
        builder.add_node("dispatch", self._dispatch)
        builder.add_node("validate", self._validate)
        builder.add_node("human_review", self._human_review)
        builder.add_node("finalize", self._finalize)

        builder.set_entry_point("plan")
        builder.add_edge("plan", "dispatch")
        builder.add_conditional_edges(
            "dispatch",
            self._after_dispatch,
            {"dispatch": "dispatch", "validate": "validate"},
        )
        builder.add_conditional_edges(
            "validate",
            self._after_validate,
            {"human_review": "human_review", "finalize": "finalize"},
        )
        builder.add_edge("human_review", "finalize")
        builder.add_edge("finalize", END)
        return builder.compile(checkpointer=CHECKPOINTER)

    def _plan(self, state: AgentState) -> dict[str, Any]:
        result = self.orchestrator.plan(state)
        forced = state.get("forced_agents") or []
        if forced:
            route = list(forced) + [r for r in result["route"] if r not in forced]
            result["route"] = route
            result["agent_outputs"]["orchestrator"]["planned_route"] = route
        return result

    def _knowledge(self, state: AgentState) -> dict[str, Any]:
        query = state.get("request", "")
        chunks = self.tools.retrieve_knowledge(query, top_k=4)
        if not chunks:
            summary = (
                "No indexed documentation was found. The knowledge base may not be "
                "ingested yet (python scripts/ingest_knowledge.py). I will not invent "
                "institutional policies."
            )
            citations: list[dict[str, Any]] = []
        else:
            excerpts = "\n".join(
                f"- {chunk['title']} ({chunk['source']}): {chunk['content'][:400]}"
                for chunk in chunks
            )
            summary = (
                "Retrieved documentation (not institutional analytics):\n"
                f"{excerpts}\n"
                "This answer is grounded only in the retrieved documents above."
            )
            citations = [
                {
                    "title": chunk["title"],
                    "source": chunk["source"],
                    "category": "documentation",
                    "score": chunk["score"],
                }
                for chunk in chunks
            ]
        return {
            "agent_outputs": {
                "knowledge": {
                    "agent": "knowledge",
                    "retrieved_chunks": [
                        {
                            "title": c["title"],
                            "source": c["source"],
                            "score": c["score"],
                            "excerpt": c["content"][:300],
                        }
                        for c in chunks
                    ],
                    "summary": summary,
                    "source_kind": "documentation",
                }
            },
            "citations": citations,
        }

    def _dispatch(self, state: AgentState) -> dict[str, Any]:
        route = list(state.get("route", []))
        if not route:
            return {"current_agent": "done"}
        next_agent = route.pop(0)
        update: dict[str, Any] = {"route": route, "current_agent": next_agent}
        try:
            if next_agent == "knowledge":
                output = self._knowledge(state)
            else:
                output = self.agents[next_agent].run(state)
        except Exception as exc:  # keep the workflow alive and record the failure
            update["errors"] = list(state.get("errors", [])) + [f"{next_agent}: {exc}"]
            return update

        outputs = {**state.get("agent_outputs", {}), **output.get("agent_outputs", {})}
        evidence = {**state.get("evidence", {}), **output.get("evidence", {})}
        citations = list(state.get("citations", [])) + list(output.get("citations", []))
        update.update({"agent_outputs": outputs, "evidence": evidence, "citations": citations})
        if output.get("errors"):
            update["errors"] = list(state.get("errors", [])) + list(output["errors"])
        if output.get("requires_human_review"):
            update["requires_human_review"] = True
        if output.get("pending_action"):
            update["pending_action"] = output["pending_action"]
        return update

    def _after_dispatch(self, state: AgentState) -> str:
        return "dispatch" if state.get("route") else "validate"

    def _validate(self, state: AgentState) -> dict[str, Any]:
        issues: list[str] = []
        outputs = state.get("agent_outputs", {})
        risk = outputs.get("dropout_risk", {})
        probability = risk.get("highest_probability")
        if probability is not None and not (0.0 <= float(probability) <= 1.0):
            issues.append("risk probability outside [0, 1]")
        if risk and risk.get("highest_probability") is None and risk.get("available") is not False:
            issues.append("risk agent produced no grounded probability")
        if state.get("pending_action") and not (
            state.get("pending_action") or {}
        ).get("requires_approval"):
            issues.append("pending action is missing an approval requirement")
        if state.get("errors"):
            issues.extend(state["errors"])

        update: dict[str, Any] = {
            "agent_outputs": {
                **outputs,
                "validator": {
                    "agent": "validator",
                    "issues": issues,
                    "passed": not issues,
                    "summary": "All agent outputs validated."
                    if not issues
                    else f"{len(issues)} validation issue(s) recorded.",
                },
            }
        }
        if state.get("requires_human_review") and not state.get("approval"):
            update["requires_human_review"] = True
        return update

    def _after_validate(self, state: AgentState) -> str:
        return "human_review" if state.get("requires_human_review") else "finalize"

    def _human_review(self, state: AgentState) -> dict[str, Any]:
        approval = state.get("approval")
        if approval is None:
            decision = interrupt(
                {
                    "type": "approval_required",
                    "pending_action": state.get("pending_action"),
                    "message": "An authorized human must approve or reject this action.",
                }
            )
            approval = decision if isinstance(decision, dict) else {"approved": bool(decision)}
        return {"approval": approval, "requires_human_review": False}

    def _finalize(self, state: AgentState) -> dict[str, Any]:
        outputs = state.get("agent_outputs", {})
        sections: list[str] = []
        for name in AGENT_ORDER:
            output = outputs.get(name)
            if not output or name == "orchestrator":
                continue
            summary = output.get("summary")
            if summary:
                sections.append(f"### {LABELS.get(name, name)}\n{summary}")
        answer = "\n\n".join(sections) or "No analytical output was produced for this request."

        citations = state.get("citations", [])
        deduped: dict[str, dict[str, Any]] = {}
        for citation in citations:
            deduped.setdefault(f"{citation.get('title')}|{citation.get('source')}", citation)
        if deduped:
            answer += "\n\n**Sources**\n" + "\n".join(
                f"- {c['title']} (`{c['source']}`) [{c.get('category', 'doc')}]"
                for c in deduped.values()
            )

        pending = state.get("pending_action")
        if pending:
            approval = state.get("approval") or {}
            status = (
                "approved"
                if approval.get("approved")
                else "rejected"
                if approval.get("approved") is False
                else "awaiting human approval"
            )
            answer += (
                f"\n\n**Human review:** {status}. Draft communication is stored with the "
                "support case and is never sent automatically."
            )
        answer += (
            "\n\n_Risk indicators are statistical decision-support signals, not judgments "
            "about individual students. Historical OULAD outcomes are not live data._"
        )
        return {"final_answer": answer}

    # ------------------------------------------------------------------- run
    def run(
        self,
        request: str,
        student_id: int | None = None,
        mode: str = "chat",
        thread_id: str | None = None,
        module: str | None = None,
        presentation: str | None = None,
        forced_agents: list[str] | None = None,
    ) -> dict[str, Any]:
        thread_id = thread_id or uuid.uuid4().hex
        config = {"configurable": {"thread_id": thread_id}}
        initial: AgentState = {
            "request": request,
            "mode": mode,
            "student_id": student_id,
            "module": module,
            "presentation": presentation,
            "forced_agents": forced_agents or [],
            "route": [],
            "agent_outputs": {},
            "evidence": {},
            "citations": [],
            "errors": [],
            "retries": 0,
            "requires_human_review": False,
            "thread_id": thread_id,
        }
        result = self.graph.invoke(initial, config)
        return self._format(result, thread_id)

    def resume(self, thread_id: str, decision: dict[str, Any]) -> dict[str, Any]:
        config = {"configurable": {"thread_id": thread_id}}
        result = self.graph.invoke(Command(resume=decision), config)
        return self._format(result, thread_id)

    def _format(self, result: dict[str, Any], thread_id: str) -> dict[str, Any]:
        interrupted = "__interrupt__" in result
        base: dict[str, Any] = {
            "thread_id": thread_id,
            "status": "pending_approval" if interrupted else "completed",
            "intent": result.get("intent"),
            "final_answer": result.get("final_answer"),
            "agent_outputs": result.get("agent_outputs", {}),
            "citations": result.get("citations", []),
            "errors": result.get("errors", []),
            "requires_human_review": bool(result.get("requires_human_review")),
            "pending_action": result.get("pending_action"),
            "approval": result.get("approval"),
            "llm_provider": self.llm.provider,
        }
        return base


def run_agents(
    db: Session,
    actor: User | None,
    request: str,
    student_id: int | None = None,
    mode: str = "chat",
    thread_id: str | None = None,
) -> dict[str, Any]:
    return WorkflowEngine(db, actor).run(
        request=request, student_id=student_id, mode=mode, thread_id=thread_id
    )
