"""Generic target-profile domain for onboarding prerequisites.

A TargetProfile describes the job-search preferences supplied by a user during
onboarding. The compatibility default is explicit so callers can distinguish a
legacy fallback from a real configured profile.

Commercial/beta mode: callers must call ``require_complete_profile`` before
executing any search, scoring, or workflow step.  Flows that receive a
COMPATIBILITY_DEFAULT profile must raise ``ProfileRequiredError`` rather than
silently using Toulouse/AI/Data assumptions.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any


class ProfileRequiredError(ValueError):
    """Raised when a complete TargetProfile is required but not available.

    Returned as HTTP 422 with error_code=TARGET_PROFILE_REQUIRED on API routes.
    Workflow/internal callers should return a skipped result with
    reason="target_profile_required".
    """

    error_code: str = "TARGET_PROFILE_REQUIRED"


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


# COMPATIBILITY_DEFAULT is a named placeholder for legacy code paths that do not
# yet receive a real TargetProfile.  It must NOT be used as a product default.
# Product flows must call require_complete_profile() before any search/scoring.
# Demo/dev/test code may use it explicitly by name.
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
    """Build a TargetProfile from raw onboarding data.

    Returns COMPATIBILITY_DEFAULT when data is absent or incomplete.
    Callers in product/beta mode must call require_complete_profile() on the
    result before executing any search, scoring, or workflow step.
    """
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


def require_complete_profile(profile: TargetProfile) -> None:
    """Raise ProfileRequiredError if profile is a compat-default placeholder.

    Call this at the entry point of any product flow (search, scoring, source
    discovery, workflow) before using the profile to drive behavior.  This
    prevents silent fallback to Toulouse/AI/Data defaults in beta/commercial mode.
    """
    if profile.is_compat_default:
        raise ProfileRequiredError(
            "A complete target profile is required for this operation. "
            "Complete the onboarding wizard to set your job-search preferences."
        )


def scoring_args_from_profile(
    profile: TargetProfile,
) -> tuple[tuple[str, ...] | None, tuple[str, ...] | None]:
    """Translate a TargetProfile into ``score_job_opening``'s profile-driven args.

    Returns ``(target_roles, target_locations)``. The COMPATIBILITY_DEFAULT
    placeholder degrades to ``(None, None)`` — its hardcoded
    python-developer/data-engineer/Toulouse vocabulary must never reach the
    scorer as if it were the user's real preference; ``(None, None)`` keeps
    the scorer in its generic, profile-agnostic mode instead.
    """
    if profile.is_compat_default:
        return None, None
    return (profile.target_roles or None), (profile.target_locations or None)


def summarize_target_profile(profile: TargetProfile) -> dict[str, Any]:
    """Build safe, non-sensitive metadata describing which profile drove a result.

    Includes only ``target_roles``/``target_locations``/``target_countries``/
    ``remote_policy`` and the compat-default flag — never CV text, contact
    details, or any other private profile data. Suitable for embedding in
    workflow reports and exports to show which profile drove a run.
    """
    return {
        "target_roles": list(profile.target_roles),
        "target_locations": list(profile.target_locations),
        "target_countries": list(profile.target_countries),
        "remote_policy": profile.remote_policy,
        "is_compat_default": profile.is_compat_default,
    }
