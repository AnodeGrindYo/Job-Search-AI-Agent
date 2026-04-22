"""Read-only platform adaptation and parser readiness profiling.

This module turns existing local source, parser, crawl, discovery, and yield
signals into inspectable profiles. It does not crawl, mutate registry state, or
execute generated parser code.
"""

from __future__ import annotations

import sqlite3
from dataclasses import asdict, dataclass

from app.db.persistence.sources_registry import SourceRecord, list_sources
from app.parsers.registry import get_parser_for_source, is_llm_parseable_source


PARSER_SUPPORT_DETERMINISTIC = "deterministic_parser"
PARSER_SUPPORT_LLM_ELIGIBLE = "llm_eligible"
PARSER_SUPPORT_METADATA_ONLY = "metadata_only"
PARSER_SUPPORT_UNSUPPORTED = "unsupported"

READINESS_READY = "ready"
READINESS_MONITOR = "monitor"
READINESS_NEEDS_REVIEW = "needs_review"
READINESS_BLOCKED = "blocked"

RECOMMENDATION_HEALTHY = "healthy_parser_signals"
RECOMMENDATION_COLLECT_EVIDENCE = "collect_crawl_evidence"
RECOMMENDATION_ENABLE_SOURCE = "parser_ready_but_source_not_enabled"
RECOMMENDATION_RECOMPUTE_YIELD = "recompute_yield"
RECOMMENDATION_REVIEW_LOW_YIELD = "review_low_yield"
RECOMMENDATION_INSPECT_ZERO_YIELD = "inspect_zero_yield"
RECOMMENDATION_USE_LLM = "use_llm_extraction_path"
RECOMMENDATION_IMPLEMENT_PARSER = "implement_parser_contract"
RECOMMENDATION_DEFINE_STRATEGY = "define_parser_strategy"
RECOMMENDATION_ADD_ROOT_URL = "add_root_url"

CRAWL_ELIGIBLE_STATUSES = frozenset({"active", "seed", "discovered", "promoted"})
LOW_YIELD_THRESHOLD = 0.5


@dataclass(frozen=True, slots=True)
class DiscoverySignals:
    candidate_mentions: int
    promotable_candidate_mentions: int
    pending_candidate_mentions: int
    accepted_candidate_mentions: int
    rejected_candidate_mentions: int


@dataclass(frozen=True, slots=True)
class PlatformEvidence:
    source_id: int
    source_name: str
    source_type: str
    root_url: str | None
    status: str
    access_mode: str | None
    success_rate: float | None
    last_checked_at: str | None
    next_check_at: str | None
    parser_name: str | None
    parser_support_status: str
    deterministic_parser_available: bool
    llm_extraction_eligible: bool
    parser_metadata_present: bool
    crawl_status_eligible: bool
    openings_extracted_count: int
    openings_relevant_count: int
    yield_score: float | None
    last_yield_computed_at: str | None
    persisted_opening_count: int
    discovery_signals: DiscoverySignals
    evidence_notes: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class PlatformRecommendation:
    status_code: str
    readiness: str
    severity: str
    summary: str
    actions: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class PlatformReadinessProfile:
    evidence: PlatformEvidence
    recommendation: PlatformRecommendation


def classify_parser_support(source: SourceRecord) -> str:
    """Classify parser support from executable parser state, not metadata alone."""
    if get_parser_for_source(source.source_name) is not None:
        return PARSER_SUPPORT_DETERMINISTIC
    if is_llm_parseable_source(source.source_type):
        return PARSER_SUPPORT_LLM_ELIGIBLE
    if source.parser_name:
        return PARSER_SUPPORT_METADATA_ONLY
    return PARSER_SUPPORT_UNSUPPORTED


def _table_exists(connection: sqlite3.Connection, table_name: str) -> bool:
    row = connection.execute(
        "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?;",
        (table_name,),
    ).fetchone()
    return row is not None


def _persisted_opening_count(
    connection: sqlite3.Connection,
    *,
    source_id: int,
) -> int:
    if not _table_exists(connection, "job_openings"):
        return 0

    row = connection.execute(
        "SELECT COUNT(*) FROM job_openings WHERE source_id = ?;",
        (source_id,),
    ).fetchone()
    return int(row[0] or 0) if row else 0


