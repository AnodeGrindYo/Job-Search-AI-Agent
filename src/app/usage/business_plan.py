"""Business-plan token analytics from real usage rows."""

from __future__ import annotations

import sqlite3
from statistics import mean, median
from typing import Any

from app.usage.ledger import Scope, _where_clause
from app.usage.pricing import estimate_cost, list_cost_profiles


def _percentile(values: list[int], percentile: float) -> int:
    if not values:
        return 0
    ordered = sorted(values)
    if len(ordered) == 1:
        return ordered[0]
    index = round((len(ordered) - 1) * percentile)
    return int(ordered[index])


def _distribution(values: list[int]) -> dict[str, Any]:
    if not values:
        return {
            "sample_size": 0,
            "min": 0,
            "max": 0,
            "avg": 0,
            "median": 0,
            "p75": 0,
            "p90": 0,
            "p95": 0,
            "p99": 0,
        }
    return {
        "sample_size": len(values),
        "min": min(values),
        "max": max(values),
        "avg": round(mean(values), 2),
        "median": int(median(values)),
        "p75": _percentile(values, 0.75),
        "p90": _percentile(values, 0.90),
        "p95": _percentile(values, 0.95),
        "p99": _percentile(values, 0.99),
    }


def _scope_user_filter(scope: Scope, since: str | None) -> tuple[str, list[Any]]:
    clause, params = _where_clause(scope, since=since)
    return clause, params


def _rows_to_ints(rows: list[tuple[Any, ...]], index: int = 0) -> list[int]:
    return [int(row[index] or 0) for row in rows]


def _has_column(connection: sqlite3.Connection, table: str, column: str) -> bool:
    rows = connection.execute(f"PRAGMA table_info({table});").fetchall()
    return any(str(row[1]) == column for row in rows)


def summarize_business_plan_usage(
    connection: sqlite3.Connection,
    *,
    scope: Scope = "human",
    since: str | None = None,
    cost_profile_id: str | None = None,
) -> dict[str, Any]:
    """Return real token distributions for business-plan modelling."""
    clause, params = _scope_user_filter(scope, since)

    per_user_rows = connection.execute(
        f"""
        SELECT user_id,
               COUNT(*) AS events,
               COALESCE(SUM(prompt_tokens), 0) AS prompt_tokens,
               COALESCE(SUM(completion_tokens), 0) AS completion_tokens,
               COALESCE(SUM(total_tokens), 0) AS total_tokens
        FROM llm_usage
        {clause}
        GROUP BY user_id
        ORDER BY total_tokens DESC;
        """,
        params,
    ).fetchall()

    per_operation_rows = connection.execute(
        f"""
        SELECT COALESCE(operation, 'unknown') AS operation,
               COUNT(*) AS events,
               COALESCE(SUM(prompt_tokens), 0) AS prompt_tokens,
               COALESCE(SUM(completion_tokens), 0) AS completion_tokens,
               COALESCE(SUM(total_tokens), 0) AS total_tokens
        FROM llm_usage
        {clause}
        GROUP BY COALESCE(operation, 'unknown')
        ORDER BY total_tokens DESC;
        """,
        params,
    ).fetchall()

    event_rows = connection.execute(
        f"""
        SELECT total_tokens, prompt_tokens, completion_tokens
        FROM llm_usage
        {clause};
        """,
        params,
    ).fetchall()

    campaign_rows = _campaign_token_rows(connection, scope=scope, since=since)
    per_step_rows = _workflow_step_token_rows(connection, scope=scope, since=since)
    prompt_total = sum(int(row[2] or 0) for row in per_user_rows)
    completion_total = sum(int(row[3] or 0) for row in per_user_rows)
    total_tokens = prompt_total + completion_total
    cost = estimate_cost(
        prompt_total,
        completion_total,
        profile_id=cost_profile_id,
    )
    return {
        "scope": scope,
        "since": since or "all_time",
        "totals": {
            "users": len(per_user_rows),
            "events": len(event_rows),
            "prompt_tokens": prompt_total,
            "completion_tokens": completion_total,
            "total_tokens": total_tokens,
            "cost": cost,
        },
        "distributions": {
            "tokens_per_user": _distribution(_rows_to_ints(per_user_rows, 4)),
            "prompt_tokens_per_user": _distribution(_rows_to_ints(per_user_rows, 2)),
            "completion_tokens_per_user": _distribution(_rows_to_ints(per_user_rows, 3)),
            "llm_calls_per_user": _distribution(_rows_to_ints(per_user_rows, 1)),
            "tokens_per_llm_call": _distribution(_rows_to_ints(event_rows, 0)),
            "prompt_tokens_per_llm_call": _distribution(_rows_to_ints(event_rows, 1)),
            "completion_tokens_per_llm_call": _distribution(_rows_to_ints(event_rows, 2)),
            "tokens_per_campaign": _distribution(_rows_to_ints(campaign_rows, 5)),
            "llm_calls_per_campaign": _distribution(_rows_to_ints(campaign_rows, 2)),
            "tokens_per_workflow_step": _distribution(_rows_to_ints(per_step_rows, 4)),
        },
        "by_user": [
            {
                "user_id": row[0],
                "events": int(row[1]),
                "prompt_tokens": int(row[2]),
                "completion_tokens": int(row[3]),
                "total_tokens": int(row[4]),
                "cost": estimate_cost(int(row[2]), int(row[3]), profile_id=cost_profile_id),
            }
            for row in per_user_rows
        ],
        "by_operation": [
            {
                "operation": row[0],
                "events": int(row[1]),
                "prompt_tokens": int(row[2]),
                "completion_tokens": int(row[3]),
                "total_tokens": int(row[4]),
                "cost": estimate_cost(int(row[2]), int(row[3]), profile_id=cost_profile_id),
            }
            for row in per_operation_rows
        ],
        "by_campaign": [
            {
                "workflow_run_id": row[0],
                "workflow_name": row[1],
                "events": int(row[2]),
                "prompt_tokens": int(row[3]),
                "completion_tokens": int(row[4]),
                "total_tokens": int(row[5]),
                "status": row[6],
                "started_at": row[7],
                "finished_at": row[8],
                "attribution_method": row[9],
                "cost": estimate_cost(int(row[3]), int(row[4]), profile_id=cost_profile_id),
            }
            for row in campaign_rows
        ],
        "by_workflow_step": [
            {
                "workflow_step_name": row[0],
                "events": int(row[1]),
                "prompt_tokens": int(row[2]),
                "completion_tokens": int(row[3]),
                "total_tokens": int(row[4]),
                "cost": estimate_cost(int(row[2]), int(row[3]), profile_id=cost_profile_id),
            }
            for row in per_step_rows
        ],
        "cost_profiles": list_cost_profiles(),
        "limitations": [
            "Token counts are real measured rows from llm_usage.",
            "Campaign attribution uses exact workflow_run_id when present; legacy rows fall back to user_id and workflow time windows.",
            "Money is not calculated unless a verified cost profile is selected.",
        ],
    }


