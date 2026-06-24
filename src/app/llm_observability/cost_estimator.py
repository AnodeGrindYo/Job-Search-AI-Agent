"""Cost estimation for LLM observability reports."""

from __future__ import annotations

from app.usage.pricing import estimate_cost_usd


def estimate_llm_cost_usd(model: str, prompt_tokens: int, completion_tokens: int) -> float | None:
    """Return configured real cost, or None when no verified profile is selected."""
    return estimate_cost_usd(model, prompt_tokens, completion_tokens)
