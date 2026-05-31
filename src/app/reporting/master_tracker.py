"""Master application tracker projection builder.

Produces a single consolidated, deterministic operational dataset joining:
- companies
- company intelligence
- job openings
- applications
- source metadata

Each row is an actionable tracking row with explicit row_type:
- application_opening: an application linked to a job opening
- opening_only: a job opening with no associated application
- company_only: a company actionable for spontaneous outreach
"""

from __future__ import annotations

import re
import sqlite3
from dataclasses import dataclass, fields
from typing import Sequence


# ---------------------------------------------------------------------------
# Column order (stable, deterministic)
# ---------------------------------------------------------------------------

MASTER_TRACKER_COLUMNS: tuple[str, ...] = (
    # Identity
    "row_type",
    "company_id",
    "company_name",
    "company_canonical_name",
    "application_id",
    "opening_id",
    "source_id",
    "source_name",
    # Company / Intelligence
    "company_domain",
    "company_headquarters_city",
    "company_type",
    "company_sector",
    "company_size_band",
    "company_careers_url",
    "company_spontaneous_application_possible",
    "intelligence_ai_data_relevance_score",
    "intelligence_remote_friendly_score",
    "intelligence_toulouse_relevance_score",
    "intelligence_france_relevance_score",
    "intelligence_international_friendliness_score",
    # Generic profile-driven scores (INIT-0130 — populated when TargetProfile is provided)
    "intelligence_role_relevance_score",
    "intelligence_location_relevance_score",
    "intelligence_targeting_bucket",
    "intelligence_next_action",
    "intelligence_primary_application_mode",
    "intelligence_inclusion_reason",
    "intelligence_confidence_score_or_evidence_count",
    # Opening
    "opening_title",
    "opening_url",
    "opening_location",
    "opening_remote_type",
    "opening_salary_text",
    "opening_posted_at",
    "opening_score",
    "opening_snippet",
    # Application
    "application_status",
    "application_date",
    "application_channel",
    "application_notes",
    "application_created_at",
    "application_updated_at",
    # Tracking / Actionability
    "preferred_application_url",
    "preferred_application_mode",
    "actionable_now",
    "needs_manual_review",
    "priority_rank_hint",
    "follow_up_recommended",
    "proof_bucket",
)


# ---------------------------------------------------------------------------
# Internal row data container
# ---------------------------------------------------------------------------

@dataclass(slots=True)
class TrackerRow:
    """One row in the master tracker projection."""

    # Identity
    row_type: str = ""
    company_id: int | None = None
    company_name: str | None = None
    company_canonical_name: str | None = None
    application_id: int | None = None
    opening_id: int | None = None
    source_id: int | None = None
    source_name: str | None = None
    # Company / Intelligence
    company_domain: str | None = None
    company_headquarters_city: str | None = None
    company_type: str | None = None
    company_sector: str | None = None
    company_size_band: str | None = None
    company_careers_url: str | None = None
    company_spontaneous_application_possible: bool = False
    intelligence_ai_data_relevance_score: float | None = None
    intelligence_remote_friendly_score: float | None = None
    intelligence_toulouse_relevance_score: float | None = None
    intelligence_france_relevance_score: float | None = None
    intelligence_international_friendliness_score: float | None = None
    # Generic profile-driven scores (INIT-0130)
    intelligence_role_relevance_score: float | None = None
    intelligence_location_relevance_score: float | None = None
    intelligence_targeting_bucket: str | None = None
    intelligence_next_action: str | None = None
    intelligence_primary_application_mode: str | None = None
    intelligence_inclusion_reason: str | None = None
    intelligence_confidence_score_or_evidence_count: float | None = None
    # Opening
    opening_title: str | None = None
    opening_url: str | None = None
    opening_location: str | None = None
    opening_remote_type: str | None = None
    opening_salary_text: str | None = None
    opening_posted_at: str | None = None
    opening_score: float | None = None
    opening_snippet: str | None = None
    # Application
    application_status: str | None = None
    application_date: str | None = None
    application_channel: str | None = None
    application_notes: str | None = None
    application_created_at: str | None = None
    application_updated_at: str | None = None
    # Tracking / Actionability
    preferred_application_url: str | None = None
    preferred_application_mode: str | None = None
    actionable_now: bool = False
    needs_manual_review: bool = False
    priority_rank_hint: int = 999
    follow_up_recommended: bool = False
    proof_bucket: str = "watchlist"

    def to_dict(self) -> dict[str, object]:
        """Return ordered dict following MASTER_TRACKER_COLUMNS."""
        d: dict[str, object] = {}
        for col in MASTER_TRACKER_COLUMNS:
            d[col] = getattr(self, col)
        return d


