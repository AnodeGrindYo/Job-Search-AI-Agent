from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass
from typing import Any


AUDIT_LOG_COLUMNS = (
    "id",
    "user_id",
    "action_type",
    "target_type",
    "target_id",
    "dry_run",
    "allowed",
    "consent_key",
    "consent_value",
    "status",
    "error_code",
    "error_detail",
    "metadata_json",
    "created_at",
)

AUDIT_LOG_SELECT = ", ".join(AUDIT_LOG_COLUMNS)


@dataclass(frozen=True, slots=True)
class LiveActionAuditRecord:
    id: int
    user_id: int
    action_type: str
    target_type: str | None
    target_id: str | None
    dry_run: bool
    allowed: bool
    consent_key: str | None
    consent_value: bool | None
    status: str
    error_code: str | None
    error_detail: str | None
    metadata_json: str
    created_at: str

    @classmethod
    def from_row(cls, row: tuple[object, ...]) -> LiveActionAuditRecord:
        return cls(
            id=int(row[0]),
            user_id=int(row[1]),
            action_type=str(row[2]),
            target_type=str(row[3]) if row[3] is not None else None,
            target_id=str(row[4]) if row[4] is not None else None,
            dry_run=bool(row[5]),
            allowed=bool(row[6]),
            consent_key=str(row[7]) if row[7] is not None else None,
            consent_value=bool(row[8]) if row[8] is not None else None,
            status=str(row[9]),
            error_code=str(row[10]) if row[10] is not None else None,
            error_detail=str(row[11]) if row[11] is not None else None,
            metadata_json=str(row[12]),
            created_at=str(row[13]),
        )


def record_live_action_attempt(
    connection: sqlite3.Connection,
    *,
    user_id: int,
    action_type: str,
    dry_run: bool,
    allowed: bool,
    status: str,
    target_type: str | None = None,
    target_id: str | None = None,
    consent_key: str | None = None,
    consent_value: bool | None = None,
    error_code: str | None = None,
    error_detail: str | None = None,
    metadata: dict[str, Any] | None = None,
) -> int:
    """Insert one audit row; return its id. Caller must commit."""
    metadata_json = json.dumps(metadata or {}, sort_keys=True)
    cursor = connection.execute(
        """
        INSERT INTO live_action_audit_log (
            user_id, action_type, target_type, target_id,
            dry_run, allowed, consent_key, consent_value,
            status, error_code, error_detail, metadata_json
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
        """,
        (
            user_id,
            action_type,
            target_type,
            target_id,
            1 if dry_run else 0,
            1 if allowed else 0,
            consent_key,
            (1 if consent_value else 0) if consent_value is not None else None,
            status,
            error_code,
            error_detail,
            metadata_json,
        ),
    )
    return int(cursor.lastrowid)


def count_allowed_email_sends_since(
    connection: sqlite3.Connection,
    *,
    user_id: int,
    since_utc: str,
) -> int:
    """Count live allowed application_email_send rows for user_id since the given UTC timestamp.

    Only counts rows where dry_run=0 and allowed=1 (successful live sends).
    Used to enforce per-user daily quota without counting blocked or dry-run attempts.
    """
    row = connection.execute(
        """
        SELECT COUNT(*)
        FROM live_action_audit_log
        WHERE user_id = ?
          AND action_type = 'application_email_send'
          AND dry_run = 0
          AND allowed = 1
          AND created_at >= ?;
        """,
        (user_id, since_utc),
    ).fetchone()
    return int(row[0]) if row is not None else 0


def list_live_action_audit_entries(
    connection: sqlite3.Connection,
    *,
    user_id: int | None = None,
    action_type: str | None = None,
    limit: int = 100,
) -> list[dict[str, Any]]:
    """Return audit log rows as plain dicts, newest first."""
    filters: list[str] = []
    params: list[Any] = []

    if user_id is not None:
        filters.append("user_id = ?")
        params.append(user_id)
    if action_type is not None:
        filters.append("action_type = ?")
        params.append(action_type)

    where = f"WHERE {' AND '.join(filters)}" if filters else ""
    params.append(limit)

    rows = connection.execute(
        f"""
        SELECT {AUDIT_LOG_SELECT}
        FROM live_action_audit_log
        {where}
        ORDER BY created_at DESC, id DESC
        LIMIT ?;
        """,
        params,
    ).fetchall()

    return [
        {
            "id": int(row[0]),
            "user_id": int(row[1]),
            "action_type": str(row[2]),
            "target_type": row[3],
            "target_id": row[4],
            "dry_run": bool(row[5]),
            "allowed": bool(row[6]),
            "consent_key": row[7],
            "consent_value": bool(row[8]) if row[8] is not None else None,
            "status": str(row[9]),
            "error_code": row[10],
            "error_detail": row[11],
            "metadata_json": str(row[12]),
            "created_at": str(row[13]),
        }
        for row in rows
    ]
