from __future__ import annotations

import json
import os
import time
import uuid
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable

from app.usage.pricing import estimate_cost


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


def fake_token_count(text: str) -> int:
    """Deterministic CI-safe token estimate without model/network calls."""
    if not text:
        return 0
    words = text.split()
    return max(1, round(len(words) * 1.35) + max(0, len(text) // 420))


@dataclass(frozen=True)
class CostAuditCall:
    timestamp: str
    run_id: str
    scenario_id: str
    persona_id: str
    phase: str
    endpoint_or_tool: str
    prompt_name: str
    model: str
    input_tokens: int
    output_tokens: int
    total_tokens: int
    cached_input_tokens: int | None
    reasoning_tokens: int | None
    latency_ms: int
    retry_count: int
    success: bool
    error_type: str | None
    entity_type: str
    entity_id: str
    batch_size: int
    dry_run: bool
    skip_llm: bool
    confirm: bool
    confirm_llm_usage: bool
    estimated_cost_eur: float | None
    cost: dict
    notes: str


class CostAuditJSONLLogger:
    def __init__(self, path: Path) -> None:
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._handle = path.open("w", encoding="utf-8", newline="\n")

    def write(self, call: CostAuditCall) -> None:
        self._handle.write(json.dumps(asdict(call), ensure_ascii=False, sort_keys=True) + "\n")
        self._handle.flush()

    def close(self) -> None:
        self._handle.close()


class CostAuditLLMWrapper:
    """Single audit wrapper for real and fake-tokenizer LLM accounting."""

    def __init__(
        self,
        *,
        logger: CostAuditJSONLLogger,
        run_id: str | None = None,
        model: str = "qwen3:8b",
        mode: str = "fake",
        generate_fn: Callable[..., str] | None = None,
        cost_profile_id: str | None = None,
    ) -> None:
        if mode not in {"fake", "real"}:
            raise ValueError("mode must be 'fake' or 'real'")
        if mode == "real" and os.environ.get("FASTJOB_COST_AUDIT_ALLOW_EXTERNAL") != "1":
            raise PermissionError(
                "real cost audit LLM calls require FASTJOB_COST_AUDIT_ALLOW_EXTERNAL=1"
            )
        self.logger = logger
        self.run_id = run_id or str(uuid.uuid4())
        self.model = model
        self.mode = mode
        self.generate_fn = generate_fn
        self.cost_profile_id = cost_profile_id

    def call(
        self,
        prompt: str,
        *,
        scenario_id: str,
        persona_id: str,
        phase: str,
        endpoint_or_tool: str,
        prompt_name: str,
        entity_type: str,
        entity_id: str,
        batch_size: int,
        dry_run: bool,
        skip_llm: bool,
        confirm: bool,
        confirm_llm_usage: bool,
        retry_count: int = 0,
        notes: str = "",
        output_hint: str = "",
    ) -> CostAuditCall:
        started = time.perf_counter()
        success = True
        error_type: str | None = None
        output_tokens = 0
        if skip_llm:
            input_tokens = 0
        else:
            input_tokens = fake_token_count(prompt)
            try:
                if self.mode == "real":
                    generate = self.generate_fn
                    if generate is None:
                        from app.llm.ollama_client import generate as real_generate

                        generate = real_generate
                    response = generate(prompt, model=self.model)
                    output_tokens = fake_token_count(str(response))
                else:
                    output_tokens = fake_token_count(output_hint or _fake_response(prompt_name))
            except Exception as exc:
                success = False
                error_type = exc.__class__.__name__
                output_tokens = 0
        latency_ms = max(0, round((time.perf_counter() - started) * 1000))
        cost = estimate_cost(input_tokens, output_tokens, profile_id=self.cost_profile_id)
        estimated_cost_eur = (
            cost["cost"]
            if cost.get("status") == "calculated" and cost.get("currency") == "EUR"
            else None
        )
        record = CostAuditCall(
            timestamp=utc_now_iso(),
            run_id=self.run_id,
            scenario_id=scenario_id,
            persona_id=persona_id,
            phase=phase,
            endpoint_or_tool=endpoint_or_tool,
            prompt_name=prompt_name,
            model=self.model,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            total_tokens=input_tokens + output_tokens,
            cached_input_tokens=None,
            reasoning_tokens=None,
            latency_ms=latency_ms,
            retry_count=retry_count,
            success=success,
            error_type=error_type,
            entity_type=entity_type,
            entity_id=entity_id,
            batch_size=int(batch_size),
            dry_run=bool(dry_run),
            skip_llm=bool(skip_llm),
            confirm=bool(confirm),
            confirm_llm_usage=bool(confirm_llm_usage),
            estimated_cost_eur=estimated_cost_eur,
            cost=cost,
            notes=notes,
        )
        self.logger.write(record)
        return record


def _fake_response(prompt_name: str) -> str:
    return (
        f"Structured synthetic response for {prompt_name}. "
        "Includes ranked opportunities, evidence, risks, and next actions."
    )
