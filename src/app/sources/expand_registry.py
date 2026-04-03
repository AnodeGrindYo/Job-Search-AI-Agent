"""Registry-wide source expansion orchestrator.

Iterates over selected registered sources, runs bounded harvest discovery
on each, persists discovered candidates (unless dry-run), and produces a
deterministic machine-readable JSON summary.

Reuses:
- ``app.sources.harvest.run_harvest`` for per-source harvest logic
- ``app.db.persistence.source_candidates.upsert_source_candidate`` for persistence
- ``app.db.persistence.sources_registry.list_sources`` for source selection
- ``app.db.persistence.source_candidates.normalize_url_for_dedupe`` for dedupe
"""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass, field
from typing import Callable

from app.db.persistence.source_candidates import (
    normalize_url_for_dedupe,
    upsert_source_candidate,
)
from app.db.persistence.sources_registry import (
    SourceRecord,
    get_source_by_id,
    list_sources as list_source_records,
)
from app.sources.harvest import (
    HarvestCandidate,
    run_harvest,
)


# ---------------------------------------------------------------------------
# Selection + filter configuration
# ---------------------------------------------------------------------------

@dataclass(frozen=True, slots=True)
class ExpandRegistryConfig:
    """All configuration for a registry-wide expansion run."""

    # Source selection filters (applied to the seed sources)
    source_id: int | None = None
    source_name: str | None = None
    source_type: str | None = None
    root_url: str | None = None
    status: str | None = None
    access_mode: str | None = None
    crawl_priority: str | None = None
    target_scope: str | None = None

    # Expansion execution controls
    limit_sources: int | None = None
    limit_pages_per_source: int | None = None
    limit_links_per_page: int | None = None
    min_confidence: float = 0.0
    include_external_domains: bool = True
    dry_run: bool = False

    # Candidate type filters (applied to discovered candidates, not seed sources)
    only_job_board: bool = False
    only_company_careers: bool = False
    only_aggregator: bool = False

    # Dedupe filter
    skip_existing_root_urls: bool = False


# ---------------------------------------------------------------------------
# Per-source result tracking
# ---------------------------------------------------------------------------

@dataclass(slots=True)
class SourceExpansionResult:
    """Tracks per-source expansion counts."""

    source_id: int
    source_name: str
    root_url: str
    processed: bool = False
    candidate_count: int = 0
    persisted_count: int = 0
    filtered_out_count: int = 0
    skipped_existing_root_url_count: int = 0


# ---------------------------------------------------------------------------
# Validation
# ---------------------------------------------------------------------------

class ExpandRegistryValidationError(Exception):
    """Raised when CLI arguments fail validation."""


def validate_config(config: ExpandRegistryConfig) -> None:
    """Validate expansion configuration. Raises ExpandRegistryValidationError."""
    if config.limit_sources is not None and config.limit_sources < 0:
        raise ExpandRegistryValidationError(
            f"--limit-sources must be non-negative, got {config.limit_sources}"
        )
    if config.limit_pages_per_source is not None and config.limit_pages_per_source < 0:
        raise ExpandRegistryValidationError(
            f"--limit-pages-per-source must be non-negative, got {config.limit_pages_per_source}"
        )
    if config.limit_links_per_page is not None and config.limit_links_per_page < 0:
        raise ExpandRegistryValidationError(
            f"--limit-links-per-page must be non-negative, got {config.limit_links_per_page}"
        )
    if not (0.0 <= config.min_confidence <= 1.0):
        raise ExpandRegistryValidationError(
            f"--min-confidence must be in [0.0, 1.0], got {config.min_confidence}"
        )

    active_type_filters = sum([
        config.only_job_board,
        config.only_company_careers,
        config.only_aggregator,
    ])
    if active_type_filters > 1:
        raise ExpandRegistryValidationError(
            "at most one of --only-job-board, --only-company-careers, "
            "--only-aggregator may be specified"
        )


# ---------------------------------------------------------------------------
# Source selection
# ---------------------------------------------------------------------------

def select_sources(
    connection: sqlite3.Connection,
    config: ExpandRegistryConfig,
) -> list[SourceRecord]:
    """Select seed sources from the registry based on config filters."""
    records = list_source_records(
        connection,
        source_type=config.source_type,
        status=config.status,
        access_mode=config.access_mode,
    )

    filtered: list[SourceRecord] = []
    for src in records:
        if not src.root_url:
            continue
        if config.source_id is not None and src.id != config.source_id:
            continue
        if config.source_name is not None and src.source_name != config.source_name:
            continue
        if config.root_url is not None and src.root_url != config.root_url:
            continue
        filtered.append(src)

    # crawl_priority and target_scope require planning overrides join
    if config.crawl_priority is not None or config.target_scope is not None:
        from app.db.persistence.sources_registry import (
            get_source_crawl_planning_override,
        )
        post_filtered: list[SourceRecord] = []
        for src in filtered:
            override = get_source_crawl_planning_override(
                connection, source_id=src.id,
            )
            if config.crawl_priority is not None:
                if override is None or override.crawl_priority != config.crawl_priority:
                    continue
            if config.target_scope is not None:
                if override is None or override.target_scope != config.target_scope:
                    continue
            post_filtered.append(src)
        filtered = post_filtered

    # Deterministic ordering: source_name, then source_id
    filtered.sort(key=lambda s: (s.source_name, s.id))

    if config.limit_sources is not None:
        filtered = filtered[:config.limit_sources]

    return filtered


