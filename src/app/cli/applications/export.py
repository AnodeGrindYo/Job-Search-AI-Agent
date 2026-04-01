"""CLI handler for exporting application-tracking data to CSV or JSON files."""
from __future__ import annotations

import argparse
import csv
import json
import os
import sys

from app.cli.applications._export_common import (
    EXPORT_FIELDS,
    collect_filters,
    query_applications,
    rows_to_records,
)


def handle_applications_export(args: argparse.Namespace) -> int:
    from app.config import load_config
    from app.db import bootstrap_from_config, connect_database

    fmt = getattr(args, "format", None)
    if fmt not in ("csv", "json"):
        print(f"Invalid format: {fmt!r}. Allowed values: csv, json", file=sys.stderr)
        return 2

    output_path = getattr(args, "output", None)
    if not output_path:
        print("Missing required argument: --output", file=sys.stderr)
        return 2

    config = load_config(args.root_dir)
    sqlite_path = bootstrap_from_config(config)
    connection = connect_database(sqlite_path)
    try:
        rows = query_applications(connection, args)
    finally:
        connection.close()

    records = rows_to_records(rows)

    parent = os.path.dirname(os.path.abspath(output_path))
    os.makedirs(parent, exist_ok=True)

    if fmt == "csv":
        _write_csv(output_path, records)
    else:
        _write_json(output_path, records)

    filters_applied = collect_filters(args)
    summary = {
        "exported_count": len(records),
        "filters_applied": filters_applied,
        "format": fmt,
        "output_path": os.path.abspath(output_path),
        "status": "ok",
    }
    print(json.dumps(summary, sort_keys=True))
    return 0


def _write_csv(output_path, records):
    with open(output_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=EXPORT_FIELDS)
        writer.writeheader()
        for rec in records:
            writer.writerow(rec)


def _write_json(output_path, records):
    ordered = []
    for rec in records:
        ordered.append({k: rec[k] for k in EXPORT_FIELDS})
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(ordered, f, ensure_ascii=False, indent=2, sort_keys=False)
