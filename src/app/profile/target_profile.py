"""Generic target-profile domain for FastJobCrawler.

A TargetProfile describes what a specific user is looking for:
roles, skills, geography, remote policy, contract preferences, etc.

The COMPATIBILITY_DEFAULT profile preserves the original hardcoded behaviour
(Toulouse / AI / Data / DevOps engineer) for local dev and existing data.
It is explicitly flagged so callers can distinguish "real user profile" from
"legacy compat shim".

Usage::

    from app.profile.target_profile import TargetProfile, COMPATIBILITY_DEFAULT, normalize_profile

    # Load from DB row (INIT-0131 will wire this properly)
    profile = normalize_profile(raw_dict)

    # Or use the compat shim explicitly
    profile = COMPATIBILITY_DEFAULT
    if profile.is_compat_default:
        # warn / log — real user has not configured their profile yet
        pass
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from typing import Any


# ---------------------------------------------------------------------------
# Remote policy
# ---------------------------------------------------------------------------

REMOTE_POLICIES = frozenset({
    "no_remote",       # présentiel uniquement
    "hybrid",          # hybride accepté
    "remote_ok",       # remote accepté mais pas exclusif
    "remote_preferred", # remote préféré
    "remote_only",     # full remote uniquement
    "any",             # pas de contrainte
})


# ---------------------------------------------------------------------------
# Contract types
# ---------------------------------------------------------------------------

CONTRACT_TYPES = frozenset({
    "cdi", "cdd", "freelance", "interim", "apprenticeship",
    "internship", "part_time", "full_time", "any",
})


# ---------------------------------------------------------------------------
# Seniority levels
# ---------------------------------------------------------------------------

SENIORITY_LEVELS = frozenset({
    "junior", "mid", "senior", "lead", "principal", "staff", "any",
})


# ---------------------------------------------------------------------------
# TargetProfile dataclass
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class TargetProfile:
    """Immutable description of a user's job-search preferences.

    All list fields are tuples so the object remains hashable.
    All text fields are stripped and lowercased for normalisation, except
    display_name which preserves original case.
    """

    # Identity / display
    display_name: str = "User"

    # Target roles — positive signals (any match → positive)
    target_roles: tuple[str, ...] = ()

    # Excluded roles — negative signals (any match → rejection)
    excluded_roles: tuple[str, ...] = ()

    # Skills — used for overlap scoring
    required_skills: tuple[str, ...] = ()
    nice_to_have_skills: tuple[str, ...] = ()

    # Geography — lowercase city names
    target_locations: tuple[str, ...] = ()

    # Extended metro area patterns for onsite/hybrid matching
    # Each entry is a regex pattern string (case-insensitive)
    location_area_patterns: tuple[str, ...] = ()

    # ISO 3166-1 alpha-2 country codes, lowercase
    target_countries: tuple[str, ...] = ()

    # Remote policy
    remote_policy: str = "any"

    # Contract types (subset of CONTRACT_TYPES)
    contract_types: tuple[str, ...] = ("any",)

    # Seniority (subset of SENIORITY_LEVELS)
    seniority: tuple[str, ...] = ("any",)

    # Salary
    min_salary: float | None = None
    max_salary: float | None = None
    salary_currency: str = "EUR"

    # Languages (ISO 639-1 codes or names)
    preferred_languages: tuple[str, ...] = ("fr",)

    # Industries / sectors — positive signals
    target_industries: tuple[str, ...] = ()

    # Industries / sectors — negative signals
    excluded_industries: tuple[str, ...] = ()

    # Company type preferences
    preferred_company_types: tuple[str, ...] = ()

    # Excluded companies / keywords
    blacklisted_companies: tuple[str, ...] = ()
    blacklisted_keywords: tuple[str, ...] = ()

    # Scoring weight overrides (0.0–1.0); None = use system default
    weight_title_match: float | None = None
    weight_location_match: float | None = None
    weight_skill_overlap: float | None = None

    # Compat flag — True only for the singleton backward-compat default
    is_compat_default: bool = False


# ---------------------------------------------------------------------------
# Compatibility/default profile (INIT-0125 shim)
# ---------------------------------------------------------------------------
# This is the ONLY place where Toulouse / AI / Data / DevOps is hardcoded.
# It must be used only when no real user profile exists, and it must
# disappear as soon as INIT-0131 (user accounts) is implemented.

COMPATIBILITY_DEFAULT = TargetProfile(
    display_name="[compat-default]",
    target_roles=(
        "python developer",
        "data engineer",
        "data scientist",
        "ml engineer",
        "machine learning engineer",
        "backend",
        "backend developer",
        "fullstack",
        "full-stack developer",
        "devops",
        "platform engineer",
        "sre",
        "software engineer",
        "développeur",
        "developpeur",
        "architect",
        "architecte",
    ),
    excluded_roles=(
        "commercial",
        "sales",
        "account manager",
        "comptable",
        "finance",
        "comptabilité",
        "accounting",
        "rh",
        "ressources humaines",
        "hr",
        "recruteur",
        "marketing",
        "seo",
        "sea",
        "growth",
        "designer",
        "ux",
        "ui",
        "graphiste",
        "chef de projet",
        "project manager",
        "po",
        "product owner",
        "support",
        "helpdesk",
        "technicien",
        "hotline",
        "stagiaire",
        "stage",
        "alternant",
        "alternance",
        "apprenti",
    ),
    required_skills=(
        "python", "fastapi", "django", "sql", "sqlite", "postgresql",
        "react", "typescript", "javascript", "docker", "kubernetes",
        "aws", "azure", "gcp", "linux", "api", "backend", "frontend",
        "data", "etl", "llm", "ai", "machine learning", "architecture",
        "security", "devops", "automation",
    ),
    target_locations=(
        "toulouse", "labège", "labege", "balma", "blagnac", "colomiers",
        "ramonville-saint-agne", "tournefeuille", "cugnaux", "basso cambo",
    ),
    location_area_patterns=(
        r"\b(toulouse|labège|labege|balma|blagnac|colomiers|ramonville"
        r"|tournefeuille|cugnaux|basso\s*cambo|castanet|saint[- ]orens"
        r"|aucamville|fenouillet|l['’]union|launaguet|muret|portet"
        r"|haute[- ]garonne|occitanie|31\d{3})\b",
    ),
    target_countries=("fr",),
    remote_policy="remote_ok",
    contract_types=("cdi",),
    seniority=("mid", "senior", "lead"),
    salary_currency="EUR",
    preferred_languages=("fr", "en"),
    target_industries=("tech", "ai", "data", "software", "devops", "cloud"),
    is_compat_default=True,
)


# ---------------------------------------------------------------------------
# Normalisation helpers
# ---------------------------------------------------------------------------

def _to_lower_tuple(value: Any) -> tuple[str, ...]:
    """Convert a string, list or JSON array to a lowercase tuple of strings."""
    if value is None:
        return ()
    if isinstance(value, str):
        text = value.strip()
        if not text:
            return ()
        if text.startswith("["):
            try:
                parsed = json.loads(text)
                if isinstance(parsed, list):
                    return tuple(str(v).strip().lower() for v in parsed if str(v).strip())
            except (json.JSONDecodeError, TypeError):
                pass
        return (text.lower(),)
    if isinstance(value, (list, tuple)):
        return tuple(str(v).strip().lower() for v in value if str(v).strip())
    return (str(value).strip().lower(),) if str(value).strip() else ()


def _coerce_remote_policy(value: Any) -> str:
    """Normalise a remote policy value to a known constant."""
    if not value:
        return "any"
    s = str(value).strip().lower()
    # common aliases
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
    s = aliases.get(s, s)
    return s if s in REMOTE_POLICIES else "any"


def normalize_profile(raw: dict[str, Any] | None) -> TargetProfile:
    """Build a TargetProfile from a raw dict (e.g. DB row or API payload).

    Returns COMPATIBILITY_DEFAULT when *raw* is None, empty, or lacks all
    meaningful fields — making the shim explicit rather than silent.
    """
    if not raw:
        return COMPATIBILITY_DEFAULT

    meaningful = (
        raw.get("target_roles")
        or raw.get("target_locations")
        or raw.get("target_countries")
        or raw.get("required_skills")
    )
    if not meaningful:
        return COMPATIBILITY_DEFAULT

    return TargetProfile(
        display_name=str(raw.get("display_name") or "User").strip(),
        target_roles=_to_lower_tuple(raw.get("target_roles")),
        excluded_roles=_to_lower_tuple(raw.get("excluded_roles")),
        required_skills=_to_lower_tuple(raw.get("required_skills")),
        nice_to_have_skills=_to_lower_tuple(raw.get("nice_to_have_skills")),
        target_locations=_to_lower_tuple(raw.get("target_locations")),
        location_area_patterns=tuple(
            str(p) for p in (raw.get("location_area_patterns") or []) if str(p).strip()
        ),
        target_countries=_to_lower_tuple(raw.get("target_countries")),
        remote_policy=_coerce_remote_policy(raw.get("remote_policy")),
        contract_types=_to_lower_tuple(raw.get("contract_types")) or ("any",),
        seniority=_to_lower_tuple(raw.get("seniority")) or ("any",),
        min_salary=raw.get("min_salary"),
        max_salary=raw.get("max_salary"),
        salary_currency=str(raw.get("salary_currency") or "EUR").strip().upper(),
        preferred_languages=_to_lower_tuple(raw.get("preferred_languages")) or ("fr",),
        target_industries=_to_lower_tuple(raw.get("target_industries")),
        excluded_industries=_to_lower_tuple(raw.get("excluded_industries")),
        preferred_company_types=_to_lower_tuple(raw.get("preferred_company_types")),
        blacklisted_companies=_to_lower_tuple(raw.get("blacklisted_companies")),
        blacklisted_keywords=_to_lower_tuple(raw.get("blacklisted_keywords")),
        weight_title_match=raw.get("weight_title_match"),
        weight_location_match=raw.get("weight_location_match"),
        weight_skill_overlap=raw.get("weight_skill_overlap"),
        is_compat_default=False,
    )


# ---------------------------------------------------------------------------
# Profile query helpers (used by scoring, sources, enrichment)
# ---------------------------------------------------------------------------

def location_area_regex(profile: TargetProfile) -> re.Pattern[str] | None:
    """Return a compiled regex matching the profile's location area, or None."""
    if not profile.location_area_patterns:
        return None
    combined = "|".join(f"(?:{p})" for p in profile.location_area_patterns)
    return re.compile(combined, re.IGNORECASE)


