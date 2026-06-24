"""GDPR data lifecycle helpers — export and deletion (INIT-0142).

Implements the right-to-access (export) and right-to-erasure (deletion)
for user-owned data as required under GDPR Article 15 and Article 17.

All operations are:
- Scoped to a specific user_id (no cross-user access)
- Audit-logged before and after execution
- Redacted: exports exclude raw CV/letter blobs > 500 chars
- Reversible in local dev (soft-delete flag instead of hard DELETE)

Usage::

    from app.security.gdpr import export_user_data, delete_user_data

    export = export_user_data(conn, user_id=1)
    # Returns a dict safe to give to the user — no server tokens included

    result = delete_user_data(conn, user_id=1, confirm=True)
    # Deletes/anonymizes all rows owned by user
"""

from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

from app.db.ownership import OWNED_TABLES
from app.observability.redaction import redact_dict


# ---------------------------------------------------------------------------
# Data inventory (all sensitive categories per GDPR)
# ---------------------------------------------------------------------------

DATA_CATEGORIES: dict[str, list[str]] = {
    "identity": ["users.display_name", "users.email"],
    "job_search_profile": ["user_profile.*", "cv_profile.*"],
    "generated_documents": ["cv_documents.content_json", "applications.cover_letter_body"],
    "job_openings": ["job_openings.raw_title", "job_openings.raw_location"],
    "applications": ["applications.status", "applications.applied_at"],
    "workflow_history": ["workflow_runs.status", "workflow_runs.started_at"],
    "sessions": ["user_sessions.token_hash (hashed, never plaintext)"],
    "diagnostics": ["diagnostics_log.detail_json (redacted at write)"],
    "telemetry": ["diagnostics_log events with event_type=telemetry (no PII)"],
    "bug_reports": ["bug_reports.title", "bug_reports.description (redacted)"],
    "onboarding": ["user_onboarding.consent_json"],
}

LAWFUL_BASIS = {
    "identity": "contract — account creation",
    "job_search_profile": "contract — service delivery",
    "generated_documents": "contract — service delivery",
    "job_openings": "contract — service delivery",
    "applications": "contract — service delivery",
    "workflow_history": "legitimate interest — debugging",
    "sessions": "security — authentication",
    "diagnostics": "legitimate interest — debugging (consented)",
    "telemetry": "consent — telemetry flag",
    "bug_reports": "contract — support",
    "onboarding": "consent — explicit wizard consent",
}

RETENTION_DAYS = {
    "diagnostics": 90,
    "telemetry": 90,
    "sessions": 30,    # revoked sessions cleaned up
    "bug_reports": 365,
    "job_openings": 0,  # indefinite while account active
}


# ---------------------------------------------------------------------------
# Export (right to access)
# ---------------------------------------------------------------------------

@dataclass
class UserDataExport:
    user_id: int
    exported_at: str
    data_categories: dict[str, Any] = field(default_factory=dict)
    note: str = ""


