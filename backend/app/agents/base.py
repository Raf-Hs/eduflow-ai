"""Base agent contract."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any

from app.orchestration.llm import LLMClient
from app.orchestration.state import AgentState
from app.tools.academic_tools import AcademicTools


class BaseAgent(ABC):
    name: str = "base"
    description: str = ""

    def __init__(self, tools: AcademicTools, llm: LLMClient) -> None:
        self.tools = tools
        self.llm = llm

    @abstractmethod
    def run(self, state: AgentState) -> dict[str, Any]:
        """Execute the agent and return a partial state update."""

    def narrative(self, fallback: str, prompt: str, schema: dict[str, Any] | None = None) -> str:
        """Use the LLM when configured, else the deterministic fallback text."""
        if not self.llm.available:
            return fallback
        text = self.llm.complete(
            system=(
                "You are a careful academic-support analyst. Use only the evidence "
                "provided. Never invent probabilities, people or policies. Never "
                "recommend punitive or exclusionary action."
            ),
            user=prompt,
            schema=schema,
        )
        return text.strip() or fallback
