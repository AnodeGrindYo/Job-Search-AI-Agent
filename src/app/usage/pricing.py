"""Estimated token pricing for the FastJob cost model.

Local Ollama inference has no per-token invoice, so these rates are an
*estimate* of the equivalent hosted cost (USD per 1M tokens), used to reason
about a sustainable price per user. They are intentionally configurable and
conservative; treat the resulting figures as planning estimates, not bills.
"""
from __future__ import annotations

# USD per 1,000,000 tokens. Default applies to any model not listed.
DEFAULT_RATE = {"input": 0.20, "output": 0.60}

MODEL_RATES: dict[str, dict[str, float]] = {
    # qwen3 family (primary local direction) — cheap small model estimate.
    "qwen3:8b": {"input": 0.18, "output": 0.54},
    "qwen3.5": {"input": 0.20, "output": 0.60},
    # nemotron secondary direction — larger model estimate.
    "nemotron-cascade-2-30b-a3b": {"input": 0.45, "output": 1.35},
}


def rate_for_model(model: str) -> dict[str, float]:
    return MODEL_RATES.get(model.lower(), DEFAULT_RATE)


def estimate_cost_usd(model: str, prompt_tokens: int, completion_tokens: int) -> float:
    """Estimated USD cost for one model call."""
    rate = rate_for_model(model)
    cost = (
        prompt_tokens / 1_000_000 * rate["input"]
        + completion_tokens / 1_000_000 * rate["output"]
    )
    return round(cost, 6)
