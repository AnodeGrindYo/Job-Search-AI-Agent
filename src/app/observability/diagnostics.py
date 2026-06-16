"""Structured diagnostics logging for FastJobCrawler (INIT-0135).

Writes sanitized, correlation-linked events to the diagnostics_log table.
All payloads are redacted before writing — no PII or secrets in the log.

Usage::

    from app.observability.diagnostics import log_event, DiagEvent

    log_event(connection, DiagEvent(
        event_type="api_request",
        level="info",
        route="/api/v1/openings",
        user_id=1,
        correlation_id=get_correlation_id(),
        status="ok",
        duration_ms=42,
        detail={"openings_count": 15},
    ))
"""

from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from app.observability.correlation import get_correlation_id
from app.observability.redaction import redact, redact_dict


# ---------------------------------------------------------------------------
# DiagEvent
# ---------------------------------------------------------------------------

DIAG_LEVELS = frozenset({"debug", "info", "warning", "error", "critical"})
DIAG_EVENT_TYPES = frozenset({
    "api_request",
    "api_error",
    "workflow_step",
    "workflow_run",
    "crawler_run",
    "auth_event",
    "onboarding_step",
    "scoring_run",
    "generation_run",
    "send_attempt",
    "system",
})

_FILE_SINK_PATH: Path | None = None


@dataclass
class DiagEvent:
    """A single structured diagnostic event."""
    event_type: str
    level: str = "info"
    route: str | None = None
    user_id: int | None = None
    correlation_id: str | None = None
    status: str | None = None           # "ok" | "error" | "degraded" | "skipped"
    duration_ms: float | None = None
    detail: dict[str, Any] = field(default_factory=dict)
    error_class: str | None = None
    error_summary: str | None = None    # sanitized — no raw exception message with PII

    def __post_init__(self) -> None:
        if self.level not in DIAG_LEVELS:
            self.level = "info"
        if not self.correlation_id:
            self.correlation_id = get_correlation_id()


# ---------------------------------------------------------------------------
# Schema setup (idempotent)
# ---------------------------------------------------------------------------

_CREATE_TABLE = """
CREATE TABLE IF NOT EXISTS diagnostics_log (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    correlation_id  TEXT NOT NULL,
    event_type      TEXT NOT NULL,
    level           TEXT NOT NULL DEFAULT 'info',
    user_id         INTEGER,
    route           TEXT,
    status          TEXT,
    duration_ms     REAL,
    error_class     TEXT,
    error_summary   TEXT,
    detail_json     TEXT,
    created_at      TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS idx_diagnostics_correlation
    ON diagnostics_log(correlation_id);
CREATE INDEX IF NOT EXISTS idx_diagnostics_user_id
    ON diagnostics_log(user_id);
CREATE INDEX IF NOT EXISTS idx_diagnostics_created_at
    ON diagnostics_log(created_at);
"""


def ensure_diagnostics_table(connection: sqlite3.Connection) -> None:
    """Create the diagnostics_log table if it doesn't exist (idempotent)."""
    connection.executescript(_CREATE_TABLE)


def configure_diagnostics_file_sink(path: Path | None) -> None:
    """Configure the optional JSONL mirror path for diagnostic events."""
    global _FILE_SINK_PATH
    _FILE_SINK_PATH = path.resolve() if path is not None else None


def get_diagnostics_file_sink() -> Path | None:
    """Return the currently configured diagnostic JSONL path, if any."""
    return _FILE_SINK_PATH


def _append_file_event(payload: dict[str, Any]) -> None:
    path = _FILE_SINK_PATH
    if path is None:
        return
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(payload, ensure_ascii=False, sort_keys=True) + "\n")
    except Exception:
        return


# ---------------------------------------------------------------------------
# Write
# ---------------------------------------------------------------------------

def log_event(
    connection: sqlite3.Connection,
    event: DiagEvent,
    *,
    auto_create_table: bool = True,
) -> int | None:
    """Write a DiagEvent to diagnostics_log. Returns the row id or None on error.

    Detail payload is redacted before writing.
    """
    if auto_create_table:
        try:
            ensure_diagnostics_table(connection)
        except Exception:
            return None

    now = datetime.now(timezone.utc).isoformat()
    safe_detail = redact_dict(event.detail) if event.detail else None
    detail_json = json.dumps(safe_detail, ensure_ascii=False) if safe_detail else None
    safe_error_summary = redact(event.error_summary) if event.error_summary else None
    row_id: int | None = None

    try:
        cursor = connection.execute(
            """
            INSERT INTO diagnostics_log
                (correlation_id, event_type, level, user_id, route, status,
                 duration_ms, error_class, error_summary, detail_json, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
            """,
            (
                event.correlation_id or get_correlation_id(),
                event.event_type,
                event.level,
                event.user_id,
                event.route,
                event.status,
                event.duration_ms,
                event.error_class,
                safe_error_summary,
                detail_json,
                now,
            ),
        )
        row_id = cursor.lastrowid
    except Exception:
        row_id = None

    _append_file_event(
        {
            "id": row_id,
            "correlation_id": event.correlation_id or get_correlation_id(),
            "event_type": event.event_type,
            "level": event.level,
            "user_id": event.user_id,
            "route": event.route,
            "status": event.status,
            "duration_ms": event.duration_ms,
            "error_class": event.error_class,
            "error_summary": safe_error_summary,
            "detail": safe_detail,
            "created_at": now,
        }
    )
    return row_id


# ---------------------------------------------------------------------------
# Read (admin/operator only — never expose to non-admins)
# ---------------------------------------------------------------------------

def list_recent_events(
    connection: sqlite3.Connection,
    *,
    limit: int = 100,
    user_id: int | None = None,
    correlation_id: str | None = None,
    level: str | None = None,
    event_type: str | None = None,
) -> list[dict[str, Any]]:
    """Return recent diagnostic events (admin use only).

    All returned payloads have already been redacted at write time.
    """
    where_parts: list[str] = []
    params: list[Any] = []

    if user_id is not None:
        where_parts.append("user_id = ?")
        params.append(user_id)
    if correlation_id:
        where_parts.append("correlation_id = ?")
        params.append(correlation_id)
    if level:
        where_parts.append("level = ?")
        params.append(level)
    if event_type:
        where_parts.append("event_type = ?")
        params.append(event_type)

    where = f"WHERE {' AND '.join(where_parts)}" if where_parts else ""
    params.append(min(limit, 500))

    rows = connection.execute(
        f"""
        SELECT id, correlation_id, event_type, level, user_id, route,
               status, duration_ms, error_class, error_summary, detail_json, created_at
        FROM diagnostics_log
        {where}
        ORDER BY created_at DESC
        LIMIT ?;
        """,
        params,
    ).fetchall()

    result = []
    for r in rows:
        detail = None
        if r[10]:
            try:
                detail = json.loads(r[10])
            except (json.JSONDecodeError, TypeError):
                detail = r[10]
        result.append({
            "id": r[0],
            "correlation_id": r[1],
            "event_type": r[2],
            "level": r[3],
            "user_id": r[4],
            "route": r[5],
            "status": r[6],
            "duration_ms": r[7],
            "error_class": r[8],
            "error_summary": r[9],
            "detail": detail,
            "created_at": r[11],
        })
    return result
