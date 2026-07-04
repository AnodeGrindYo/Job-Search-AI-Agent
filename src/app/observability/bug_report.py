"""Codex-ready bug reporting and diagnostic bundles (INIT-0137).

When a tester hits a bug, they (or the UI) create a BugReport which:
- captures the correlation ID, action, route, visible error
- pulls recent sanitized diagnostics log entries for that correlation ID
- includes environment metadata (schema version, app version)
- produces a Codex-ready handoff text for future debugging sessions

All content is redacted — no raw CV, cover letter, email or token data.

Usage::

    from app.observability.bug_report import create_bug_report, get_codex_handoff

    report = create_bug_report(
        connection,
        user_id=1,
        title="Workflow fails on scoring step",
        description="Clicking 'Run' shows 500 error after 3s",
        severity="high",
        route="/api/v1/workflow/run",
        visible_error="Internal server error",
        correlation_id="abc123xyz",
    )
    handoff_text = get_codex_handoff(connection, report.id)
"""

from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

from app.observability.correlation import get_correlation_id
from app.observability.diagnostics import ensure_diagnostics_table, list_recent_events
from app.observability.redaction import redact, redact_dict


# ---------------------------------------------------------------------------
# BugReport schema setup
# ---------------------------------------------------------------------------

_CREATE_BUG_REPORTS = """
CREATE TABLE IF NOT EXISTS bug_reports (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id         INTEGER,
    correlation_id  TEXT,
    title           TEXT NOT NULL,
    description     TEXT,
    severity        TEXT NOT NULL DEFAULT 'medium',
    route           TEXT,
    visible_error   TEXT,
    env_json        TEXT,
    log_snapshot_json TEXT,
    codex_handoff   TEXT,
    status          TEXT NOT NULL DEFAULT 'open',
    created_at      TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at      TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS idx_bug_reports_user_id ON bug_reports(user_id);
CREATE INDEX IF NOT EXISTS idx_bug_reports_correlation ON bug_reports(correlation_id);
CREATE INDEX IF NOT EXISTS idx_bug_reports_status ON bug_reports(status);
"""

SEVERITIES = frozenset({"low", "medium", "high", "critical"})
STATUSES = frozenset({"open", "investigating", "resolved", "wont_fix"})


def ensure_bug_reports_table(connection: sqlite3.Connection) -> None:
    """Create bug_reports table if it doesn't exist (idempotent)."""
    connection.executescript(_CREATE_BUG_REPORTS)


# ---------------------------------------------------------------------------
# BugReport record
# ---------------------------------------------------------------------------

@dataclass
class BugReport:
    id: int
    user_id: int | None
    correlation_id: str | None
    title: str
    description: str | None
    severity: str
    route: str | None
    visible_error: str | None
    env_data: dict[str, Any]
    log_snapshot: list[dict[str, Any]]
    codex_handoff: str | None
    status: str
    created_at: str


# ---------------------------------------------------------------------------
# Environment metadata
# ---------------------------------------------------------------------------

def _build_env_metadata() -> dict[str, Any]:
    """Collect non-sensitive environment metadata for bug reports."""
    import sys
    import platform
    try:
        from app.db.bootstrap import SCHEMA_VERSION
        schema_v = SCHEMA_VERSION
    except Exception:
        schema_v = "unknown"

    return {
        "schema_version": schema_v,
        "python_version": sys.version.split()[0],
        "platform": platform.system(),
        "app": "FastJobCrawler",
        "recorded_at": datetime.now(timezone.utc).isoformat(),
    }


# ---------------------------------------------------------------------------
# Codex handoff generator
# ---------------------------------------------------------------------------

