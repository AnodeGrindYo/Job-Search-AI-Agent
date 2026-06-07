"""Reusable crawl-and-persist function for registered sources.

Selects sources from the registry that have parsers, fetches each via
a pluggable *fetch_fn*, parses jobs, and upserts companies + openings.
Returns a deterministic summary dict.

Supports three extraction modes:
- **CSS parsers** (existing): hand-coded per-source parsers for job boards.
- **LLM careers** (existing): specialized LLM extraction for company
  careers pages (``source_type == "company_careers"``).
- **LLM generic** (new): generic LLM extraction for any job page.
  Used as fallback when no CSS parser is registered and
  ``enable_llm_extraction=True``.

This module is used by the autopilot worker and can be called from any
context that provides a database connection and a fetch function.
"""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from typing import Callable
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

FetchFn = Callable[[str], str | None]
ParserLookupFn = Callable[[str], Callable[[str], list[dict]] | None]


_API_PARSER_NAMES = frozenset({"greenhouse_api", "lever_api", "ashby_api"})


def _normalize_positive_limit(value: int | None) -> int | None:
    if value is None:
        return None
    try:
        normalized = int(value)
    except (TypeError, ValueError):
        return None
    return normalized if normalized > 0 else None


def _replace_query_param(url: str, name: str, value: str) -> str:
    parts = urlsplit(url)
    pairs = parse_qsl(parts.query, keep_blank_values=True)
    replaced = False
    updated_pairs: list[tuple[str, str]] = []
    for key, existing_value in pairs:
        if key.lower() == name.lower():
            updated_pairs.append((key, value))
            replaced = True
        else:
            updated_pairs.append((key, existing_value))
    if not replaced:
        updated_pairs.append((name, value))
    return urlunsplit(
        (
            parts.scheme,
            parts.netloc,
            parts.path,
            urlencode(updated_pairs, doseq=True),
            parts.fragment,
        )
    )


def _crawl_urls_for_source(
    *,
    root_url: str,
    pagination_expectation: str,
    page_limit: int | None,
) -> tuple[str, ...]:
    """Return a bounded crawl frontier for one source."""
    normalized_limit = _normalize_positive_limit(page_limit)
    if normalized_limit is None or normalized_limit <= 1:
        return (root_url,)
    if pagination_expectation != "numbered_pages":
        return (root_url,)

    urls = [root_url]
    for page_number in range(2, normalized_limit + 1):
        urls.append(_replace_query_param(root_url, "page", str(page_number)))
    return tuple(dict.fromkeys(urls))


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def _source_rotation_metadata(
    connection: sqlite3.Connection,
    source_ids: list[int],
) -> dict[int, tuple[str | None, float | None]]:
    if not source_ids:
        return {}
    placeholders = ", ".join("?" for _ in source_ids)
    rows = connection.execute(
        f"""
        SELECT id, last_checked_at, yield_score
        FROM sources_registry
        WHERE id IN ({placeholders});
        """,
        tuple(source_ids),
    ).fetchall()
    return {int(row[0]): (row[1], row[2]) for row in rows}


def _rotation_key(
    source_id: int,
    metadata: dict[int, tuple[str | None, float | None]],
) -> tuple[int, float, int]:
    last_checked_at, yield_score = metadata.get(source_id, (None, None))
    freshness_rank = 0 if last_checked_at is None else 1
    yield_rank = -(float(yield_score) if yield_score is not None else -1.0)
    return (freshness_rank, yield_rank, source_id)


