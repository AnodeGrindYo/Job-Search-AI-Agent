"""Per-user workspace ownership helpers (INIT-0132).

All user-owned tables now carry a user_id column (added by migration).
This module provides:

- `owner_filter(user_id)` — SQL WHERE clause fragment with params
- `assert_owner(connection, table, row_id, user_id)` — raises OwnershipError
  if the row does not belong to the given user
- `list_owned(connection, table, user_id, columns)` — select rows for owner
- `LOCAL_DEV_USER_ID` — explicit constant for the singleton dev user

Design rules:
- Every SELECT / UPDATE / DELETE against an owned table MUST pass user_id.
- Never expose a raw "SELECT * FROM applications" without a WHERE user_id = ?.
- Use assert_owner before any mutation in an endpoint handler.
- The local-dev singleton is user_id = 1; all legacy rows are migrated to 1.
"""

from __future__ import annotations

import sqlite3
from typing import Any


LOCAL_DEV_USER_ID: int = 1

# Tables that have user_id ownership (added by INIT-0132 migration)
OWNED_TABLES: frozenset[str] = frozenset({
    "user_profile",
    "cv_profile",
    "cv_documents",
    "applications",
    "workflow_runs",
})


class OwnershipError(PermissionError):
    """Raised when a user attempts to access a row they do not own."""


def owner_where(user_id: int) -> tuple[str, tuple[int]]:
    """Return (WHERE clause, params) for owner filtering.

    Usage::
        clause, params = owner_where(user_id)
        rows = conn.execute(f"SELECT * FROM t WHERE {clause}", params).fetchall()
    """
    return "user_id = ?", (user_id,)


def assert_owner(
    connection: sqlite3.Connection,
    table: str,
    row_id: int,
    user_id: int,
) -> None:
    """Raise OwnershipError if row_id in table does not belong to user_id.

    Call this before any mutation (UPDATE / DELETE) in an endpoint that
    receives user input. Silently passes if the row belongs to the user.
    """
    if table not in OWNED_TABLES:
        raise ValueError(f"Table {table!r} is not in OWNED_TABLES")

    row = connection.execute(
        f"SELECT user_id FROM {table} WHERE id = ?;",
        (row_id,),
    ).fetchone()

    if row is None:
        raise OwnershipError(f"Row {row_id} not found in {table}")

    if row[0] != user_id:
        raise OwnershipError(
            f"User {user_id} does not own row {row_id} in {table} "
            f"(owned by {row[0]})"
        )


def list_owned(
    connection: sqlite3.Connection,
    table: str,
    user_id: int,
    *,
    columns: str = "*",
    extra_where: str = "",
    extra_params: tuple[Any, ...] = (),
    order_by: str = "id ASC",
    limit: int | None = None,
) -> list[tuple[Any, ...]]:
    """Select rows from *table* that belong to *user_id*.

    Args:
        columns:      SQL column list, default "*"
        extra_where:  Additional WHERE conditions (AND-ed), without WHERE keyword
        extra_params: Params for extra_where
        order_by:     ORDER BY clause (without keyword)
        limit:        Optional LIMIT
    """
    where = "user_id = ?"
    params: list[Any] = [user_id]

    if extra_where:
        where += f" AND ({extra_where})"
        params.extend(extra_params)

    sql = f"SELECT {columns} FROM {table} WHERE {where} ORDER BY {order_by}"
    if limit is not None:
        sql += f" LIMIT {int(limit)}"

    return connection.execute(sql, params).fetchall()


def get_owned(
    connection: sqlite3.Connection,
    table: str,
    row_id: int,
    user_id: int,
    *,
    columns: str = "*",
) -> tuple[Any, ...] | None:
    """Fetch a single owned row, or None if missing or not owned."""
    row = connection.execute(
        f"SELECT {columns} FROM {table} WHERE id = ? AND user_id = ?;",
        (row_id, user_id),
    ).fetchone()
    return row


def count_owned(
    connection: sqlite3.Connection,
    table: str,
    user_id: int,
) -> int:
    """Return the number of rows in *table* owned by *user_id*."""
    row = connection.execute(
        f"SELECT COUNT(*) FROM {table} WHERE user_id = ?;",
        (user_id,),
    ).fetchone()
    return int(row[0]) if row else 0


def migrate_singleton_to_owner(
    connection: sqlite3.Connection,
    table: str,
    target_user_id: int = LOCAL_DEV_USER_ID,
) -> int:
    """Claim all NULL or unowned rows in *table* for *target_user_id*.

    Safe to call on tables that predate INIT-0132 — only rows with
    user_id IS NULL are touched. Returns number of rows updated.
    """
    result = connection.execute(
        f"UPDATE {table} SET user_id = ? WHERE user_id IS NULL;",
        (target_user_id,),
    )
    return result.rowcount
