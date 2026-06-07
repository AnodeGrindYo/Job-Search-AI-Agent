from __future__ import annotations

import sqlite3
import urllib.request
from dataclasses import asdict
from typing import Callable

from fastapi import APIRouter, Depends, Query, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field

from app.crawlers.crawl4ai_adapter import Crawl4AIAdapter
from app.crawlers.run_sources import run_crawl_sources
from app.db.persistence.source_candidates import upsert_source_candidate
from app.db.persistence.sources_registry import list_sources as list_source_records
from app.auth.session import require_admin
from app.server.dependencies import get_db
from app.sources import (
    CrawlTargetSelection,
    SourceRegistryRepository,
    build_catalog_summary,
    build_platform_readiness_snapshot,
    seed_curated_sources,
    select_crawl_targets,
)
from app.sources.active_discovery import run_active_discovery
from app.sources.coverage_report import build_source_coverage_report
from app.sources.discovery_audit import (
    build_discovery_session_id,
    record_discovery_execution,
    utc_now_iso,
)
from app.sources.expand_registry import (
    ExpandRegistryConfig,
    ExpandRegistryValidationError,
    run_expand_registry,
    serialize_report as serialize_expand_registry_report,
    validate_config as validate_expand_registry_config,
)
from app.sources.harvest import HarvestCandidate, run_harvest


router = APIRouter(
    prefix="/admin/sources",
    tags=["admin-sources"],
    dependencies=[Depends(require_admin)],
)


FetchFn = Callable[[str], str | None]


class CrawlRunPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    source_id: int | None = Field(default=None, ge=1)
    source_name: str | None = None
    source_type: str | None = None
    root_url: str | None = None
    status: str | None = None
    access_mode: str | None = None
    crawl_priority: str | None = None
    target_scope: str | None = None
    max_sources: int | None = Field(default=None, ge=1)
    page_limit: int | None = Field(default=None, ge=1)
    links_per_page_limit: int | None = Field(default=None, ge=1)
    dry_run: bool = True
    enable_llm_extraction: bool = False
    confirm_network_access: bool = False


class ExpandRegistryPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    source_id: int | None = Field(default=None, ge=1)
    source_name: str | None = None
    source_type: str | None = None
    root_url: str | None = None
    status: str | None = None
    access_mode: str | None = None
    crawl_priority: str | None = None
    target_scope: str | None = None
    limit_sources: int | None = Field(default=None, ge=0)
    limit_pages_per_source: int | None = Field(default=None, ge=0)
    limit_links_per_page: int | None = Field(default=None, ge=0)
    min_confidence: float = Field(default=0.0, ge=0.0, le=1.0)
    include_external_domains: bool = True
    dry_run: bool = True
    only_job_board: bool = False
    only_company_careers: bool = False
    only_aggregator: bool = False
    skip_existing_root_urls: bool = False
    confirm_network_access: bool = False


class HarvestDiscoveryPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    seed_urls: list[str] = Field(default_factory=list)
    source_ids: list[int] = Field(default_factory=list)
    source_type: str | None = None
    status: str | None = None
    access_mode: str | None = None
    limit_sources: int | None = Field(default=None, ge=0)
    limit_pages: int | None = Field(default=None, ge=0)
    limit_links_per_page: int | None = Field(default=None, ge=0)
    min_confidence: float = Field(default=0.0, ge=0.0, le=1.0)
    include_external_domains: bool = True
    dry_run: bool = True
    confirm_network_access: bool = False


class ActiveDiscoveryPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    query_seeds: list[str] | None = None
    model: str = "qwen3:8b"
    limit_queries: int | None = Field(default=None, ge=1)
    delay_seconds: float = Field(default=0.0, ge=0.0)
    max_results_per_query: int = Field(default=15, ge=1)
    min_relevance: float = Field(default=0.0, ge=0.0, le=1.0)
    dry_run: bool = True
    confirm_network_access: bool = False
    confirm_llm_usage: bool = False


def _error_response(status_code: int, *, error: str, code: str) -> JSONResponse:
    return JSONResponse(status_code=status_code, content={"error": error, "code": code})


def _network_consent_required(action: str) -> JSONResponse:
    return _error_response(
        403,
        error=f"{action} requires confirm_network_access=true",
        code="NETWORK_ACCESS_CONSENT_REQUIRED",
    )


