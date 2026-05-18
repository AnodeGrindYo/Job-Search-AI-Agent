"""Multi-source crawl execution handler."""

from __future__ import annotations

import argparse
import json
import sys

from app.config import load_config
from app.crawlers.crawl4ai_adapter import Crawl4AIAdapter
from app.crawlers.run_sources import run_crawl_sources
from app.db import bootstrap_from_config, connect_database
from app.parsers.registry import get_parser_for_source
from app.sources import (
    CrawlTargetSelection,
    SourceRegistryRepository,
    select_crawl_targets,
)


def _overall_status(summary: dict[str, object]) -> str:
    total_selected = int(summary.get("total_selected") or 0)
    total_crawled = int(summary.get("total_crawled") or 0)
    total_failed = int(summary.get("total_failed") or 0)
    if total_selected == 0 or total_failed == 0:
        return "ok"
    if total_crawled > 0:
        return "partial"
    return "error"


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

        adapter = Crawl4AIAdapter()

        def fetch_fn(url: str) -> str | None:
            result = adapter.fetch_url(url)
            if not result.get("success"):
                raise RuntimeError(
                    result.get("error_message") or f"HTTP {result.get('status_code')}"
                )
            html = result.get("html")
            return str(html) if html else None

        summary = run_crawl_sources(
            connection,
            fetch_fn=fetch_fn,
            source_ids=[source.source_id for source in sources],
            page_limit=getattr(args, "page_limit", None),
            links_per_page_limit=getattr(args, "links_per_page_limit", None),
            parser_lookup=get_parser_for_source,
        )
        summary.pop("dry_run", None)
        summary["status"] = _overall_status(summary)

        if int(summary.get("total_persisted") or 0) > 0:
            from app.sources.quality_tracking import update_all_source_yields

            update_all_source_yields(connection)
            connection.commit()

    finally:
        connection.close()

    print(json.dumps(summary))
    return 0 if summary["status"] in ("ok", "partial") else 1
