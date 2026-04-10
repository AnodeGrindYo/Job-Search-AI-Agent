"""
Multi-source crawl execution handler.

Iterates sources selected from the registry, fetches each via Crawl4AI,
parses jobs using the parser registry, and persists results with
deduplication via upsert_job_opening. Scoring is applied after each
successful upsert so persisted openings carry relevance data immediately.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from app.config import load_config
from app.crawlers.crawl4ai_adapter import Crawl4AIAdapter
from app.db import bootstrap_from_config, connect_database
from app.db.persistence.companies import upsert_company
from app.db.persistence.job_openings import upsert_job_opening
from app.parsers.registry import get_parser_for_source
from app.scoring.normalizer import infer_remote_type, infer_seniority, normalize_location, normalize_title
from app.scoring.scorer import score_job_opening
from app.sources import (
    CrawlTargetSelection,
    SourceRegistryRepository,
    select_crawl_targets,
)

def handle_crawl_run(args: argparse.Namespace) -> int:
    config = load_config(args.root_dir)
    sqlite_path = bootstrap_from_config(config)
    connection = connect_database(sqlite_path)

    try:
        repository = SourceRegistryRepository(connection)
        selection = CrawlTargetSelection(
            source_id=args.source_id,
            source_name=args.source_name,
            source_type=args.source_type,
            root_url=args.root_url,
            status=args.status,
            access_mode=args.access_mode,
            crawl_priority=args.crawl_priority,
            target_scope=args.target_scope,
        )
        try:
            sources = select_crawl_targets(repository, selection)
        except ValueError as exc:
            print(
                json.dumps({"status": "error", "error": str(exc)}),
                file=sys.stderr,
            )
            return 1

        total_selected = len(sources)
        total_crawled = 0
        total_failed = 0
        total_parsed = 0
        total_persisted = 0
        source_summaries: list[dict] = []

        adapter = Crawl4AIAdapter()

        for source in sources:
            source_name: str = source.definition.source_name
            source_id: int = source.source_id
            crawl_url: str | None = source.definition.root_url

            if not crawl_url:
                source_summaries.append(
                    {
                        "source_id": source_id,
                        "source_name": source_name,
                        "status": "skipped_no_url",
                        "parsed": 0,
                        "persisted": 0,
                    }
                )
                continue

            parser = get_parser_for_source(source_name)
            if parser is None:
                source_summaries.append(
                    {
                        "source_id": source_id,
                        "source_name": source_name,
                        "status": "skipped_no_parser",
                        "parsed": 0,
                        "persisted": 0,
                    }
                )
                continue

            try:
                result = adapter.fetch_url(crawl_url)
                if not result.get("success"):
                    raise RuntimeError(
                        result.get("error_message") or f"HTTP {result.get('status_code')}"
                    )
                total_crawled += 1

                html = result.get("html") or ""
                jobs = parser(html)
                source_parsed = len(jobs)
                total_parsed += source_parsed

                source_persisted = 0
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
                        continue  # upsert_job_opening requires at least canonical_url

                    raw_loc: str | None = job.get("location") or None

                    # Normalization
                    norm_title = normalize_title(raw_title.strip())
                    norm_loc = normalize_location(raw_loc)
                    remote_type = infer_remote_type(raw_title, raw_loc)
                    seniority = infer_seniority(raw_title)

                    # Scoring
                    score, reasons, rejections = score_job_opening(raw_title, raw_loc)
                    reasons_json = json.dumps(reasons) if reasons else None
                    rejections_json = json.dumps(rejections) if rejections else None
                    description_text = job.get("description") or job.get("snippet") or None
                    description_source = job.get("description_source") or (
                        "listing_snippet" if description_text else None
                    )

                    upsert_job_opening(
                        connection,
                        company_id=company_record.id,
                        source_id=source_id,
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

                total_persisted += source_persisted
                source_summaries.append(
                    {
                        "source_id": source_id,
                        "source_name": source_name,
                        "status": "ok",
                        "parsed": source_parsed,
                        "persisted": source_persisted,
                    }
                )

            except Exception as exc:  # noqa: BLE001
                total_failed += 1
                source_summaries.append(
                    {
                        "source_id": source_id,
                        "source_name": source_name,
                        "status": "error",
                        "error": str(exc),
                        "parsed": 0,
                        "persisted": 0,
                    }
                )

        if total_selected == 0 or total_failed == 0:
            overall_status = "ok"
        elif total_crawled > 0:
            overall_status = "partial"
        else:
            overall_status = "error"

        # Recompute yield scores after crawl
        if total_persisted > 0:
            from app.sources.quality_tracking import update_all_source_yields
            update_all_source_yields(connection)
            connection.commit()

    finally:
        connection.close()

    summary = {
        "status": overall_status,
        "total_selected": total_selected,
        "total_crawled": total_crawled,
        "total_failed": total_failed,
        "total_parsed": total_parsed,
        "total_persisted": total_persisted,
        "sources": source_summaries,
    }
    print(json.dumps(summary))
    return 0 if overall_status in ("ok", "partial") else 1
