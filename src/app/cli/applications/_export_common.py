"""Shared query and conversion logic for application export commands."""
from __future__ import annotations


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


def query_applications(connection, args):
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

    user_id = getattr(args, "user_id", None)
    if user_id is not None:
        filters.append("a.user_id = ?")
        params.append(user_id)

    if filters:
        query += " WHERE " + " AND ".join(filters)

    query += " ORDER BY a.id ASC"

    limit = getattr(args, "limit", None)
    if limit is not None:
        query += " LIMIT ?"
        params.append(limit)

    return connection.execute(query, params).fetchall()


def rows_to_records(rows):
    """Convert raw SQL rows to ordered dicts with stable field names."""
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


def collect_filters(args):
    """Collect applied filter values from CLI args."""
    filters = {}
    for name in ("status", "company_id", "opening_id", "limit"):
        val = getattr(args, name, None)
        if val is not None:
            filters[name] = val
    return filters
