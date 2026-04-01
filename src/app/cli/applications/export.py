"""CLI handler for exporting application-tracking data to CSV or JSON files."""
from __future__ import annotations

import argparse
import csv
import json
import os
import sys


EXPORT_FIELDS = [
    "application_id",
    "status",
    "application_date",
    "mode",
    "company_id",
    "company_name",
    "opening_id",
    "opening_title",
    "opening_url",
    "notes",
    "created_at",
    "updated_at",
]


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
        rows = _query_applications(connection, args)
    finally:
        connection.close()

    records = _rows_to_records(rows)

    parent = os.path.dirname(os.path.abspath(output_path))
    os.makedirs(parent, exist_ok=True)

    if fmt == "csv":
        _write_csv(output_path, records)
    else:
        _write_json(output_path, records)

    filters_applied = _collect_filters(args)
    summary = {
        "exported_count": len(records),
        "filters_applied": filters_applied,
        "format": fmt,
        "output_path": os.path.abspath(output_path),
        "status": "ok",
    }
    print(json.dumps(summary, sort_keys=True))
    return 0


def _query_applications(connection, args):
    """Query applications with LEFT JOINs to companies and job_openings."""
    query = (
        "SELECT "
        "a.id, "
        "a.status, "
        "a.applied_at, "
        "a.application_type, "
        "a.company_id, "
        "c.name, "
        "a.job_opening_id, "
        "jo.raw_title, "
        "jo.canonical_url, "
        "jo.posting_url, "
        "a.notes, "
        "a.applied_at, "
        "a.applied_at "
        "FROM applications a "
        "LEFT JOIN companies c ON a.company_id = c.id "
        "LEFT JOIN job_openings jo ON a.job_opening_id = jo.id"
    )
    filters = []
    params = []

    status = getattr(args, "status", None)
    if status is not None:
        filters.append("a.status = ?")
        params.append(status)

    company_id = getattr(args, "company_id", None)
    if company_id is not None:
        filters.append("a.company_id = ?")
        params.append(company_id)

    opening_id = getattr(args, "opening_id", None)
    if opening_id is not None:
        filters.append("a.job_opening_id = ?")
        params.append(opening_id)

    if filters:
        query += " WHERE " + " AND ".join(filters)

    query += " ORDER BY a.id ASC"

    limit = getattr(args, "limit", None)
    if limit is not None:
        query += " LIMIT ?"
        params.append(limit)

    return connection.execute(query, params).fetchall()


def _rows_to_records(rows):
    records = []
    for row in rows:
        opening_url = row[8] if row[8] else row[9]
        records.append({
            "application_id": row[0],
            "status": row[1],
            "application_date": row[2],
            "mode": row[3],
            "company_id": row[4],
            "company_name": row[5],
            "opening_id": row[6],
            "opening_title": row[7],
            "opening_url": opening_url,
            "notes": row[10],
            "created_at": row[11],
            "updated_at": row[12],
        })
    return records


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


def _collect_filters(args):
    filters = {}
    for name in ("status", "company_id", "opening_id", "limit"):
        val = getattr(args, name, None)
        if val is not None:
            filters[name] = val
    return filters
