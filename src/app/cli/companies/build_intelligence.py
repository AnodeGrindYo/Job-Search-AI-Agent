"""CLI handler for companies build-intelligence command."""

from __future__ import annotations

import argparse
import json
import sys

from app.config import load_config
from app.db import bootstrap_from_config, connect_database
from app.enrichment.company_intelligence import run_intelligence_pipeline


def handle_companies_build_intelligence(args: argparse.Namespace) -> int:
    config = load_config(args.root_dir)
    sqlite_path = bootstrap_from_config(config)
    connection = connect_database(sqlite_path)

    try:
        company_id = getattr(args, "company_id", None)
        canonical_name = getattr(args, "canonical_name", None)
        only_missing = getattr(args, "only_missing", False)
        limit = getattr(args, "limit", None)

        result = run_intelligence_pipeline(
            connection,
            company_id=company_id,
            canonical_name=canonical_name,
            only_missing=only_missing,
            limit=limit,
        )
        print(json.dumps(result, ensure_ascii=False, sort_keys=True))
        return 0
    except ValueError as exc:
        print(json.dumps({"error": str(exc)}), file=sys.stderr)
        return 2
    finally:
        connection.close()
