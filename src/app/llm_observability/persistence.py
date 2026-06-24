"""SQLite persistence for local-first LLM observability metrics."""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from typing import Any

from app.llm_observability.privacy import redact_observability_payload
from app.llm_observability.schemas import LLMCallRecord


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def ensure_llm_observability_tables(connection: sqlite3.Connection) -> None:
    """Create optional observability tables without requiring a schema bump."""
    connection.executescript(
        """
        CREATE TABLE IF NOT EXISTS llm_observability_events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            model TEXT NOT NULL,
            provider TEXT NOT NULL,
            operation TEXT,
            prompt_tokens INTEGER NOT NULL DEFAULT 0,
            completion_tokens INTEGER NOT NULL DEFAULT 0,
            total_tokens INTEGER NOT NULL DEFAULT 0,
            estimated_cost_usd REAL,
            latency_ms INTEGER,
            time_to_first_token_ms INTEGER,
            status TEXT NOT NULL DEFAULT 'ok',
            error_class TEXT,
            error_summary TEXT,
            prompt_name TEXT,
            prompt_version TEXT,
            correlation_id TEXT,
            is_synthetic INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
        CREATE INDEX IF NOT EXISTS idx_llm_observability_events_user
        ON llm_observability_events(user_id);
        CREATE INDEX IF NOT EXISTS idx_llm_observability_events_created
        ON llm_observability_events(created_at);
        CREATE INDEX IF NOT EXISTS idx_llm_observability_events_status
        ON llm_observability_events(status);

        CREATE TABLE IF NOT EXISTS prompt_versions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            version TEXT NOT NULL,
            description TEXT,
            active INTEGER NOT NULL DEFAULT 1,
            metadata_json TEXT,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            UNIQUE(name, version)
        );
        CREATE INDEX IF NOT EXISTS idx_prompt_versions_name
        ON prompt_versions(name);

        CREATE TABLE IF NOT EXISTS prompt_evaluations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            prompt_name TEXT NOT NULL,
            prompt_version TEXT,
            evaluator TEXT NOT NULL,
            score REAL NOT NULL,
            label TEXT NOT NULL,
            notes TEXT,
            metadata_json TEXT,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
        CREATE INDEX IF NOT EXISTS idx_prompt_evaluations_prompt
        ON prompt_evaluations(prompt_name, prompt_version);
        """
    )
    _migrate_nullable_estimated_cost(connection)


def _migrate_nullable_estimated_cost(connection: sqlite3.Connection) -> None:
    columns = connection.execute("PRAGMA table_info(llm_observability_events);").fetchall()
    estimated = next((column for column in columns if column[1] == "estimated_cost_usd"), None)
    if estimated is None or int(estimated[3]) == 0:
        return
    connection.executescript(
        """
        ALTER TABLE llm_observability_events RENAME TO llm_observability_events_old_cost;
        CREATE TABLE llm_observability_events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            model TEXT NOT NULL,
            provider TEXT NOT NULL,
            operation TEXT,
            prompt_tokens INTEGER NOT NULL DEFAULT 0,
            completion_tokens INTEGER NOT NULL DEFAULT 0,
            total_tokens INTEGER NOT NULL DEFAULT 0,
            estimated_cost_usd REAL,
            latency_ms INTEGER,
            time_to_first_token_ms INTEGER,
            status TEXT NOT NULL DEFAULT 'ok',
            error_class TEXT,
            error_summary TEXT,
            prompt_name TEXT,
            prompt_version TEXT,
            correlation_id TEXT,
            is_synthetic INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
        INSERT INTO llm_observability_events (
            id, user_id, model, provider, operation, prompt_tokens,
            completion_tokens, total_tokens, estimated_cost_usd, latency_ms,
            time_to_first_token_ms, status, error_class, error_summary,
            prompt_name, prompt_version, correlation_id, is_synthetic, created_at
        )
        SELECT id, user_id, model, provider, operation, prompt_tokens,
               completion_tokens, total_tokens, NULLIF(estimated_cost_usd, 0),
               latency_ms, time_to_first_token_ms, status, error_class,
               error_summary, prompt_name, prompt_version, correlation_id,
               is_synthetic, created_at
        FROM llm_observability_events_old_cost;
        DROP TABLE llm_observability_events_old_cost;
        CREATE INDEX IF NOT EXISTS idx_llm_observability_events_user
        ON llm_observability_events(user_id);
        CREATE INDEX IF NOT EXISTS idx_llm_observability_events_created
        ON llm_observability_events(created_at);
        CREATE INDEX IF NOT EXISTS idx_llm_observability_events_status
        ON llm_observability_events(status);
        """
    )


