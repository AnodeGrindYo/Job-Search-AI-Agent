"""CLI handler for companies harvest-intelligence command."""

from __future__ import annotations

import argparse
import json
import sys

from app.config import load_config
from app.db import bootstrap_from_config, connect_database
from app.enrichment.company_evidence_harvest import (
    _null_fetcher,
    run_evidence_harvest_pipeline,
    simple_http_fetcher,
)


def handle_companies_harvest_intelligence(args: argparse.Namespace) -> int:
    config = load_config(args.root_dir)
    sqlite_path = bootstrap_from_config(config)
    connection = connect_database(sqlite_path)

    try:
        company_id = getattr(args, "company_id", None)
        canonical_name = getattr(args, "canonical_name", None)
        only_missing = getattr(args, "only_missing", False)
        limit = getattr(args, "limit", None)
        max_pages = getattr(args, "max_pages_per_company", 10)
        include_opening_urls = getattr(args, "include_opening_urls", False)
        include_source_urls = getattr(args, "include_source_urls", False)
        dry_run = getattr(args, "dry_run", False)

        fetcher = _null_fetcher if dry_run else simple_http_fetcher

        result = run_evidence_harvest_pipeline(
            connection,
            company_id=company_id,
            canonical_name=canonical_name,
            only_missing=only_missing,
            limit=limit,
            max_pages_per_company=max_pages,
            include_opening_urls=include_opening_urls,
            include_source_urls=include_source_urls,
            dry_run=dry_run,
            fetcher=fetcher,
        )
        print(json.dumps(result, ensure_ascii=False, sort_keys=True))
        return 0
    except ValueError as exc:
        print(json.dumps({"error": str(exc)}), file=sys.stderr)
        return 2
    finally:
        connection.close()
