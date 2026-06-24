"""Persistence and aggregation for LLM token usage (business-model ledger).

One row per model call: who, which model, how many prompt/completion tokens,
whether it was synthetic (automated test) traffic, and when. Aggregations
power the admin usage/cost console.
"""
from __future__ import annotations

import sqlite3
from typing import Any, Literal

from app.usage.pricing import estimate_cost, estimate_cost_usd

Scope = Literal["all", "human", "synthetic"]


def _table_columns(connection: sqlite3.Connection, table: str) -> set[str]:
    return {str(row[1]) for row in connection.execute(f"PRAGMA table_info({table});").fetchall()}


def record_llm_usage(
    connection: sqlite3.Connection,
    *,
    user_id: int | None,
    model: str,
    prompt_tokens: int,
    completion_tokens: int,
    operation: str | None = None,
    workflow_run_id: int | None = None,
    workflow_step_id: int | None = None,
    workflow_step_name: str | None = None,
    feature_name: str | None = None,
    prompt_name: str | None = None,
    prompt_version: str | None = None,
    provider: str | None = None,
    is_synthetic: bool = False,
    correlation_id: str | None = None,
) -> int:
    """Insert one usage row. Returns the new row id."""
    total = int(prompt_tokens) + int(completion_tokens)
    optional_values = {
        "workflow_run_id": workflow_run_id,
        "workflow_step_id": workflow_step_id,
        "workflow_step_name": workflow_step_name,
        "feature_name": feature_name,
        "prompt_name": prompt_name,
        "prompt_version": prompt_version,
        "provider": provider,
    }
    existing_columns = _table_columns(connection, "llm_usage")
    columns = [
        "user_id",
        "model",
        "operation",
        "prompt_tokens",
        "completion_tokens",
        "total_tokens",
    ]
    values: list[Any] = [
        user_id,
        model,
        operation,
        int(prompt_tokens),
        int(completion_tokens),
        total,
    ]
    for column, value in optional_values.items():
        if column in existing_columns:
            columns.append(column)
            values.append(value)
    columns.extend(["is_synthetic", "correlation_id"])
    values.extend([1 if is_synthetic else 0, correlation_id])
    placeholders = ", ".join("?" for _ in columns)
    cursor = connection.execute(
        f"INSERT INTO llm_usage ({', '.join(columns)}) VALUES ({placeholders});",
        tuple(values),
    )
    connection.commit()
    return int(cursor.lastrowid)


def _where_clause(scope: Scope, *, since: str | None = None) -> tuple[str, list[Any]]:
    parts: list[str] = []
    params: list[Any] = []
    if scope == "human":
        parts.append("is_synthetic = 0")
    elif scope == "synthetic":
        parts.append("is_synthetic = 1")
    if since:
        parts.append("created_at >= ?")
        params.append(since)
    return ("WHERE " + " AND ".join(parts), params) if parts else ("", params)


def _totals(connection: sqlite3.Connection, scope: Scope, *, since: str | None = None) -> dict[str, Any]:
    clause, params = _where_clause(scope, since=since)
    row = connection.execute(
        f"""
        SELECT
            COUNT(*),
            COALESCE(SUM(prompt_tokens), 0),
            COALESCE(SUM(completion_tokens), 0),
            COALESCE(SUM(total_tokens), 0),
            COUNT(DISTINCT user_id)
        FROM llm_usage
        {clause};
        """,
        params,
    ).fetchone()
    events = int(row[0])
    prompt = int(row[1])
    completion = int(row[2])
    total = int(row[3])
    users = int(row[4])
    return {
        "events": events,
        "prompt_tokens": prompt,
        "completion_tokens": completion,
        "total_tokens": total,
        "distinct_users": users,
    }


def _per_model(connection: sqlite3.Connection, scope: Scope, *, since: str | None = None) -> list[dict[str, Any]]:
    clause, params = _where_clause(scope, since=since)
    rows = connection.execute(
        f"""
        SELECT model,
               COUNT(*),
               COALESCE(SUM(prompt_tokens), 0),
               COALESCE(SUM(completion_tokens), 0),
               COALESCE(SUM(total_tokens), 0)
        FROM llm_usage
        {clause}
        GROUP BY model
        ORDER BY SUM(total_tokens) DESC;
        """,
        params,
    ).fetchall()
    result = []
    for model, events, prompt, completion, total in rows:
        result.append(
            {
                "model": model,
                "events": int(events),
                "prompt_tokens": int(prompt),
                "completion_tokens": int(completion),
                "total_tokens": int(total),
                "cost": estimate_cost(int(prompt), int(completion)),
                "estimated_cost_usd": estimate_cost_usd(model or "", int(prompt), int(completion)),
            }
        )
    return result


