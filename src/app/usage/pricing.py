"""Real cost profiles for LLM usage.

Token consumption is measured by FastJob. Money is only calculated when an
explicit cost profile is selected. There is no silent default estimate.
"""
from __future__ import annotations

import os
from dataclasses import asdict, dataclass
from typing import Any


@dataclass(frozen=True)
class TokenCostProfile:
    id: str
    label: str
    provider: str
    model_label: str
    currency: str
    input_per_1m: float
    output_per_1m: float
    source_url: str
    checked_at: str
    notes: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


NO_COST_PROFILE = "none"


REAL_COST_PROFILES: dict[str, TokenCostProfile] = {
    "mistral_large_official_2026_06_24": TokenCostProfile(
        id="mistral_large_official_2026_06_24",
        label="Mistral Large official API pricing",
        provider="Mistral AI",
        model_label="Mistral Large",
        currency="USD",
        input_per_1m=2.0,
        output_per_1m=6.0,
        source_url="https://mistral.ai/pricing/",
        checked_at="2026-06-24",
        notes="Official Mistral pricing page states pricing per million input and output tokens.",
    ),
    "scaleway_generative_apis_beta_2026_06_24": TokenCostProfile(
        id="scaleway_generative_apis_beta_2026_06_24",
        label="Scaleway Generative APIs beta",
        provider="Scaleway",
        model_label="Generative APIs beta",
        currency="EUR",
        input_per_1m=0.0,
        output_per_1m=0.0,
        source_url="https://www.scaleway.com/en/generative-apis/",
        checked_at="2026-06-24",
        notes="Official Scaleway page says the beta is free and GA will be pay-per-token.",
    ),
}


def active_cost_profile_id() -> str:
    value = os.environ.get("FASTJOBCRAWLER_LLM_COST_PROFILE", "").strip()
    return value or NO_COST_PROFILE


def get_cost_profile(profile_id: str | None = None) -> TokenCostProfile | None:
    resolved = profile_id or active_cost_profile_id()
    if resolved == NO_COST_PROFILE:
        return None
    return REAL_COST_PROFILES.get(resolved)


def list_cost_profiles() -> list[dict[str, Any]]:
    return [
        {
            "id": NO_COST_PROFILE,
            "label": "No cost calculation",
            "provider": "none",
            "model_label": "not selected",
            "currency": None,
            "input_per_1m": None,
            "output_per_1m": None,
            "source_url": None,
            "checked_at": None,
            "notes": "Use this when no verified pricing profile applies.",
        },
        *[profile.to_dict() for profile in REAL_COST_PROFILES.values()],
    ]


def estimate_cost_usd(
    model: str,
    prompt_tokens: int,
    completion_tokens: int,
    *,
    profile_id: str | None = None,
) -> float | None:
    """Return cost only for an explicitly selected verified USD profile."""
    profile = get_cost_profile(profile_id)
    if profile is None or profile.currency != "USD":
        return None
    cost = (
        int(prompt_tokens) / 1_000_000 * profile.input_per_1m
        + int(completion_tokens) / 1_000_000 * profile.output_per_1m
    )
    return round(cost, 6)


def estimate_cost(
    prompt_tokens: int,
    completion_tokens: int,
    *,
    profile_id: str | None = None,
) -> dict[str, Any]:
    """Return a transparent cost result with the profile and status."""
    profile = get_cost_profile(profile_id)
    if profile is None:
        return {
            "status": "not_configured",
            "cost": None,
            "currency": None,
            "profile": None,
            "message": "No verified LLM cost profile is selected.",
        }
    cost = (
        int(prompt_tokens) / 1_000_000 * profile.input_per_1m
        + int(completion_tokens) / 1_000_000 * profile.output_per_1m
    )
    return {
        "status": "calculated",
        "cost": round(cost, 6),
        "currency": profile.currency,
        "profile": profile.to_dict(),
        "message": "Cost is calculated from the selected verified pricing profile.",
    }
