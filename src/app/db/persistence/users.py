"""Persistence helpers for user accounts and API session tokens (INIT-0131)."""

from __future__ import annotations

import hashlib
import secrets
import sqlite3
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any


# ---------------------------------------------------------------------------
# Domain records
# ---------------------------------------------------------------------------

@dataclass
class UserRecord:
    id: int
    email: str
    display_name: str
    status: str          # 'active' | 'suspended' | 'pending'
    is_admin: bool
    account_kind: str
    created_at: str
    updated_at: str


@dataclass
class UserSessionRecord:
    id: int
    user_id: int
    token_hash: str
    label: str | None
    expires_at: str | None
    revoked: bool
    created_at: str


# ---------------------------------------------------------------------------
# Token helpers
# ---------------------------------------------------------------------------

TOKEN_BYTES = 32  # 256-bit entropy → 43-char URL-safe base64


def generate_token() -> str:
    """Generate a new cryptographically secure bearer token."""
    return secrets.token_urlsafe(TOKEN_BYTES)


def hash_token(token: str) -> str:
    """Return SHA-256 hex digest of a bearer token (stored in DB)."""
    return hashlib.sha256(token.encode()).hexdigest()


# ---------------------------------------------------------------------------
# User CRUD
# ---------------------------------------------------------------------------

def _has_column(connection: sqlite3.Connection, table: str, column: str) -> bool:
    rows = connection.execute(f"PRAGMA table_info({table});").fetchall()
    return any(row[1] == column for row in rows)


def _row_to_user(row: tuple[Any, ...]) -> UserRecord:
    has_account_kind = len(row) >= 8
    return UserRecord(
        id=row[0],
        email=row[1],
        display_name=row[2],
        status=row[3],
        is_admin=bool(row[4]),
        account_kind=row[5] if has_account_kind else "tester",
        created_at=row[6] if has_account_kind else row[5],
        updated_at=row[7] if has_account_kind else row[6],
    )


def get_user_by_id(connection: sqlite3.Connection, user_id: int) -> UserRecord | None:
    account_kind_column = (
        "account_kind" if _has_column(connection, "users", "account_kind") else "'tester'"
    )
    row = connection.execute(
        "SELECT id, email, display_name, status, is_admin, "
        f"{account_kind_column}, created_at, updated_at FROM users WHERE id = ?;",
        (user_id,),
    ).fetchone()
    return _row_to_user(row) if row else None


def get_user_by_email(connection: sqlite3.Connection, email: str) -> UserRecord | None:
    account_kind_column = (
        "account_kind" if _has_column(connection, "users", "account_kind") else "'tester'"
    )
    row = connection.execute(
        "SELECT id, email, display_name, status, is_admin, "
        f"{account_kind_column}, created_at, updated_at FROM users WHERE email = ?;",
        (email.strip().lower(),),
    ).fetchone()
    return _row_to_user(row) if row else None


def create_user(
    connection: sqlite3.Connection,
    email: str,
    display_name: str,
    *,
    status: str = "active",
    is_admin: bool = False,
    account_kind: str = "tester",
) -> UserRecord:
    """Create a new user account. Raises ValueError on duplicate email."""
    now = datetime.now(timezone.utc).isoformat()
    email_normalized = email.strip().lower()
    try:
        if _has_column(connection, "users", "account_kind"):
            connection.execute(
                """
                INSERT INTO users (
                    email, display_name, status, is_admin, account_kind,
                    created_at, updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?);
                """,
                (
                    email_normalized,
                    display_name.strip(),
                    status,
                    int(is_admin),
                    account_kind,
                    now,
                    now,
                ),
            )
        else:
            connection.execute(
                """
                INSERT INTO users (email, display_name, status, is_admin, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?);
                """,
                (email_normalized, display_name.strip(), status, int(is_admin), now, now),
            )
    except sqlite3.IntegrityError as exc:
        raise ValueError(f"Email already registered: {email_normalized}") from exc

    row_id = connection.execute("SELECT last_insert_rowid();").fetchone()[0]
    user = get_user_by_id(connection, row_id)
    assert user is not None
    return user


def list_users(connection: sqlite3.Connection) -> list[UserRecord]:
    account_kind_column = (
        "account_kind" if _has_column(connection, "users", "account_kind") else "'tester'"
    )
    rows = connection.execute(
        "SELECT id, email, display_name, status, is_admin, "
        f"{account_kind_column}, created_at, updated_at FROM users ORDER BY id ASC;",
    ).fetchall()
    return [_row_to_user(r) for r in rows]


