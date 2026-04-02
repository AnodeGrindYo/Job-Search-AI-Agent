"""CLI handler for master-tracker-export command."""

from __future__ import annotations

import argparse
import csv
import json
import os
import sys

from app.reporting.master_tracker import (
    MASTER_TRACKER_COLUMNS,
    build_master_tracker_projection,
    count_row_types,
    filter_tracker_rows,
)


def handle_master_tracker_export(args: argparse.Namespace) -> int:
    from app.config import load_config
    from app.db import bootstrap_from_config, connect_database

    fmt = getattr(args, "format", None)
    if fmt not in ("csv", "json"):
        print(
            json.dumps({"error": f"Invalid format: {fmt!r}. Allowed: csv, json"}),
            file=sys.stderr,
        )
        return 2

    output_path = getattr(args, "output", None)
    if not output_path:
        print(
            json.dumps({"error": "Missing required argument: --output"}),
            file=sys.stderr,
        )
        return 2

    config = load_config(args.root_dir)
    sqlite_path = bootstrap_from_config(config)
    connection = connect_database(sqlite_path)
    try:
        all_rows = build_master_tracker_projection(connection)
    finally:
        connection.close()

    # Apply filters
    filtered = filter_tracker_rows(
        all_rows,
        company_id=getattr(args, "company_id", None),
        canonical_name=getattr(args, "canonical_name", None),
        status=getattr(args, "status", None),
        row_type=getattr(args, "row_type", None),
        only_actionable=getattr(args, "only_actionable", False),
        only_needs_review=getattr(args, "only_needs_review", False),
        limit=getattr(args, "limit", None),
    )

    records = [r.to_dict() for r in filtered]

    abs_output = os.path.abspath(output_path)
    parent = os.path.dirname(abs_output)
    os.makedirs(parent, exist_ok=True)

    if fmt == "csv":
        _write_csv(abs_output, records)
    else:
        _write_json(abs_output, records)

    filters_applied = _collect_filters(args)
    summary = {
        "exported_count": len(records),
        "filters_applied": filters_applied,
        "format": fmt,
        "output_path": abs_output,
        "row_type_counts": count_row_types(filtered),
        "status": "ok",
    }
    print(json.dumps(summary, sort_keys=True))
    return 0


def _write_csv(output_path: str, records: list[dict]) -> None:
    with open(output_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(MASTER_TRACKER_COLUMNS))
        writer.writeheader()
        for rec in records:
            writer.writerow(rec)


def _write_json(output_path: str, records: list[dict]) -> None:
    ordered = []
    for rec in records:
        ordered.append({k: rec[k] for k in MASTER_TRACKER_COLUMNS})
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(ordered, f, ensure_ascii=False, indent=2, sort_keys=False)


def _collect_filters(args: argparse.Namespace) -> dict:
    filters: dict = {}
    for name in ("company_id", "canonical_name", "status", "row_type", "limit"):
        val = getattr(args, name, None)
        if val is not None:
            filters[name] = val
    if getattr(args, "only_actionable", False):
        filters["only_actionable"] = True
    if getattr(args, "only_needs_review", False):
        filters["only_needs_review"] = True
    return filters