def _campaign_token_rows(
    connection: sqlite3.Connection,
    *,
    scope: Scope,
    since: str | None,
) -> list[tuple[Any, ...]]:
    if _has_column(connection, "llm_usage", "workflow_run_id"):
        exact_rows = _exact_campaign_token_rows(connection, scope=scope, since=since)
        if exact_rows:
            return exact_rows

    scope_filter = ""
    params: list[Any] = []
    if scope == "human":
        scope_filter = "AND u.is_synthetic = 0"
    elif scope == "synthetic":
        scope_filter = "AND u.is_synthetic = 1"
    if since:
        scope_filter += " AND u.created_at >= ?"
        params.append(since)
    return connection.execute(
        f"""
        SELECT wr.id,
               wr.workflow_name,
               COUNT(u.id) AS events,
               COALESCE(SUM(u.prompt_tokens), 0) AS prompt_tokens,
               COALESCE(SUM(u.completion_tokens), 0) AS completion_tokens,
               COALESCE(SUM(u.total_tokens), 0) AS total_tokens,
               wr.status,
               wr.started_at,
               wr.finished_at,
               'user_id_and_workflow_time_window' AS attribution_method
        FROM workflow_runs AS wr
        LEFT JOIN llm_usage AS u
          ON u.user_id = wr.user_id
         AND u.created_at >= wr.started_at
         AND u.created_at <= COALESCE(wr.finished_at, CURRENT_TIMESTAMP)
         {scope_filter}
        GROUP BY wr.id
        HAVING events > 0
        ORDER BY total_tokens DESC;
        """,
        params,
    ).fetchall()


def _exact_campaign_token_rows(
    connection: sqlite3.Connection,
    *,
    scope: Scope,
    since: str | None,
) -> list[tuple[Any, ...]]:
    scope_filter = ""
    params: list[Any] = []
    if scope == "human":
        scope_filter = "AND u.is_synthetic = 0"
    elif scope == "synthetic":
        scope_filter = "AND u.is_synthetic = 1"
    if since:
        scope_filter += " AND u.created_at >= ?"
        params.append(since)
    return connection.execute(
        f"""
        SELECT wr.id,
               wr.workflow_name,
               COUNT(u.id) AS events,
               COALESCE(SUM(u.prompt_tokens), 0) AS prompt_tokens,
               COALESCE(SUM(u.completion_tokens), 0) AS completion_tokens,
               COALESCE(SUM(u.total_tokens), 0) AS total_tokens,
               wr.status,
               wr.started_at,
               wr.finished_at,
               'workflow_run_id' AS attribution_method
        FROM workflow_runs AS wr
        JOIN llm_usage AS u
          ON u.workflow_run_id = wr.id
         {scope_filter}
        GROUP BY wr.id
        HAVING events > 0
        ORDER BY total_tokens DESC;
        """,
        params,
    ).fetchall()


def _workflow_step_token_rows(
    connection: sqlite3.Connection,
    *,
    scope: Scope,
    since: str | None,
) -> list[tuple[Any, ...]]:
    if not _has_column(connection, "llm_usage", "workflow_step_name"):
        return []
    clause, params = _scope_user_filter(scope, since)
    return connection.execute(
        f"""
        SELECT COALESCE(workflow_step_name, operation, 'unknown') AS workflow_step_name,
               COUNT(*) AS events,
               COALESCE(SUM(prompt_tokens), 0) AS prompt_tokens,
               COALESCE(SUM(completion_tokens), 0) AS completion_tokens,
               COALESCE(SUM(total_tokens), 0) AS total_tokens
        FROM llm_usage
        {clause}
        GROUP BY COALESCE(workflow_step_name, operation, 'unknown')
        ORDER BY total_tokens DESC;
        """,
        params,
    ).fetchall()