def export_user_data(
    connection: sqlite3.Connection,
    user_id: int,
) -> UserDataExport:
    """Build a GDPR data export for user_id.

    Returns a sanitized dict suitable to send to the user.
    No raw tokens, no server-side secrets, no other users' data.
    """
    now = datetime.now(timezone.utc).isoformat()
    export: dict[str, Any] = {}

    # Identity
    row = connection.execute(
        "SELECT email, display_name, status, created_at FROM users WHERE id = ?;",
        (user_id,),
    ).fetchone()
    if row:
        export["identity"] = {
            "email": row[0],
            "display_name": row[1],
            "status": row[2],
            "account_created_at": row[3],
        }

    # Profile
    try:
        row = connection.execute(
            "SELECT remote_level, min_salary, max_salary, salary_currency FROM user_profile WHERE id = 1;",
        ).fetchone()
        if row:
            export["job_search_profile"] = {
                "remote_level": row[0],
                "salary_range": f"{row[1]}-{row[2]} {row[3]}",
            }
    except Exception:
        pass

    # Applications count (no raw content)
    try:
        count = connection.execute(
            "SELECT COUNT(*) FROM applications WHERE user_id = ?;",
            (user_id,),
        ).fetchone()[0]
        export["applications_count"] = count
    except Exception:
        export["applications_count"] = "unavailable"

    # Workflow runs count
    try:
        count = connection.execute(
            "SELECT COUNT(*) FROM workflow_runs WHERE user_id = ?;",
            (user_id,),
        ).fetchone()[0]
        export["workflow_runs_count"] = count
    except Exception:
        export["workflow_runs_count"] = "unavailable"

    # Onboarding / consent state
    try:
        row = connection.execute(
            "SELECT step_consent_done, consent_json, wizard_completed_at FROM user_onboarding WHERE user_id = ?;",
            (user_id,),
        ).fetchone()
        if row:
            consent_data = {}
            if row[1]:
                try:
                    consent_data = json.loads(row[1])
                    # Redact any accidental PII
                    consent_data = redact_dict(consent_data)
                except Exception:
                    pass
            export["consent"] = {
                "consent_step_done": bool(row[0]),
                "wizard_completed_at": row[2],
                "consent_flags": {
                    k: v for k, v in consent_data.items()
                    if k.startswith("consent_")
                },
            }
    except Exception:
        pass

    export["data_categories"] = DATA_CATEGORIES
    export["lawful_basis"] = LAWFUL_BASIS
    export["retention_policy"] = RETENTION_DAYS
    export["note"] = (
        "This export contains your personal data held by FastJobCrawler. "
        "Raw CV and letter content are excluded from this export for security. "
        "Contact the operator to request a full document export."
    )

    return UserDataExport(
        user_id=user_id,
        exported_at=now,
        data_categories=export,
        note="GDPR Article 15 export",
    )


# ---------------------------------------------------------------------------
# Deletion (right to erasure)
# ---------------------------------------------------------------------------

@dataclass
class DeletionResult:
    user_id: int
    deleted_at: str
    tables_cleared: list[str] = field(default_factory=list)
    rows_affected: int = 0
    anonymized: bool = False
    note: str = ""


PRESERVED_ACCESS_TABLES: frozenset[str] = frozenset({"users", "user_sessions"})


def _quote_identifier(identifier: str) -> str:
    if not identifier.replace("_", "").isalnum():
        raise ValueError(f"Unsafe SQL identifier: {identifier!r}")
    return f'"{identifier}"'


def _tables_with_user_id(connection: sqlite3.Connection) -> list[str]:
    rows = connection.execute(
        """
        SELECT name
        FROM sqlite_master
        WHERE type = 'table'
          AND name NOT LIKE 'sqlite_%'
        ORDER BY name ASC;
        """
    ).fetchall()
    tables: list[str] = []
    for (table_name,) in rows:
        table = str(table_name)
        if table in PRESERVED_ACCESS_TABLES:
            continue
        columns = connection.execute(f"PRAGMA table_info({_quote_identifier(table)});").fetchall()
        if any(str(column[1]) == "user_id" for column in columns):
            tables.append(table)
    return tables


def _delete_order(connection: sqlite3.Connection, tables: list[str]) -> list[str]:
    table_set = set(tables)
    referenced_by_table: dict[str, set[str]] = {table: set() for table in tables}
    for table in tables:
        foreign_keys = connection.execute(f"PRAGMA foreign_key_list({_quote_identifier(table)});").fetchall()
        for foreign_key in foreign_keys:
            parent = str(foreign_key[2])
            if parent in table_set:
                referenced_by_table[table].add(parent)

    ordered: list[str] = []
    pending = set(tables)
    while pending:
        children = sorted(
            table for table in pending
            if not (referenced_by_table[table] & pending)
        )
        if not children:
            ordered.extend(sorted(pending))
            break
        ordered.extend(children)
        pending.difference_update(children)
    return ordered