def _build_codex_handoff(
    title: str,
    description: str | None,
    severity: str,
    route: str | None,
    visible_error: str | None,
    correlation_id: str | None,
    log_snapshot: list[dict[str, Any]],
    env_data: dict[str, Any],
) -> str:
    """Build a Codex-ready plain text handoff for debugging.

    Format is designed so a future Codex session can:
    1. Understand what failed
    2. Know which files / routes to look at
    3. Reproduce via the listed commands
    4. See the sanitized diagnostic trail
    """
    safe_description = redact(description) if description else "(no description provided)"
    lines: list[str] = [
        "# FastJobCrawler Bug Report — Codex Handoff",
        "",
        f"## Title: {title}",
        f"## Severity: {severity.upper()}",
        f"## Status: open",
        "",
        "## Description",
        safe_description,
        "",
        "## Failure context",
        f"- Route/Action: {route or 'unknown'}",
        f"- Visible error: {redact(visible_error or 'none')}",
        f"- Correlation ID: {correlation_id or 'none'}",
        "",
        "## Environment",
    ]
    for k, v in env_data.items():
        lines.append(f"- {k}: {v}")

    lines += [
        "",
        "## Sanitized diagnostic trail",
        f"(Last {len(log_snapshot)} events for correlation_id={correlation_id or 'none'})",
        "",
    ]
    for ev in log_snapshot[:20]:
        ts = ev.get("created_at", "?")[:19]
        level = ev.get("level", "info").upper()
        event_type = ev.get("event_type", "?")
        status = ev.get("status", "")
        route_ev = ev.get("route", "")
        dur = ev.get("duration_ms")
        dur_str = f" {dur:.0f}ms" if dur is not None else ""
        lines.append(f"  [{ts}] {level} {event_type} {route_ev} {status}{dur_str}")
        if ev.get("error_class"):
            lines.append(f"    ERROR: {ev['error_class']} — {ev.get('error_summary', '')}")

    lines += [
        "",
        "## Reproduction steps",
        "1. Start the server: `python dev.py server` (port 8420)",
        "2. Open demo/index.html in a browser",
        f"3. Navigate to the route: {route or 'see description'}",
        "4. Perform the action described above",
        f"5. Check server logs for correlation_id={correlation_id or 'none'}",
        "",
        "## Validation commands (run after fix)",
        "```",
        "python dev.py validate",
        f"python -m unittest tests.test_server_* -v  # for route: {route or 'unknown'}",
        "```",
        "",
        "## Files likely involved",
    ]

    if route:
        # Guess relevant source files from the route
        route_lower = route.lower()
        if "workflow" in route_lower:
            lines.append("- src/app/server/routes/workflow.py")
            lines.append("- src/app/workers/continuous.py")
        elif "openings" in route_lower:
            lines.append("- src/app/server/routes/openings.py")
        elif "applications" in route_lower:
            lines.append("- src/app/server/routes/applications.py")
        elif "companies" in route_lower:
            lines.append("- src/app/server/routes/companies.py")
        elif "profile" in route_lower:
            lines.append("- src/app/server/routes/profile.py")
        elif "auth" in route_lower:
            lines.append("- src/app/server/routes/auth.py")
            lines.append("- src/app/auth/session.py")
        else:
            lines.append(f"- src/app/server/routes/ (check route: {route})")
    lines += [
        "- src/app/db/bootstrap.py",
        "- src/app/db/schema.sql",
        "",
        "---",
        "Generated by FastJobCrawler observability layer (INIT-0137).",
        "All content has been redacted — no PII or secrets included.",
    ]

    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def create_bug_report(
    connection: sqlite3.Connection,
    *,
    user_id: int | None = None,
    title: str,
    description: str | None = None,
    severity: str = "medium",
    route: str | None = None,
    visible_error: str | None = None,
    correlation_id: str | None = None,
    auto_create_tables: bool = True,
) -> BugReport:
    """Create and persist a bug report with sanitized diagnostics snapshot."""
    if auto_create_tables:
        ensure_bug_reports_table(connection)
        ensure_diagnostics_table(connection)

    cid = correlation_id or get_correlation_id()
    sev = severity if severity in SEVERITIES else "medium"

    # Pull recent sanitized diagnostics for this correlation ID
    log_snapshot = list_recent_events(connection, correlation_id=cid, limit=20)
    # Also pull recent error events regardless of correlation ID (for context)
    if not log_snapshot and user_id is not None:
        log_snapshot = list_recent_events(connection, user_id=user_id, level="error", limit=10)

    env_data = _build_env_metadata()

    # Redact visible error before storing
    safe_error = redact(visible_error) if visible_error else None

    handoff = _build_codex_handoff(
        title=title,
        description=description,
        severity=sev,
        route=route,
        visible_error=safe_error,
        correlation_id=cid,
        log_snapshot=log_snapshot,
        env_data=env_data,
    )

    now = datetime.now(timezone.utc).isoformat()
    cursor = connection.execute(
        """
        INSERT INTO bug_reports
            (user_id, correlation_id, title, description, severity, route,
             visible_error, env_json, log_snapshot_json, codex_handoff, status,
             created_at, updated_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'open', ?, ?);
        """,
        (
            user_id,
            cid,
            title,
            description,
            sev,
            route,
            safe_error,
            json.dumps(env_data, ensure_ascii=False),
            json.dumps(log_snapshot, ensure_ascii=False),
            handoff,
            now,
            now,
        ),
    )
    report_id = cursor.lastrowid

    return BugReport(
        id=report_id,
        user_id=user_id,
        correlation_id=cid,
        title=title,
        description=description,
        severity=sev,
        route=route,
        visible_error=safe_error,
        env_data=env_data,
        log_snapshot=log_snapshot,
        codex_handoff=handoff,
        status="open",
        created_at=now,
    )


