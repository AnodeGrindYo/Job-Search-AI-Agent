"""CLI handler for ``sources expand-registry``."""

from __future__ import annotations

import argparse
import json
import sys

from app.config import load_config
from app.db import bootstrap_from_config, connect_database
from app.sources.expand_registry import (
    ExpandRegistryConfig,
    ExpandRegistryValidationError,
    run_expand_registry,
    serialize_report,
    validate_config,
)


def handle_sources_expand_registry(args: argparse.Namespace) -> int:
    config = ExpandRegistryConfig(
        source_id=getattr(args, "source_id", None),
        source_name=getattr(args, "source_name", None),
        source_type=getattr(args, "source_type", None),
        root_url=getattr(args, "root_url", None),
        status=getattr(args, "status", None),
        access_mode=getattr(args, "access_mode", None),
        crawl_priority=getattr(args, "crawl_priority", None),
        target_scope=getattr(args, "target_scope", None),
        limit_sources=getattr(args, "limit_sources", None),
        limit_pages_per_source=getattr(args, "limit_pages_per_source", None),
        limit_links_per_page=getattr(args, "limit_links_per_page", None),
        min_confidence=getattr(args, "min_confidence", 0.0),
        include_external_domains=not getattr(args, "no_external_domains", False),
        dry_run=getattr(args, "dry_run", False),
        only_job_board=getattr(args, "only_job_board", False),
        only_company_careers=getattr(args, "only_company_careers", False),
        only_aggregator=getattr(args, "only_aggregator", False),
        skip_existing_root_urls=getattr(args, "skip_existing_root_urls", False),
    )

    try:
        validate_config(config)
    except ExpandRegistryValidationError as exc:
        print(
            json.dumps({"status": "error", "message": str(exc)}, sort_keys=True),
            file=sys.stderr,
        )
        return 2

    cfg = load_config(args.root_dir)
    sqlite_path = bootstrap_from_config(cfg)
    connection = connect_database(sqlite_path)

    try:
        import urllib.request

        def fetch_fn(url: str) -> str | None:
            try:
                req = urllib.request.Request(
                    url,
                    headers={"User-Agent": "FastJobCrawler/0.1 ExpandRegistry"},
                )
                with urllib.request.urlopen(req, timeout=30) as resp:
                    return resp.read().decode("utf-8", errors="replace")
            except Exception:
                return None

        report = run_expand_registry(
            connection=connection,
            config=config,
            fetch_fn=fetch_fn,
        )

        if not config.dry_run:
            connection.commit()

    except ExpandRegistryValidationError as exc:
        connection.rollback()
        print(
            json.dumps({"status": "error", "message": str(exc)}, sort_keys=True),
            file=sys.stderr,
        )
        return 2
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()

    print(json.dumps(serialize_report(report), indent=2, sort_keys=True))
    return 0
