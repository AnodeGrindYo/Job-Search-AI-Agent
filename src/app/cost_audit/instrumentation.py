from __future__ import annotations

import hashlib
import json
import os
import re
import time
import uuid
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable


TOKENIZER_NAME = "fastjob_audit_regex_v1"
TOKENIZER_DESCRIPTION = (
    "Deterministic repository tokenizer used for tokenizer_only audit runs. "
    "It is applied to final prompts built by the product code; it is not a "
    "model pricing tokenizer."
)


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds")


def audit_tokenize(text: str) -> list[str]:
    """Tokenize audit text deterministically without network/model calls."""
    if not text:
        return []
    return re.findall(r"\w+|[^\w\s]", text, flags=re.UNICODE)


def audit_token_count(text: str) -> int:
    return len(audit_tokenize(text))


def prompt_hash(prompt: str, system: str | None = None) -> str:
    digest = hashlib.sha256()
    digest.update((system or "").encode("utf-8"))
    digest.update(b"\0")
    digest.update(prompt.encode("utf-8"))
    return digest.hexdigest()


@dataclass(frozen=True)
class TokenAuditCall:
    timestamp: str
    run_id: str
    scenario_id: str
    persona_id: str
    phase: str
    surface: str
    endpoint_or_tool: str
    mcp_operation_id: str | None
    prompt_name: str
    model: str
    input_tokens: int
    output_tokens: int
    total_tokens: int
    cached_input_tokens: int | None
    reasoning_tokens: int | None
    tokenizer: str
    token_count_source: str
    output_token_source: str
    prompt_hash: str
    prompt_chars: int
    response_chars: int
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
    mode: str
    notes: str


@dataclass(frozen=True)
class TokenAuditRun:
    timestamp: str
    run_id: str
    scenario_id: str
    persona_id: str
    segment: str
    mode: str
    status: str
    phases_executed: list[str]
    surfaces_executed: list[str]
    llm_call_count: int
    input_tokens: int
    output_tokens: int
    total_tokens: int
    applications_created: int
    applications_sent: int
    interviews_prepared: int
    errors: list[str]


@dataclass(frozen=True)
class CoverageRow:
    run_id: str
    scenario_id: str
    persona_id: str
    phase: str
    path: str
    surface: str
    endpoint_or_tool: str
    mcp_operation_id: str | None
    expected: bool
    executed: bool
    prompt_built: bool
    llm_call_count: int
    batch_size: int
    status: str
    evidence: str


class JSONLWriter:
    def __init__(self, path: Path) -> None:
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._handle = path.open("w", encoding="utf-8", newline="\n")

    def write(self, row: Any) -> None:
        payload = asdict(row) if hasattr(row, "__dataclass_fields__") else dict(row)
        self._handle.write(json.dumps(payload, ensure_ascii=False, sort_keys=True) + "\n")
        self._handle.flush()

    def close(self) -> None:
        self._handle.close()


class TokenAuditLLMWrapper:
    """Single instrumentation point for token-audit LLM calls."""

    def __init__(
        self,
        *,
        logger: JSONLWriter,
        run_id: str | None = None,
        mode: str = "tokenizer_only",
        model: str = "qwen3:8b",
        generate_fn: Callable[..., str] | None = None,
    ) -> None:
        if mode not in {"tokenizer_only", "real_llm"}:
            raise ValueError("mode must be 'tokenizer_only' or 'real_llm'")
        if mode == "real_llm" and os.environ.get("FASTJOB_COST_AUDIT_ALLOW_EXTERNAL") != "1":
            raise PermissionError(
                "real_llm token audit requires FASTJOB_COST_AUDIT_ALLOW_EXTERNAL=1"
            )
        self.logger = logger
        self.run_id = run_id or str(uuid.uuid4())
        self.mode = mode
        self.model = model
        self.generate_fn = generate_fn

    def generate(
        self,
        prompt: str,
        *,
        scenario_id: str,
        persona_id: str,
        phase: str,
        surface: str,
        endpoint_or_tool: str,
        prompt_name: str,
        entity_type: str,
        entity_id: str,
        batch_size: int = 1,
        dry_run: bool = True,
        skip_llm: bool = False,
        confirm: bool = False,
        confirm_llm_usage: bool = True,
        retry_count: int = 0,
        system: str | None = None,
        mcp_operation_id: str | None = None,
        notes: str = "",
        fixture_response: str = "",
        **kwargs: Any,
    ) -> str:
        started = time.perf_counter()
        success = True
        error_type: str | None = None
        response = ""
        model = str(kwargs.get("model") or self.model)
        input_tokens = 0 if skip_llm else audit_token_count(_combined_prompt(system, prompt))
        output_source = "skipped"
        try:
            if not skip_llm:
                if self.mode == "real_llm":
                    generate = self.generate_fn
                    if generate is None:
                        from app.llm.ollama_client import generate as generate
                    response = str(generate(prompt, model=model, system=system, **_forwardable(kwargs)))
                    output_source = "real_llm_response"
                else:
                    response = fixture_response or fixture_for_prompt(prompt_name)
                    output_source = "fixture:token_audit_llm_outputs_v1"
        except Exception as exc:
            success = False
            error_type = exc.__class__.__name__
            response = ""
            output_source = "error"
        latency_ms = max(0, round((time.perf_counter() - started) * 1000))
        output_tokens = 0 if skip_llm else audit_token_count(response)
        call = TokenAuditCall(
            timestamp=utc_now_iso(),
            run_id=self.run_id,
            scenario_id=scenario_id,
            persona_id=persona_id,
            phase=phase,
            surface=surface,
            endpoint_or_tool=endpoint_or_tool,
            mcp_operation_id=mcp_operation_id,
            prompt_name=prompt_name,
            model=model,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            total_tokens=input_tokens + output_tokens,
            cached_input_tokens=None,
            reasoning_tokens=None,
            tokenizer=TOKENIZER_NAME,
            token_count_source="final_product_prompt",
            output_token_source=output_source,
            prompt_hash=prompt_hash(prompt, system),
            prompt_chars=len(prompt) + len(system or ""),
            response_chars=len(response),
            latency_ms=latency_ms,
            retry_count=int(retry_count),
            success=success,
            error_type=error_type,
            entity_type=entity_type,
            entity_id=entity_id,
            batch_size=int(batch_size),
            dry_run=bool(dry_run),
            skip_llm=bool(skip_llm),
            confirm=bool(confirm),
            confirm_llm_usage=bool(confirm_llm_usage),
            mode=self.mode,
            notes=notes,
        )
        self.logger.write(call)
        return response