def _discovery_signals(
    connection: sqlite3.Connection,
    source: SourceRecord,
) -> DiscoverySignals:
    if not _table_exists(connection, "source_candidates"):
        return DiscoverySignals(0, 0, 0, 0, 0)

    clauses = [
        "promoted_source_id = ?",
        "duplicate_of_source_id = ?",
    ]
    parameters: list[object] = [source.id, source.id]
    if source.root_url:
        clauses.append("root_url = ?")
        parameters.append(source.root_url)
        clauses.append("discovered_url = ?")
        parameters.append(source.root_url)

    row = connection.execute(
        f"""
        SELECT
            COUNT(*),
            SUM(CASE WHEN is_promotable = 1 THEN 1 ELSE 0 END),
            SUM(CASE WHEN review_status = 'pending' THEN 1 ELSE 0 END),
            SUM(CASE WHEN review_status = 'accepted' THEN 1 ELSE 0 END),
            SUM(CASE WHEN review_status = 'rejected' THEN 1 ELSE 0 END)
        FROM source_candidates
        WHERE {" OR ".join(clauses)};
        """,
        tuple(parameters),
    ).fetchone()
    if row is None:
        return DiscoverySignals(0, 0, 0, 0, 0)

    return DiscoverySignals(
        candidate_mentions=int(row[0] or 0),
        promotable_candidate_mentions=int(row[1] or 0),
        pending_candidate_mentions=int(row[2] or 0),
        accepted_candidate_mentions=int(row[3] or 0),
        rejected_candidate_mentions=int(row[4] or 0),
    )


def _evidence_notes(
    source: SourceRecord,
    *,
    support_status: str,
    persisted_opening_count: int,
) -> tuple[str, ...]:
    notes: list[str] = []

    if source.parser_name and support_status == PARSER_SUPPORT_METADATA_ONLY:
        notes.append("parser_name_is_metadata_only")

    if source.source_type == "careers_site" and not is_llm_parseable_source(
        source.source_type
    ):
        notes.append("careers_site_not_llm_parseable_by_current_contract")

    if (
        source.last_yield_computed_at is not None
        and source.openings_extracted_count == 0
    ):
        notes.append("zero_yield_is_ambiguous_without_crawl_error_context")

    if (
        source.last_yield_computed_at is not None
        and persisted_opening_count != source.openings_extracted_count
    ):
        notes.append("persisted_opening_count_differs_from_stored_yield_count")

    return tuple(notes)


def _build_evidence(
    connection: sqlite3.Connection,
    source: SourceRecord,
) -> PlatformEvidence:
    support_status = classify_parser_support(source)
    persisted_count = _persisted_opening_count(connection, source_id=source.id)
    return PlatformEvidence(
        source_id=source.id,
        source_name=source.source_name,
        source_type=source.source_type,
        root_url=source.root_url,
        status=source.status,
        access_mode=source.access_mode,
        success_rate=source.success_rate,
        last_checked_at=source.last_checked_at,
        next_check_at=source.next_check_at,
        parser_name=source.parser_name,
        parser_support_status=support_status,
        deterministic_parser_available=(
            support_status == PARSER_SUPPORT_DETERMINISTIC
        ),
        llm_extraction_eligible=(support_status == PARSER_SUPPORT_LLM_ELIGIBLE),
        parser_metadata_present=bool(source.parser_name),
        crawl_status_eligible=source.status in CRAWL_ELIGIBLE_STATUSES,
        openings_extracted_count=source.openings_extracted_count,
        openings_relevant_count=source.openings_relevant_count,
        yield_score=source.yield_score,
        last_yield_computed_at=source.last_yield_computed_at,
        persisted_opening_count=persisted_count,
        discovery_signals=_discovery_signals(connection, source),
        evidence_notes=_evidence_notes(
            source,
            support_status=support_status,
            persisted_opening_count=persisted_count,
        ),
    )


