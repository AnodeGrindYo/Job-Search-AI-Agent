"""World state snapshot and LLM cycle planner.

Provides ``build_world_state(connection)`` which returns a compact dict
summarising current system state: source health, opening freshness,
company intelligence gaps, application progress, and recent workflow runs.

This snapshot is designed as input context for an LLM planner that decides
which pipeline steps to prioritise in the next cycle.
"""

from __future__ import annotations

import sqlite3
from datetime import datetime, timezone


def _now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _scalar(connection: sqlite3.Connection, sql: str,
            params: tuple = ()) -> int:
    """Execute a COUNT or similar scalar query, returning 0 on failure."""
    row = connection.execute(sql, params).fetchone()
    return int(row[0]) if row and row[0] is not None else 0


def _avg(connection: sqlite3.Connection, sql: str,
         params: tuple = ()) -> float | None:
    """Execute an AVG query, returning None if no rows."""
    row = connection.execute(sql, params).fetchone()
    if row and row[0] is not None:
        return round(float(row[0]), 3)
    return None


def _status_counts(connection: sqlite3.Connection, table: str,
                   column: str = "status") -> dict[str, int]:
    """Return {status_value: count} for a given table and column."""
    rows = connection.execute(
        f"SELECT {column}, COUNT(*) FROM {table} GROUP BY {column};"
    ).fetchall()
    return {str(status or "unknown"): count for status, count in rows}


def _table_exists(connection: sqlite3.Connection, name: str) -> bool:
    row = connection.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?;",
        (name,),
    ).fetchone()
    return row is not None


# ---------------------------------------------------------------------------
# Section builders
# ---------------------------------------------------------------------------

def _sources_section(connection: sqlite3.Connection) -> dict:
    if not _table_exists(connection, "sources_registry"):
        return {}
    total = _scalar(connection, "SELECT COUNT(*) FROM sources_registry;")
    by_status = _status_counts(connection, "sources_registry")
    avg_yield = _avg(
        connection,
        "SELECT AVG(yield_score) FROM sources_registry "
        "WHERE yield_score IS NOT NULL;",
    )
    avg_success = _avg(
        connection,
        "SELECT AVG(success_rate) FROM sources_registry "
        "WHERE success_rate IS NOT NULL;",
    )
    with_yield = _scalar(
        connection,
        "SELECT COUNT(*) FROM sources_registry "
        "WHERE yield_score IS NOT NULL;",
    )
    return {
        "total": total,
        "by_status": by_status,
        "avg_yield_score": avg_yield,
        "avg_success_rate": avg_success,
        "with_yield_score": with_yield,
    }


def _candidates_section(connection: sqlite3.Connection) -> dict:
    if not _table_exists(connection, "source_candidates"):
        return {}
    total = _scalar(connection, "SELECT COUNT(*) FROM source_candidates;")
    promotable = _scalar(
        connection,
        "SELECT COUNT(*) FROM source_candidates WHERE is_promotable = 1;",
    )
    awaiting_llm = _scalar(
        connection,
        "SELECT COUNT(*) FROM source_candidates "
        "WHERE llm_assessed_at IS NULL;",
    )
    return {
        "total": total,
        "promotable": promotable,
        "awaiting_llm_assessment": awaiting_llm,
    }


def _companies_section(connection: sqlite3.Connection) -> dict:
    if not _table_exists(connection, "companies"):
        return {}
    total = _scalar(connection, "SELECT COUNT(*) FROM companies;")
    with_domain = _scalar(
        connection,
        "SELECT COUNT(*) FROM companies "
        "WHERE domain IS NOT NULL AND domain != '';",
    )
    without_careers = _scalar(
        connection,
        "SELECT COUNT(*) FROM companies "
        "WHERE domain IS NOT NULL AND domain != '' "
        "AND (careers_url IS NULL OR careers_url = '');",
    )
    avg_fit = _avg(
        connection,
        "SELECT AVG(fit_score) FROM companies WHERE fit_score IS NOT NULL;",
    )
    return {
        "total": total,
        "with_domain": with_domain,
        "without_careers_url": without_careers,
        "avg_fit_score": avg_fit,
    }


def _openings_section(connection: sqlite3.Connection) -> dict:
    if not _table_exists(connection, "job_openings"):
        return {}
    total = _scalar(connection, "SELECT COUNT(*) FROM job_openings;")
    by_status = _status_counts(connection, "job_openings")
    return {
        "total": total,
        "by_status": by_status,
    }


def _intelligence_section(connection: sqlite3.Connection) -> dict:
    if not _table_exists(connection, "company_intelligence"):
        return {}
    total = _scalar(connection, "SELECT COUNT(*) FROM company_intelligence;")
    by_status = _status_counts(
        connection, "company_intelligence", "investigation_status",
    )
    with_llm = _scalar(
        connection,
        "SELECT COUNT(*) FROM company_intelligence "
        "WHERE llm_analysis_at IS NOT NULL;",
    )
    return {
        "total": total,
        "by_status": by_status,
        "with_llm_analysis": with_llm,
    }


def _applications_section(connection: sqlite3.Connection) -> dict:
    if not _table_exists(connection, "applications"):
        return {}
    total = _scalar(connection, "SELECT COUNT(*) FROM applications;")
    by_status = _status_counts(connection, "applications")
    return {
        "total": total,
        "by_status": by_status,
    }


def _recent_runs_section(connection: sqlite3.Connection) -> dict:
    if not _table_exists(connection, "workflow_runs"):
        return {}
    rows = connection.execute(
        "SELECT workflow_name, MAX(started_at) "
        "FROM workflow_runs GROUP BY workflow_name;",
    ).fetchall()
    return {name: ts for name, ts in rows if name and ts}


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def build_world_state(connection: sqlite3.Connection) -> dict:
    """Build a compact snapshot of the current system state.

    Returns a dict suitable for JSON serialisation and LLM context
    injection.  All sections are optional — missing tables produce
    empty dicts rather than errors.
    """
    return {
        "snapshot_at": _now_iso(),
        "sources": _sources_section(connection),
        "source_candidates": _candidates_section(connection),
        "companies": _companies_section(connection),
        "openings": _openings_section(connection),
        "intelligence": _intelligence_section(connection),
        "applications": _applications_section(connection),
        "recent_runs": _recent_runs_section(connection),
    }