def _llm_consent_required(action: str) -> JSONResponse:
    return _error_response(
        403,
        error=f"{action} requires confirm_llm_usage=true",
        code="LLM_USAGE_CONSENT_REQUIRED",
    )


def _default_fetch(url: str) -> str | None:
    request = urllib.request.Request(
        url,
        headers={
            "User-Agent": (
                "Mozilla/5.0 (compatible; FastJobCrawlerLocalAdmin/1.0; "
                "+https://local.fastjobcrawler)"
            )
        },
    )
    with urllib.request.urlopen(request, timeout=20) as response:
        raw = response.read()
    return raw.decode("utf-8", errors="replace")


def _fetch_fn_from_request(request: Request) -> FetchFn:
    override = getattr(request.app.state, "admin_sources_fetch_fn", None)
    if override is not None:
        return override
    return _default_fetch


def _crawl4ai_fetch_fn() -> FetchFn:
    adapter = Crawl4AIAdapter()

    def fetch(url: str) -> str | None:
        result = adapter.fetch_url(url)
        if not result.get("success"):
            return None
        html = result.get("html")
        return str(html) if html else None

    return fetch


def _serialize_crawl_target(target) -> dict[str, object]:
    definition = target.definition
    return {
        "source_id": target.source_id,
        "source_name": definition.source_name,
        "source_type": definition.source_type,
        "root_url": definition.root_url,
        "access_mode": definition.access_mode,
        "status": definition.status,
        "crawl_priority": target.crawl_planning.crawl_priority,
        "target_scope": target.crawl_planning.target_scope,
        "parser_strategy": target.crawl_planning.parser_strategy,
        "pagination_expectation": target.crawl_planning.pagination_expectation,
    }


def _build_crawl_selection(payload: CrawlRunPayload) -> CrawlTargetSelection:
    return CrawlTargetSelection(
        source_id=payload.source_id,
        source_name=payload.source_name,
        source_type=payload.source_type,
        root_url=payload.root_url,
        status=payload.status,
        access_mode=payload.access_mode,
        crawl_priority=payload.crawl_priority,
        target_scope=payload.target_scope,
    )


def _build_expand_config(payload: ExpandRegistryPayload) -> ExpandRegistryConfig:
    return ExpandRegistryConfig(
        source_id=payload.source_id,
        source_name=payload.source_name,
        source_type=payload.source_type,
        root_url=payload.root_url,
        status=payload.status,
        access_mode=payload.access_mode,
        crawl_priority=payload.crawl_priority,
        target_scope=payload.target_scope,
        limit_sources=payload.limit_sources,
        limit_pages_per_source=payload.limit_pages_per_source,
        limit_links_per_page=payload.limit_links_per_page,
        min_confidence=payload.min_confidence,
        include_external_domains=payload.include_external_domains,
        dry_run=payload.dry_run,
        only_job_board=payload.only_job_board,
        only_company_careers=payload.only_company_careers,
        only_aggregator=payload.only_aggregator,
        skip_existing_root_urls=payload.skip_existing_root_urls,
    )


def _source_urls_for_harvest(
    connection: sqlite3.Connection,
    payload: HarvestDiscoveryPayload,
) -> list[tuple[int | None, str]]:
    selected_ids = set(payload.source_ids)
    records = list_source_records(
        connection,
        source_type=payload.source_type,
        status=payload.status,
        access_mode=payload.access_mode,
    )
    urls: list[tuple[int | None, str]] = []
    for source in records:
        if selected_ids and source.id not in selected_ids:
            continue
        if not source.root_url:
            continue
        urls.append((source.id, source.root_url))
    if payload.limit_sources is not None:
        urls = urls[: payload.limit_sources]
    return urls