def run_crawl_sources(
    connection: sqlite3.Connection,
    *,
    fetch_fn: FetchFn,
    max_sources: int | None = None,
    source_ids: list[int] | None = None,
    dry_run: bool = False,
    enable_llm_extraction: bool = False,
    page_limit: int | None = None,
    links_per_page_limit: int | None = None,
    parser_lookup: ParserLookupFn | None = None,
    target_roles: tuple[str, ...] | None = None,
    target_locations: tuple[str, ...] | None = None,
) -> dict:
    """Crawl registered sources and persist discovered openings.

    Args:
        connection: Open SQLite connection.
        fetch_fn: Callable(url) -> HTML string or None on failure.
        max_sources: Maximum number of sources to crawl (None = all).
        source_ids: Optional list of specific source IDs to crawl.
        dry_run: If True, skip persistence.
        enable_llm_extraction: If True, sources without a CSS parser
            are processed via LLM extraction.  ``company_careers`` sources
            use the specialised careers parser; all other types use the
            generic LLM job extractor (requires a running Ollama instance).
        page_limit: Maximum pages to fetch per source for supported pagination
            shapes.  ``None`` preserves the historical single-page behavior.
        links_per_page_limit: Maximum parsed listings to keep per fetched page.
        parser_lookup: Optional parser registry override, mainly for tests and
            CLI compatibility seams.
        target_roles: Optional active-profile role preferences forwarded to
            ``score_job_opening`` for profile-driven scoring. ``None`` keeps
            the scorer in its generic, profile-agnostic mode.
        target_locations: Optional active-profile location preferences
            forwarded to ``score_job_opening`` for profile-driven scoring.
            ``None`` keeps the scorer in its generic, profile-agnostic mode.

    Returns:
        Summary dict with total_selected, total_crawled, total_parsed,
        total_persisted, and per-source details.
    """
    from app.db.persistence.companies import upsert_company
    from app.db.persistence.job_openings import upsert_job_opening
    from app.db.persistence.sources_registry import update_source_crawl_lifecycle
    from app.parsers.registry import get_parser_for_source, is_llm_parseable_source
    from app.scoring.normalizer import (
        infer_remote_type,
        infer_seniority,
        normalize_location,
        normalize_title,
    )
    from app.scoring.scorer import score_job_opening
    from app.sources import SourceRegistryRepository

    # Select sources that have a status suitable for crawling
    repository = SourceRegistryRepository(connection)
    all_sources = repository.list_sources()
    resolve_parser = parser_lookup or get_parser_for_source

    # Filter to active sources with parsers (CSS or LLM)
    eligible = []
    for registered_source in all_sources:
        src = registered_source.definition
        if source_ids is not None and registered_source.source_id not in source_ids:
            continue
        if not src.root_url:
            continue
        has_css_parser = (
            resolve_parser(src.source_name) is not None
            or (src.parser_name is not None and resolve_parser(src.parser_name) is not None)
        )
        # LLM extraction: company_careers uses specialized parser,
        # all other sources use the generic LLM extractor as fallback.
        can_use_llm = enable_llm_extraction and not has_css_parser
        if not has_css_parser and not can_use_llm:
            continue
        if src.status not in (None, "active", "seed", "pending", "discovered", "promoted"):
            continue
        eligible.append(registered_source)

    rotation_metadata = _source_rotation_metadata(
        connection,
        [registered_source.source_id for registered_source in eligible],
    )
    eligible = sorted(
        eligible,
        key=lambda registered_source: _rotation_key(
            registered_source.source_id,
            rotation_metadata,
        ),
    )

    if max_sources is not None and max_sources > 0:
        eligible = eligible[:max_sources]

    total_selected = len(eligible)
    total_crawled = 0
    total_failed = 0
    total_parsed = 0
    total_persisted = 0
    source_summaries: list[dict] = []

    listing_limit = _normalize_positive_limit(links_per_page_limit)

    for registered_source in eligible:
        src = registered_source.definition
        parser = resolve_parser(src.source_name) or (
            resolve_parser(src.parser_name) if src.parser_name is not None else None
        )
        use_llm = parser is None and enable_llm_extraction
        # Determine which LLM path: specialized careers parser or generic extractor
        use_llm_careers = (
            use_llm and is_llm_parseable_source(src.source_type)
        )
        use_llm_generic = use_llm and not use_llm_careers

        if parser is None and not use_llm:
            continue  # already filtered, but defensive

        crawl_urls = _crawl_urls_for_source(
            root_url=src.root_url or "",
            pagination_expectation=registered_source.crawl_planning.pagination_expectation,
            page_limit=page_limit,
        )
        source_pages_attempted = 0
        source_pages_succeeded = 0
        source_pages_failed = 0
        source_parsed = 0
        source_persisted = 0
        source_errors: list[str] = []
        source_had_exception = False
        parser_type = "none"

        try:
            for crawl_url in crawl_urls:
                source_pages_attempted += 1
                try:
                    html = fetch_fn(crawl_url)
                    if html is None:
                        source_pages_failed += 1
                        source_errors.append(f"fetch_failed: {crawl_url}")
                        continue

                    total_crawled += 1

                    if use_llm_careers:
                        from app.parsers.llm_careers import (
                            parse_careers_page,
                            simplify_html_for_llm,
                        )
                        simplified = simplify_html_for_llm(html)
                        jobs = parse_careers_page(simplified, src.source_name)
                        parser_type = "llm_careers"
                    elif use_llm_generic:
                        from app.parsers.llm_job_extractor import extract_jobs
                        jobs = extract_jobs(html, src.source_name)
                        parser_type = "llm_generic"
                    else:
                        jobs = parser(html)
                        if src.parser_name in _API_PARSER_NAMES:
                            parser_type = "api"
                        else:
                            parser_type = "css"

                    if listing_limit is not None:
                        jobs = jobs[:listing_limit]

                    source_pages_succeeded += 1
                    page_parsed = len(jobs)
                    source_parsed += page_parsed
                    total_parsed += page_parsed

                    if not dry_run:
                        for job in jobs:
                            company_raw: str = job.get("company") or ""
                            if not company_raw.strip():
                                continue
                            canonical_name = company_raw.strip().lower()
                            company_record = upsert_company(
                                connection,
                                name=company_raw.strip(),
                                canonical_name=canonical_name,
                            )
                            connection.commit()

                            canonical_url: str | None = job.get("url") or None
                            raw_title: str = job.get("title") or ""
                            if not raw_title.strip():
                                continue
                            if canonical_url is None:
                                continue

                            raw_loc: str | None = job.get("location") or None
                            norm_title = normalize_title(raw_title.strip())
                            norm_loc = normalize_location(raw_loc)
                            remote_type = infer_remote_type(raw_title, raw_loc)
                            seniority = infer_seniority(raw_title)
                            score, reasons, rejections = score_job_opening(
                                raw_title,
                                raw_loc,
                                target_locations=target_locations,
                                target_roles=target_roles,
                            )
                            reasons_json = json.dumps(reasons) if reasons else None
                            rejections_json = json.dumps(rejections) if rejections else None
                            description_text = job.get("description") or job.get("snippet") or None
                            description_source = job.get("description_source") or (
                                "listing_snippet" if description_text else None
                            )

                            upsert_job_opening(
                                connection,
                                company_id=company_record.id,
                                source_id=registered_source.source_id,
                                raw_title=raw_title.strip(),
                                normalized_title=norm_title,
                                raw_location=raw_loc,
                                normalized_location=norm_loc,
                                remote_type=remote_type,
                                canonical_url=canonical_url,
                                salary_raw=job.get("salary") or None,
                                published_at=job.get("published") or None,
                                description_text=description_text,
                                description_source=description_source,
                                relevance_score=score,
                                seniority_hint=seniority,
                                relevance_reasons=reasons_json,
                                rejection_reasons=rejections_json,
                                status="discovered",
                            )
                            connection.commit()
                            source_persisted += 1
                except Exception as exc:
                    source_had_exception = True
                    if parser_type == "none":
                        parser_type = "unknown"
                    source_pages_failed += 1
                    source_errors.append(f"{crawl_url}: {exc}")

            total_persisted += source_persisted
            lifecycle_record = None
            if not dry_run and source_pages_succeeded > 0:
                lifecycle_record = update_source_crawl_lifecycle(
                    connection,
                    registered_source.source_id,
                    parsed_count=source_parsed,
                    checked_at=_utc_now_iso(),
                )
                connection.commit()
            if source_pages_succeeded == 0:
                status = "error" if source_had_exception else "fetch_failed"
                total_failed += 1
            elif source_pages_failed > 0:
                status = "partial"
            else:
                status = "ok"
            source_summaries.append({
                "source_id": registered_source.source_id,
                "source_name": src.source_name,
                "status": status,
                "parser_type": parser_type,
                "pagination_expectation": registered_source.crawl_planning.pagination_expectation,
                "pages_attempted": source_pages_attempted,
                "pages_succeeded": source_pages_succeeded,
                "pages_failed": source_pages_failed,
                "parsed": source_parsed,
                "persisted": source_persisted,
                "consecutive_empty_crawls": (
                    lifecycle_record.consecutive_empty_crawls
                    if lifecycle_record is not None
                    else None
                ),
                "auto_inactivated": (
                    lifecycle_record is not None
                    and lifecycle_record.status == "inactive"
                    and src.status != "inactive"
                ),
                "errors": source_errors,
            })

        except Exception as exc:
            total_failed += 1
            source_summaries.append({
                "source_id": registered_source.source_id,
                "source_name": src.source_name,
                "status": "error",
                "parser_type": "unknown",
                "error": str(exc),
                "pagination_expectation": registered_source.crawl_planning.pagination_expectation,
                "pages_attempted": source_pages_attempted,
                "pages_succeeded": source_pages_succeeded,
                "pages_failed": source_pages_failed,
                "parsed": 0,
                "persisted": 0,
                "errors": source_errors,
            })

    return {
        "total_selected": total_selected,
        "total_crawled": total_crawled,
        "total_failed": total_failed,
        "total_parsed": total_parsed,
        "total_persisted": total_persisted,
        "dry_run": dry_run,
        "sources": source_summaries,
    }
