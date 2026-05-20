from __future__ import annotations

import argparse
import json
import sqlite3
import sys
from urllib.parse import urlparse

from app.config import load_config
from app.db import bootstrap_from_config, connect_database


def _derive_domain(url: str | None) -> str | None:
    """Extract a domain from a URL, stripping common job-board prefixes."""
    if not url:
        return None
    try:
        host = urlparse(url).hostname
        if not host:
            return None
        for prefix in ("www.", "careers.", "jobs.", "apply.", "boards.", "hiring."):
            if host.startswith(prefix):
                host = host[len(prefix):]
        if not host or "." not in host:
            return None
        return host
    except Exception:
        return None


def sync_companies_from_openings(
    connection: sqlite3.Connection,
    *,
    dry_run: bool = False,
) -> dict:
    """Backfill company domain fields derived from linked job opening URLs.

    For each company that has linked job openings but no domain set, derives
    a domain from the first posting URL and updates the company record.

    Args:
        connection: SQLite connection.
        dry_run: When True, compute changes but do not persist them.

    Returns:
        Summary dict with counts and optionally updated company ids.
    """
    total_openings = connection.execute(
        "SELECT COUNT(*) FROM job_openings;"
    ).fetchone()[0]

    rows = connection.execute(
        """
        SELECT
            c.id,
            c.name,
            c.canonical_name,
            c.domain,
            COUNT(o.id) AS opening_count,
            MIN(o.posting_url) AS first_posting_url
        FROM job_openings o
        JOIN companies c ON o.company_id = c.id
        GROUP BY c.id
        ORDER BY c.canonical_name ASC;
        """
    ).fetchall()

    companies_created = 0
    companies_matched = 0
    companies_skipped = 0
    created_ids: list[int] = []

    for row in rows:
        company_id = row[0]
        domain = row[3]
        first_posting_url = row[5]

        if domain:
            companies_matched += 1
            continue

        derived = _derive_domain(first_posting_url)
        if derived:
            if not dry_run:
                connection.execute(
                    "UPDATE companies SET domain = ?, updated_at = CURRENT_TIMESTAMP WHERE id = ?;",
                    (derived, company_id),
                )
            companies_created += 1
            created_ids.append(company_id)
        else:
            companies_skipped += 1

    if not dry_run:
        connection.commit()

    return {
        "companies_created": companies_created,
        "companies_matched": companies_matched,
        "companies_skipped": companies_skipped,
        "created_ids": created_ids,
        "openings_scanned": total_openings,
        "status": "ok",
    }


def handle_companies_sync_from_openings(args: argparse.Namespace) -> int:
    config = load_config(args.root_dir)
    sqlite_path = bootstrap_from_config(config)
    connection = connect_database(sqlite_path)
    try:
        summary = sync_companies_from_openings(connection)
        print(json.dumps(summary, sort_keys=True))
        return 0
    finally:
        connection.close()
