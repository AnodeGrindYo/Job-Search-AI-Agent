"""Deterministic company intelligence snapshot pipeline.

Computes structured intelligence from local evidence already present
in the database: companies, job_openings, applications, sources.

No network calls, no paid APIs.
Every non-null heuristic value is explainable from local stored evidence.
LLM enrichment is optional and controlled by the ``skip_llm`` flag.
"""

from __future__ import annotations

import json
import logging
import re
import sqlite3
from dataclasses import dataclass, asdict, field
from datetime import datetime, timezone
from typing import Sequence
from urllib.parse import urlparse

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Keyword / pattern lists for deterministic heuristic scoring
# ---------------------------------------------------------------------------

_AI_DATA_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"\b(machine\s+learning|ML\b)", re.IGNORECASE), "ML"),
    (re.compile(r"\b(artificial\s+intelligence|AI\b)", re.IGNORECASE), "AI"),
    (re.compile(r"\b(deep\s+learning|neural\s+net)", re.IGNORECASE), "Deep Learning"),
    (re.compile(r"\b(NLP|natural\s+language)", re.IGNORECASE), "NLP"),
    (re.compile(r"\b(computer\s+vision|CV\b)", re.IGNORECASE), "Computer Vision"),
    (re.compile(r"\b(data\s+engineer)", re.IGNORECASE), "Data Engineering"),
    (re.compile(r"\b(data\s+scientist)", re.IGNORECASE), "Data Science"),
    (re.compile(r"\b(data\s+analyst)", re.IGNORECASE), "Data Analysis"),
    (re.compile(r"\b(big\s+data|hadoop|spark)", re.IGNORECASE), "Big Data"),
    (re.compile(r"\b(LLM|GPT|transformer)", re.IGNORECASE), "LLM/Generative AI"),
    (re.compile(r"\b(python)\b", re.IGNORECASE), "Python"),
    (re.compile(r"\b(tensorflow|pytorch|keras)\b", re.IGNORECASE), "ML Framework"),
]

_REMOTE_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"\b(full[- ]?remote|100\s*%\s*remote|télétravail\s+complet)\b", re.IGNORECASE), "full_remote"),
    (re.compile(r"\b(remote\s+ok|remote\s+possible|remote\s+friendly)\b", re.IGNORECASE), "remote_friendly"),
    (re.compile(r"\b(remote|télétravail|teletravail|distanciel)\b", re.IGNORECASE), "remote_mention"),
    (re.compile(r"\b(hybrid|hybride)\b", re.IGNORECASE), "hybrid"),
]

_TOULOUSE_PATTERNS: list[re.Pattern[str]] = [
    re.compile(r"\btoulouse\b", re.IGNORECASE),
    re.compile(r"\blabège\b", re.IGNORECASE),
    re.compile(r"\bbalma\b", re.IGNORECASE),
    re.compile(r"\bblagnac\b", re.IGNORECASE),
    re.compile(r"\bcolomiers\b", re.IGNORECASE),
    re.compile(r"\bramonville\b", re.IGNORECASE),
    re.compile(r"\btournefeuille\b", re.IGNORECASE),
    re.compile(r"\bcugnaux\b", re.IGNORECASE),
    re.compile(r"\bbasso\s+cambo\b", re.IGNORECASE),
]

_FRANCE_PATTERNS: list[re.Pattern[str]] = [
    re.compile(r"\bfrance\b", re.IGNORECASE),
    re.compile(r"\bparis\b", re.IGNORECASE),
    re.compile(r"\blyon\b", re.IGNORECASE),
    re.compile(r"\bbordeaux\b", re.IGNORECASE),
    re.compile(r"\bnantes\b", re.IGNORECASE),
    re.compile(r"\bmarseille\b", re.IGNORECASE),
    re.compile(r"\bstrasbourg\b", re.IGNORECASE),
    re.compile(r"\blille\b", re.IGNORECASE),
    re.compile(r"\bmontpellier\b", re.IGNORECASE),
    re.compile(r"\brennes\b", re.IGNORECASE),
    re.compile(r"\bgrenoble\b", re.IGNORECASE),
]

_INTERNATIONAL_PATTERNS: list[re.Pattern[str]] = [
    re.compile(r"\b(international|worldwide|global)\b", re.IGNORECASE),
    re.compile(r"\b(english\s+speaking|english\s+required)\b", re.IGNORECASE),
    re.compile(r"\b(eu\s+remote|europe\s+remote)\b", re.IGNORECASE),
    re.compile(r"\b(anywhere|distributed)\b", re.IGNORECASE),
]


# ---------------------------------------------------------------------------
# Snapshot dataclass
# ---------------------------------------------------------------------------

