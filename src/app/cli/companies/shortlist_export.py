"""CLI handler for exporting an actionable shortlist of companies."""
from __future__ import annotations

import argparse
import csv
import json
import os
import sys


DEFAULT_FIT_SCORE_THRESHOLD = 0.70
DEFAULT_PRIORITY_SCORE_THRESHOLD = 0.70

SHORTLIST_FIELDS = [
    "company_id",
    "name",
    "canonical_name",
    "domain",
    "headquarters_city",
    "has_toulouse_presence",
    "company_type",
    "sector",
    "fit_score",
    "priority_score",
    "openings_count",
    "applications_count",
    "last_opening_url",
    "last_opening_title",
    "notes",
    "created_at",
    "updated_at",
]

SHORTLIST_FIELDS_NO_NOTES = [f for f in SHORTLIST_FIELDS if f != "notes"]


def _build_shortlist_query(args, fit_threshold, priority_threshold):
    """Build the SQL query for the company shortlist with LEFT JOIN aggregates."""
    query = (
        "SELECT "
        "c.id, "
        "c.name, "
        "c.canonical_name, "
        "c.domain, "
        "c.headquarters_city, "
        "c.has_toulouse_presence, "
        "c.company_type, "
        "c.sector, "
        "c.fit_score, "
        "c.priority_score, "
        "c.notes, "
        "c.created_at, "
        "c.updated_at, "
        "COUNT(DISTINCT jo.id) AS openings_count, "
        "COUNT(DISTINCT a.id) AS applications_count, "
        "MAX(COALESCE(jo.canonical_url, jo.posting_url)) AS last_opening_url, "
        "MAX(jo.raw_title) AS last_opening_title "
        "FROM companies c "
        "LEFT JOIN job_openings jo ON jo.company_id = c.id "
        "LEFT JOIN applications a ON a.company_id = c.id"
    )
    where_parts = []
    params: list = []

    # Pre-filters on company fields
    canonical_name = getattr(args, "canonical_name", None)
    if canonical_name is not None:
        where_parts.append("c.canonical_name = ?")
        params.append(canonical_name)

    company_type = getattr(args, "company_type", None)
    if company_type is not None:
        where_parts.append("c.company_type = ?")
        params.append(company_type)

    sector = getattr(args, "sector", None)
    if sector is not None:
        where_parts.append("c.sector = ?")
        params.append(sector)

    headquarters_city = getattr(args, "headquarters_city", None)
    if headquarters_city is not None:
        where_parts.append("c.headquarters_city = ?")
        params.append(headquarters_city)

    has_toulouse_presence = getattr(args, "has_toulouse_presence", None)
    if has_toulouse_presence is not None:
        val = 1 if has_toulouse_presence == "yes" else 0
        where_parts.append("c.has_toulouse_presence = ?")
        params.append(val)

    if where_parts:
        query += " WHERE " + " AND ".join(where_parts)

    query += " GROUP BY c.id"

    # Shortlist eligibility HAVING clause
    having_parts = []
    having_parts.append("applications_count = 0")
    having_parts.append("openings_count > 0")
    having_parts.append(
        "(c.priority_score IS NOT NULL AND c.priority_score >= ?)"
    )
    params.append(priority_threshold)
    having_parts.append(
        "(c.fit_score IS NOT NULL AND c.fit_score >= ?)"
    )
    params.append(fit_threshold)

    query += " HAVING (" + " OR ".join(having_parts) + ")"

    # Post-eligibility filters
    only_without_application = getattr(args, "only_without_application", None)
    if only_without_application == "yes":
        query += " AND applications_count = 0"

    only_with_openings = getattr(args, "only_with_openings", None)
    if only_with_openings == "yes":
        query += " AND openings_count > 0"

    # Deterministic ordering
    query += (
        " ORDER BY "
        "(CASE WHEN applications_count = 0 THEN 0 ELSE 1 END) ASC, "
        "(CASE WHEN openings_count > 0 THEN 0 ELSE 1 END) ASC, "
        "(CASE WHEN c.priority_score IS NOT NULL THEN 0 ELSE 1 END) ASC, "
        "c.priority_score DESC, "
        "(CASE WHEN c.fit_score IS NOT NULL THEN 0 ELSE 1 END) ASC, "
        "c.fit_score DESC, "
        "c.id ASC"
    )

    return query, params


def _rows_to_records(rows, include_notes):
    """Convert raw SQL rows to ordered dicts."""
    records = []
    for row in rows:
        rec = {
            "company_id": row[0],
            "name": row[1],
            "canonical_name": row[2],
            "domain": row[3],
            "headquarters_city": row[4],
            "has_toulouse_presence": bool(row[5]),
            "company_type": row[6],
            "sector": row[7],
            "fit_score": row[8],
            "priority_score": row[9],
            "openings_count": row[13],
            "applications_count": row[14],
            "last_opening_url": row[15],
            "last_opening_title": row[16],
            "notes": row[10],
            "created_at": row[11],
            "updated_at": row[12],
        }
        if not include_notes:
            del rec["notes"]
        records.append(rec)
    return records


def handle_companies_shortlist_export(args: argparse.Namespace) -> int:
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

    min_fit_score = getattr(args, "min_fit_score", None)
    min_priority_score = getattr(args, "min_priority_score", None)
    fit_threshold = float(min_fit_score) if min_fit_score is not None else DEFAULT_FIT_SCORE_THRESHOLD
    priority_threshold = float(min_priority_score) if min_priority_score is not None else DEFAULT_PRIORITY_SCORE_THRESHOLD

    config = load_config(args.root_dir)
    sqlite_path = bootstrap_from_config(config)
    connection = connect_database(sqlite_path)
    try:
        query, params = _build_shortlist_query(args, fit_threshold, priority_threshold)
        rows = connection.execute(query, params).fetchall()
    finally:
        connection.close()

    records = _rows_to_records(rows, include_notes)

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
        "thresholds_used": {
            "fit_score": fit_threshold,
            "priority_score": priority_threshold,
        },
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
    for name in (
        "canonical_name", "company_type", "sector",
        "headquarters_city", "has_toulouse_presence",
        "min_fit_score", "min_priority_score",
        "only_without_application", "only_with_openings",
        "limit",
    ):
        val = getattr(args, name, None)
        if val is not None:
            filters[name] = val
    return filters