def _per_user(connection: sqlite3.Connection, scope: Scope, *, since: str | None = None) -> list[dict[str, Any]]:
    clause, params = _where_clause(scope, since=since)
    rows = connection.execute(
        f"""
        SELECT u.user_id,
               us.email,
               us.display_name,
               us.account_kind,
               u.events,
               u.prompt_tokens,
               u.completion_tokens,
               u.total_tokens,
               u.last_at
        FROM (
            SELECT user_id,
                   COUNT(*) AS events,
                   COALESCE(SUM(prompt_tokens), 0) AS prompt_tokens,
                   COALESCE(SUM(completion_tokens), 0) AS completion_tokens,
                   COALESCE(SUM(total_tokens), 0) AS total_tokens,
                   MAX(created_at) AS last_at
            FROM llm_usage
            {clause}
            GROUP BY user_id
        ) AS u
        LEFT JOIN users AS us ON us.id = u.user_id
        ORDER BY u.total_tokens DESC;
        """,
        params,
    ).fetchall()
    result = []
    for row in rows:
        prompt = int(row[5])
        completion = int(row[6])
        result.append(
            {
                "user_id": row[0],
                "email": row[1],
                "display_name": row[2],
                "account_kind": row[3] or "tester",
                "events": int(row[4]),
                "prompt_tokens": prompt,
                "completion_tokens": completion,
                "total_tokens": int(row[7]),
                "last_at": row[8],
                "cost": estimate_cost(prompt, completion),
                "estimated_cost_usd": estimate_cost_usd("", prompt, completion),
            }
        )
    return result


def summarize_usage(
    connection: sqlite3.Connection,
    *,
    scope: Scope = "all",
    since: str | None = None,
) -> dict[str, Any]:
    """Return totals + per-model + per-user breakdown for the given scope."""
    by_model = _per_model(connection, scope, since=since)
    totals = _totals(connection, scope, since=since)
    cost = estimate_cost(totals["prompt_tokens"], totals["completion_tokens"])
    totals["cost"] = cost
    totals["estimated_cost_usd"] = cost["cost"] if cost["currency"] == "USD" else None
    return {
        "scope": scope,
        "since": since or "all_time",
        "totals": totals,
        "by_model": by_model,
        "by_user": _per_user(connection, scope, since=since),
    }


def summarize_usage_for_user(
    connection: sqlite3.Connection,
    *,
    user_id: int,
    scope: Scope = "all",
) -> dict[str, Any]:
    """Return token totals and model breakdown for a single user."""
    scope_filter = ""
    params: list[Any] = [user_id]
    if scope == "human":
        scope_filter = " AND is_synthetic = 0"
    elif scope == "synthetic":
        scope_filter = " AND is_synthetic = 1"

    totals_row = connection.execute(
        f"""
        SELECT
            COUNT(*),
            COALESCE(SUM(prompt_tokens), 0),
            COALESCE(SUM(completion_tokens), 0),
            COALESCE(SUM(total_tokens), 0),
            MAX(created_at)
        FROM llm_usage
        WHERE user_id = ?{scope_filter};
        """,
        params,
    ).fetchone()
    model_rows = connection.execute(
        f"""
        SELECT model,
               COUNT(*),
               COALESCE(SUM(prompt_tokens), 0),
               COALESCE(SUM(completion_tokens), 0),
               COALESCE(SUM(total_tokens), 0)
        FROM llm_usage
        WHERE user_id = ?{scope_filter}
        GROUP BY model
        ORDER BY SUM(total_tokens) DESC;
        """,
        params,
    ).fetchall()

    by_model = []
    for model, events, prompt, completion, total in model_rows:
        cost = estimate_cost_usd(model or "", int(prompt), int(completion))
        by_model.append(
            {
                "model": model,
                "events": int(events),
                "prompt_tokens": int(prompt),
                "completion_tokens": int(completion),
                "total_tokens": int(total),
                "cost": estimate_cost(int(prompt), int(completion)),
                "estimated_cost_usd": cost,
            }
        )
    total_cost = estimate_cost(int(totals_row[1]), int(totals_row[2]))

    return {
        "scope": scope,
        "user_id": user_id,
        "totals": {
            "events": int(totals_row[0]),
            "prompt_tokens": int(totals_row[1]),
            "completion_tokens": int(totals_row[2]),
            "total_tokens": int(totals_row[3]),
            "last_at": totals_row[4],
            "cost": total_cost,
            "estimated_cost_usd": total_cost["cost"] if total_cost["currency"] == "USD" else None,
        },
        "by_model": by_model,
    }


def list_usage_events(
    connection: sqlite3.Connection,
    *,
    scope: Scope = "all",
    limit: int = 100,
    offset: int = 0,
    since: str | None = None,
) -> dict[str, Any]:
    """Return a page of raw usage events (most recent first)."""
    clause, params = _where_clause(scope, since=since)
    total = int(
        connection.execute(
            f"SELECT COUNT(*) FROM llm_usage {clause};",
            params,
        ).fetchone()[0]
    )
    rows = connection.execute(
        f"""
        SELECT id, user_id, model, operation, prompt_tokens, completion_tokens,
               total_tokens, workflow_run_id, workflow_step_id,
               workflow_step_name, feature_name, prompt_name, prompt_version,
               provider, is_synthetic, correlation_id, created_at
        FROM llm_usage
        {clause}
        ORDER BY id DESC
        LIMIT ? OFFSET ?;
        """,
        (*params, limit, offset),
    ).fetchall()
    events = [
        {
            "id": row[0],
            "user_id": row[1],
            "model": row[2],
            "operation": row[3],
            "prompt_tokens": int(row[4]),
            "completion_tokens": int(row[5]),
            "total_tokens": int(row[6]),
            "workflow_run_id": row[7],
            "workflow_step_id": row[8],
            "workflow_step_name": row[9],
            "feature_name": row[10],
            "prompt_name": row[11],
            "prompt_version": row[12],
            "provider": row[13],
            "is_synthetic": bool(row[14]),
            "correlation_id": row[15],
            "created_at": row[16],
        }
        for row in rows
    ]
    return {"data": events, "total": total, "limit": limit, "offset": offset}