def _persist_harvest_candidate(
    connection: sqlite3.Connection,
    candidate: HarvestCandidate,
    *,
    discovery_session_id: str,
) -> tuple[bool, bool]:
    record, created = upsert_source_candidate(
        connection,
        discovered_url=candidate.candidate_url,
        source_name=candidate.anchor_text[:200] if candidate.anchor_text else None,
        source_type_candidate=candidate.candidate_type,
        access_mode_candidate="html",
        discovery_method="harvest_discovery",
        discovery_query=candidate.evidence_notes[:500] if candidate.evidence_notes else None,
        discovered_from_url=candidate.discovered_from_url,
        domain=candidate.domain,
        title_hint=candidate.anchor_text[:500] if candidate.anchor_text else None,
        description_hint=candidate.looks_like,
        confidence_score=candidate.confidence_score,
        is_promotable=candidate.is_promotable,
        promotion_reason=candidate.evidence_notes[:500] if candidate.is_promotable else None,
        rejection_reason=candidate.evidence_notes[:500] if not candidate.is_promotable else None,
        discovery_session_id=discovery_session_id,
        llm_score=candidate.llm_score,
        llm_reasoning=candidate.llm_reasoning,
        llm_site_type=candidate.llm_site_type,
        llm_geographic_scope=candidate.llm_geographic_scope,
        llm_geographic_focus=candidate.llm_geographic_focus,
        llm_resource_focus=candidate.llm_resource_focus,
    )
    return created, record.is_promotable


def _persist_active_candidate(
    connection: sqlite3.Connection,
    **kwargs,
) -> bool:
    _, created = upsert_source_candidate(connection, **kwargs)
    return created


def _record_discovery_log(
    connection: sqlite3.Connection,
    *,
    run_type: str,
    discovery_session_id: str,
    started_at: str,
    sources_checked: int,
    errors_count: int,
    summary: dict[str, object],
    status: str = "ok",
) -> int:
    return record_discovery_execution(
        connection,
        run_type=run_type,
        discovery_session_id=discovery_session_id,
        started_at=started_at,
        finished_at=utc_now_iso(),
        sources_checked=sources_checked,
        errors_count=errors_count,
        summary=summary,
        status=status,
    )


@router.post("/seed")
def seed_sources(connection: sqlite3.Connection = Depends(get_db)) -> dict[str, object]:
    repository = SourceRegistryRepository(connection)
    report = seed_curated_sources(repository)
    connection.commit()
    return {
        "data": {
            "definition_count": report.definition_count,
            "created_count": report.created_count,
            "existing_count": report.existing_count,
            "registered_source_count": len(report.registered_sources),
        }
    }


@router.get("/readiness")
def get_readiness(
    source_type: str | None = Query(default=None),
    status: str | None = Query(default=None),
    access_mode: str | None = Query(default=None),
    summary_only: bool = Query(default=False),
    connection: sqlite3.Connection = Depends(get_db),
) -> dict[str, object]:
    snapshot = build_platform_readiness_snapshot(
        connection,
        source_type=source_type,
        status=status,
        access_mode=access_mode,
    )
    data = {"summary": snapshot["summary"]} if summary_only else snapshot
    return {"data": data}


@router.get("/coverage-report")
def get_coverage_report(
    connection: sqlite3.Connection = Depends(get_db),
) -> dict[str, object]:
    return {"data": build_source_coverage_report(connection)}


@router.get("/catalog-summary")
def get_catalog_summary(
    connection: sqlite3.Connection = Depends(get_db),
) -> dict[str, object]:
    return {"data": build_catalog_summary(connection)}


@router.post("/crawl-run")
def run_selected_crawl(
    payload: CrawlRunPayload,
    connection: sqlite3.Connection = Depends(get_db),
) -> dict[str, object]:
    try:
        selection = _build_crawl_selection(payload)
        targets = list(
            select_crawl_targets(SourceRegistryRepository(connection), selection)
        )
    except ValueError as exc:
        return _error_response(400, error=str(exc), code="INVALID_CRAWL_SELECTION")

    if payload.max_sources is not None:
        targets = targets[: payload.max_sources]

    if payload.dry_run and not payload.confirm_network_access:
        return {
            "data": {
                "status": "dry_run",
                "network_access": "not_requested",
                "selected_source_count": len(targets),
                "sources": [_serialize_crawl_target(target) for target in targets],
            }
        }

    if not payload.confirm_network_access:
        return _network_consent_required("selected crawl run")

    source_ids = [target.source_id for target in targets]
    summary = run_crawl_sources(
        connection,
        fetch_fn=_crawl4ai_fetch_fn(),
        source_ids=source_ids,
        dry_run=payload.dry_run,
        enable_llm_extraction=payload.enable_llm_extraction,
        page_limit=payload.page_limit,
        links_per_page_limit=payload.links_per_page_limit,
    )
    if not payload.dry_run:
        connection.commit()
    summary["requested_source_count"] = len(source_ids)
    return {"data": summary}


