"""Tool layer with explicit permission boundaries.

Every tool declares whether it reads data or changes state. Agents may call
read-only tools freely; state-changing tools (creating cases, generating
reports) require the invoking user to hold the matching permission and are
always audited by the workflow layer.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from sqlalchemy.orm import Session

from app.models import User
from app.security.rbac import has_permission
from app.services.data_catalog import DataCatalog
from app.services.prediction import PredictionService
from app.services.rag import retrieve


@dataclass
class ToolSpec:
    name: str
    description: str
    permission: str
    mutating: bool
    handler: Callable[..., Any]
    tags: list[str] = field(default_factory=list)


class ToolPermissionError(PermissionError):
    pass


class AcademicTools:
    """Read-only academic tools plus gated report generation."""

    def __init__(self, db: Session, actor: User | None = None) -> None:
        self.db = db
        self.actor = actor
        self.catalog = DataCatalog()
        self.predictions = PredictionService()
        self.registry: dict[str, ToolSpec] = {
            "get_student_profile": ToolSpec(
                "get_student_profile",
                "Retrieve a student's enrollment, performance and engagement profile.",
                "students:read",
                False,
                self.get_student_profile,
                ["academics"],
            ),
            "get_student_performance": ToolSpec(
                "get_student_performance",
                "Retrieve assessment-level performance for a student.",
                "students:read",
                False,
                self.get_student_performance,
                ["academics"],
            ),
            "get_risk_prediction": ToolSpec(
                "get_risk_prediction",
                "Get ML-predicted withdrawal risk and SHAP factors for a student.",
                "students:read",
                False,
                self.get_risk_prediction,
                ["ml"],
            ),
            "get_course_stats": ToolSpec(
                "get_course_stats",
                "Retrieve module/presentation level statistics.",
                "analytics:read",
                False,
                self.get_course_stats,
                ["analytics"],
            ),
            "get_institutional_overview": ToolSpec(
                "get_institutional_overview",
                "Retrieve institution-wide academic indicators.",
                "dashboard:read",
                False,
                self.get_institutional_overview,
                ["analytics"],
            ),
            "list_students_at_risk": ToolSpec(
                "list_students_at_risk",
                "List students ranked by rule-based academic risk.",
                "students:read",
                False,
                self.list_students_at_risk,
                ["academics"],
            ),
            "retrieve_knowledge": ToolSpec(
                "retrieve_knowledge",
                "Search the academic knowledge base (RAG) with source attribution.",
                "agents:use",
                False,
                self.retrieve_knowledge,
                ["knowledge"],
            ),
        }

    # ------------------------------------------------------------- guard rails
    def check_permission(self, tool_name: str) -> None:
        spec = self.registry[tool_name]
        if self.actor is not None and not has_permission(self.actor.role, spec.permission):
            raise ToolPermissionError(
                f"Role '{self.actor.role}' is not allowed to call tool '{tool_name}'"
            )

    def call(self, tool_name: str, **kwargs: Any) -> Any:
        self.check_permission(tool_name)
        return self.registry[tool_name].handler(**kwargs)

    def describe(self) -> list[dict[str, Any]]:
        return [
            {
                "name": spec.name,
                "description": spec.description,
                "permission": spec.permission,
                "mutating": spec.mutating,
                "tags": spec.tags,
            }
            for spec in self.registry.values()
        ]

    # ------------------------------------------------------------------ tools
    def get_student_profile(self, student_id: int) -> dict[str, Any] | None:
        return self.catalog.student_detail(int(student_id))

    def get_student_performance(self, student_id: int) -> dict[str, Any] | None:
        return self.catalog.student_performance(int(student_id))

    def get_risk_prediction(self, student_id: int) -> list[dict[str, Any]]:
        if not self.predictions.available:
            return []
        return self.predictions.predict_student(int(student_id))

    def get_course_stats(self, module: str | None = None) -> list[dict[str, Any]]:
        return self.catalog.course_stats(module)

    def get_institutional_overview(self) -> dict[str, Any]:
        return self.catalog.overview()

    def list_students_at_risk(self, limit: int = 10) -> list[dict[str, Any]]:
        return self.catalog.students_at_risk(limit=limit)

    def retrieve_knowledge(self, query: str, top_k: int = 4) -> list[dict[str, Any]]:
        return retrieve(self.db, query, top_k=top_k)
