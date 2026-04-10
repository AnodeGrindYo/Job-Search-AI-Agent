"""
CLI handler for listing job openings with normalization and scoring fields.
"""
from __future__ import annotations

import argparse
import json
from app.db import connect_database, bootstrap_from_config
from app.config import load_config
from app.db.persistence import JobOpeningRecord
from app.db.persistence.job_openings import JOB_OPENING_SELECT

def handle_openings_list(args: argparse.Namespace) -> int:
    import sys
    from app.db.persistence.companies import COMPANY_SELECT, CompanyRecord
    from app.db.persistence.sources_registry import SOURCE_SELECT, SourceRecord
    config = load_config(args.root_dir)
    sqlite_path = bootstrap_from_config(config)
    connection = connect_database(sqlite_path)
    try:
        # Build query with joins for company/source names
        select_fields = [
            "job_openings.id",
            "job_openings.company_id",
            "companies.name AS company_name",
            "job_openings.source_id",
            "sources_registry.source_name AS source_name",
            "job_openings.raw_title",
            "job_openings.normalized_title",
            "job_openings.raw_location",
            "job_openings.normalized_location",
            "job_openings.remote_type",
            "job_openings.canonical_url",
            "job_openings.salary_raw",
            "job_openings.published_at",
            "job_openings.description_text",
            "job_openings.description_source",
            "job_openings.relevance_score",
            "job_openings.seniority_hint",
            "job_openings.status",
            "job_openings.created_at",
            "job_openings.updated_at"
        ]
        query = f"SELECT {', '.join(select_fields)} FROM job_openings "
        query += "LEFT JOIN companies ON job_openings.company_id = companies.id "
        query += "LEFT JOIN sources_registry ON job_openings.source_id = sources_registry.id "
        filters = []
        params = []
        # Filtering
        if getattr(args, "company", None):
            filters.append("job_openings.company_id = ?")
            params.append(args.company)
        if getattr(args, "source_id", None):
            filters.append("job_openings.source_id = ?")
            params.append(args.source_id)
        if getattr(args, "source_name", None):
            filters.append("sources_registry.source_name = ?")
            params.append(args.source_name)
        if getattr(args, "normalized_title", None):
            filters.append("job_openings.normalized_title = ?")
            params.append(args.normalized_title)
        if getattr(args, "remote_type", None):
            filters.append("job_openings.remote_type = ?")
            params.append(args.remote_type)
        if getattr(args, "location", None):
            filters.append("job_openings.normalized_location = ?")
            params.append(args.location)
        if getattr(args, "min_score", None) is not None:
            try:
                min_score = float(args.min_score)
            except Exception:
                print(json.dumps({"error": "Invalid min_score: must be a float"}), file=sys.stderr)
                return 2
            filters.append("job_openings.relevance_score >= ?")
            params.append(min_score)
        if getattr(args, "status", None):
            filters.append("job_openings.status = ?")
            params.append(args.status)
        if filters:
            query += " WHERE " + " AND ".join(filters)
        # Sorting
        if getattr(args, "order", None) == "score_desc" or not getattr(args, "order", None):
            query += " ORDER BY job_openings.relevance_score DESC, job_openings.created_at DESC, job_openings.id ASC"
        elif getattr(args, "order", None) == "score_asc":
            query += " ORDER BY job_openings.relevance_score ASC, job_openings.created_at DESC, job_openings.id ASC"
        elif getattr(args, "order", None) == "recent":
            query += " ORDER BY job_openings.created_at DESC, job_openings.id ASC"
        # Limit
        limit = getattr(args, "limit", 50)
        query += " LIMIT ?"
        params.append(limit)
        try:
            rows = connection.execute(query, params).fetchall()
        except Exception as exc:
            print(json.dumps({"error": str(exc)}), file=sys.stderr)
            return 2
        # Output
        result = []
        for row in rows:
            result.append({
                "id": row[0],
                "company_id": row[1],
                "company_name": row[2],
                "source_id": row[3],
                "source_name": row[4],
                "raw_title": row[5],
                "normalized_title": row[6],
                "raw_location": row[7],
                "normalized_location": row[8],
                "remote_type": row[9],
                "canonical_url": row[10],
                "salary_raw": row[11],
                "published_at": row[12],
                "description_text": row[13],
                "description_source": row[14],
                "relevance_score": row[15],
                "seniority_hint": row[16],
                "status": row[17],
                "created_at": row[18],
                "updated_at": row[19],
            })
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return 0
    finally:
        connection.close()

# --- openings inspect CLI handler ---
def handle_openings_inspect(args: argparse.Namespace) -> int:
    import sys
    from app.db.persistence.job_openings import get_job_opening_by_id
    from app.db.persistence.companies import get_company_by_id
    from app.db.persistence.sources_registry import get_source_by_id
    import os
    config = load_config(args.root_dir)
    if os.environ.get("FASTJOBCRAWLER_SKIP_BOOTSTRAP") == "1":
        sqlite_path = config.database.sqlite_path
    else:
        sqlite_path = bootstrap_from_config(config)
    connection = connect_database(sqlite_path)
    try:
        # Validate argument
        opening_id = getattr(args, "opening_id", None)
        if opening_id is None:
            print("Missing required argument: --opening-id", file=sys.stderr)
            return 2
        try:
            opening_id = int(opening_id)
        except Exception:
            print("Invalid opening id: must be an integer", file=sys.stderr)
            return 2
        opening = get_job_opening_by_id(connection, opening_id)
        if not opening:
            print(f"Opening not found for id={opening_id}", file=sys.stderr)
            return 1
        # Join company and source
        company = get_company_by_id(connection, opening.company_id) if opening.company_id else None
        source = get_source_by_id(connection, opening.source_id) if opening.source_id else None
        # Parse reasons fields
        def parse_json_field(val):
            if val is None:
                return None
            try:
                parsed = json.loads(val)
                if isinstance(parsed, list):
                    return parsed
                return None
            except Exception:
                return None
        result = {
            "opening_id": opening.id,
            "company_id": opening.company_id,
            "source_id": opening.source_id,
            "company_name": company.name if company else None,
            "company_canonical_name": company.canonical_name if company else None,
            "source_name": source.source_name if source else None,
            "raw_title": opening.raw_title,
            "normalized_title": opening.normalized_title,
            "raw_location": opening.raw_location,
            "normalized_location": opening.normalized_location,
            "remote_type": opening.remote_type,
            "canonical_url": opening.canonical_url,
            "salary_raw": opening.salary_raw,
            "published_at": opening.published_at,
            "description_text": opening.description_text,
            "description_source": opening.description_source,
            "created_at": opening.created_at,
            "updated_at": opening.updated_at,
            "relevance_score": opening.relevance_score,
            "seniority_hint": opening.seniority_hint,
            "relevance_reasons": parse_json_field(opening.relevance_reasons),
            "rejection_reasons": parse_json_field(opening.rejection_reasons),
            "status": opening.status,
        }
        print(json.dumps(result, ensure_ascii=False, sort_keys=True))
        return 0
    finally:
        connection.close()