@dataclass(slots=True)
class CompanyIntelligenceSnapshot:
    """Structured company intelligence computed from local evidence."""

    # Identity / coverage
    company_id: int
    canonical_name: str
    normalized_domain: str | None = None
    preferred_careers_url: str | None = None
    openings_count: int = 0
    applications_count: int = 0
    latest_opening_title: str | None = None
    latest_opening_url: str | None = None
    latest_source_name: str | None = None

    # Targetability
    has_live_openings: bool = False
    spontaneous_application_possible: bool = False
    actionable_without_opening: bool = False
    likely_primary_application_mode: str = "unknown"

    # Relevance scores [0.0, 1.0]
    ai_data_relevance_score: float = 0.0
    remote_friendly_score: float = 0.0
    toulouse_relevance_score: float = 0.0
    france_relevance_score: float = 0.0
    international_friendliness_score: float = 0.0

    # Generic profile-driven scores (INIT-0128 — populated when a real TargetProfile is provided)
    role_relevance_score: float = 0.0       # how well company openings match profile target roles
    location_relevance_score: float = 0.0  # how well company locations match profile geography

    # Operational signals
    recommended_targeting_bucket: str = "watchlist"
    recommended_next_action: str = "monitor_only"
    inclusion_reason: str = ""
    evidence_count: int = 0

    def to_dict(self) -> dict:
        return asdict(self)


# ---------------------------------------------------------------------------
# Evidence gathering from SQLite
# ---------------------------------------------------------------------------

@dataclass(frozen=True, slots=True)
class _OpeningEvidence:
    """Minimal opening data used for intelligence computation."""
    opening_id: int
    raw_title: str
    raw_location: str | None
    remote_type: str | None
    posting_url: str | None
    canonical_url: str | None
    relevance_score: float | None
    status: str
    source_id: int | None
    last_seen_at: str | None


def _fetch_openings_for_company(
    connection: sqlite3.Connection,
    company_id: int,
) -> list[_OpeningEvidence]:
    rows = connection.execute(
        """
        SELECT id, raw_title, raw_location, remote_type,
               posting_url, canonical_url, relevance_score,
               status, source_id, last_seen_at
        FROM job_openings
        WHERE company_id = ?
        ORDER BY id DESC;
        """,
        (company_id,),
    ).fetchall()
    return [
        _OpeningEvidence(
            opening_id=r[0],
            raw_title=r[1],
            raw_location=r[2],
            remote_type=r[3],
            posting_url=r[4],
            canonical_url=r[5],
            relevance_score=r[6],
            status=r[7],
            source_id=r[8],
            last_seen_at=r[9],
        )
        for r in rows
    ]


def _fetch_application_count(
    connection: sqlite3.Connection,
    company_id: int,
) -> int:
    row = connection.execute(
        "SELECT COUNT(*) FROM applications WHERE company_id = ?;",
        (company_id,),
    ).fetchone()
    return row[0] if row else 0


def _fetch_source_name(
    connection: sqlite3.Connection,
    source_id: int | None,
) -> str | None:
    if source_id is None:
        return None
    row = connection.execute(
        "SELECT source_name FROM sources_registry WHERE id = ?;",
        (source_id,),
    ).fetchone()
    return row[0] if row else None


# ---------------------------------------------------------------------------
# Domain derivation
# ---------------------------------------------------------------------------

def derive_domain(
    company_domain: str | None,
    careers_url: str | None,
    opening_urls: Sequence[str],
) -> str | None:
    """Derive a normalized domain from company data or opening URLs."""
    if company_domain:
        return _clean_domain(company_domain)
    if careers_url:
        d = _extract_domain_from_url(careers_url)
        if d:
            return d
    for url in opening_urls:
        d = _extract_domain_from_url(url)
        if d:
            return d
    return None


def _extract_domain_from_url(url: str) -> str | None:
    if not url:
        return None
    try:
        parsed = urlparse(url)
        host = parsed.hostname
        if host:
            return _clean_domain(host)
    except Exception:
        pass
    return None


def _clean_domain(domain: str) -> str:
    domain = domain.lower().strip()
    if domain.startswith("www."):
        domain = domain[4:]
    return domain


# ---------------------------------------------------------------------------
# Preferred careers URL derivation
# ---------------------------------------------------------------------------

def derive_careers_url(
    company_careers_url: str | None,
    spontaneous_url: str | None,
    opening_urls: Sequence[str],
) -> str | None:
    """Pick the best careers URL from available evidence."""
    if company_careers_url:
        return company_careers_url
    if spontaneous_url:
        return spontaneous_url
    # Check opening URLs for /careers or /jobs patterns
    for url in opening_urls:
        if url and re.search(r"/(careers|jobs|recrutement|emploi|join)", url, re.IGNORECASE):
            return url
    # Fallback: first opening URL
    if opening_urls:
        return opening_urls[0]
    return None


# ---------------------------------------------------------------------------
# Heuristic scoring functions
# ---------------------------------------------------------------------------

