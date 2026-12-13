"""Academic Advisor Agent: evidence-based interventions and communication drafts.

The agent never penalizes, excludes or decides about a student. Any external
communication is a draft that requires human approval.
"""

from __future__ import annotations

from typing import Any

from app.agents.base import BaseAgent
from app.orchestration.state import AgentState

FORBIDDEN_LANGUAGE = ("expel", "dismiss", "penalize", "punish", "suspend", "fail the student")


class AcademicAdvisorAgent(BaseAgent):
    name = "academic_advisor"
    description = "Interprets risk evidence and drafts support interventions for human approval."

    def run(self, state: AgentState) -> dict[str, Any]:
        student_id = state.get("student_id")
        if student_id is None:
            return {
                "agent_outputs": {
                    self.name: {
                        "agent": self.name,
                        "error": "student_required",
                        "summary": "A student id is required to prepare an intervention.",
                    }
                }
            }

        evidence = state.get("evidence", {})
        outputs = state.get("agent_outputs", {})
        risk_output = outputs.get("dropout_risk", {})
        success_output = outputs.get("student_success", {})
        performance_output = outputs.get("academic_performance", {})
        band = risk_output.get("risk_band") or success_output.get("risk_band") or "unknown"
        probability = risk_output.get("highest_probability")
        concerns: list[str] = list(success_output.get("concerns", [])) + list(
            performance_output.get("findings", [])
        )
        failed = any("failed" in concern.lower() for concern in concerns)
        inactive = any("engagement" in concern.lower() or "no assessments" in concern.lower() for concern in concerns)

        recommendations: list[dict[str, Any]] = []
        if band == "high":
            recommendations.append(
                {
                    "priority": "high",
                    "action": "Advisor outreach within 48 hours",
                    "rationale": "Model and rule indicators both flag elevated withdrawal risk.",
                }
            )
        if inactive:
            recommendations.append(
                {
                    "priority": "high",
                    "action": "Check for access, workload or personal barriers",
                    "rationale": "Low early engagement or missing submissions reduces opportunity to succeed.",
                }
            )
        if failed:
            recommendations.append(
                {
                    "priority": "medium",
                    "action": "Offer tutoring and assessment feedback session",
                    "rationale": "At least one early assessment was failed.",
                }
            )
        if not recommendations:
            recommendations.append(
                {
                    "priority": "low",
                    "action": "Monitor and send a light-touch check-in",
                    "rationale": "No severe indicators were found; keep the student on a watch list.",
                }
            )

        module = "your current module"
        profile = evidence.get("student_profile") or {}
        enrollments = profile.get("enrollments") or []
        if enrollments:
            module = f"{enrollments[0]['code_module']} {enrollments[0]['code_presentation']}"

        fallback_draft = (
            f"Subject: Support check-in for {module}\n\n"
            f"Hello,\n\n"
            f"I'm writing from the academic support team about your studies in {module}. "
            "We'd like to make sure you have the support you need. "
            + (
                "Some early indicators suggest that extra support could help right now. "
                if concerns
                else "We're checking in to see how things are going. "
            )
            + "We can offer study planning, tutoring, or a confidential conversation about "
            "any barriers you are facing.\n\n"
            "Would you like to meet with an advisor this week? You can reply to this message "
            "or book a slot through the student support portal.\n\n"
            "Kind regards,\nAcademic Support Team"
        )

        draft = fallback_draft
        if self.llm.available:
            candidate = self.narrative(
                fallback=fallback_draft,
                prompt=(
                    "Rewrite this support email to be warm, specific and non-judgmental. "
                    f"Student id {student_id}, module {module}, concerns: {concerns[:4]}. "
                    "Do not include risk probabilities or numerical predictions. "
                    "Do not threaten consequences.\n\n" + fallback_draft
                ),
            )
            lowered = candidate.lower()
            if (
                len(candidate) > 80
                and "%" not in candidate
                and not any(word in lowered for word in FORBIDDEN_LANGUAGE)
            ):
                draft = candidate

        escalation = band == "high" and failed
        summary = (
            f"Prepared {len(recommendations)} recommendation(s) for student {student_id} "
            f"(risk band: {band}). "
            + ("Case flagged for senior advisor review. " if escalation else "")
            + "The communication draft requires human approval before sending."
        )
        pending_action = {
            "type": "student_communication",
            "student_id": student_id,
            "module": module,
            "draft": draft,
            "recommendations": recommendations,
            "requires_approval": True,
            "risk_probability_snapshot": probability,
            "note": "No message may be sent without an authorized reviewer's approval.",
        }
        return {
            "agent_outputs": {
                self.name: {
                    "agent": self.name,
                    "student_id": student_id,
                    "risk_band": band,
                    "recommendations": recommendations,
                    "communication_draft": draft,
                    "escalate": escalation,
                    "summary": summary,
                }
            },
            "evidence": {"intervention_plan": pending_action},
            "pending_action": pending_action,
            "requires_human_review": state.get("mode", "chat") == "workflow",
        }
