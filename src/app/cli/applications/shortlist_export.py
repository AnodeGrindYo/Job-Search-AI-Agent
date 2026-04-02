"""CLI handler for exporting an actionable shortlist of applications."""
from __future__ import annotations

import argparse
import csv
import json
import os
import sys


DEFAULT_ACTIONABLE_STATUSES = [
    "draft",
    "ready",
    "to_review",
    "sent",
    "follow_up",
]

STATUS_PRIORITY_ORDER = {
    "follow_up": 0,
    "ready": 1,
    "draft": 2,
    "to_review": 3,
    "sent": 4,
}

SHORTLIST_FIELDS = [
    "application_id",
    "status",
    "application_date",
    "company_id",
    "company_name",
    "opening_id",
    "opening_title",
    "opening_url",
    "channel",
    "notes",
    "created_at",
    "updated_at",
]

SHORTLIST_FIELDS_NO_NOTES = [f for f in SHORTLIST_FIELDS if f != "notes"]


def _query_shortlist(connection, statuses, args):
    """Query applications with LEFT JOINs, filtered to actionable statuses."""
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
    params: list = []

    placeholders = ", ".join("?" for _ in statuses)
    filters.append(f"a.status IN ({placeholders})")
    params.extend(statuses)

    company_id = getattr(args, "company_id", None)
    if company_id is not None:
        filters.append("a.company_id = ?")
        params.append(company_id)

    opening_id = getattr(args, "opening_id", None)
    if opening_id is not None:
        filters.append("a.job_opening_id = ?")
        params.append(opening_id)

    channel = getattr(args, "channel", None)
    if channel is not None:
        filters.append("a.application_type = ?")
        params.append(channel)

    query += " WHERE " + " AND ".join(filters)
    query += " ORDER BY a.id ASC"

    return connection.execute(query, params).fetchall()


def _rows_to_shortlist_records(rows, include_notes):
    """Convert raw SQL rows to ordered dicts for shortlist export."""
    records = []
    for row in rows:
        opening_url = row[8] if row[8] else row[9]
        rec = {
            "application_id": row[0],
            "status": row[1],
            "application_date": row[2],
            "company_id": row[4],
            "company_name": row[5],
            "opening_id": row[6],
            "opening_title": row[7],
            "opening_url": opening_url,
            "channel": row[3],
            "notes": row[10],
            "created_at": row[11],
            "updated_at": row[12],
        }
        if not include_notes:
            del rec["notes"]
        records.append(rec)
    return records


def _sort_key(record):
    """Deterministic sort key: status priority, then application_date asc, then id asc."""
    status = record.get("status", "")
    priority = STATUS_PRIORITY_ORDER.get(status, 999)
    app_date = record.get("application_date") or ""
    app_id = record.get("application_id", 0)
    return (priority, app_date, app_id)


def handle_applications_shortlist_export(args: argparse.Namespace) -> int:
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

    include_notes = getattr(args, "include_notes", "yes") != "no"

    user_statuses = getattr(args, "status", None)
    if user_statuses:
        statuses = list(user_statuses)
    else:
        statuses = list(DEFAULT_ACTIONABLE_STATUSES)

    config = load_config(args.root_dir)
    sqlite_path = bootstrap_from_config(config)
    connection = connect_database(sqlite_path)
    try:
        rows = _query_shortlist(connection, statuses, args)
    finally:
        connection.close()

    records = _rows_to_shortlist_records(rows, include_notes)
    records.sort(key=_sort_key)

    limit = getattr(args, "limit", None)
    if limit is not None:
        records = records[:limit]

    parent = os.path.dirname(os.path.abspath(output_path))
    os.makedirs(parent, exist_ok=True)

    fields = SHORTLIST_FIELDS if include_notes else SHORTLIST_FIELDS_NO_NOTES

    if fmt == "csv":
        _write_csv(output_path, records, fields)
    else:
        _write_json(output_path, records, fields)

    filters_applied = _collect_filters(args)
    summary = {
        "exported_count": len(records),
        "filters_applied": filters_applied,
        "format": fmt,
        "output_path": os.path.abspath(output_path),
        "status": "ok",
        "statuses_used": statuses,
    }
    print(json.dumps(summary, sort_keys=True))
    return 0


def _write_csv(output_path, records, fields):
    with open(output_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        for rec in records:
            writer.writerow(rec)


def _write_json(output_path, records, fields):
    ordered = []
    for rec in records:
        ordered.append({k: rec[k] for k in fields})
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(ordered, f, ensure_ascii=False, indent=2, sort_keys=False)


def _collect_filters(args):
    """Collect applied filter values from CLI args."""
    filters = {}
    for name in ("status", "company_id", "opening_id", "channel", "limit"):
        val = getattr(args, name, None)
        if val is not None:
            filters[name] = val
    return filters
