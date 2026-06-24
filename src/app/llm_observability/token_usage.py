"""Token usage aggregation facade for admin observability screens."""

from __future__ import annotations

import sqlite3
from typing import Any

from app.usage.ledger import Scope, list_usage_events, summarize_usage, summarize_usage_for_user


def get_usage_summary(
    connection: sqlite3.Connection,
    *,
    scope: Scope = "all",
    since: str | None = None,
) -> dict[str, Any]:
    return summarize_usage(connection, scope=scope, since=since)


def get_user_usage_summary(
    connection: sqlite3.Connection,
    *,
    user_id: int,
    scope: Scope = "all",
) -> dict[str, Any]:
    return summarize_usage_for_user(connection, user_id=user_id, scope=scope)


def get_usage_event_page(
    connection: sqlite3.Connection,
    *,
    scope: Scope = "all",
    limit: int = 100,
    offset: int = 0,
    since: str | None = None,
) -> dict[str, Any]:
    return list_usage_events(
        connection,
        scope=scope,
        limit=limit,
        offset=offset,
        since=since,
    )