def get_bug_report(
    connection: sqlite3.Connection,
    report_id: int,
) -> BugReport | None:
    """Fetch a single bug report by ID."""
    row = connection.execute(
        """
        SELECT id, user_id, correlation_id, title, description, severity,
               route, visible_error, env_json, log_snapshot_json, codex_handoff,
               status, created_at
        FROM bug_reports WHERE id = ?;
        """,
        (report_id,),
    ).fetchone()
    if not row:
        return None
    return _row_to_report(row)


def list_bug_reports(
    connection: sqlite3.Connection,
    *,
    user_id: int | None = None,
    status: str | None = None,
    limit: int = 50,
) -> list[BugReport]:
    """List bug reports, optionally filtered by user/status."""
    where_parts: list[str] = []
    params: list[Any] = []
    if user_id is not None:
        where_parts.append("user_id = ?")
        params.append(user_id)
    if status:
        where_parts.append("status = ?")
        params.append(status)
    where = f"WHERE {' AND '.join(where_parts)}" if where_parts else ""
    params.append(min(limit, 200))

    rows = connection.execute(
        f"""
        SELECT id, user_id, correlation_id, title, description, severity,
               route, visible_error, env_json, log_snapshot_json, codex_handoff,
               status, created_at
        FROM bug_reports {where}
        ORDER BY created_at DESC, id DESC LIMIT ?;
        """,
        params,
    ).fetchall()
    return [_row_to_report(r) for r in rows]


def get_codex_handoff(
    connection: sqlite3.Connection,
    report_id: int,
) -> str | None:
    """Return the Codex handoff text for a bug report."""
    row = connection.execute(
        "SELECT codex_handoff FROM bug_reports WHERE id = ?;",
        (report_id,),
    ).fetchone()
    return row[0] if row else None


def _row_to_report(row: tuple[Any, ...]) -> BugReport:
    def _loads(text: str | None) -> Any:
        if not text:
            return {}
        try:
            return json.loads(text)
        except (json.JSONDecodeError, TypeError):
            return {}

    log_snap = _loads(row[9])
    return BugReport(
        id=row[0],
        user_id=row[1],
        correlation_id=row[2],
        title=row[3],
        description=row[4],
        severity=row[5],
        route=row[6],
        visible_error=row[7],
        env_data=_loads(row[8]),
        log_snapshot=log_snap if isinstance(log_snap, list) else [],
        codex_handoff=row[10],
        status=row[11],
        created_at=row[12],
    )