# ---------------------------------------------------------------------------
# Existing root_url set for skip-existing-root-urls
# ---------------------------------------------------------------------------

def _build_existing_root_urls(connection: sqlite3.Connection) -> set[str]:
    """Build set of normalized root_urls from current sources_registry."""
    all_sources = list_source_records(connection)
    urls: set[str] = set()
    for src in all_sources:
        if src.root_url:
            urls.add(normalize_url_for_dedupe(src.root_url))
    return urls


# ---------------------------------------------------------------------------
# Candidate type filter
# ---------------------------------------------------------------------------

_CANDIDATE_TYPE_FILTER_MAP = {
    "only_job_board": frozenset({"job_board", "remote_board"}),
    "only_company_careers": frozenset({"company_careers", "ats_endpoint"}),
    "only_aggregator": frozenset({"aggregator"}),
}


def _get_allowed_types(config: ExpandRegistryConfig) -> frozenset[str] | None:
    """Return the set of allowed candidate types, or None if no filter."""
    if config.only_job_board:
        return _CANDIDATE_TYPE_FILTER_MAP["only_job_board"]
    if config.only_company_careers:
        return _CANDIDATE_TYPE_FILTER_MAP["only_company_careers"]
    if config.only_aggregator:
        return _CANDIDATE_TYPE_FILTER_MAP["only_aggregator"]
    return None


# ---------------------------------------------------------------------------
# Main orchestration
# ---------------------------------------------------------------------------

@dataclass(slots=True)
class ExpandRegistryReport:
    """Final result of an expand-registry run."""

    status: str = "ok"
    selected_source_count: int = 0
    processed_source_count: int = 0
    candidate_count_total: int = 0
    candidate_count_persisted: int = 0
    candidate_count_skipped_existing_root_url: int = 0
    candidate_count_filtered_out: int = 0
    candidate_count_by_type: dict[str, int] = field(default_factory=dict)
    sources: list[dict] = field(default_factory=list)
    filters_applied: dict[str, object] = field(default_factory=dict)
    dry_run: bool = False


