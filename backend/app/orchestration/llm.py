"""LLM access with a documented local fallback.

When ``OPENAI_API_KEY`` is configured, agents may use OpenAI for narrative
synthesis and intent classification. Without a key (or if a call fails), agents
use deterministic, evidence-based templates. Agents never rely on the LLM for
numbers: risk probabilities come from the ML prediction service and analytics
from the Gold layer.
"""

from __future__ import annotations

import json
from typing import Any

from app.core.config import settings
from app.core.logging import get_logger

logger = get_logger(__name__)


class LLMClient:
    def __init__(self) -> None:
        self._client: Any = None
        self.provider = "local-deterministic"
        if settings.openai_api_key:
            try:
                from openai import OpenAI

                self._client = OpenAI(api_key=settings.openai_api_key)
                self.provider = "openai"
            except Exception as exc:  # pragma: no cover - env dependent
                logger.warning("OpenAI client unavailable, using local fallback: %s", exc)

    @property
    def available(self) -> bool:
        return self._client is not None

    def complete(
        self,
        system: str,
        user: str,
        schema: dict[str, Any] | None = None,
        temperature: float = 0.1,
    ) -> str:
        """Return model text, or an empty string when the LLM is unavailable."""
        if not self._client:
            return ""
        try:
            kwargs: dict[str, Any] = {
                "model": settings.openai_model,
                "messages": [
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ],
                "temperature": temperature,
            }
            if schema:
                kwargs["response_format"] = {
                    "type": "json_schema",
                    "json_schema": {"name": "agent_output", "schema": schema, "strict": False},
                }
            response = self._client.chat.completions.create(**kwargs)
            return response.choices[0].message.content or ""
        except Exception as exc:  # pragma: no cover - network dependent
            logger.warning("LLM call failed, falling back to deterministic output: %s", exc)
            return ""

    def complete_json(
        self, system: str, user: str, schema: dict[str, Any]
    ) -> dict[str, Any] | None:
        raw = self.complete(system, user, schema=schema)
        if not raw:
            return None
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            return None


def get_llm() -> LLMClient:
    return LLMClient()
