"""Orchestrator agent: intent understanding and routing plan."""

from __future__ import annotations

from typing import Any

from app.agents.base import BaseAgent
from app.orchestration.state import AgentState

ROUTES = {
    "student_success",
    "academic_performance",
    "dropout_risk",
    "academic_advisor",
    "reporting",
    "knowledge",
}

KEYWORDS: dict[str, tuple[str, ...]] = {
    "dropout_risk": ("risk", "dropout", "withdraw", "retention", "early warning"),
    "academic_performance": ("performance", "grade", "score", "assessment", "fail"),
    "academic_advisor": ("support", "intervention", "advice", "draft", "email", "contact"),
    "reporting": ("report", "institution", "executive", "module", "course", "overview", "compare"),
    "knowledge": ("policy", "document", "dataset", "schema", "meaning", "explain", "how does", "what is"),
}


class OrchestratorAgent(BaseAgent):
    name = "orchestrator"
    description = "Classifies the request and plans which specialized agents to run."

    def run(self, state: AgentState) -> dict[str, Any]:
        """BaseAgent contract: planning is the orchestrator's work."""
        return self.plan(state)

    def plan(self, state: AgentState) -> dict[str, Any]:
        request = (state.get("request") or "").lower()
        student_id = state.get("student_id")
        mode = state.get("mode", "chat")
        route: list[str] = []

        if student_id:
            route.append("student_success")
            for agent, words in KEYWORDS.items():
                if agent in {"reporting", "knowledge"}:
                    continue
                if any(word in request for word in words):
                    route.append(agent)
            if "academic_advisor" not in route and mode == "workflow":
                route.append("academic_advisor")
        else:
            if any(word in request for word in KEYWORDS["dropout_risk"]):
                route.append("dropout_risk")
            if any(word in request for word in KEYWORDS["reporting"]):
                route.append("reporting")
            if any(word in request for word in KEYWORDS["knowledge"]):
                route.append("knowledge")
            if not route:
                route.append("reporting")

        if any(word in request for word in KEYWORDS["knowledge"]) and "knowledge" not in route:
            route.append("knowledge")

        # De-duplicate while preserving order.
        route = list(dict.fromkeys(route))
        intent = "knowledge" if route == ["knowledge"] else route[0]
        if student_id and "dropout_risk" in route:
            intent = "risk_analysis"

        return {
            "intent": intent,
            "route": route,
            "agent_outputs": {
                self.name: {
                    "agent": self.name,
                    "intent": intent,
                    "planned_route": route,
                    "mode": mode,
                    "summary": f"Planned agents: {', '.join(route)}.",
                }
            },
        }