def compute_ai_data_relevance(
    titles: Sequence[str],
    locations: Sequence[str | None],
    company_sector: str | None,
    company_notes: str | None,
) -> float:
    """Score [0.0, 1.0] for AI/data relevance from local evidence."""
    corpus = " ".join(titles)
    if company_sector:
        corpus += " " + company_sector
    if company_notes:
        corpus += " " + company_notes

    hits = set()
    for pattern, label in _AI_DATA_PATTERNS:
        if pattern.search(corpus):
            hits.add(label)

    if not hits:
        return 0.0
    # Scale: 1 hit = 0.2, 2 = 0.35, 3 = 0.5, 4 = 0.65, 5+ = 0.8, 7+ = 1.0
    n = len(hits)
    if n >= 7:
        return 1.0
    if n >= 5:
        return 0.8
    if n >= 4:
        return 0.65
    if n >= 3:
        return 0.5
    if n >= 2:
        return 0.35
    return 0.2


def compute_remote_friendly_score(
    openings: Sequence[_OpeningEvidence],
    titles: Sequence[str],
    locations: Sequence[str | None],
) -> float:
    """Score [0.0, 1.0] for remote-friendliness from local evidence."""
    if not openings and not titles:
        return 0.0

    corpus_parts: list[str] = list(titles)
    for loc in locations:
        if loc:
            corpus_parts.append(loc)
    corpus = " ".join(corpus_parts)

    # Check for explicit remote type in openings
    remote_type_counts = {"full": 0, "hybrid": 0, "onsite": 0}
    for opening in openings:
        if opening.remote_type in remote_type_counts:
            remote_type_counts[opening.remote_type] += 1

    total = sum(remote_type_counts.values())
    if total > 0:
        full_ratio = remote_type_counts["full"] / total
        hybrid_ratio = remote_type_counts["hybrid"] / total
        return round(min(full_ratio * 1.0 + hybrid_ratio * 0.5, 1.0), 2)

    # Fallback: text pattern matching
    best = 0.0
    for pattern, label in _REMOTE_PATTERNS:
        if pattern.search(corpus):
            if label == "full_remote":
                best = max(best, 1.0)
            elif label == "remote_friendly":
                best = max(best, 0.7)
            elif label == "remote_mention":
                best = max(best, 0.4)
            elif label == "hybrid":
                best = max(best, 0.3)
    return best


def compute_toulouse_relevance(
    company_has_toulouse_presence: bool,
    company_headquarters_city: str | None,
    company_toulouse_relevance_score: float | None,
    locations: Sequence[str | None],
) -> float:
    """Score [0.0, 1.0] for Toulouse relevance from local evidence."""
    if company_toulouse_relevance_score is not None and company_toulouse_relevance_score > 0:
        return min(company_toulouse_relevance_score, 1.0)

    score = 0.0
    if company_has_toulouse_presence:
        score = max(score, 0.8)

    hq = company_headquarters_city or ""
    for pattern in _TOULOUSE_PATTERNS:
        if pattern.search(hq):
            score = max(score, 1.0)
            break

    for loc in locations:
        if loc:
            for pattern in _TOULOUSE_PATTERNS:
                if pattern.search(loc):
                    score = max(score, 0.6)
                    break
            if score >= 0.6:
                break

    return score


def compute_france_relevance(
    toulouse_score: float,
    company_headquarters_city: str | None,
    locations: Sequence[str | None],
) -> float:
    """Score [0.0, 1.0] for France relevance from local evidence."""
    if toulouse_score >= 0.5:
        return max(toulouse_score, 0.6)

    corpus_parts: list[str] = []
    if company_headquarters_city:
        corpus_parts.append(company_headquarters_city)
    for loc in locations:
        if loc:
            corpus_parts.append(loc)
    corpus = " ".join(corpus_parts)

    for pattern in _FRANCE_PATTERNS:
        if pattern.search(corpus):
            return 0.5

    # Also check Toulouse patterns in corpus
    for pattern in _TOULOUSE_PATTERNS:
        if pattern.search(corpus):
            return 0.6

    return 0.0


def compute_international_friendliness(
    titles: Sequence[str],
    locations: Sequence[str | None],
    company_domain: str | None,
) -> float:
    """Score [0.0, 1.0] for international friendliness from local evidence."""
    corpus_parts: list[str] = list(titles)
    for loc in locations:
        if loc:
            corpus_parts.append(loc)
    corpus = " ".join(corpus_parts)

    hits = 0
    for pattern in _INTERNATIONAL_PATTERNS:
        if pattern.search(corpus):
            hits += 1

    # .com domain is a weak international signal
    if company_domain and company_domain.endswith(".com"):
        hits += 1

    if hits == 0:
        return 0.0
    if hits == 1:
        return 0.3
    if hits == 2:
        return 0.5
    return min(0.3 + hits * 0.2, 1.0)


# ---------------------------------------------------------------------------
# Generic profile-driven evidence scoring (INIT-0128)
# ---------------------------------------------------------------------------