def matches_target_role(title: str, profile: TargetProfile) -> bool:
    """Return True if *title* contains any target role keyword from *profile*."""
    if not profile.target_roles:
        return False
    title_lower = title.lower()
    return any(role in title_lower for role in profile.target_roles)


def matches_excluded_role(title: str, profile: TargetProfile) -> bool:
    """Return True if *title* contains any excluded role keyword from *profile*."""
    if not profile.excluded_roles:
        return False
    title_lower = title.lower()
    return any(role in title_lower for role in profile.excluded_roles)


def is_location_acceptable(
    location_text: str,
    remote_type: str,
    profile: TargetProfile,
) -> tuple[bool, str | None]:
    """Return (acceptable, rejection_reason) for a job location.

    - Full-remote jobs are always acceptable (remote_policy permitting).
    - Onsite/hybrid jobs must match the profile's location area.
    - remote_policy='no_remote' rejects full-remote jobs.
    """
    if not location_text and remote_type != "full":
        return True, None  # no location info — don't reject blindly

    # Remote policy gate
    if remote_type == "full":
        if profile.remote_policy == "no_remote":
            return False, "Full remote rejected by profile"
        return True, None

    # Onsite/hybrid: check location area
    area_re = location_area_regex(profile)
    if area_re is None:
        # Profile has no location constraint → accept all
        return True, None

    if area_re.search(location_text):
        return True, None

    # Check plain city names as fallback
    loc_lower = location_text.lower()
    if any(city in loc_lower for city in profile.target_locations):
        return True, None

    location_label = (
        ", ".join(profile.target_locations[:2]) or "profile locations"
    )
    return False, f"Onsite/hybrid outside {location_label}"