# ---------------------------------------------------------------------------
# SQL query: fetch all raw data needed for projection
# ---------------------------------------------------------------------------

_RAW_QUERY = """\
SELECT
    c.id                AS c_id,
    c.name              AS c_name,
    c.canonical_name    AS c_canonical_name,
    c.domain            AS c_domain,
    c.headquarters_city AS c_headquarters_city,
    c.company_type      AS c_company_type,
    c.sector            AS c_sector,
    c.size_band         AS c_size_band,
    c.careers_url       AS c_careers_url,
    c.spontaneous_application_possible AS c_spontaneous,
    c.spontaneous_application_url AS c_spontaneous_url,
    c.inclusion_reason  AS c_inclusion_reason,
    ci.summary_short    AS ci_summary_short,
    ci.technical_signals AS ci_technical_signals,
    ci.ai_signals       AS ci_ai_signals,
    ci.hiring_signals   AS ci_hiring_signals,
    ci.local_presence_details AS ci_local_presence,
    ci.why_relevant_for_user AS ci_why_relevant,
    ci.investigation_status AS ci_status,
    ci.investigation_confidence AS ci_confidence,
    jo.id               AS jo_id,
    jo.raw_title        AS jo_raw_title,
    jo.normalized_title AS jo_normalized_title,
    jo.raw_location     AS jo_raw_location,
    jo.normalized_location AS jo_normalized_location,
    jo.remote_type      AS jo_remote_type,
    jo.salary_raw       AS jo_salary_raw,
    jo.posting_url      AS jo_posting_url,
    jo.canonical_url    AS jo_canonical_url,
    jo.published_at     AS jo_published_at,
    jo.relevance_score  AS jo_relevance_score,
    jo.source_id        AS jo_source_id,
    jo.status           AS jo_status,
    a.id                AS a_id,
    a.status            AS a_status,
    a.applied_at        AS a_applied_at,
    a.application_type  AS a_application_type,
    a.notes             AS a_notes,
    a.job_opening_id    AS a_job_opening_id,
    sr.source_name      AS sr_source_name
FROM companies c
LEFT JOIN company_intelligence ci ON ci.company_id = c.id
LEFT JOIN job_openings jo ON jo.company_id = c.id
LEFT JOIN applications a ON (
    a.company_id = c.id
    AND (
        (a.job_opening_id IS NOT NULL AND a.job_opening_id = jo.id)
        OR (a.job_opening_id IS NULL AND jo.id IS NULL)
    )
)
LEFT JOIN sources_registry sr ON sr.id = jo.source_id
ORDER BY c.canonical_name ASC, c.id ASC, jo.id ASC, a.id ASC
"""


# ---------------------------------------------------------------------------
# Intelligence signal extraction from packed text fields
# ---------------------------------------------------------------------------

_SCORE_PATTERN = re.compile(r"(\w+)=([\d.]+)")


def _extract_score_from_signals(text: str | None, key: str) -> float | None:
    """Extract a named numeric value from packed signal text like 'key=0.5'."""
    if not text:
        return None
    for m in _SCORE_PATTERN.finditer(text):
        if m.group(1) == key:
            try:
                return float(m.group(2))
            except ValueError:
                pass
    return None