def record_llm_observability_event(
    connection: sqlite3.Connection,
    record: LLMCallRecord,
) -> int:
    """Persist one sanitized LLM observability event."""
    ensure_llm_observability_tables(connection)
    safe = redact_observability_payload(record.to_dict())
    cursor = connection.execute(
        """
        INSERT INTO llm_observability_events (
            user_id, model, provider, operation, prompt_tokens,
            completion_tokens, total_tokens, estimated_cost_usd, latency_ms,
            time_to_first_token_ms, status, error_class, error_summary,
            prompt_name, prompt_version, correlation_id, is_synthetic
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
        """,
        (
            safe["user_id"],
            safe["model"],
            safe["provider"],
            safe["operation"],
            int(safe["prompt_tokens"]),
            int(safe["completion_tokens"]),
            int(safe["total_tokens"]),
            safe["estimated_cost_usd"],
            safe["latency_ms"],
            safe["time_to_first_token_ms"],
            safe["status"],
            safe["error_class"],
            safe["error_summary"],
            safe["prompt_name"],
            safe["prompt_version"],
            safe["correlation_id"],
            1 if safe["is_synthetic"] else 0,
        ),
    )
    connection.commit()
    return int(cursor.lastrowid)


def list_recent_llm_events(
    connection: sqlite3.Connection,
    *,
    limit: int = 100,
    user_id: int | None = None,
    status: str | None = None,
) -> list[dict[str, Any]]:
    ensure_llm_observability_tables(connection)
    clauses: list[str] = []
    params: list[Any] = []
    if user_id is not None:
        clauses.append("user_id = ?")
        params.append(user_id)
    if status:
        clauses.append("status = ?")
        params.append(status)
    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    rows = connection.execute(
        f"""
        SELECT id, user_id, model, provider, operation, prompt_tokens,
               completion_tokens, total_tokens, estimated_cost_usd, latency_ms,
               time_to_first_token_ms, status, error_class, error_summary,
               prompt_name, prompt_version, correlation_id, is_synthetic, created_at
        FROM llm_observability_events
        {where}
        ORDER BY id DESC
        LIMIT ?;
        """,
        (*params, min(max(limit, 1), 500)),
    ).fetchall()
    return [
        {
            "id": row[0],
            "user_id": row[1],
            "model": row[2],
            "provider": row[3],
            "operation": row[4],
            "prompt_tokens": int(row[5]),
            "completion_tokens": int(row[6]),
            "total_tokens": int(row[7]),
            "estimated_cost_usd": float(row[8]) if row[8] is not None else None,
            "latency_ms": row[9],
            "time_to_first_token_ms": row[10],
            "status": row[11],
            "error_class": row[12],
            "error_summary": row[13],
            "prompt_name": row[14],
            "prompt_version": row[15],
            "correlation_id": row[16],
            "is_synthetic": bool(row[17]),
            "created_at": row[18],
        }
        for row in rows
    ]


def summarize_llm_observability(connection: sqlite3.Connection) -> dict[str, Any]:
    ensure_llm_observability_tables(connection)
    totals = connection.execute(
        """
        SELECT COUNT(*),
               COALESCE(SUM(total_tokens), 0),
               SUM(estimated_cost_usd),
               COALESCE(AVG(latency_ms), 0),
               COALESCE(AVG(time_to_first_token_ms), 0),
               SUM(CASE WHEN status != 'ok' THEN 1 ELSE 0 END)
        FROM llm_observability_events;
        """
    ).fetchone()
    by_prompt = connection.execute(
        """
        SELECT COALESCE(prompt_name, 'unversioned'),
               COALESCE(prompt_version, 'unknown'),
               COUNT(*),
               COALESCE(AVG(latency_ms), 0),
               SUM(CASE WHEN status != 'ok' THEN 1 ELSE 0 END)
        FROM llm_observability_events
        GROUP BY prompt_name, prompt_version
        ORDER BY COUNT(*) DESC
        LIMIT 20;
        """
    ).fetchall()
    return {
        "totals": {
            "events": int(totals[0]),
            "total_tokens": int(totals[1]),
            "estimated_cost_usd": round(float(totals[2]), 6) if totals[2] is not None else None,
            "avg_latency_ms": round(float(totals[3]), 2),
            "avg_time_to_first_token_ms": round(float(totals[4]), 2),
            "errors": int(totals[5] or 0),
        },
        "by_prompt": [
            {
                "prompt_name": row[0],
                "prompt_version": row[1],
                "events": int(row[2]),
                "avg_latency_ms": round(float(row[3]), 2),
                "errors": int(row[4] or 0),
            }
            for row in by_prompt
        ],
    }


