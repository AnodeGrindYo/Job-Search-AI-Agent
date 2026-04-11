from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def build_discovery_session_id(run_type: str, *, now: str | None = None) -> str:
    timestamp = (now or utc_now_iso()).replace("-", "").replace(":", "").replace("T", "-").replace("Z", "")
    normalized = "".join(ch if ch.isalnum() else "-" for ch in run_type.lower()).strip("-")
    return f"{normalized}-{timestamp}"


def record_discovery_execution(
    connection: sqlite3.Connection,
    *,
    run_type: str,
    discovery_session_id: str,
    started_at: str,
    finished_at: str,
    sources_checked: int,
    errors_count: int,
    summary: dict[str, object],
    status: str = "ok",
) -> int:
    payload = dict(summary)
    payload["discovery_session_id"] = discovery_session_id
    cursor = connection.execute(
        """
        INSERT INTO execution_logs (
            run_type,
            started_at,
            finished_at,
            sources_checked,
            errors_count,
            summary,
            status
        )
        VALUES (?, ?, ?, ?, ?, ?, ?);
        """,
        (
            run_type,
            started_at,
            finished_at,
            int(sources_checked),
            int(errors_count),
            json.dumps(payload, sort_keys=True),
            status,
        ),
    )
    return int(cursor.lastrowid)