def _parse_intelligence_scores(
    technical_signals: str | None,
    ai_signals: str | None,
    local_presence: str | None,
    ci_confidence: float | None,
    ci_why_relevant: str | None,
) -> dict[str, float | None]:
    """Parse intelligence scores from packed signal text fields."""
    ai_data = _extract_score_from_signals(technical_signals, "ai_data_relevance")
    remote = _extract_score_from_signals(technical_signals, "remote_friendly")
    intl = _extract_score_from_signals(technical_signals, "international")
    toulouse = _extract_score_from_signals(local_presence, "toulouse_relevance")
    france = _extract_score_from_signals(local_presence, "france_relevance")
    # Generic profile-driven scores (INIT-0130 — written by company_intelligence when profile provided)
    role_relevance = _extract_score_from_signals(technical_signals, "role_relevance")
    location_relevance = _extract_score_from_signals(local_presence, "location_relevance")

    return {
        "ai_data_relevance": ai_data,
        "remote_friendly": remote,
        "toulouse_relevance": toulouse,
        "france_relevance": france,
        "international_friendliness": intl,
        "role_relevance": role_relevance,
        "location_relevance": location_relevance,
    }


def _infer_targeting_bucket_from_signals(
    scores: dict[str, float | None],
    has_openings: bool,
    has_applications: bool,
) -> str:
    """Infer targeting bucket from parsed signal scores.

    Prefers generic role/location scores (INIT-0130) when available;
    falls back to ai_data/toulouse for compat path.
    """
    role = scores.get("role_relevance") or 0.0
    location = scores.get("location_relevance") or 0.0
    ai = scores.get("ai_data_relevance") or 0.0
    toulouse = scores.get("toulouse_relevance") or 0.0

    if has_applications:
        return "active_pipeline"

    # Profile-driven path: use generic scores when they carry signal
    if role > 0.0 or location > 0.0:
        primary = max(role, location)
        if has_openings and primary >= 0.3:
            return "high_priority"
        if has_openings and primary >= 0.2:
            return "medium_priority"
        if has_openings:
            return "low_priority"
        return "watchlist"

    # Compat path: ai_data + toulouse
    if has_openings and (ai >= 0.3 or toulouse >= 0.5):
        return "high_priority"
    if has_openings and (ai >= 0.2 or toulouse >= 0.3):
        return "medium_priority"
    if has_openings:
        return "low_priority"
    return "watchlist"


def _infer_application_mode_from_signals(
    ci_ai_signals: str | None,
    has_opening: bool,
    has_careers_url: bool,
    spontaneous_possible: bool,
) -> str:
    """Infer primary application mode from available signals."""
    # Try extracting from AI signals first
    if ci_ai_signals and "mode=" in ci_ai_signals:
        m = re.search(r"mode=(\w+)", ci_ai_signals)
        if m:
            return m.group(1)
    if has_opening:
        return "direct_opening"
    if has_careers_url:
        return "company_careers"
    if spontaneous_possible:
        return "spontaneous"
    return "unknown"


# ---------------------------------------------------------------------------
# Derivation rules
# ---------------------------------------------------------------------------

def derive_preferred_application_url(
    opening_url: str | None,
    careers_url: str | None,
    spontaneous_url: str | None,
) -> str | None:
    """Priority: opening_url > careers_url > spontaneous_url > null."""
    if opening_url:
        return opening_url
    if careers_url:
        return careers_url
    if spontaneous_url:
        return spontaneous_url
    return None


def derive_preferred_application_mode(
    row_type: str,
    opening_url: str | None,
    careers_url: str | None,
    spontaneous_possible: bool,
) -> str:
    """Deterministic inference of preferred application mode."""
    if row_type == "application_opening" and opening_url:
        return "direct_opening"
    if opening_url:
        return "direct_opening"
    if careers_url:
        return "company_careers"
    if spontaneous_possible:
        return "spontaneous"
    return "unknown"


def derive_actionable_now(
    opening_url: str | None,
    careers_url: str | None,
    spontaneous_possible: bool,
) -> bool:
    """True when there is a concrete path to act."""
    return bool(opening_url) or bool(careers_url) or spontaneous_possible


def derive_needs_manual_review(
    row_type: str,
    opening_url: str | None,
    careers_url: str | None,
    spontaneous_possible: bool,
    application_mode: str,
) -> bool:
    """True when the row is useful but incomplete/ambiguous."""
    if application_mode == "unknown":
        return True
    if row_type == "company_only" and not careers_url and not spontaneous_possible:
        return True
    if row_type == "opening_only" and not opening_url:
        return True
    return False