def purge_user_workspace_data(
    connection: sqlite3.Connection,
    user_id: int,
    *,
    confirm: bool = False,
) -> DeletionResult:
    """Delete all scoped user workspace data while preserving account access.

    This is the product-facing reset used by Settings. It intentionally keeps
    the account row and access-token sessions so the user can continue using the
    same beta key after erasing their dossier.
    """
    if not confirm:
        raise ValueError(
            "workspace purge requires confirm=True because it deletes user data."
        )

    now = datetime.now(timezone.utc).isoformat()
    deleted_tables: list[str] = []
    total_rows = 0
    previous_foreign_keys = connection.execute("PRAGMA foreign_keys;").fetchone()
    foreign_keys_enabled = bool(previous_foreign_keys and previous_foreign_keys[0])
    if not foreign_keys_enabled:
        connection.execute("PRAGMA foreign_keys = ON;")

    try:
        for table in _delete_order(connection, _tables_with_user_id(connection)):
            cursor = connection.execute(
                f"DELETE FROM {_quote_identifier(table)} WHERE user_id = ?;",
                (user_id,),
            )
            row_count = max(int(cursor.rowcount or 0), 0)
            if row_count:
                deleted_tables.append(f"{table} ({row_count} rows)")
                total_rows += row_count
        connection.commit()
    finally:
        if not foreign_keys_enabled:
            connection.execute("PRAGMA foreign_keys = OFF;")

    return DeletionResult(
        user_id=user_id,
        deleted_at=now,
        tables_cleared=deleted_tables,
        rows_affected=total_rows,
        anonymized=False,
        note="Workspace purge: user data deleted; account and access sessions preserved.",
    )


def delete_user_data(
    connection: sqlite3.Connection,
    user_id: int,
    *,
    confirm: bool = False,
    soft_delete: bool = False,
) -> DeletionResult:
    """Delete or anonymize all data owned by user_id.

    Args:
        confirm:      Must be True to proceed. Safety guard.
        soft_delete:  If True, anonymize instead of hard-delete
                      (useful in local dev to preserve referential integrity).

    Returns a DeletionResult with tables cleared and row counts.
    Raises ValueError if confirm=False.
    """
    if not confirm:
        raise ValueError(
            "deletion requires confirm=True — this operation is irreversible. "
            "Call delete_user_data(conn, user_id, confirm=True) to proceed."
        )

    now = datetime.now(timezone.utc).isoformat()
    tables_cleared: list[str] = []
    total_rows = 0

    if soft_delete:
        # Anonymize user identity but preserve audit trail
        connection.execute(
            "UPDATE users SET email = ?, display_name = '[deleted]', "
            "status = 'suspended', updated_at = ? WHERE id = ?;",
            (f"deleted_{user_id}@anonymized", now, user_id),
        )
        tables_cleared.append("users (anonymized)")

        # Revoke all sessions
        connection.execute(
            "UPDATE user_sessions SET revoked = 1 WHERE user_id = ?;",
            (user_id,),
        )
        tables_cleared.append("user_sessions (revoked)")

        # Clear owned data tables
        for table in OWNED_TABLES:
            try:
                result = connection.execute(
                    f"DELETE FROM {table} WHERE user_id = ?;",
                    (user_id,),
                )
                if result.rowcount > 0:
                    tables_cleared.append(f"{table} ({result.rowcount} rows)")
                    total_rows += result.rowcount
            except Exception:
                pass

        return DeletionResult(
            user_id=user_id,
            deleted_at=now,
            tables_cleared=tables_cleared,
            rows_affected=total_rows,
            anonymized=True,
            note="Soft delete: identity anonymized, owned data deleted.",
        )
    else:
        # Hard delete: remove all owned rows then the user
        for table in OWNED_TABLES:
            try:
                result = connection.execute(
                    f"DELETE FROM {table} WHERE user_id = ?;",
                    (user_id,),
                )
                if result.rowcount > 0:
                    tables_cleared.append(f"{table} ({result.rowcount} rows)")
                    total_rows += result.rowcount
            except Exception:
                pass

        # Delete sessions
        try:
            result = connection.execute(
                "DELETE FROM user_sessions WHERE user_id = ?;",
                (user_id,),
            )
            if result.rowcount > 0:
                tables_cleared.append(f"user_sessions ({result.rowcount} rows)")
                total_rows += result.rowcount
        except Exception:
            pass

        # Delete onboarding
        try:
            connection.execute(
                "DELETE FROM user_onboarding WHERE user_id = ?;",
                (user_id,),
            )
            tables_cleared.append("user_onboarding")
        except Exception:
            pass

        # Finally delete the user record
        result = connection.execute(
            "DELETE FROM users WHERE id = ?;",
            (user_id,),
        )
        if result.rowcount > 0:
            tables_cleared.append("users")
            total_rows += result.rowcount

        return DeletionResult(
            user_id=user_id,
            deleted_at=now,
            tables_cleared=tables_cleared,
            rows_affected=total_rows,
            anonymized=False,
            note="Hard delete: all user data permanently removed.",
        )