def update_user(
    connection: sqlite3.Connection,
    user_id: int,
    *,
    email: str | None = None,
    display_name: str | None = None,
    status: str | None = None,
    is_admin: bool | None = None,
    account_kind: str | None = None,
) -> UserRecord:
    """Update editable user metadata and return the updated account."""
    updates: list[str] = []
    params: list[Any] = []
    if email is not None:
        updates.append("email = ?")
        params.append(email.strip().lower())
    if display_name is not None:
        updates.append("display_name = ?")
        params.append(display_name.strip())
    if status is not None:
        updates.append("status = ?")
        params.append(status.strip())
    if is_admin is not None:
        updates.append("is_admin = ?")
        params.append(int(is_admin))
    if account_kind is not None and _has_column(connection, "users", "account_kind"):
        updates.append("account_kind = ?")
        params.append(account_kind.strip())
    if not updates:
        user = get_user_by_id(connection, user_id)
        if user is None:
            raise ValueError(f"User not found: {user_id}")
        return user

    updates.append("updated_at = ?")
    params.append(datetime.now(timezone.utc).isoformat())
    params.append(user_id)
    try:
        connection.execute(
            f"UPDATE users SET {', '.join(updates)} WHERE id = ?;",
            tuple(params),
        )
    except sqlite3.IntegrityError as exc:
        raise ValueError("Email already registered") from exc

    user = get_user_by_id(connection, user_id)
    if user is None:
        raise ValueError(f"User not found: {user_id}")
    return user


# ---------------------------------------------------------------------------
# Session CRUD
# ---------------------------------------------------------------------------

def _row_to_session(row: tuple[Any, ...]) -> UserSessionRecord:
    return UserSessionRecord(
        id=row[0],
        user_id=row[1],
        token_hash=row[2],
        label=row[3],
        expires_at=row[4],
        revoked=bool(row[5]),
        created_at=row[6],
    )


def create_session(
    connection: sqlite3.Connection,
    user_id: int,
    *,
    label: str | None = None,
    expires_at: str | None = None,
) -> tuple[str, UserSessionRecord]:
    """Create a new session and return (raw_token, session_record).

    The raw_token is returned ONCE and never stored — only its hash is persisted.
    """
    raw_token = generate_token()
    token_hash = hash_token(raw_token)
    now = datetime.now(timezone.utc).isoformat()

    connection.execute(
        """
        INSERT INTO user_sessions (user_id, token_hash, label, expires_at, revoked, created_at)
        VALUES (?, ?, ?, ?, 0, ?);
        """,
        (user_id, token_hash, label, expires_at, now),
    )
    row_id = connection.execute("SELECT last_insert_rowid();").fetchone()[0]
    row = connection.execute(
        "SELECT id, user_id, token_hash, label, expires_at, revoked, created_at "
        "FROM user_sessions WHERE id = ?;",
        (row_id,),
    ).fetchone()
    assert row is not None
    return raw_token, _row_to_session(row)


def get_session_by_token(
    connection: sqlite3.Connection,
    raw_token: str,
) -> UserSessionRecord | None:
    """Look up a session by the raw bearer token (hashes it internally)."""
    token_hash = hash_token(raw_token)
    row = connection.execute(
        "SELECT id, user_id, token_hash, label, expires_at, revoked, created_at "
        "FROM user_sessions WHERE token_hash = ?;",
        (token_hash,),
    ).fetchone()
    return _row_to_session(row) if row else None


def get_session_by_id(
    connection: sqlite3.Connection,
    session_id: int,
) -> UserSessionRecord | None:
    row = connection.execute(
        "SELECT id, user_id, token_hash, label, expires_at, revoked, created_at "
        "FROM user_sessions WHERE id = ?;",
        (session_id,),
    ).fetchone()
    return _row_to_session(row) if row else None


def list_user_sessions(
    connection: sqlite3.Connection,
    user_id: int,
) -> list[UserSessionRecord]:
    rows = connection.execute(
        "SELECT id, user_id, token_hash, label, expires_at, revoked, created_at "
        "FROM user_sessions WHERE user_id = ? ORDER BY id DESC;",
        (user_id,),
    ).fetchall()
    return [_row_to_session(row) for row in rows]


def revoke_session(connection: sqlite3.Connection, session_id: int) -> None:
    connection.execute(
        "UPDATE user_sessions SET revoked = 1 WHERE id = ?;",
        (session_id,),
    )


def revoke_all_user_sessions(connection: sqlite3.Connection, user_id: int) -> None:
    connection.execute(
        "UPDATE user_sessions SET revoked = 1 WHERE user_id = ?;",
        (user_id,),
    )
