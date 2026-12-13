"""Student Success Agent: academic profile analysis and concern detection."""

from __future__ import annotations

from typing import Any

from app.agents.base import BaseAgent
from app.orchestration.state import AgentState


class StudentSuccessAgent(BaseAgent):
    name = "student_success"
    description = "Assesses student academic profiles, engagement and success indicators."

    def run(self, state: AgentState) -> dict[str, Any]:
        student_id = state.get("student_id")
        if student_id is None:
            candidates = self.tools.list_students_at_risk(limit=5)
            summary = (
                "Institution-wide view: "
                + (
                    "no student is currently in the high-risk band."
                    if not candidates
                    else f"{len(candidates)} high-risk enrollments shown, ranked by rule-based risk score."
                )
            )
            return {
                "agent_outputs": {
                    self.name: {
                        "agent": self.name,
                        "scope": "institution",
                        "candidates": candidates,
                        "summary": summary,
                    }
                },
                "evidence": {"at_risk_candidates": candidates},
            }

        profile = self.tools.get_student_profile(int(student_id))
        if not profile:
            return {
                "agent_outputs": {
                    self.name: {
                        "agent": self.name,
                        "student_id": student_id,
                        "error": "student_not_found",
                        "summary": f"No enrollment records found for student {student_id}.",
                    }
                },
                "errors": [f"student_success: student {student_id} not found"],
            }

        concerns: list[str] = []
        bands: list[str] = []
        for enrollment in profile["enrollments"]:
            bands.append(str(enrollment.get("rule_risk_band", "low")))
            label = f"{enrollment['code_module']} {enrollment['code_presentation']}"
            if enrollment.get("rule_risk_band") == "high":
                concerns.append(f"{label}: high rule-based risk band")
            score = enrollment.get("weighted_score")
            if score is not None and score < 50:
                concerns.append(f"{label}: weighted score below 50 ({score:.1f})")
            if not enrollment.get("early_assessments_submitted"):
                concerns.append(f"{label}: no assessments submitted by day 60")
            clicks = enrollment.get("clicks_first_60") or 0
            if clicks < 100:
                concerns.append(f"{label}: low early VLE engagement ({int(clicks)} clicks)")

        worst = "high" if "high" in bands else "medium" if "medium" in bands else "low"
        summary = (
            f"Student {student_id} has {len(profile['enrollments'])} enrollment(s); "
            f"highest concern level: {worst}. "
            + (f"{len(concerns)} concern(s) detected." if concerns else "No major concerns detected.")
        )
        return {
            "agent_outputs": {
                self.name: {
                    "agent": self.name,
                    "student_id": student_id,
                    "enrollments_analyzed": len(profile["enrollments"]),
                    "risk_band": worst,
                    "concerns": concerns,
                    "summary": summary,
                    "evidence_source": "Gold layer (OULAD-derived)",
                }
            },
            "evidence": {
                "student_profile": profile,
                "student_success_band": worst,
            },
            "citations": [
                {
                    "title": "EduFlow Gold analytical layer",
                    "source": "data/gold/student_academic_profile.parquet",
                    "category": "analytics",
                }
            ],
        }
