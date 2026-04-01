"""CLI handler for exporting filtered job openings to CSV or JSON files."""
from __future__ import annotations

import argparse
import csv
import io
import json
import os
import sys


EXPORT_FIELDS = [
    "opening_id",
    "title",
    "company_name",
    "opening_url",
    "source_name",
    "remote_type",
    "location_raw",
    "score",
    "published_at",
]


def handle_openings_export(args: argparse.Namespace) -> int:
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
        rows = _query_openings(connection, args)
    finally:
        connection.close()

    records = _rows_to_records(rows)

    # Create parent directories if needed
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


def _query_openings(connection, args):
    select_fields = [
        "job_openings.id",
        "job_openings.raw_title",
        "companies.name",
        "job_openings.canonical_url",
        "job_openings.posting_url",
        "sources_registry.source_name",
        "job_openings.remote_type",
        "job_openings.raw_location",
        "job_openings.relevance_score",
        "job_openings.published_at",
    ]
    query = (
        f"SELECT {', '.join(select_fields)} FROM job_openings "
        "LEFT JOIN companies ON job_openings.company_id = companies.id "
        "LEFT JOIN sources_registry ON job_openings.source_id = sources_registry.id"
    )
    filters = []
    params = []

    company = getattr(args, "company", None)
    if company is not None:
        filters.append("job_openings.company_id = ?")
        params.append(company)

    source_name = getattr(args, "source_name", None)
    if source_name is not None:
        filters.append("sources_registry.source_name = ?")
        params.append(source_name)

    remote_type = getattr(args, "remote_type", None)
    if remote_type is not None:
        filters.append("job_openings.remote_type = ?")
        params.append(remote_type)

    min_score = getattr(args, "min_score", None)
    if min_score is not None:
        filters.append("job_openings.relevance_score >= ?")
        params.append(min_score)

    if filters:
        query += " WHERE " + " AND ".join(filters)

    query += " ORDER BY job_openings.relevance_score DESC, job_openings.id ASC"

    limit = getattr(args, "limit", None)
    if limit is not None:
        query += " LIMIT ?"
        params.append(limit)

    return connection.execute(query, params).fetchall()


def _rows_to_records(rows):
    records = []
    for row in rows:
        opening_url = row[3] if row[3] else row[4]
        records.append({
            "opening_id": row[0],
            "title": row[1],
            "company_name": row[2],
            "opening_url": opening_url,
            "source_name": row[5],
            "remote_type": row[6],
            "location_raw": row[7],
            "score": row[8],
            "published_at": row[9],
        })
    return records


def _write_csv(output_path, records):
    with open(output_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=EXPORT_FIELDS)
        writer.writeheader()
        for rec in records:
            writer.writerow(rec)


def _write_json(output_path, records):
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(records, f, indent=2, ensure_ascii=False, sort_keys=False)
        f.write("\n")


def _collect_filters(args):
    filters = {}
    for name in ("company", "source_name", "remote_type", "min_score", "limit"):
        val = getattr(args, name, None)
        if val is not None:
            filters[name] = val
    return filters