def upsert_prompt_version(
    connection: sqlite3.Connection,
    *,
    name: str,
    version: str,
    description: str | None = None,
    active: bool = True,
    metadata: dict[str, Any] | None = None,
) -> int:
    ensure_llm_observability_tables(connection)
    metadata_json = json.dumps(
        redact_observability_payload(metadata or {}),
        ensure_ascii=False,
        sort_keys=True,
    )
    now = _utc_now()
    connection.execute(
        """
        INSERT INTO prompt_versions (
            name, version, description, active, metadata_json, created_at, updated_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(name, version) DO UPDATE SET
            description = excluded.description,
            active = excluded.active,
            metadata_json = excluded.metadata_json,
            updated_at = excluded.updated_at;
        """,
        (name, version, description, 1 if active else 0, metadata_json, now, now),
    )
    connection.commit()
    return int(
        connection.execute(
            "SELECT id FROM prompt_versions WHERE name = ? AND version = ?;",
            (name, version),
        ).fetchone()[0]
    )


def list_prompt_versions(connection: sqlite3.Connection) -> list[dict[str, Any]]:
    ensure_llm_observability_tables(connection)
    rows = connection.execute(
        """
        SELECT id, name, version, description, active, metadata_json,
               created_at, updated_at
        FROM prompt_versions
        ORDER BY name ASC, version DESC;
        """
    ).fetchall()
    result = []
    for row in rows:
        metadata: dict[str, Any] = {}
        if row[5]:
            try:
                metadata = json.loads(row[5])
            except json.JSONDecodeError:
                metadata = {}
        result.append(
            {
                "id": row[0],
                "name": row[1],
                "version": row[2],
                "description": row[3],
                "active": bool(row[4]),
                "metadata": metadata,
                "created_at": row[6],
                "updated_at": row[7],
            }
        )
    return result


def record_prompt_evaluation(
    connection: sqlite3.Connection,
    *,
    prompt_name: str,
    prompt_version: str | None,
    evaluator: str,
    score: float,
    label: str,
    notes: str | None = None,
    metadata: dict[str, Any] | None = None,
) -> int:
    ensure_llm_observability_tables(connection)
    metadata_json = json.dumps(
        redact_observability_payload(metadata or {}),
        ensure_ascii=False,
        sort_keys=True,
    )
    cursor = connection.execute(
        """
        INSERT INTO prompt_evaluations (
            prompt_name, prompt_version, evaluator, score, label, notes, metadata_json
        ) VALUES (?, ?, ?, ?, ?, ?, ?);
        """,
        (
            prompt_name,
            prompt_version,
            evaluator,
            float(score),
            label,
            notes,
            metadata_json,
        ),
    )
    connection.commit()
    return int(cursor.lastrowid)


def list_prompt_evaluations(
    connection: sqlite3.Connection,
    *,
    limit: int = 100,
) -> list[dict[str, Any]]:
    ensure_llm_observability_tables(connection)
    rows = connection.execute(
        """
        SELECT id, prompt_name, prompt_version, evaluator, score, label,
               notes, metadata_json, created_at
        FROM prompt_evaluations
        ORDER BY id DESC
        LIMIT ?;
        """,
        (min(max(limit, 1), 500),),
    ).fetchall()
    result = []
    for row in rows:
        metadata: dict[str, Any] = {}
        if row[7]:
            try:
                metadata = json.loads(row[7])
            except json.JSONDecodeError:
                metadata = {}
        result.append(
            {
                "id": row[0],
                "prompt_name": row[1],
                "prompt_version": row[2],
                "evaluator": row[3],
                "score": float(row[4]),
                "label": row[5],
                "notes": row[6],
                "metadata": metadata,
                "created_at": row[8],
            }
        )
    return result