def profile_to_dict(profile: TargetProfile) -> dict[str, Any]:
    """Serialise a TargetProfile to a plain dict (for DB persistence)."""
    return {
        "display_name": profile.display_name,
        "target_roles": list(profile.target_roles),
        "excluded_roles": list(profile.excluded_roles),
        "required_skills": list(profile.required_skills),
        "nice_to_have_skills": list(profile.nice_to_have_skills),
        "target_locations": list(profile.target_locations),
        "location_area_patterns": list(profile.location_area_patterns),
        "target_countries": list(profile.target_countries),
        "remote_policy": profile.remote_policy,
        "contract_types": list(profile.contract_types),
        "seniority": list(profile.seniority),
        "min_salary": profile.min_salary,
        "max_salary": profile.max_salary,
        "salary_currency": profile.salary_currency,
        "preferred_languages": list(profile.preferred_languages),
        "target_industries": list(profile.target_industries),
        "excluded_industries": list(profile.excluded_industries),
        "preferred_company_types": list(profile.preferred_company_types),
        "blacklisted_companies": list(profile.blacklisted_companies),
        "blacklisted_keywords": list(profile.blacklisted_keywords),
        "weight_title_match": profile.weight_title_match,
        "weight_location_match": profile.weight_location_match,
        "weight_skill_overlap": profile.weight_skill_overlap,
        "is_compat_default": profile.is_compat_default,
    }