def derive_priority_rank_hint(
    row_type: str,
    application_status: str | None,
    targeting_bucket: str | None,
    opening_score: float | None,
    actionable: bool,
) -> int:
    """Deterministic sortable numeric priority. Lower = higher priority."""
    base = 500

    # Application status adjustments
    status_weights = {
        "sent": -200,
        "interview": -250,
        "offer": -300,
        "draft": -100,
        "rejected": 100,
        "withdrawn": 100,
    }
    if application_status:
        base += status_weights.get(application_status, 0)

    # Targeting bucket adjustments
    bucket_weights = {
        "active_pipeline": -150,
        "high_priority": -100,
        "medium_priority": -50,
        "low_priority": 0,
        "watchlist": 50,
    }
    if targeting_bucket:
        base += bucket_weights.get(targeting_bucket, 0)

    # Opening score adjustment (higher score = lower rank number)
    if opening_score is not None:
        base -= int(opening_score * 100)

    # Actionability bonus
    if actionable:
        base -= 50

    # Row type adjustments
    if row_type == "application_opening":
        base -= 100
    elif row_type == "opening_only":
        base -= 50

    return max(1, base)


def derive_follow_up_recommended(
    row_type: str,
    application_status: str | None,
    actionable: bool,
) -> bool:
    """True when follow-up is recommended based on status."""
    if application_status in ("sent", "interview"):
        return True
    if row_type == "opening_only" and actionable:
        return True
    return False


def derive_proof_bucket(
    row_type: str,
    application_status: str | None,
    actionable: bool,
) -> str:
    """Categorize for proof-of-search evidence."""
    if application_status in ("sent", "interview", "offer"):
        return "applied"
    if application_status == "draft":
        return "ready_to_apply"
    if row_type == "opening_only" and actionable:
        return "ready_to_apply"
    if row_type in ("opening_only", "company_only"):
        return "company_research_target"
    return "watchlist"


# ---------------------------------------------------------------------------
# Projection builder
# ---------------------------------------------------------------------------