def run_expand_registry(
    *,
    connection: sqlite3.Connection,
    config: ExpandRegistryConfig,
    fetch_fn: Callable[[str], str | None],
) -> ExpandRegistryReport:
    """Execute the registry-wide source expansion pipeline.

    For each selected registered source:
    1. Use its root_url as the seed URL
    2. Run bounded harvest via ``run_harvest``
    3. Filter candidates by type and existing root_url
    4. Persist candidates unless dry_run
    5. Aggregate counts per source and globally

    Returns a deterministic ExpandRegistryReport.
    """
    validate_config(config)

    sources = select_sources(connection, config)
    allowed_types = _get_allowed_types(config)
    existing_root_urls = (
        _build_existing_root_urls(connection) if config.skip_existing_root_urls else set()
    )

    report = ExpandRegistryReport(
        selected_source_count=len(sources),
        dry_run=config.dry_run,
    )

    # Build filters_applied (sorted keys)
    filters: dict[str, object] = {}
    if config.source_id is not None:
        filters["source_id"] = config.source_id
    if config.source_name is not None:
        filters["source_name"] = config.source_name
    if config.source_type is not None:
        filters["source_type"] = config.source_type
    if config.root_url is not None:
        filters["root_url"] = config.root_url
    if config.status is not None:
        filters["status"] = config.status
    if config.access_mode is not None:
        filters["access_mode"] = config.access_mode
    if config.crawl_priority is not None:
        filters["crawl_priority"] = config.crawl_priority
    if config.target_scope is not None:
        filters["target_scope"] = config.target_scope
    if config.limit_sources is not None:
        filters["limit_sources"] = config.limit_sources
    if config.limit_pages_per_source is not None:
        filters["limit_pages_per_source"] = config.limit_pages_per_source
    if config.limit_links_per_page is not None:
        filters["limit_links_per_page"] = config.limit_links_per_page
    if config.min_confidence > 0.0:
        filters["min_confidence"] = config.min_confidence
    if not config.include_external_domains:
        filters["include_external_domains"] = False
    if config.only_job_board:
        filters["only_job_board"] = True
    if config.only_company_careers:
        filters["only_company_careers"] = True
    if config.only_aggregator:
        filters["only_aggregator"] = True
    if config.skip_existing_root_urls:
        filters["skip_existing_root_urls"] = True
    report.filters_applied = dict(sorted(filters.items()))

    # Global dedupe set across all sources
    global_seen_normalized: set[str] = set()

    for src in sources:
        src_result = SourceExpansionResult(
            source_id=src.id,
            source_name=src.source_name,
            root_url=src.root_url,
        )

        # Build per-source persist function that tracks created status
        per_source_created: list[bool] = []

        def make_persist_fn(conn: sqlite3.Connection):
            def _persist(candidate: HarvestCandidate) -> tuple[bool, bool]:
                record, created = upsert_source_candidate(
                    conn,
                    discovered_url=candidate.candidate_url,
                    source_name=candidate.anchor_text[:200] if candidate.anchor_text else None,
                    source_type_candidate=candidate.candidate_type,
                    access_mode_candidate="html",
                    discovery_method="expand_registry",
                    discovery_query=candidate.evidence_notes[:500] if candidate.evidence_notes else None,
                    discovered_from_url=candidate.discovered_from_url,
                    domain=candidate.domain,
                    title_hint=candidate.anchor_text[:500] if candidate.anchor_text else None,
                    description_hint=candidate.looks_like,
                    confidence_score=candidate.confidence_score,
                    is_promotable=candidate.is_promotable,
                    promotion_reason=candidate.evidence_notes[:500] if candidate.is_promotable else None,
                    rejection_reason=candidate.evidence_notes[:500] if not candidate.is_promotable else None,
                )
                per_source_created.append(created)
                return (created, record.is_promotable)
            return _persist

        persist_fn = make_persist_fn(connection)

        # Dummy persist for dry-run or when we want to filter first
        def noop_persist(candidate: HarvestCandidate) -> tuple[bool, bool]:
            return (True, candidate.is_promotable)

        # Run harvest for this single source
        _, candidates = run_harvest(
            source_urls=[(src.id, src.root_url)],
            seed_urls=[],
            fetch_fn=fetch_fn,
            persist_fn=noop_persist,  # We handle persistence manually below
            limit_pages=config.limit_pages_per_source,
            limit_links_per_page=config.limit_links_per_page,
            min_confidence=config.min_confidence,
            include_external_domains=config.include_external_domains,
            dry_run=True,  # Always dry-run in harvest; we persist below
        )

        src_result.processed = True
        report.processed_source_count += 1

        # Process each candidate with our filters
        for candidate in candidates:
            # Global dedupe across sources
            if candidate.normalized_url in global_seen_normalized:
                continue
            global_seen_normalized.add(candidate.normalized_url)

            src_result.candidate_count += 1
            report.candidate_count_total += 1

            # Candidate type count (always counted, even if filtered out)
            ctype = candidate.candidate_type
            report.candidate_count_by_type[ctype] = (
                report.candidate_count_by_type.get(ctype, 0) + 1
            )

            # Apply candidate type filter
            if allowed_types is not None and ctype not in allowed_types:
                src_result.filtered_out_count += 1
                report.candidate_count_filtered_out += 1
                continue

            # Apply skip-existing-root-urls
            if config.skip_existing_root_urls:
                if candidate.normalized_url in existing_root_urls:
                    src_result.skipped_existing_root_url_count += 1
                    report.candidate_count_skipped_existing_root_url += 1
                    continue

            # Persist (or skip in dry-run)
            if not config.dry_run:
                persist_fn(candidate)

            src_result.persisted_count += 1
            report.candidate_count_persisted += 1

        report.sources.append({
            "source_id": src_result.source_id,
            "source_name": src_result.source_name,
            "root_url": src_result.root_url,
            "processed": src_result.processed,
            "candidate_count": src_result.candidate_count,
            "persisted_count": src_result.persisted_count,
            "filtered_out_count": src_result.filtered_out_count,
            "skipped_existing_root_url_count": src_result.skipped_existing_root_url_count,
        })

    # Sort candidate_count_by_type keys
    report.candidate_count_by_type = dict(sorted(report.candidate_count_by_type.items()))

    return report


def serialize_report(report: ExpandRegistryReport) -> dict:
    """Serialize the report to a JSON-compatible dict with sorted keys."""
    return {
        "candidate_count_by_type": report.candidate_count_by_type,
        "candidate_count_filtered_out": report.candidate_count_filtered_out,
        "candidate_count_persisted": report.candidate_count_persisted,
        "candidate_count_skipped_existing_root_url": report.candidate_count_skipped_existing_root_url,
        "candidate_count_total": report.candidate_count_total,
        "dry_run": report.dry_run,
        "filters_applied": report.filters_applied,
        "processed_source_count": report.processed_source_count,
        "selected_source_count": report.selected_source_count,
        "sources": report.sources,
        "status": report.status,
    }
