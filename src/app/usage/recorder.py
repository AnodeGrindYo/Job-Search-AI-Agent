"""Wire the Ollama client's usage hook to the persistent ledger.

Kept separate from ``ollama_client`` so the LLM layer stays free of any
database dependency: the client merely emits token counts to a registered
observer; this module is that observer when the server is running.
"""
from __future__ import annotations

import sqlite3
from pathlib import Path

from app.usage.context import get_current_user_id
from app.usage.ledger import record_llm_usage
from app.llm_observability.gateway import record_observed_call


def _account_kind(connection: sqlite3.Connection, user_id: int | None) -> str:
    if user_id is None:
        return "anonymous"
    try:
        row = connection.execute(
            "SELECT account_kind FROM users WHERE id = ?;", (user_id,)
        ).fetchone()
    except sqlite3.Error:
        return "tester"
    if row is None or row[0] is None:
        return "tester"
    return str(row[0])


def install_db_usage_recorder(sqlite_path: Path) -> None:
    """Register a usage observer that persists every model call to the ledger.

    Failures are swallowed: accounting must never break generation.
    """
    from app.llm import ollama_client

    def observer(
        *,
        model: str,
        prompt_tokens: int,
        completion_tokens: int,
        provider: str = "ollama",
    ) -> None:
        if prompt_tokens <= 0 and completion_tokens <= 0:
            return
        try:
            correlation_id = None
            try:
                from app.observability.correlation import get_correlation_id

                correlation_id = get_correlation_id()
            except Exception:
                pass

            user_id = get_current_user_id()
            connection = sqlite3.connect(Path(sqlite_path).resolve(), check_same_thread=False)
            try:
                kind = _account_kind(connection, user_id)
                record_llm_usage(
                    connection,
                    user_id=user_id,
                    model=model,
                    prompt_tokens=prompt_tokens,
                    completion_tokens=completion_tokens,
                    is_synthetic=(kind == "synthetic"),
                    correlation_id=correlation_id,
                )
                record_observed_call(
                    connection,
                    user_id=user_id,
                    model=model,
                    provider=provider,
                    prompt_tokens=prompt_tokens,
                    completion_tokens=completion_tokens,
                    operation=None,
                    correlation_id=correlation_id,
                    is_synthetic=(kind == "synthetic"),
                )
            finally:
                connection.close()
        except Exception:
            # Best-effort: never propagate accounting errors into generation.
            pass

    ollama_client.set_usage_observer(observer)
