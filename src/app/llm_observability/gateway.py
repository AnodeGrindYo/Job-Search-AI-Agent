"""Central LLM gateway wrapper with local observability."""

from __future__ import annotations

import sqlite3
from pathlib import Path

from app.llm_observability.cost_estimator import estimate_llm_cost_usd
from app.llm_observability.latency_metrics import LatencyTimer
from app.llm_observability.litellm_client import (
    chat_completion,
    completion_text,
    get_litellm_status,
    usage_counts,
)
from app.llm_observability.persistence import record_llm_observability_event
from app.llm_observability.privacy import summarize_text
from app.llm_observability.schemas import LLMCallRecord


def _correlation_id() -> str | None:
    try:
        from app.observability.correlation import get_correlation_id

        return get_correlation_id()
    except Exception:
        return None


class LLMObservabilityGateway:
    """Gateway that routes LLM calls and records local observability metrics."""

    def __init__(
        self,
        *,
        sqlite_path: Path | None = None,
        connection: sqlite3.Connection | None = None,
    ) -> None:
        self.sqlite_path = sqlite_path
        self.connection = connection

    def _connect(self) -> sqlite3.Connection | None:
        if self.connection is not None:
            return self.connection
        if self.sqlite_path is None:
            return None
        return sqlite3.connect(Path(self.sqlite_path).resolve(), check_same_thread=False)

    def record_call(self, record: LLMCallRecord) -> int | None:
        """Persist an already observed call; swallow persistence failures."""
        connection = self._connect()
        if connection is None:
            return None
        close = connection is not self.connection
        try:
            return record_llm_observability_event(connection, record)
        except Exception:
            return None
        finally:
            if close:
                connection.close()

    def generate(
        self,
        prompt: str,
        *,
        model: str = "qwen3:8b",
        system: str | None = None,
        base_url: str = "http://localhost:11434",
        timeout: int = 300,
        temperature: float = 0.1,
        user_id: int | None = None,
        operation: str | None = None,
        prompt_name: str | None = None,
        prompt_version: str | None = None,
        is_synthetic: bool = False,
    ) -> str:
        """Generate text through LiteLLM when configured, otherwise Ollama."""
        timer = LatencyTimer.start()
        provider = "ollama"
        prompt_tokens = 0
        completion_tokens = 0
        try:
            if get_litellm_status().status == "configured":
                provider = "litellm"
                response = chat_completion(
                    model=model,
                    prompt=prompt,
                    system=system,
                    temperature=temperature,
                    timeout=timeout,
                )
                text = completion_text(response)
                prompt_tokens, completion_tokens = usage_counts(response)
            else:
                from app.llm.ollama_client import generate

                text = generate(
                    prompt,
                    model=model,
                    system=system,
                    base_url=base_url,
                    timeout=timeout,
                    temperature=temperature,
                )
            self._record_completion(
                model=model,
                provider=provider,
                operation=operation,
                user_id=user_id,
                prompt_tokens=prompt_tokens,
                completion_tokens=completion_tokens,
                timer=timer,
                status="ok",
                prompt_name=prompt_name,
                prompt_version=prompt_version,
                is_synthetic=is_synthetic,
            )
            return text
        except Exception as exc:
            self._record_completion(
                model=model,
                provider=provider,
                operation=operation,
                user_id=user_id,
                prompt_tokens=prompt_tokens,
                completion_tokens=completion_tokens,
                timer=timer,
                status="error",
                error_class=exc.__class__.__name__,
                error_summary=summarize_text(str(exc)),
                prompt_name=prompt_name,
                prompt_version=prompt_version,
                is_synthetic=is_synthetic,
            )
            raise

    def _record_completion(
        self,
        *,
        model: str,
        provider: str,
        operation: str | None,
        user_id: int | None,
        prompt_tokens: int,
        completion_tokens: int,
        timer: LatencyTimer,
        status: str,
        prompt_name: str | None,
        prompt_version: str | None,
        is_synthetic: bool,
        error_class: str | None = None,
        error_summary: str | None = None,
    ) -> None:
        total_tokens = int(prompt_tokens) + int(completion_tokens)
        record = LLMCallRecord(
            user_id=user_id,
            model=model,
            provider=provider,
            operation=operation,
            prompt_tokens=int(prompt_tokens),
            completion_tokens=int(completion_tokens),
            total_tokens=total_tokens,
            estimated_cost_usd=estimate_llm_cost_usd(model, int(prompt_tokens), int(completion_tokens)),
            latency_ms=timer.elapsed_ms(),
            time_to_first_token_ms=timer.time_to_first_token_ms(),
            status=status,
            error_class=error_class,
            error_summary=error_summary,
            prompt_name=prompt_name,
            prompt_version=prompt_version,
            correlation_id=_correlation_id(),
            is_synthetic=is_synthetic,
        )
        self.record_call(record)


def record_observed_call(
    connection: sqlite3.Connection,
    *,
    user_id: int | None,
    model: str,
    provider: str,
    prompt_tokens: int,
    completion_tokens: int,
    operation: str | None = None,
    latency_ms: int | None = None,
    time_to_first_token_ms: int | None = None,
    status: str = "ok",
    error_class: str | None = None,
    error_summary: str | None = None,
    prompt_name: str | None = None,
    prompt_version: str | None = None,
    correlation_id: str | None = None,
    is_synthetic: bool = False,
) -> int:
    total_tokens = int(prompt_tokens) + int(completion_tokens)
    return record_llm_observability_event(
        connection,
        LLMCallRecord(
            user_id=user_id,
            model=model,
            provider=provider,
            operation=operation,
            prompt_tokens=int(prompt_tokens),
            completion_tokens=int(completion_tokens),
            total_tokens=total_tokens,
            estimated_cost_usd=estimate_llm_cost_usd(model, int(prompt_tokens), int(completion_tokens)),
            latency_ms=latency_ms,
            time_to_first_token_ms=time_to_first_token_ms,
            status=status,
            error_class=error_class,
            error_summary=error_summary,
            prompt_name=prompt_name,
            prompt_version=prompt_version,
            correlation_id=correlation_id,
            is_synthetic=is_synthetic,
        ),
    )
