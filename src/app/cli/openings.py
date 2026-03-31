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
                "relevance_score": row[13],
                "seniority_hint": row[14],
                "status": row[15],
                "created_at": row[16],
                "updated_at": row[17],
            })
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return 0
    finally:
        connection.close()
