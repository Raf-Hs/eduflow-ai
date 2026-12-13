"""Dropout Risk Agent: quotes ML predictions; never invents probabilities."""

from __future__ import annotations

from typing import Any

from app.agents.base import BaseAgent
from app.orchestration.state import AgentState


class DropoutRiskAgent(BaseAgent):
    name = "dropout_risk"
    description = "Explains ML withdrawal-risk predictions and their contributing factors."

    def run(self, state: AgentState) -> dict[str, Any]:
        student_id = state.get("student_id")
        if student_id is None:
            highest = (
                self.tools.predictions.highest_risk(limit=5)
                if self.tools.predictions.available
                else []
            )
            summary = (
                "Highest-risk enrollments from the trained model: "
                + (
                    ", ".join(
                        f"{item['enrollment_id']} ({item['probability_withdrawn']:.1%})"
                        for item in highest
                        if item.get("probability_withdrawn") is not None
                    )
                    or "no scored predictions available."
                )
            )
            return {
                "agent_outputs": {
                    self.name: {
                        "agent": self.name,
                        "scope": "institution",
                        "predictions": highest,
                        "summary": summary,
                        "source": "trained_ml_model",
                    }
                },
                "evidence": {"highest_risk": highest},
            }

        if not self.tools.predictions.available:
            return {
                "agent_outputs": {
                    self.name: {
                        "agent": self.name,
                        "student_id": student_id,
                        "available": False,
                        "summary": (
                            "The ML risk model is not available in this deployment. "
                            "No probability is reported; rule-based risk bands remain available."
                        ),
                    }
                },
                "errors": ["dropout_risk: model unavailable"],
            }

        predictions = self.tools.get_risk_prediction(int(student_id))
        if not predictions:
            return {
                "agent_outputs": {
                    self.name: {
                        "agent": self.name,
                        "student_id": student_id,
                        "available": False,
                        "summary": (
                            f"No day-60 feature rows exist for student {student_id}, "
                            "so no ML probability can be reported."
                        ),
                    }
                }
            }

        top = max(predictions, key=lambda p: p["probability_withdrawn"])
        factors = top.get("top_factors", [])[:3]
        factor_text = ", ".join(
            f"{factor['feature']} ({factor['direction'].replace('_', ' ')})"
            for factor in factors
        )
        summary = (
            f"ML withdrawal risk at the day-60 cutoff: {top['probability_withdrawn']:.1%} "
            f"({top['risk_band']} band) for {top['module']} {top['presentation']}. "
            f"Model: {top['model_type']} v{top['model_version']}. "
            + (f"Main contributing factors: {factor_text}. " if factor_text else "")
            + "This is a statistical estimate for decision support, not a judgment about the student."
        )
        return {
            "agent_outputs": {
                self.name: {
                    "agent": self.name,
                    "student_id": student_id,
                    "predictions": predictions,
                    "highest_probability": top["probability_withdrawn"],
                    "risk_band": top["risk_band"],
                    "top_factors": factors,
                    "summary": summary,
                    "source": "trained_ml_model",
                    "distinction": (
                        "This is a prospective risk estimate at day 60, not a historical outcome."
                    ),
                }
            },
            "evidence": {"risk_predictions": predictions},
            "citations": [
                {
                    "title": "Dropout-risk model metadata",
                    "source": "ml/models/dropout_risk_metadata.json",
                    "category": "ml",
                }
            ],
        }