def build_master_tracker_projection(
    connection: sqlite3.Connection,
) -> list[TrackerRow]:
    """Build the full master tracker projection from the database.

    Returns a list of TrackerRow instances, deterministically ordered.
    """
    rows = connection.execute(_RAW_QUERY).fetchall()

    # Collect raw rows into structured groups
    # Key: (company_id, opening_id or None, application_id or None)
    seen_keys: set[tuple[int, int | None, int | None]] = set()
    # Track which companies have openings or applications
    companies_with_openings: set[int] = set()
    companies_with_applications: set[int] = set()
    # Track opening-ids that have applications
    openings_with_applications: set[int] = set()

    tracker_rows: list[TrackerRow] = []

    for row in rows:
        (
            c_id, c_name, c_canonical_name, c_domain,
            c_headquarters_city, c_company_type, c_sector, c_size_band,
            c_careers_url, c_spontaneous, c_spontaneous_url, c_inclusion_reason,
            ci_summary_short, ci_technical_signals, ci_ai_signals,
            ci_hiring_signals, ci_local_presence, ci_why_relevant,
            ci_status, ci_confidence,
            jo_id, jo_raw_title, jo_normalized_title,
            jo_raw_location, jo_normalized_location, jo_remote_type,
            jo_salary_raw, jo_posting_url, jo_canonical_url,
            jo_published_at, jo_relevance_score, jo_source_id, jo_status,
            a_id, a_status, a_applied_at, a_application_type, a_notes,
            a_job_opening_id, sr_source_name,
        ) = row

        spontaneous = bool(c_spontaneous)

        key = (c_id, jo_id, a_id)
        if key in seen_keys:
            continue
        seen_keys.add(key)

        if jo_id is not None:
            companies_with_openings.add(c_id)
        if a_id is not None:
            companies_with_applications.add(c_id)
            if jo_id is not None:
                openings_with_applications.add(jo_id)

        # Determine row type
        if a_id is not None and jo_id is not None:
            row_type = "application_opening"
        elif a_id is not None and jo_id is None:
            row_type = "application_opening"  # company-level application
        elif jo_id is not None and a_id is None:
            row_type = "opening_only"
        else:
            # Both jo_id and a_id are None -> company-only candidate
            row_type = "company_only"

        # Opening URL
        opening_url = jo_posting_url or jo_canonical_url
        # Opening title
        opening_title = jo_normalized_title or jo_raw_title

        # Intelligence scores
        intel_scores = _parse_intelligence_scores(
            ci_technical_signals, ci_ai_signals,
            ci_local_presence, ci_confidence, ci_why_relevant,
        )

        has_openings = c_id in companies_with_openings or jo_id is not None
        has_applications = a_id is not None

        targeting_bucket = _infer_targeting_bucket_from_signals(
            intel_scores, has_openings, has_applications,
        )

        app_mode_intel = _infer_application_mode_from_signals(
            ci_ai_signals, jo_id is not None, bool(c_careers_url), spontaneous,
        )

        # Derived fields
        pref_url = derive_preferred_application_url(
            opening_url, c_careers_url, c_spontaneous_url,
        )
        pref_mode = derive_preferred_application_mode(
            row_type, opening_url, c_careers_url, spontaneous,
        )
        actionable = derive_actionable_now(
            opening_url, c_careers_url, spontaneous,
        )
        manual_review = derive_needs_manual_review(
            row_type, opening_url, c_careers_url, spontaneous, pref_mode,
        )
        priority = derive_priority_rank_hint(
            row_type, a_status, targeting_bucket,
            jo_relevance_score, actionable,
        )
        follow_up = derive_follow_up_recommended(
            row_type, a_status, actionable,
        )
        proof = derive_proof_bucket(
            row_type, a_status, actionable,
        )

        # Build inclusion reason from intelligence or company-level reason
        incl_reason = ci_why_relevant or c_inclusion_reason

        tr = TrackerRow(
            row_type=row_type,
            company_id=c_id,
            company_name=c_name,
            company_canonical_name=c_canonical_name,
            application_id=a_id,
            opening_id=jo_id,
            source_id=jo_source_id,
            source_name=sr_source_name,
            company_domain=c_domain,
            company_headquarters_city=c_headquarters_city,
            company_type=c_company_type,
            company_sector=c_sector,
            company_size_band=c_size_band,
            company_careers_url=c_careers_url,
            company_spontaneous_application_possible=spontaneous,
            intelligence_ai_data_relevance_score=intel_scores.get("ai_data_relevance"),
            intelligence_remote_friendly_score=intel_scores.get("remote_friendly"),
            intelligence_toulouse_relevance_score=intel_scores.get("toulouse_relevance"),
            intelligence_france_relevance_score=intel_scores.get("france_relevance"),
            intelligence_international_friendliness_score=intel_scores.get("international_friendliness"),
            intelligence_role_relevance_score=intel_scores.get("role_relevance"),
            intelligence_location_relevance_score=intel_scores.get("location_relevance"),
            intelligence_targeting_bucket=targeting_bucket,
            intelligence_next_action=None,
            intelligence_primary_application_mode=app_mode_intel,
            intelligence_inclusion_reason=incl_reason,
            intelligence_confidence_score_or_evidence_count=ci_confidence,
            opening_title=opening_title,
            opening_url=opening_url,
            opening_location=jo_normalized_location or jo_raw_location,
            opening_remote_type=jo_remote_type,
            opening_salary_text=jo_salary_raw,
            opening_posted_at=jo_published_at,
            opening_score=jo_relevance_score,
            opening_snippet=jo_raw_title if jo_raw_title != opening_title else None,
            application_status=a_status,
            application_date=a_applied_at,
            application_channel=a_application_type,
            application_notes=a_notes,
            application_created_at=a_applied_at,
            application_updated_at=a_applied_at,
            preferred_application_url=pref_url,
            preferred_application_mode=pref_mode,
            actionable_now=actionable,
            needs_manual_review=manual_review,
            priority_rank_hint=priority,
            follow_up_recommended=follow_up,
            proof_bucket=proof,
        )
        tracker_rows.append(tr)

    # Second pass: remove opening_only rows where the opening has an application
    tracker_rows = [
        r for r in tracker_rows
        if not (r.row_type == "opening_only" and r.opening_id in openings_with_applications)
    ]

    # Second pass: filter out company_only rows for companies that have openings or applications
    tracker_rows = [
        r for r in tracker_rows
        if not (
            r.row_type == "company_only"
            and (
                r.company_id in companies_with_openings
                or r.company_id in companies_with_applications
            )
        )
    ]

    # Sort deterministically: by priority_rank_hint ASC, then company_canonical_name, then opening_id, then application_id
    tracker_rows.sort(key=lambda r: (
        r.priority_rank_hint,
        r.company_canonical_name or "",
        r.opening_id or 0,
        r.application_id or 0,
    ))

    return tracker_rows