def compute_role_relevance(
    titles: "Sequence[str]",
    locations: "Sequence[str | None]",
    company_sector: str | None,
    company_notes: str | None,
    profile: "TargetProfile",
) -> float:
    """Score [0.0, 1.0] for how well this company's evidence matches the profile's target roles.

    Checks profile.target_roles and profile.required_skills against opening
    titles, sector and notes. Scales with number of distinct matches.
    Falls back to 0.0 when profile has no role/skill constraints.
    """
    from app.profile.target_profile import TargetProfile  # local import avoids circular

    corpus_parts: list[str] = list(titles)
    for loc in locations:
        if loc:
            corpus_parts.append(loc)
    if company_sector:
        corpus_parts.append(company_sector)
    if company_notes:
        corpus_parts.append(company_notes)
    corpus_lower = " ".join(corpus_parts).lower()

    if not corpus_lower.strip():
        return 0.0

    hits = 0
    total = len(profile.target_roles) + len(profile.required_skills)
    if total == 0:
        return 0.0

    for role in profile.target_roles:
        if role and role in corpus_lower:
            hits += 1

    for skill in profile.required_skills:
        if skill and re.search(r"\b" + re.escape(skill) + r"\b", corpus_lower):
            hits += 1

    ratio = hits / total
    # Scale to [0, 1]: few matches = weak signal
    if ratio >= 0.4:
        return 1.0
    if ratio >= 0.2:
        return 0.7
    if ratio >= 0.1:
        return 0.4
    if hits >= 1:
        return 0.2
    return 0.0


def compute_location_relevance(
    company_headquarters_city: str | None,
    locations: "Sequence[str | None]",
    profile: "TargetProfile",
) -> float:
    """Score [0.0, 1.0] for how well company locations match the profile's geography.

    Uses profile.target_locations and profile.location_area_patterns.
    Returns 0.5 for remote-friendly companies when profile allows remote.
    Returns 0.0 when profile has no location constraints (no penalty).
    """
    from app.profile.target_profile import TargetProfile, location_area_regex

    # No location constraints → neutral (0.0, not a penalty)
    if not profile.target_locations and not profile.location_area_patterns:
        return 0.0

    corpus_parts: list[str] = []
    if company_headquarters_city:
        corpus_parts.append(company_headquarters_city)
    for loc in locations:
        if loc:
            corpus_parts.append(loc)
    corpus_lower = " ".join(corpus_parts).lower()

    if not corpus_lower.strip():
        return 0.0

    # Check compiled area pattern first (precise)
    area_re = location_area_regex(profile)
    if area_re and area_re.search(corpus_lower):
        return 1.0

    # Check plain city names (fallback)
    for city in profile.target_locations:
        if city and city in corpus_lower:
            return 0.8

    # Remote-friendly signal for profiles that allow remote
    if profile.remote_policy not in ("no_remote",):
        if re.search(r"\b(remote|télétravail|teletravail|distanciel)\b", corpus_lower, re.IGNORECASE):
            return 0.5

    return 0.0


# ---------------------------------------------------------------------------
# Targetability inference
# ---------------------------------------------------------------------------

def infer_application_mode(
    has_live_openings: bool,
    spontaneous_possible: bool,
    careers_url: str | None,
) -> str:
    """Determine the most likely application mode."""
    if has_live_openings:
        return "direct_opening"
    if spontaneous_possible:
        return "spontaneous"
    if careers_url:
        return "company_careers"
    return "unknown"


def infer_targeting_bucket(
    openings_count: int,
    applications_count: int,
    ai_data_relevance: float,
    remote_friendly: float,
    toulouse_relevance: float,
    has_live_openings: bool,
    role_relevance: float = 0.0,
    location_relevance: float = 0.0,
) -> str:
    """Assign a priority bucket based on aggregated signals.

    When role_relevance/location_relevance are provided (profile-driven path)
    they override ai_data_relevance/toulouse_relevance for the bucket decision.
    The compat path passes role_relevance=0.0 and uses the old signals.
    """
    # Profile-driven path: use generic scores when they carry signal
    if role_relevance > 0.0 or location_relevance > 0.0:
        primary = max(role_relevance, location_relevance)
        if has_live_openings and primary >= 0.3:
            return "high_priority"
        if openings_count > 0 and primary >= 0.2:
            return "medium_priority"
        if openings_count > 0:
            return "low_priority"
        return "watchlist"

    # Compat path: Toulouse + AI/Data signals (unchanged)
    if has_live_openings and (ai_data_relevance >= 0.3 or toulouse_relevance >= 0.5):
        return "high_priority"
    if openings_count > 0 and (ai_data_relevance >= 0.2 or toulouse_relevance >= 0.3):
        return "medium_priority"
    if openings_count > 0:
        return "low_priority"
    return "watchlist"


def infer_next_action(
    targeting_bucket: str,
    has_live_openings: bool,
    applications_count: int,
    spontaneous_possible: bool,
    careers_url: str | None,
) -> str:
    """Recommend a next action based on targeting state."""
    if applications_count > 0:
        return "monitor_only"

    if targeting_bucket == "high_priority" and has_live_openings:
        return "apply_now"

    if targeting_bucket in ("high_priority", "medium_priority"):
        if careers_url:
            return "inspect_company_careers"
        if spontaneous_possible:
            return "spontaneous_outreach"

    if targeting_bucket == "medium_priority" and has_live_openings:
        return "apply_now"

    return "monitor_only"


