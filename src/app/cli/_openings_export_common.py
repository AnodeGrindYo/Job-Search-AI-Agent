"""Shared query and conversion logic for openings export commands."""
from __future__ import annotations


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


def query_openings(connection, args):
    """Query job openings with LEFT JOINs to companies and sources_registry."""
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


def rows_to_records(rows):
    """Convert raw SQL rows to ordered dicts with stable field names."""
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


def collect_filters(args):
    """Collect applied filter values from CLI args."""
    filters = {}
    for name in ("company", "source_name", "remote_type", "min_score", "limit"):
        val = getattr(args, name, None)
        if val is not None:
            filters[name] = val
    return filters