# ---------------------------------------------------------------------------
# Filtering
# ---------------------------------------------------------------------------

def filter_tracker_rows(
    rows: list[TrackerRow],
    *,
    company_id: int | None = None,
    canonical_name: str | None = None,
    status: str | None = None,
    row_type: str | None = None,
    only_actionable: bool = False,
    only_needs_review: bool = False,
    limit: int | None = None,
) -> list[TrackerRow]:
    """Apply filters to tracker rows. Rows must already be sorted."""
    result = rows

    if company_id is not None:
        result = [r for r in result if r.company_id == company_id]

    if canonical_name is not None:
        result = [r for r in result if r.company_canonical_name == canonical_name]

    if status is not None:
        result = [r for r in result if r.application_status == status]

    if row_type is not None:
        result = [r for r in result if r.row_type == row_type]

    if only_actionable:
        result = [r for r in result if r.actionable_now]

    if only_needs_review:
        result = [r for r in result if r.needs_manual_review]

    if limit is not None and limit > 0:
        result = result[:limit]

    return result


# ---------------------------------------------------------------------------
# Row type counting
# ---------------------------------------------------------------------------

def count_row_types(rows: list[TrackerRow]) -> dict[str, int]:
    """Count rows by row_type."""
    counts: dict[str, int] = {}
    for r in rows:
        counts[r.row_type] = counts.get(r.row_type, 0) + 1
    return counts


# ---------------------------------------------------------------------------
# Export metadata (INIT-0130)
# ---------------------------------------------------------------------------

@dataclass(slots=True)
class ReportMetadata:
    """Profile snapshot attached to every export for reproducibility.

    Allows a report consumer to know exactly which profile produced the scores
    and which scoring version was in effect — making exports stable across
    profile changes and auditable.
    """
    profile_display_name: str
    profile_is_compat_default: bool
    profile_target_roles: tuple[str, ...]
    profile_target_locations: tuple[str, ...]
    profile_target_countries: tuple[str, ...]
    profile_remote_policy: str
    scoring_version: str = "INIT-0130"
    generated_at: str = ""

    def to_dict(self) -> dict[str, object]:
        return {
            "profile_display_name": self.profile_display_name,
            "profile_is_compat_default": self.profile_is_compat_default,
            "profile_target_roles": list(self.profile_target_roles),
            "profile_target_locations": list(self.profile_target_locations),
            "profile_target_countries": list(self.profile_target_countries),
            "profile_remote_policy": self.profile_remote_policy,
            "scoring_version": self.scoring_version,
            "generated_at": self.generated_at,
        }


def build_report_metadata(
    profile: "TargetProfile | None" = None,
) -> ReportMetadata:
    """Build export metadata from a TargetProfile (or compat default)."""
    from datetime import datetime, timezone
    from app.profile.target_profile import COMPATIBILITY_DEFAULT

    p = profile if profile is not None else COMPATIBILITY_DEFAULT
    return ReportMetadata(
        profile_display_name=p.display_name,
        profile_is_compat_default=p.is_compat_default,
        profile_target_roles=p.target_roles[:10],
        profile_target_locations=p.target_locations[:5],
        profile_target_countries=p.target_countries,
        profile_remote_policy=p.remote_policy,
        generated_at=datetime.now(timezone.utc).isoformat(),
    )