def build_inclusion_reason(
    openings_count: int,
    applications_count: int,
    ai_data_relevance: float,
    toulouse_relevance: float,
    remote_friendly: float,
    company_inclusion_reason: str | None,
    role_relevance: float = 0.0,
    location_relevance: float = 0.0,
    profile_display_name: str | None = None,
) -> str:
    """Build a deterministic evidence-based inclusion reason string."""
    parts: list[str] = []

    if company_inclusion_reason:
        parts.append(company_inclusion_reason)

    if openings_count > 0:
        parts.append(f"{openings_count} opening(s) on record")
    if applications_count > 0:
        parts.append(f"{applications_count} application(s) tracked")

    # Profile-driven signals (preferred when available)
    if role_relevance >= 0.2:
        label = f"profile role match (score={role_relevance:.2f})"
        if profile_display_name and not profile_display_name.startswith("[compat"):
            label += f" for {profile_display_name}"
        parts.append(label)
    elif ai_data_relevance >= 0.3:
        parts.append("AI/data relevance detected in openings")

    if location_relevance >= 0.3:
        label = f"profile location match (score={location_relevance:.2f})"
        parts.append(label)
    elif toulouse_relevance >= 0.5:
        parts.append("Toulouse presence or relevance")

    if remote_friendly >= 0.5:
        parts.append("remote-friendly signals")

    if not parts:
        return "registered company, no strong signals yet"

    return "; ".join(parts)


# ---------------------------------------------------------------------------
# Main pipeline function
# ---------------------------------------------------------------------------

def build_company_intelligence_snapshot(
    connection: sqlite3.Connection,
    company_id: int,
    canonical_name: str,
    domain: str | None,
    careers_url: str | None,
    spontaneous_application_possible: bool,
    spontaneous_application_url: str | None,
    has_toulouse_presence: bool,
    headquarters_city: str | None,
    toulouse_relevance_score: float | None,
    sector: str | None,
    notes: str | None,
    inclusion_reason: str | None,
    profile: "TargetProfile | None" = None,
) -> CompanyIntelligenceSnapshot:
    """Build a full intelligence snapshot for one company from local evidence."""

    openings = _fetch_openings_for_company(connection, company_id)
    app_count = _fetch_application_count(connection, company_id)

    titles = [o.raw_title for o in openings]
    locations = [o.raw_location for o in openings]
    opening_urls = [
        u for o in openings
        for u in [o.posting_url, o.canonical_url]
        if u
    ]

    # Identity / coverage
    normalized_domain = derive_domain(domain, careers_url, opening_urls)
    preferred_careers = derive_careers_url(
        careers_url, spontaneous_application_url, opening_urls,
    )

    latest = openings[0] if openings else None
    latest_title = latest.raw_title if latest else None
    latest_url = (latest.posting_url or latest.canonical_url) if latest else None

    # Resolve a source name: prefer latest opening's source, fall back to any opening with a source.
    latest_source_id = latest.source_id if latest else None
    if latest_source_id is None:
        for o in openings:
            if o.source_id is not None:
                latest_source_id = o.source_id
                break
    latest_source_name = _fetch_source_name(
        connection, latest_source_id,
    ) if latest_source_id is not None else None

    has_live = any(o.status == "discovered" for o in openings)

    # Relevance scores — compat path (always computed for backward compat)
    ai_data = compute_ai_data_relevance(titles, locations, sector, notes)
    remote_score = compute_remote_friendly_score(openings, titles, locations)
    toulouse_score = compute_toulouse_relevance(
        has_toulouse_presence, headquarters_city,
        toulouse_relevance_score, locations,
    )
    france_score = compute_france_relevance(
        toulouse_score, headquarters_city, locations,
    )
    intl_score = compute_international_friendliness(
        titles, locations, normalized_domain,
    )

    # Generic profile-driven scores (populated when a real profile is provided)
    _use_compat = profile is None or profile.is_compat_default
    if not _use_compat:
        role_score = compute_role_relevance(titles, locations, sector, notes, profile)
        loc_score = compute_location_relevance(headquarters_city, locations, profile)
        profile_name = profile.display_name
    else:
        role_score = 0.0
        loc_score = 0.0
        profile_name = None

    # Targetability
    app_mode = infer_application_mode(
        has_live, spontaneous_application_possible, preferred_careers,
    )
    actionable = spontaneous_application_possible or bool(preferred_careers)

    # Operational signals
    bucket = infer_targeting_bucket(
        len(openings), app_count, ai_data, remote_score,
        toulouse_score, has_live,
        role_relevance=role_score,
        location_relevance=loc_score,
    )
    next_action = infer_next_action(
        bucket, has_live, app_count,
        spontaneous_application_possible, preferred_careers,
    )
    reason = build_inclusion_reason(
        len(openings), app_count, ai_data,
        toulouse_score, remote_score, inclusion_reason,
        role_relevance=role_score,
        location_relevance=loc_score,
        profile_display_name=profile_name,
    )

    evidence = len(openings) + app_count + (1 if domain else 0) + (1 if careers_url else 0)

    return CompanyIntelligenceSnapshot(
        company_id=company_id,
        canonical_name=canonical_name,
        normalized_domain=normalized_domain,
        preferred_careers_url=preferred_careers,
        openings_count=len(openings),
        applications_count=app_count,
        latest_opening_title=latest_title,
        latest_opening_url=latest_url,
        latest_source_name=latest_source_name,
        has_live_openings=has_live,
        spontaneous_application_possible=spontaneous_application_possible,
        actionable_without_opening=actionable,
        likely_primary_application_mode=app_mode,
        ai_data_relevance_score=round(ai_data, 2),
        remote_friendly_score=round(remote_score, 2),
        toulouse_relevance_score=round(toulouse_score, 2),
        france_relevance_score=round(france_score, 2),
        international_friendliness_score=round(intl_score, 2),
        role_relevance_score=round(role_score, 2),
        location_relevance_score=round(loc_score, 2),
        recommended_targeting_bucket=bucket,
        recommended_next_action=next_action,
        inclusion_reason=reason,
        evidence_count=evidence,
    )


