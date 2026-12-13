"""Typed state shared by every node in the LangGraph workflow."""

from __future__ import annotations

from typing import Any, TypedDict


class AgentState(TypedDict, total=False):
    request: str
    mode: str
    intent: str
    student_id: int | None
    module: str | None
    presentation: str | None
    forced_agents: list[str]
    route: list[str]
    current_agent: str
    completed_agents: list[str]
    evidence: dict[str, Any]
    agent_outputs: dict[str, Any]
    citations: list[dict[str, Any]]
    errors: list[str]
    retries: int
    requires_human_review: bool
    pending_action: dict[str, Any] | None
    approval: dict[str, Any] | None
    final_answer: str
    thread_id: str
