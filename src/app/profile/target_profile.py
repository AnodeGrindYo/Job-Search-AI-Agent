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
import re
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
    excluded_roles: tuple[str, ...] = ()
    required_skills: tuple[str, ...] = ()
    target_industries: tuple[str, ...] = ()
    target_locations: tuple[str, ...] = ()
    target_countries: tuple[str, ...] = ()
    location_area_patterns: tuple[str, ...] = ()
    remote_policy: str = "any"
    contract_types: tuple[str, ...] = ()
    min_salary: float | None = None
    salary_currency: str = "EUR"
    preferred_languages: tuple[str, ...] = ()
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
        "devops",
    ),
    excluded_roles=("sales", "rh"),
    required_skills=("python", "sql"),
    target_industries=("tech", "ai", "data"),
    target_locations=("toulouse",),
    target_countries=("fr",),
    location_area_patterns=(r"\b(toulouse|blagnac|colomiers|haute-garonne|31)\b",),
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


def _coerce_float(value: Any) -> float | None:
    if value in (None, ""):
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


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
        excluded_roles=_to_lower_tuple(raw.get("excluded_roles")),
        required_skills=_to_lower_tuple(raw.get("required_skills")),
        target_industries=_to_lower_tuple(raw.get("target_industries")),
        target_locations=target_locations,
        target_countries=target_countries,
        location_area_patterns=_to_lower_tuple(raw.get("location_area_patterns")),
        remote_policy=_coerce_remote_policy(raw.get("remote_policy")),
        contract_types=_to_lower_tuple(raw.get("contract_types")),
        min_salary=_coerce_float(raw.get("min_salary")),
        salary_currency=str(raw.get("salary_currency") or "EUR").strip().upper() or "EUR",
        preferred_languages=_to_lower_tuple(raw.get("preferred_languages")),
        is_compat_default=False,
    )


def matches_target_role(title: str | None, profile: TargetProfile) -> bool:
    """Return whether an opening title matches one of the profile target roles."""
    text = (title or "").lower()
    if not text:
        return False
    return any(role in text for role in profile.target_roles)


def matches_excluded_role(title: str | None, profile: TargetProfile) -> bool:
    """Return whether an opening title matches one of the profile excluded roles."""
    text = (title or "").lower()
    if not text:
        return False
    return any(role in text for role in profile.excluded_roles)


def _is_full_remote(remote_status: str | None) -> bool:
    return (remote_status or "").strip().lower() in {
        "full",
        "full_remote",
        "remote",
        "remote_only",
        "worldwide",
    }


def is_location_acceptable(
    location_text: str | None,
    remote_status: str | None,
    profile: TargetProfile,
) -> tuple[bool, str | None]:
    """Check whether a job location is compatible with the target profile."""
    remote_is_full = _is_full_remote(remote_status)
    if remote_is_full:
        if profile.remote_policy == "no_remote":
            return False, "Full remote is excluded by the target profile."
        return True, None

    text = (location_text or "").strip().lower()
    if not text:
        return True, None

    constraints = profile.target_locations or profile.location_area_patterns
    if not constraints:
        return True, None

    if any(location in text for location in profile.target_locations):
        return True, None

    for pattern in profile.location_area_patterns:
        try:
            if re.search(pattern, text, flags=re.IGNORECASE):
                return True, None
        except re.error:
            if pattern in text:
                return True, None

    expected = ", ".join(profile.target_locations or profile.location_area_patterns)
    return False, f"Location does not match target area: {expected}."


def location_area_regex(profile: TargetProfile) -> re.Pattern[str] | None:
    """Build a compiled regex for a profile's location area constraints."""
    patterns: list[str] = []
    for pattern in profile.location_area_patterns:
        if pattern:
            patterns.append(f"(?:{pattern})")
    for location in profile.target_locations:
        if location:
            patterns.append(r"\b" + re.escape(location) + r"\b")
    if not patterns:
        return None
    try:
        return re.compile("|".join(patterns), re.IGNORECASE)
    except re.error:
        escaped = [re.escape(pattern) for pattern in patterns if pattern]
        return re.compile("|".join(escaped), re.IGNORECASE) if escaped else None


def profile_to_dict(profile: TargetProfile) -> dict[str, Any]:
    """Serialize a TargetProfile to a JSON-friendly dict."""
    return {
        "display_name": profile.display_name,
        "target_roles": list(profile.target_roles),
        "excluded_roles": list(profile.excluded_roles),
        "required_skills": list(profile.required_skills),
        "target_industries": list(profile.target_industries),
        "target_locations": list(profile.target_locations),
        "target_countries": list(profile.target_countries),
        "location_area_patterns": list(profile.location_area_patterns),
        "remote_policy": profile.remote_policy,
        "contract_types": list(profile.contract_types),
        "min_salary": profile.min_salary,
        "salary_currency": profile.salary_currency,
        "preferred_languages": list(profile.preferred_languages),
        "is_compat_default": profile.is_compat_default,
    }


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
