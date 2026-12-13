"""Academic Performance Agent: assessment analysis and course comparison."""

from __future__ import annotations

from typing import Any

from app.agents.base import BaseAgent
from app.orchestration.state import AgentState


class AcademicPerformanceAgent(BaseAgent):
    name = "academic_performance"
    description = "Analyzes assessment results and compares them with course-level statistics."

    def run(self, state: AgentState) -> dict[str, Any]:
        student_id = state.get("student_id")
        if student_id is None:
            return {
                "agent_outputs": {
                    self.name: {
                        "agent": self.name,
                        "error": "student_required",
                        "summary": "A student id is required for assessment-level analysis.",
                    }
                }
            }
        performance = self.tools.get_student_performance(int(student_id))
        if not performance:
            return {
                "agent_outputs": {
                    self.name: {
                        "agent": self.name,
                        "student_id": student_id,
                        "error": "no_performance_records",
                        "summary": f"No assessment records for student {student_id}.",
                    }
                },
                "errors": [f"academic_performance: no records for {student_id}"],
            }

        course_stats = {
            (c["code_module"], c["code_presentation"]): c
            for c in self.tools.get_course_stats()
        }
        findings: list[str] = []
        comparisons: list[dict[str, Any]] = []
        for row in performance["performance"]:
            module = row["code_module"]
            presentation = row["code_presentation"]
            course = course_stats.get((module, presentation), {})
            mean = row.get("mean_score")
            course_mean = course.get("mean_weighted_score")
            gap = (
                round(float(mean) - float(course_mean), 2)
                if mean is not None and course_mean is not None
                else None
            )
            comparisons.append(
                {
                    "module": module,
                    "presentation": presentation,
                    "student_mean_score": mean,
                    "course_mean_weighted_score": course_mean,
                    "gap": gap,
                    "failed_assessments": row.get("failed_assessments"),
                    "assessments_submitted": row.get("assessments_submitted"),
                }
            )
            if gap is not None and gap < -10:
                findings.append(f"{module} {presentation}: mean score {gap:.1f} points below course average")
            if (row.get("failed_assessments") or 0) > 0:
                findings.append(f"{module} {presentation}: {row['failed_assessments']} failed assessment(s)")
            if row.get("std_score") is not None and row["std_score"] > 20:
                findings.append(f"{module} {presentation}: high score variability (std {row['std_score']:.1f})")

        summary = (
            f"Reviewed {len(performance['performance'])} enrollment(s) for student {student_id}. "
            + (f"{len(findings)} performance concern(s) identified." if findings else "Performance is broadly consistent with course norms.")
        )
        return {
            "agent_outputs": {
                self.name: {
                    "agent": self.name,
                    "student_id": student_id,
                    "comparisons": comparisons,
                    "findings": findings,
                    "summary": summary,
                    "evidence_source": "Gold layer + assessment statistics",
                }
            },
            "evidence": {"student_performance": performance, "performance_comparisons": comparisons},
            "citations": [
                {
                    "title": "EduFlow assessment analytics",
                    "source": "data/gold/student_performance.parquet",
                    "category": "analytics",
                }
            ],
        }