@router.post("/expand-registry")
def expand_registry(
    payload: ExpandRegistryPayload,
    request: Request,
    connection: sqlite3.Connection = Depends(get_db),
) -> dict[str, object]:
    if not payload.confirm_network_access:
        return _network_consent_required("registry expansion")

    config = _build_expand_config(payload)
    try:
        validate_expand_registry_config(config)
    except ExpandRegistryValidationError as exc:
        return _error_response(400, error=str(exc), code="INVALID_EXPAND_REGISTRY")

    report = run_expand_registry(
        connection=connection,
        config=config,
        fetch_fn=_fetch_fn_from_request(request),
    )
    if not payload.dry_run:
        connection.commit()
    return {"data": serialize_expand_registry_report(report)}


@router.post("/harvest-discovery")
def harvest_discovery(
    payload: HarvestDiscoveryPayload,
    request: Request,
    connection: sqlite3.Connection = Depends(get_db),
) -> dict[str, object]:
    if not payload.confirm_network_access:
        return _network_consent_required("harvest discovery")

    source_urls = _source_urls_for_harvest(connection, payload)
    seed_urls = [url.strip() for url in payload.seed_urls if url.strip()]
    if not source_urls and not seed_urls:
        return _error_response(
            400,
            error="harvest discovery requires at least one source URL or seed URL",
            code="NO_DISCOVERY_INPUT",
        )

    started_at = utc_now_iso()
    discovery_session_id = build_discovery_session_id("harvest_discovery", now=started_at)

    def persist_fn(candidate: HarvestCandidate) -> tuple[bool, bool]:
        return _persist_harvest_candidate(
            connection,
            candidate,
            discovery_session_id=discovery_session_id,
        )

    report, candidates = run_harvest(
        source_urls=source_urls,
        seed_urls=seed_urls,
        fetch_fn=_fetch_fn_from_request(request),
        persist_fn=persist_fn,
        limit_pages=payload.limit_pages,
        limit_links_per_page=payload.limit_links_per_page,
        min_confidence=payload.min_confidence,
        include_external_domains=payload.include_external_domains,
        dry_run=payload.dry_run,
        discovery_session_id=discovery_session_id,
    )
    data = {
        "report": asdict(report),
        "candidates": [asdict(candidate) for candidate in candidates],
    }
    log_id = _record_discovery_log(
        connection,
        run_type="harvest_discovery",
        discovery_session_id=discovery_session_id,
        started_at=started_at,
        sources_checked=report.sources_used,
        errors_count=len(report.errors),
        summary=data["report"],
        status=report.status,
    )
    connection.commit()
    data["execution_log_id"] = log_id
    return {"data": data}


@router.post("/discover-active")
def discover_active(
    payload: ActiveDiscoveryPayload,
    request: Request,
    connection: sqlite3.Connection = Depends(get_db),
) -> dict[str, object]:
    if not payload.confirm_network_access:
        return _network_consent_required("active discovery")

    classify_fn = getattr(request.app.state, "admin_sources_classify_fn", None)
    generate_fn = getattr(request.app.state, "admin_sources_generate_fn", None)
    if classify_fn is None and not payload.confirm_llm_usage:
        return _llm_consent_required("active discovery classification")
    if payload.query_seeds is None and generate_fn is None and not payload.confirm_llm_usage:
        return _llm_consent_required("active discovery query generation")

    started_at = utc_now_iso()
    discovery_session_id = build_discovery_session_id("active_discovery", now=started_at)
    sources = list_source_records(connection)

    def persist_fn(**kwargs) -> bool:
        return _persist_active_candidate(connection, **kwargs)

    report = run_active_discovery(
        sources,
        model=payload.model,
        generate_fn=generate_fn,
        fetch_fn=_fetch_fn_from_request(request),
        classify_fn=classify_fn,
        persist_fn=persist_fn,
        limit_queries=payload.limit_queries,
        delay_seconds=payload.delay_seconds,
        max_results_per_query=payload.max_results_per_query,
        min_relevance=payload.min_relevance,
        dry_run=payload.dry_run,
        query_seeds=payload.query_seeds,
        discovery_session_id=discovery_session_id,
    )
    data = asdict(report)
    log_id = _record_discovery_log(
        connection,
        run_type="active_discovery",
        discovery_session_id=discovery_session_id,
        started_at=started_at,
        sources_checked=len(sources),
        errors_count=len(report.errors),
        summary=data,
    )
    connection.commit()
    data["execution_log_id"] = log_id
    return {"data": data}