def fixture_for_prompt(prompt_name: str) -> str:
    fixtures = {
        "onboarding_reformulator": json.dumps(
            {
                "headline": "Profil synthétique audit",
                "summary": "Candidat créé pour mesurer les prompts réels.",
                "target_roles": ["AI Engineer"],
                "core_skills": ["Python", "LLM", "Automatisation"],
                "remote_level": "hybrid",
                "onsite_zones": ["France"],
            },
            ensure_ascii=False,
        ),
        "cv_importer_text": json.dumps(
            {
                "headline": "Ingénieur IA senior",
                "summary": "Profil expérimenté en automatisation et LLM.",
                "target_roles": ["AI Engineer", "LLM Engineer"],
                "core_skills": ["Python", "FastAPI", "LLM"],
                "experiences": [{"title": "Lead AI Engineer", "company": "Example"}],
                "education_entries": [{"degree": "Master Informatique", "school": "Université"}],
                "languages": [{"language": "français", "level": "natif"}],
            },
            ensure_ascii=False,
        ),
        "diploma_research_extractor": json.dumps(
            {
                "skills": ["statistiques", "Python", "gestion de projet"],
                "confidence": "medium",
                "evidence": ["Programme RNCP", "référentiel école"],
            },
            ensure_ascii=False,
        ),
        "active_source_discovery": json.dumps(
            {
                "queries": [
                    "site:jobs.example.com AI Engineer remote France",
                    "recrutement data analyst Toulouse CDI",
                ]
            },
            ensure_ascii=False,
        ),
        "source_llm_classifier": json.dumps(
            {
                "site_type": "job_board",
                "relevance_score": 0.86,
                "geographic_scope": "country",
                "geographic_focus": "France",
                "resource_focus": "general_job_board",
                "estimated_volume": "medium",
                "has_relevant_job_listings": True,
                "reasoning": "Page careers active with visible openings.",
            },
            ensure_ascii=False,
        ),
        "crawl_llm_extraction": json.dumps(
            [
                {
                    "title": "AI Engineer",
                    "company": "ExampleTech",
                    "location": "Paris",
                    "remote": "hybrid",
                    "description": "Build LLM-powered workflow automation.",
                }
            ],
            ensure_ascii=False,
        ),
        "application_materials_combined": (
            "Madame, Monsieur,\nJe vous propose ma candidature ciblée pour ce poste. "
            "Mon expérience en automatisation et systèmes LLM correspond aux enjeux décrits."
        ),
        "email_preflight": "Objet : Candidature ciblée\nBonjour, veuillez trouver ma candidature adaptée.",
        "followup_generator_if_enabled": json.dumps(
            {
                "subject": "Relance candidature",
                "body": "Bonjour, je me permets de relancer ma candidature avec intérêt.",
            },
            ensure_ascii=False,
        ),
        "interview_prep_simulation": json.dumps(
            [
                {
                    "question_text": "Décrivez une automatisation LLM livrée en production.",
                    "question_type": "technical",
                    "hint": "Utiliser une structure contexte, action, résultat.",
                }
            ],
            ensure_ascii=False,
        ),
        "assistant_streaming_reply": "Je vais piloter la mission avec vos critères et préparer les validations utiles.",
        "browser_agent_model_prompt": json.dumps(
            {"action": "ask_user", "reason": "Le formulaire demande un consentement explicite."},
            ensure_ascii=False,
        ),
        "feedback_summary": json.dumps(
            {"lessons": ["Privilégier les offres hybrides"], "next_actions": ["Relancer jeudi"]},
            ensure_ascii=False,
        ),
    }
    return fixtures.get(prompt_name, json.dumps({"status": "ok", "prompt_name": prompt_name}))


def _combined_prompt(system: str | None, prompt: str) -> str:
    return f"{system}\n\n{prompt}" if system else prompt


def _forwardable(kwargs: dict[str, Any]) -> dict[str, Any]:
    return {
        key: value
        for key, value in kwargs.items()
        if key in {"base_url", "temperature", "timeout"}
    }
