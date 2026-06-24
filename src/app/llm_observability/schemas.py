"""Dataclasses used by the LLM observability layer."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any, Literal

IntegrationStatus = Literal["configured", "disabled", "degraded"]


@dataclass(frozen=True)
class LLMCallRecord:
    """Sanitized per-call observability record."""

    user_id: int | None
    model: str
    provider: str
    operation: str | None
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int
    estimated_cost_usd: float | None
    latency_ms: int | None = None
    time_to_first_token_ms: int | None = None
    status: str = "ok"
    error_class: str | None = None
    error_summary: str | None = None
    prompt_name: str | None = None
    prompt_version: str | None = None
    correlation_id: str | None = None
    is_synthetic: bool = False

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class PromptVersionRecord:
    """Prompt version metadata without raw prompt text."""

    name: str
    version: str
    description: str | None = None
    active: bool = True
    metadata: dict[str, Any] | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class PromptEvaluationRecord:
    """Prompt or answer evaluation result."""

    prompt_name: str
    prompt_version: str | None
    evaluator: str
    score: float
    label: str
    notes: str | None = None
    metadata: dict[str, Any] | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class ObservabilityIntegration:
    """Runtime status for an optional self-hosted observability integration."""

    key: str
    label: str
    status: IntegrationStatus
    reason: str
    url: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