# ---------------------------------------------------------------------------
# Persistence bridge: snapshot -> company_intelligence table
# ---------------------------------------------------------------------------

def persist_snapshot(
    connection: sqlite3.Connection,
    snapshot: CompanyIntelligenceSnapshot,
    *,
    llm_summary_activity: str | None = None,
    llm_positioning_angle: str | None = None,
    llm_fit_score: float | None = None,
    llm_weak_signals: str | None = None,
    llm_analysis_at: str | None = None,
) -> None:
    """Upsert a snapshot into the company_intelligence table.

    Maps the rich snapshot fields into the existing schema columns.
    Signal data is stored as structured text in the appropriate columns.
    Optional LLM analysis fields are passed through when available.
    """
    from app.db.persistence.company_intelligence import upsert_company_intelligence

    # Pack signals into structured text for existing columns
    technical_signals = _pack_technical_signals(snapshot)
    ai_signals = _pack_ai_signals(snapshot)
    hiring_signals = _pack_hiring_signals(snapshot)

    summary_short = _build_summary_short(snapshot)
    why_relevant = _build_why_relevant(snapshot)

    upsert_company_intelligence(
        connection,
        company_id=snapshot.company_id,
        summary_short=summary_short,
        summary_long=None,
        products_or_services=None,
        technical_signals=technical_signals,
        ai_signals=ai_signals,
        data_signals=_pack_data_signals(snapshot),
        software_signals=None,
        hiring_signals=hiring_signals,
        local_presence_details=_pack_local_presence(snapshot),
        why_relevant_for_user=why_relevant,
        investigation_status="completed",
        investigation_confidence=_compute_confidence(snapshot),
        llm_summary_activity=llm_summary_activity,
        llm_positioning_angle=llm_positioning_angle,
        llm_fit_score=llm_fit_score,
        llm_weak_signals=llm_weak_signals,
        llm_analysis_at=llm_analysis_at,
    )


def _pack_technical_signals(snapshot: CompanyIntelligenceSnapshot) -> str | None:
    parts: list[str] = []
    if snapshot.role_relevance_score >= 0.2:
        parts.append(f"role_relevance={snapshot.role_relevance_score}")
    elif snapshot.ai_data_relevance_score >= 0.2:
        parts.append(f"ai_data_relevance={snapshot.ai_data_relevance_score}")
    if snapshot.remote_friendly_score >= 0.2:
        parts.append(f"remote_friendly={snapshot.remote_friendly_score}")
    if snapshot.international_friendliness_score >= 0.2:
        parts.append(f"international={snapshot.international_friendliness_score}")
    return "; ".join(parts) if parts else None


def _pack_ai_signals(snapshot: CompanyIntelligenceSnapshot) -> str | None:
    if snapshot.ai_data_relevance_score < 0.1:
        return None
    return f"ai_data_relevance_score={snapshot.ai_data_relevance_score}"


def _pack_data_signals(snapshot: CompanyIntelligenceSnapshot) -> str | None:
    parts: list[str] = []
    parts.append(f"openings_count={snapshot.openings_count}")
    parts.append(f"applications_count={snapshot.applications_count}")
    parts.append(f"evidence_count={snapshot.evidence_count}")
    parts.append(f"targeting_bucket={snapshot.recommended_targeting_bucket}")
    parts.append(f"next_action={snapshot.recommended_next_action}")
    parts.append(f"application_mode={snapshot.likely_primary_application_mode}")
    return "; ".join(parts)


