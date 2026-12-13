"""Reporting Agent: institutional and course-level summaries."""

from __future__ import annotations

from typing import Any

from app.agents.base import BaseAgent
from app.orchestration.state import AgentState


class ReportingAgent(BaseAgent):
    name = "reporting"
    description = "Summarizes institutional indicators and course comparisons."

    def run(self, state: AgentState) -> dict[str, Any]:
        overview = self.tools.get_institutional_overview()
        totals = overview["totals"]
        courses = overview["courses"]
        highest = (
            max(courses, key=lambda c: c["withdrawal_rate"]) if courses else None
        )
        lowest = (
            min(courses, key=lambda c: c["withdrawal_rate"]) if courses else None
        )
        executive = (
            f"{totals['enrollments']:,} enrollments across {totals['unique_students']:,} students, "
            f"{totals['modules']} modules and {totals['presentations']} module presentations. "
            f"Average weighted score: {overview['average_academic_performance']}. "
            f"Historical withdrawal rate: {overview['historical_withdrawal_rate']:.1%}. "
            f"{overview['students_requiring_attention']:,} enrollments fall in the high rule-based risk band."
        )
        comparison = []
        if highest and lowest:
            comparison = [
                {
                    "code_module": highest["code_module"],
                    "code_presentation": highest["code_presentation"],
                    "withdrawal_rate": round(float(highest["withdrawal_rate"]), 4),
                    "label": "highest historical withdrawal rate",
                },
                {
                    "code_module": lowest["code_module"],
                    "code_presentation": lowest["code_presentation"],
                    "withdrawal_rate": round(float(lowest["withdrawal_rate"]), 4),
                    "label": "lowest historical withdrawal rate",
                },
            ]
        return {
            "agent_outputs": {
                self.name: {
                    "agent": self.name,
                    "executive_summary": executive,
                    "course_comparison": comparison,
                    "risk_distribution": overview["risk_distribution"],
                    "totals": totals,
                    "summary": executive,
                    "note": (
                        "Historical outcomes describe past OULAD cohorts; they are not "
                        "live institutional metrics."
                    ),
                }
            },
            "evidence": {"institutional_overview": overview},
            "citations": [
                {
                    "title": "EduFlow institutional analytics",
                    "source": "data/gold/course_performance.parquet",
                    "category": "analytics",
                }
            ],
        }
