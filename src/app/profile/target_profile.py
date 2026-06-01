"""Generic target-profile domain for onboarding prerequisites.

A TargetProfile describes the job-search preferences supplied by a user during
onboarding. The compatibility default is explicit so callers can distinguish a
legacy fallback from a real configured profile.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any


REMOTE_POLICIES = frozenset(
    {
        "no_remote",
        "hybrid",
        "remote_ok",
        "remote_preferred",
        "remote_only",
        "any",
    }
)


@dataclass(frozen=True)
class TargetProfile:
    """Immutable description of a user's job-search preferences."""

    display_name: str = "User"
    target_roles: tuple[str, ...] = ()
    target_locations: tuple[str, ...] = ()
    target_countries: tuple[str, ...] = ()
    remote_policy: str = "any"
    is_compat_default: bool = False


COMPATIBILITY_DEFAULT = TargetProfile(
    display_name="[compat-default]",
    target_roles=(
        "python developer",
        "data engineer",
        "backend developer",
        "software engineer",
    ),
    target_locations=("toulouse",),
    target_countries=("fr",),
    remote_policy="remote_ok",
    is_compat_default=True,
)


def _to_lower_tuple(value: Any) -> tuple[str, ...]:
    """Convert a string, list, tuple, or JSON array string to lowercase values."""
    if value is None:
        return ()
    if isinstance(value, str):
        text = value.strip()
        if not text:
            return ()
        if text.startswith("["):
            try:
                parsed = json.loads(text)
            except (json.JSONDecodeError, TypeError):
                parsed = None
            if isinstance(parsed, list):
                return tuple(str(item).strip().lower() for item in parsed if str(item).strip())
        return (text.lower(),)
    if isinstance(value, (list, tuple)):
        return tuple(str(item).strip().lower() for item in value if str(item).strip())
    text = str(value).strip()
    return (text.lower(),) if text else ()


def _coerce_remote_policy(value: Any) -> str:
    if not value:
        return "any"
    normalized = str(value).strip().lower()
    aliases = {
        "full": "remote_only",
        "full_remote": "remote_only",
        "remote": "remote_ok",
        "hybrid_or_remote": "remote_ok",
        "partial": "hybrid",
        "none": "no_remote",
        "on_site": "no_remote",
        "onsite": "no_remote",
        "worldwide": "remote_only",
    }
    normalized = aliases.get(normalized, normalized)
    return normalized if normalized in REMOTE_POLICIES else "any"


def normalize_profile(raw: dict[str, Any] | None) -> TargetProfile:
    """Build a TargetProfile from raw onboarding data."""
    if not raw:
        return COMPATIBILITY_DEFAULT

    target_roles = _to_lower_tuple(raw.get("target_roles"))
    target_locations = _to_lower_tuple(raw.get("target_locations"))
    target_countries = _to_lower_tuple(raw.get("target_countries"))

    if not (target_roles or target_locations or target_countries):
        return COMPATIBILITY_DEFAULT

    return TargetProfile(
        display_name=str(raw.get("display_name") or "User").strip(),
        target_roles=target_roles,
        target_locations=target_locations,
        target_countries=target_countries,
        remote_policy=_coerce_remote_policy(raw.get("remote_policy")),
        is_compat_default=False,
    )
