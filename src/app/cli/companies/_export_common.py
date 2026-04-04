"""Shared query and conversion logic for companies export commands."""
from __future__ import annotations


EXPORT_FIELDS = [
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
    "careers_url",
    "notes",
    "created_at",
    "updated_at",
]


def query_companies(connection, args):
    """Query companies with LEFT JOIN aggregates for openings and applications."""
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
        "c.careers_url, "
        "c.notes, "
        "c.created_at, "
        "c.updated_at, "
        "COUNT(DISTINCT jo.id) AS openings_count, "
        "COUNT(DISTINCT a.id) AS applications_count "
        "FROM companies c "
        "LEFT JOIN job_openings jo ON jo.company_id = c.id "
        "LEFT JOIN applications a ON a.company_id = c.id"
    )
    filters = []
    params = []

    company_type = getattr(args, "company_type", None)
    if company_type is not None:
        filters.append("c.company_type = ?")
        params.append(company_type)

    has_toulouse_presence = getattr(args, "has_toulouse_presence", None)
    if has_toulouse_presence is not None:
        val = 1 if has_toulouse_presence == "yes" else 0
        filters.append("c.has_toulouse_presence = ?")
        params.append(val)

    if filters:
        query += " WHERE " + " AND ".join(filters)

    query += " GROUP BY c.id"
    query += " ORDER BY c.priority_score DESC, c.fit_score DESC, c.id ASC"

    limit = getattr(args, "limit", None)
    if limit is not None:
        query += " LIMIT ?"
        params.append(limit)

    return connection.execute(query, params).fetchall()


def rows_to_records(rows):
    """Convert raw SQL rows to ordered dicts with stable field names."""
    records = []
    for row in rows:
        records.append({
            "company_id": row[0],
            "name": row[1],
            "canonical_name": row[2],
            "domain": row[3],
            "headquarters_city": row[4],
            "has_toulouse_presence": bool(row[5]) if row[5] is not None else False,
            "company_type": row[6],
            "sector": row[7],
            "fit_score": row[8],
            "priority_score": row[9],
            "openings_count": row[14],
            "applications_count": row[15],
            "careers_url": row[10],
            "notes": row[11],
            "created_at": row[12],
            "updated_at": row[13],
        })
    return records


def collect_filters(args):
    """Collect applied filter values from CLI args."""
    filters = {}
    for name in ("company_type", "has_toulouse_presence", "limit"):
        val = getattr(args, name, None)
        if val is not None:
            filters[name] = val
    return filters