def _recommend(evidence: PlatformEvidence) -> PlatformRecommendation:
    if not evidence.root_url:
        return PlatformRecommendation(
            status_code=RECOMMENDATION_ADD_ROOT_URL,
            readiness=READINESS_BLOCKED,
            severity="warning",
            summary="The source cannot be crawled until it has a root URL.",
            actions=("Add or confirm the source root_url before parser work.",),
        )

    if evidence.parser_support_status == PARSER_SUPPORT_UNSUPPORTED:
        return PlatformRecommendation(
            status_code=RECOMMENDATION_DEFINE_STRATEGY,
            readiness=READINESS_BLOCKED,
            severity="warning",
            summary="No executable parser, LLM path, or parser metadata is available.",
            actions=("Define the intended parser or extraction strategy.",),
        )

    if evidence.parser_support_status == PARSER_SUPPORT_METADATA_ONLY:
        return PlatformRecommendation(
            status_code=RECOMMENDATION_IMPLEMENT_PARSER,
            readiness=READINESS_NEEDS_REVIEW,
            severity="warning",
            summary="The registry names a parser, but no runtime parser is registered.",
            actions=(
                "Implement and register a deterministic parser, or explicitly map the source to a supported LLM extraction contract.",
            ),
        )

    if evidence.parser_support_status == PARSER_SUPPORT_LLM_ELIGIBLE:
        return PlatformRecommendation(
            status_code=RECOMMENDATION_USE_LLM,
            readiness=READINESS_NEEDS_REVIEW,
            severity="info",
            summary="The source type is eligible for the existing LLM extraction path.",
            actions=(
                "Run a bounded dry-run extraction with supplied or fetched HTML before promoting automation.",
            ),
        )

    if not evidence.crawl_status_eligible:
        return PlatformRecommendation(
            status_code=RECOMMENDATION_ENABLE_SOURCE,
            readiness=READINESS_NEEDS_REVIEW,
            severity="info",
            summary="A deterministic parser exists, but the source status is not crawl-eligible.",
            actions=("Review the source status before enabling scheduled crawl execution.",),
        )

    if evidence.yield_score is None:
        if evidence.persisted_opening_count > 0:
            return PlatformRecommendation(
                status_code=RECOMMENDATION_RECOMPUTE_YIELD,
                readiness=READINESS_MONITOR,
                severity="info",
                summary="Openings exist for this source, but yield metrics are not computed.",
                actions=("Recompute source yield metrics after the next crawl batch.",),
            )
        return PlatformRecommendation(
            status_code=RECOMMENDATION_COLLECT_EVIDENCE,
            readiness=READINESS_MONITOR,
            severity="info",
            summary="The source has executable parser support but no persisted yield evidence yet.",
            actions=("Collect crawl evidence before judging parser quality.",),
        )

    if evidence.openings_extracted_count == 0:
        return PlatformRecommendation(
            status_code=RECOMMENDATION_INSPECT_ZERO_YIELD,
            readiness=READINESS_NEEDS_REVIEW,
            severity="warning",
            summary="Stored yield is zero; that can mean no jobs, parser mismatch, or crawl-page mismatch.",
            actions=(
                "Inspect the latest crawl evidence before changing parser or source status.",
            ),
        )

    if evidence.yield_score < LOW_YIELD_THRESHOLD:
        return PlatformRecommendation(
            status_code=RECOMMENDATION_REVIEW_LOW_YIELD,
            readiness=READINESS_NEEDS_REVIEW,
            severity="warning",
            summary="The source has low relevant-opening yield, but yield alone is not parser failure proof.",
            actions=(
                "Review parsed openings, source scope, and relevance rules before modifying the parser.",
            ),
        )

    return PlatformRecommendation(
        status_code=RECOMMENDATION_HEALTHY,
        readiness=READINESS_READY,
        severity="info",
        summary="The source has executable parser support and positive local yield evidence.",
        actions=("Keep monitoring yield and parsed-opening quality over future crawls.",),
    )


def build_platform_readiness_profiles(
    connection: sqlite3.Connection,
    *,
    source_type: str | None = None,
    status: str | None = None,
    access_mode: str | None = None,
) -> tuple[PlatformReadinessProfile, ...]:
    """Build deterministic read-only profiles for registered sources."""
    sources = list_sources(
        connection,
        source_type=source_type,
        status=status,
        access_mode=access_mode,
    )
    profiles = [
        PlatformReadinessProfile(
            evidence=evidence,
            recommendation=_recommend(evidence),
        )
        for evidence in (_build_evidence(connection, source) for source in sources)
    ]
    profiles.sort(
        key=lambda profile: (
            profile.evidence.source_name,
            profile.evidence.source_type,
            profile.evidence.root_url or "",
            profile.evidence.source_id,
        )
    )
    return tuple(profiles)


def serialize_platform_readiness_profile(
    profile: PlatformReadinessProfile,
) -> dict[str, object]:
    """Serialize a profile with separate evidence and recommendation sections."""
    return {
        "evidence": asdict(profile.evidence),
        "recommendation": asdict(profile.recommendation),
    }


def build_platform_readiness_snapshot(
    connection: sqlite3.Connection,
    *,
    source_type: str | None = None,
    status: str | None = None,
    access_mode: str | None = None,
) -> dict[str, object]:
    """Return a summary plus serialized platform readiness profiles."""
    profiles = build_platform_readiness_profiles(
        connection,
        source_type=source_type,
        status=status,
        access_mode=access_mode,
    )
    support_counts: dict[str, int] = {
        PARSER_SUPPORT_DETERMINISTIC: 0,
        PARSER_SUPPORT_LLM_ELIGIBLE: 0,
        PARSER_SUPPORT_METADATA_ONLY: 0,
        PARSER_SUPPORT_UNSUPPORTED: 0,
    }
    recommendation_counts: dict[str, int] = {}
    for profile in profiles:
        support = profile.evidence.parser_support_status
        support_counts[support] = support_counts.get(support, 0) + 1
        code = profile.recommendation.status_code
        recommendation_counts[code] = recommendation_counts.get(code, 0) + 1

    return {
        "summary": {
            "total_sources": len(profiles),
            "parser_support_counts": support_counts,
            "recommendation_counts": dict(sorted(recommendation_counts.items())),
        },
        "profiles": [
            serialize_platform_readiness_profile(profile)
            for profile in profiles
        ],
    }
