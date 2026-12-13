"""Pydantic schemas for the EduFlow API."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field


# ---------------------------------------------------------------------- auth
class LoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=6, max_length=128)


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    email: EmailStr
    full_name: str
    role: str
    is_active: bool


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in_minutes: int
    user: UserOut


# ------------------------------------------------------------------ students
class PaginatedStudents(BaseModel):
    items: list[dict[str, Any]]
    page: int
    page_size: int
    total: int
    pages: int
    filters: dict[str, Any]


# -------------------------------------------------------------------- agents
class ChatRequest(BaseModel):
    message: str = Field(min_length=2, max_length=8000)
    student_id: int | None = Field(default=None, ge=1)
    session_id: str | None = None


class AgentExecuteRequest(BaseModel):
    agent: Literal[
        "student_success",
        "academic_performance",
        "dropout_risk",
        "academic_advisor",
        "reporting",
        "knowledge",
    ]
    request: str = Field(default="", max_length=8000)
    student_id: int | None = Field(default=None, ge=1)


class AgentResponse(BaseModel):
    thread_id: str
    status: str
    intent: str | None = None
    final_answer: str | None = None
    agent_outputs: dict[str, Any] = Field(default_factory=dict)
    citations: list[dict[str, Any]] = Field(default_factory=list)
    errors: list[str] = Field(default_factory=list)
    requires_human_review: bool = False
    pending_action: dict[str, Any] | None = None
    approval: dict[str, Any] | None = None
    llm_provider: str | None = None
    session_id: str | None = None


# ----------------------------------------------------------------- workflows
class EarlyWarningRequest(BaseModel):
    student_id: int | None = Field(default=None, ge=1)
    module: str | None = None
    limit: int = Field(default=3, ge=1, le=20)
    idempotency_key: str | None = Field(default=None, max_length=128)


class PerformanceAnalysisRequest(BaseModel):
    student_id: int = Field(ge=1)
    focus: str = Field(default="overall performance", max_length=500)
    idempotency_key: str | None = None


class StudentSupportRequest(BaseModel):
    student_id: int = Field(ge=1)
    reason: str = Field(default="Advisor-initiated support", max_length=500)
    idempotency_key: str | None = None


class InstitutionalReportRequest(BaseModel):
    report_type: Literal[
        "institutional", "academic_performance", "dropout_risk"
    ] = "institutional"
    format: Literal["csv", "pdf"] = "pdf"
    title: str | None = None
    idempotency_key: str | None = None


# --------------------------------------------------------------------- cases
class CaseOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    student_id: int
    module: str
    presentation: str
    risk_score: float
    risk_band: str
    priority: str
    status: str
    summary: str
    evidence: dict[str, Any]
    recommendation: str
    communication_draft: str
    decision: str | None
    decision_notes: str | None
    reviewed_by: str | None
    reviewed_at: datetime | None
    created_at: datetime
    updated_at: datetime


class CaseReviewRequest(BaseModel):
    decision: Literal["approved", "rejected"]
    notes: str = Field(default="", max_length=4000)


# ------------------------------------------------------------------- reports
class ReportGenerateRequest(BaseModel):
    report_type: Literal[
        "institutional", "academic_performance", "dropout_risk", "student"
    ]
    format: Literal["csv", "pdf"] = "pdf"
    parameters: dict[str, Any] = Field(default_factory=dict)
    title: str | None = None


class ReportOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    title: str
    report_type: str
    format: str
    status: str
    summary: str
    parameters: dict[str, Any]
    created_at: datetime


# --------------------------------------------------------------------- misc
class WorkflowResponse(BaseModel):
    workflow: str
    run_id: str
    idempotent_replay: bool
    status: str
    thread_id: str | None = None
    case: CaseOut | None = None
    report: ReportOut | None = None
    result: dict[str, Any] = Field(default_factory=dict)


class ErrorDetail(BaseModel):
    code: str
    message: str
    details: Any | None = None


class ErrorResponse(BaseModel):
    error: ErrorDetail
