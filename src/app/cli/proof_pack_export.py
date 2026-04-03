"""CLI handler for reporting build-proof-pack command."""

from __future__ import annotations

import argparse
import json
import sys


def handle_proof_pack_export(args: argparse.Namespace) -> int:
    from app.config import load_config
    from app.db import bootstrap_from_config, connect_database
    from app.reporting.proof_pack import build_proof_pack

    output_dir = getattr(args, "output_dir", None)
    if not output_dir:
        print(
            json.dumps({"error": "Missing required argument: --output-dir"}),
            file=sys.stderr,
        )
        return 2

    include_json = getattr(args, "include_json", True)
    include_csv = getattr(args, "include_csv", True)
    if not include_json and not include_csv:
        print(
            json.dumps({"error": "At least one of --include-json or --include-csv must be enabled."}),
            file=sys.stderr,
        )
        return 2

    config = load_config(args.root_dir)
    sqlite_path = bootstrap_from_config(config)
    connection = connect_database(sqlite_path)
    try:
        result = build_proof_pack(
            connection,
            output_dir,
            company_id=getattr(args, "company_id", None),
            canonical_name=getattr(args, "canonical_name", None),
            status=getattr(args, "status", None),
            row_type=getattr(args, "row_type", None),
            only_actionable=getattr(args, "only_actionable", False),
            only_needs_review=getattr(args, "only_needs_review", False),
            limit=getattr(args, "limit", None),
            include_json=include_json,
            include_csv=include_csv,
        )
    except Exception as exc:
        print(
            json.dumps({"error": str(exc), "status": "error"}),
            file=sys.stderr,
        )
        return 2
    finally:
        connection.close()

    print(json.dumps(result, sort_keys=True))
    return 0
