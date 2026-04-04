"""Reusable crawl-and-persist function for registered sources.

Selects sources from the registry that have parsers, fetches each via
a pluggable *fetch_fn*, parses jobs, and upserts companies + openings.
Returns a deterministic summary dict.

Supports two extraction modes:
- **CSS parsers** (existing): hand-coded per-source parsers for job boards.
- **LLM extraction** (new): local LLM extracts structured job data from
  careers pages when ``enable_llm_extraction=True``.

This module is used by the autopilot worker and can be called from any
context that provides a database connection and a fetch function.
"""

from __future__ import annotations

import json
import sqlite3
from typing import Callable

FetchFn = Callable[[str], str | None]


def run_crawl_sources(
    connection: sqlite3.Connection,
    *,
    fetch_fn: FetchFn,
    max_sources: int | None = None,
    source_ids: list[int] | None = None,
    dry_run: bool = False,
    enable_llm_extraction: bool = False,
) -> dict:
    """Crawl registered sources and persist discovered openings.

    Args:
        connection: Open SQLite connection.
        fetch_fn: Callable(url) -> HTML string or None on failure.
        max_sources: Maximum number of sources to crawl (None = all).
        source_ids: Optional list of specific source IDs to crawl.
        dry_run: If True, skip persistence.
        enable_llm_extraction: If True, also process ``company_careers``
            sources via LLM extraction (requires a running Ollama instance).

    Returns:
        Summary dict with total_selected, total_crawled, total_parsed,
        total_persisted, and per-source details.
    """
    from app.db.persistence.companies import upsert_company
    from app.db.persistence.job_openings import upsert_job_opening
    from app.db.persistence.sources_registry import list_sources
    from app.parsers.registry import get_parser_for_source, is_llm_parseable_source
    from app.scoring.normalizer import (
        infer_remote_type,
        infer_seniority,
        normalize_location,
        normalize_title,
    )
    from app.scoring.scorer import score_job_opening

    # Select sources that have a status suitable for crawling
    all_sources = list_sources(connection)

    # Filter to active sources with parsers (CSS or LLM)
    eligible = []
    for src in all_sources:
        if source_ids is not None and src.id not in source_ids:
            continue
        if not src.root_url:
            continue
        has_css_parser = get_parser_for_source(src.source_name) is not None
        has_llm_parser = (
            enable_llm_extraction and is_llm_parseable_source(src.source_type)
        )
        if not has_css_parser and not has_llm_parser:
            continue
        if src.status not in (None, "active", "seed", "discovered", "promoted"):
            continue
        eligible.append(src)

    if max_sources is not None and max_sources > 0:
        eligible = eligible[:max_sources]

    total_selected = len(eligible)
    total_crawled = 0
    total_failed = 0
    total_parsed = 0
    total_persisted = 0
    source_summaries: list[dict] = []

    for src in eligible:
        parser = get_parser_for_source(src.source_name)
        use_llm = (
            parser is None
            and enable_llm_extraction
            and is_llm_parseable_source(src.source_type)
        )

        if parser is None and not use_llm:
            continue  # already filtered, but defensive

        try:
            html = fetch_fn(src.root_url)
            if html is None:
                source_summaries.append({
                    "source_id": src.id,
                    "source_name": src.source_name,
                    "status": "fetch_failed",
                    "parsed": 0,
                    "persisted": 0,
                })
                total_failed += 1
                continue

            total_crawled += 1

            if use_llm:
                from app.parsers.llm_careers import (
                    parse_careers_page,
                    simplify_html_for_llm,
                )
                simplified = simplify_html_for_llm(html)
                jobs = parse_careers_page(simplified, src.source_name)
            else:
                jobs = parser(html)
            source_parsed = len(jobs)
            total_parsed += source_parsed

            source_persisted = 0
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
                    score, reasons, rejections = score_job_opening(raw_title, raw_loc)
                    reasons_json = json.dumps(reasons) if reasons else None
                    rejections_json = json.dumps(rejections) if rejections else None

                    upsert_job_opening(
                        connection,
                        company_id=company_record.id,
                        source_id=src.id,
                        raw_title=raw_title.strip(),
                        normalized_title=norm_title,
                        raw_location=raw_loc,
                        normalized_location=norm_loc,
                        remote_type=remote_type,
                        canonical_url=canonical_url,
                        salary_raw=job.get("salary") or None,
                        published_at=job.get("published") or None,
                        relevance_score=score,
                        seniority_hint=seniority,
                        relevance_reasons=reasons_json,
                        rejection_reasons=rejections_json,
                        status="discovered",
                    )
                    connection.commit()
                    source_persisted += 1

            total_persisted += source_persisted
            source_summaries.append({
                "source_id": src.id,
                "source_name": src.source_name,
                "status": "ok",
                "parsed": source_parsed,
                "persisted": source_persisted,
            })

        except Exception as exc:
            total_failed += 1
            source_summaries.append({
                "source_id": src.id,
                "source_name": src.source_name,
                "status": "error",
                "error": str(exc),
                "parsed": 0,
                "persisted": 0,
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