def _pack_hiring_signals(snapshot: CompanyIntelligenceSnapshot) -> str | None:
    parts: list[str] = []
    if snapshot.has_live_openings:
        parts.append("has_live_openings")
    if snapshot.spontaneous_application_possible:
        parts.append("spontaneous_possible")
    if snapshot.latest_opening_title:
        parts.append(f"latest_title={snapshot.latest_opening_title}")
    return "; ".join(parts) if parts else None


def _pack_local_presence(snapshot: CompanyIntelligenceSnapshot) -> str | None:
    parts: list[str] = []
    if snapshot.location_relevance_score >= 0.1:
        parts.append(f"location_relevance={snapshot.location_relevance_score}")
    if snapshot.toulouse_relevance_score >= 0.1:
        parts.append(f"toulouse_relevance={snapshot.toulouse_relevance_score}")
    if snapshot.france_relevance_score >= 0.1:
        parts.append(f"france_relevance={snapshot.france_relevance_score}")
    return "; ".join(parts) if parts else None


def _build_summary_short(snapshot: CompanyIntelligenceSnapshot) -> str:
    parts: list[str] = [
        f"{snapshot.canonical_name}",
        f"bucket={snapshot.recommended_targeting_bucket}",
        f"action={snapshot.recommended_next_action}",
    ]
    if snapshot.openings_count > 0:
        parts.append(f"{snapshot.openings_count} opening(s)")
    if snapshot.normalized_domain:
        parts.append(f"domain={snapshot.normalized_domain}")
    return " | ".join(parts)


def _build_why_relevant(snapshot: CompanyIntelligenceSnapshot) -> str:
    return snapshot.inclusion_reason


def _compute_confidence(snapshot: CompanyIntelligenceSnapshot) -> float:
    """Heuristic confidence [0.0, 1.0] based on evidence quantity."""
    evidence = snapshot.evidence_count
    if evidence == 0:
        return 0.1
    if evidence <= 2:
        return 0.3
    if evidence <= 5:
        return 0.5
    if evidence <= 10:
        return 0.7
    return 0.9


# ---------------------------------------------------------------------------
# Batch pipeline
# ---------------------------------------------------------------------------

def _run_llm_analysis(
    connection: sqlite3.Connection,
    company,
    snapshot: CompanyIntelligenceSnapshot,
    *,
    generate_fn=None,
    model: str = "qwen3:8b",
) -> dict:
    """Run LLM analysis on a company and return LLM fields for persistence.

    Returns a dict with llm_* keys on success, empty dict on failure or skip.
    """
    # Fetch existing intelligence as evidence
    from app.db.persistence.company_intelligence import (
        get_company_intelligence_by_company_id,
    )
    existing = get_company_intelligence_by_company_id(connection, company.id)

    # Skip with explicit reason if no crawled evidence is available
    has_crawled_evidence = existing is not None and any([
        existing.technical_signals,
        existing.ai_signals,
        existing.data_signals,
        existing.software_signals,
        existing.hiring_signals,
        existing.local_presence_details,
    ])
    if not has_crawled_evidence:
        logger.info(
            "LLM analysis skipped for company %s (id=%d): no crawled evidence available",
            company.canonical_name, company.id,
        )
        return {"llm_skipped_reason": "no_crawled_evidence"}

    # Skip LLM for low-relevance companies
    max_heuristic = max(
        snapshot.ai_data_relevance_score,
        snapshot.remote_friendly_score,
        snapshot.toulouse_relevance_score,
        snapshot.france_relevance_score,
    )
    if max_heuristic < 0.3:
        logger.info(
            "LLM analysis skipped for company %s (id=%d): max_heuristic=%.2f < 0.3",
            company.canonical_name, company.id, max_heuristic,
        )
        return {"llm_skipped_reason": f"low_heuristic:{max_heuristic:.2f}"}

    from app.llm.company_analyst import analyze_company

    # Build company dict from the CompanyRecord
    company_dict = {
        "canonical_name": company.canonical_name,
        "name": getattr(company, "name", None),
        "domain": company.domain,
        "company_type": getattr(company, "company_type", None),
        "sector": company.sector,
        "size_band": getattr(company, "size_band", None),
        "headquarters_city": company.headquarters_city,
        "has_toulouse_presence": company.has_toulouse_presence,
        "careers_url": company.careers_url,
        "notes": company.notes,
    }

    # Fetch openings as dicts
    openings = _fetch_openings_for_company(connection, company.id)
    openings_dicts = [
        {
            "raw_title": o.raw_title,
            "raw_location": o.raw_location,
            "remote_type": o.remote_type,
        }
        for o in openings
    ]

    # Pass all available crawled evidence fields to the LLM context
    evidence = {
        "technical_signals": existing.technical_signals,
        "ai_signals": existing.ai_signals,
        "data_signals": existing.data_signals,
        "software_signals": existing.software_signals,
        "hiring_signals": existing.hiring_signals,
        "local_presence_details": existing.local_presence_details,
    }

    try:
        analysis = analyze_company(
            company_dict,
            openings_dicts,
            evidence=evidence,
            generate_fn=generate_fn,
            model=model,
        )
    except Exception:
        logger.exception(
            "LLM analysis failed for company %s (id=%d)",
            company.canonical_name, company.id,
        )
        return {}

    weak_signals_json = json.dumps(analysis.weak_signals or [])
    now = datetime.now(timezone.utc).isoformat()

    return {
        "llm_summary_activity": analysis.summary_activity or None,
        "llm_positioning_angle": analysis.best_positioning_angle or None,
        "llm_fit_score": analysis.fit_score if analysis.fit_score > 0 else None,
        "llm_weak_signals": weak_signals_json if analysis.weak_signals else None,
        "llm_analysis_at": now,
    }


def run_intelligence_pipeline(
    connection: sqlite3.Connection,
    *,
    company_id: int | None = None,
    canonical_name: str | None = None,
    only_missing: bool = False,
    limit: int | None = None,
    skip_llm: bool = False,
    generate_fn=None,
    model: str = "qwen3:8b",
) -> dict:
    """Run the intelligence pipeline for selected companies.

    Args:
        skip_llm: When True, skip LLM analysis (heuristic-only mode).
        generate_fn: Optional LLM generate function for testing.
        model: Ollama model name for LLM analysis.

    Returns a summary dict suitable for JSON output.
    """
    from app.db.persistence.companies import COMPANY_SELECT, CompanyRecord

    # Build selection query
    query = f"SELECT {COMPANY_SELECT} FROM companies"
    filters: list[str] = []
    params: list[object] = []

    if company_id is not None:
        filters.append("id = ?")
        params.append(company_id)
    if canonical_name is not None:
        filters.append("canonical_name = ?")
        params.append(canonical_name)

    if filters:
        query += " WHERE " + " AND ".join(filters)
    query += " ORDER BY id ASC"

    if limit is not None and limit > 0:
        query += " LIMIT ?"
        params.append(limit)

    rows = connection.execute(query, params).fetchall()
    companies = [CompanyRecord.from_row(r) for r in rows]

    built_ids: list[int] = []
    skipped_ids: list[int] = []

    for company in companies:
        if only_missing:
            from app.db.persistence.company_intelligence import (
                get_company_intelligence_by_company_id,
            )
            existing = get_company_intelligence_by_company_id(
                connection, company.id,
            )
            if existing is not None:
                skipped_ids.append(company.id)
                continue

        snapshot = build_company_intelligence_snapshot(
            connection,
            company_id=company.id,
            canonical_name=company.canonical_name,
            domain=company.domain,
            careers_url=company.careers_url,
            spontaneous_application_possible=company.spontaneous_application_possible,
            spontaneous_application_url=company.spontaneous_application_url,
            has_toulouse_presence=company.has_toulouse_presence,
            headquarters_city=company.headquarters_city,
            toulouse_relevance_score=company.toulouse_relevance_score,
            sector=company.sector,
            notes=company.notes,
            inclusion_reason=company.inclusion_reason,
        )

        llm_fields: dict = {}
        if not skip_llm:
            llm_fields = _run_llm_analysis(
                connection, company, snapshot,
                generate_fn=generate_fn, model=model,
            )

        # Strip internal control keys before persistence
        llm_fields.pop("llm_skipped_reason", None)

        persist_snapshot(connection, snapshot, **llm_fields)
        built_ids.append(company.id)

    connection.commit()

    filters_applied: list[str] = []
    if company_id is not None:
        filters_applied.append(f"company_id={company_id}")
    if canonical_name is not None:
        filters_applied.append(f"canonical_name={canonical_name}")
    if only_missing:
        filters_applied.append("only_missing=true")
    if limit is not None:
        filters_applied.append(f"limit={limit}")
    if skip_llm:
        filters_applied.append("skip_llm=true")

    result: dict = {
        "status": "ok",
        "total_selected": len(companies),
        "total_built": len(built_ids),
        "total_skipped": len(skipped_ids),
        "company_ids_built": built_ids,
        "filters_applied": filters_applied,
    }

    # Single-company enriched result
    if len(built_ids) == 1:
        cid = built_ids[0]
        target = [c for c in companies if c.id == cid][0]
        snap = build_company_intelligence_snapshot(
            connection,
            company_id=target.id,
            canonical_name=target.canonical_name,
            domain=target.domain,
            careers_url=target.careers_url,
            spontaneous_application_possible=target.spontaneous_application_possible,
            spontaneous_application_url=target.spontaneous_application_url,
            has_toulouse_presence=target.has_toulouse_presence,
            headquarters_city=target.headquarters_city,
            toulouse_relevance_score=target.toulouse_relevance_score,
            sector=target.sector,
            notes=target.notes,
            inclusion_reason=target.inclusion_reason,
        )
        result["snapshot"] = snap.to_dict()

    return result
