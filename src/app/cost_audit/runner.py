from __future__ import annotations

import csv
import json
import shutil
import tempfile
import uuid
from contextlib import contextmanager
from dataclasses import asdict
from pathlib import Path
from typing import Any, Iterator
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.cost_audit.instrumentation import (
    CoverageRow,
    JSONLWriter,
    TokenAuditCall,
    TokenAuditLLMWrapper,
    TokenAuditRun,
    fixture_for_prompt,
    utc_now_iso,
)
from app.cost_audit.reporting import (
    build_token_audit_report,
    write_business_summary,
    write_coverage_csv,
    write_json,
    write_report_markdown,
)
from app.db import connect_database
from app.db.persistence.users import create_session, create_user
from app.llm.onboarding_reformulator import reformulate_step
from app.profile.cv_importer import extract_profile_fields
from app.server.app import create_app


DEFAULT_SCENARIO_PATH = Path("docs/audit_scenario/fastjob_llm_cost_audit_scenarios.json")

PHASE_SPECS = {
    "onboarding": ("fastapi_rest", "POST /api/v1/onboarding/step/{step}", "onboarding_reformulator"),
    "cv_import": ("fastapi_rest", "POST /api/v1/cv/profile", "cv_importer_text"),
    "skill_gaps": ("assistant_stream", "POST /api/v1/assistant/respond-stream", "assistant_streaming_reply"),
    "github_analysis": ("mcp_tool", "POST /api/v1/profile/github/analyze", "github_profile_analysis"),
    "diploma_research": ("mcp_tool", "POST /api/v1/profile/research-diplomas", "diploma_research_extractor"),
    "source_discovery": ("fastapi_rest", "internal source discovery workflow", "active_source_discovery"),
    "source_classification": ("fastapi_rest", "internal source classifier", "source_llm_classifier"),
    "opening_extraction": ("mcp_tool", "GET /api/v1/openings", "crawl_llm_extraction"),
    "company_intelligence": ("fastapi_rest", "internal company intelligence workflow", "company_build_intelligence"),
    "qualification": ("assistant_stream", "POST /api/v1/assistant/respond-stream", "assistant_streaming_reply"),
    "documents": ("mcp_tool", "POST /api/v1/applications", "application_materials_combined"),
    "email": ("mcp_tool", "POST /api/v1/applications/{application_id}/send", "email_preflight"),
    "followup": ("mcp_tool", "POST /api/v1/applications/{application_id}/followup", "followup_generator_if_enabled"),
    "forms": ("mcp_tool", "browser agent preflight", "browser_agent_model_prompt"),
    "interview": ("fastapi_rest", "internal interview coach", "interview_prep_simulation"),
    "learning": ("fastapi_rest", "internal learning feedback", "feedback_summary"),
    "workflow": ("mcp_tool", "POST /api/v1/workflow/start", "assistant_streaming_reply"),
    "reporting": ("fastapi_rest", "GET /api/v1/reports/*", "feedback_summary"),
}

def load_scenario_file(path: Path) -> dict[str, Any]:
    resolved = resolve_scenario_path(path)
    return json.loads(resolved.read_text(encoding="utf-8"))


def resolve_scenario_path(path: Path) -> Path:
    if path.exists():
        return path
    fallback = DEFAULT_SCENARIO_PATH.parent / path.name
    if fallback.exists():
        return fallback
    raise FileNotFoundError(path)


def run_token_audit(
    *,
    scenario_path: Path = DEFAULT_SCENARIO_PATH,
    output_dir: Path = Path("artifacts/token_audit"),
    mode: str = "tokenizer_only",
    model: str = "qwen3:8b",
) -> dict[str, Any]:
    data = load_scenario_file(scenario_path)
    personas = data["personas"]
    scenario_runs = data["scenario_runs"]
    persona_by_id = {persona["persona_id"]: persona for persona in personas}
    run_id = str(uuid.uuid4())
    output_dir.mkdir(parents=True, exist_ok=True)

    call_path = output_dir / "token_audit_llm_calls.jsonl"
    run_path = output_dir / "token_audit_runs.jsonl"
    coverage_path = output_dir / "token_audit_coverage_matrix.csv"
    call_logger = JSONLWriter(call_path)
    run_logger = JSONLWriter(run_path)
    wrapper = TokenAuditLLMWrapper(logger=call_logger, run_id=run_id, mode=mode, model=model)
    calls: list[TokenAuditCall] = []
    runs: list[TokenAuditRun] = []
    coverage: list[CoverageRow] = []
    try:
        with _audit_app() as env:
            for scenario in scenario_runs:
                for persona_id in scenario["persona_ids"]:
                    persona = persona_by_id[persona_id]
                    token, user_id = env.create_persona_user(persona)
                    ctx = _RunContext(
                        run_id=run_id,
                        scenario=scenario,
                        persona=persona,
                        user_id=user_id,
                        auth_headers={"Authorization": f"Bearer {token}"},
                        client=env.client,
                        mcp_operations=env.mcp_operations,
                        operation_by_route=env.operation_by_route,
                        wrapper=wrapper,
                    )
                    before_count = len(calls)
                    rows = _execute_scenario_persona(ctx, calls)
                    coverage.extend(rows)
                    run = _build_run_record(ctx, calls[before_count:], rows)
                    runs.append(run)
                    run_logger.write(run)
    finally:
        call_logger.close()
        run_logger.close()

    write_coverage_csv(coverage_path, coverage)
    _write_calls_csv(output_dir / "token_audit_llm_calls.csv", calls)
    report = build_token_audit_report(
        calls=calls,
        runs=runs,
        coverage=coverage,
        scenario_count=len(scenario_runs),
        persona_count=len(personas),
        mode=mode,
        run_id=run_id,
    )
    write_json(output_dir / "token_audit_report.json", report)
    write_report_markdown(report, output_dir / "token_audit_report.md")
    write_business_summary(report, output_dir / "token_audit_business_plan_summary.md")
    return report


def run_cost_audit(**kwargs: Any) -> dict[str, Any]:
    """Backward-compatible entry point now routed to token audit semantics."""
    if "cost_profile_id" in kwargs:
        kwargs.pop("cost_profile_id")
    if kwargs.get("mode") == "fake":
        kwargs["mode"] = "tokenizer_only"
    if kwargs.get("mode") == "real":
        kwargs["mode"] = "real_llm"
    return run_token_audit(**kwargs)


class _AuditApp:
    def __init__(self, root_dir: Path) -> None:
        self.root_dir = root_dir
        self.app = create_app(root_dir=root_dir)
        self.client = TestClient(self.app, raise_server_exceptions=True)
        self.mcp_operations = set(getattr(self.app.state, "mcp_operation_ids", set()))
        self.operation_by_route = _operation_by_route(self.app)

    def close(self) -> None:
        self.client.close()

    def create_persona_user(self, persona: dict[str, Any]) -> tuple[str, int]:
        connection = connect_database(self.app.state.sqlite_path)
        try:
            email = f"{persona['persona_id'].lower()}-{uuid.uuid4().hex[:8]}@audit.local"
            user = create_user(connection, email=email, display_name=persona["name"])
            token, _session = create_session(connection, user.id, label="token-audit")
            connection.commit()
            return token, user.id
        finally:
            connection.close()


@contextmanager
def _audit_app() -> Iterator[_AuditApp]:
    root = Path(tempfile.mkdtemp(prefix="fastjob-token-audit-"))
    env: _AuditApp | None = None
    try:
        env = _AuditApp(root)
        yield env
    finally:
        if env is not None:
            env.close()
        shutil.rmtree(root, ignore_errors=True)


class _RunContext:
    def __init__(
        self,
        *,
        run_id: str,
        scenario: dict[str, Any],
        persona: dict[str, Any],
        user_id: int,
        auth_headers: dict[str, str],
        client: TestClient,
        mcp_operations: set[str],
        operation_by_route: dict[str, str],
        wrapper: TokenAuditLLMWrapper,
    ) -> None:
        self.run_id = run_id
        self.scenario = scenario
        self.persona = persona
        self.user_id = user_id
        self.auth_headers = auth_headers
        self.client = client
        self.mcp_operations = mcp_operations
        self.operation_by_route = operation_by_route
        self.wrapper = wrapper

    @property
    def scenario_id(self) -> str:
        return str(self.scenario["scenario_id"])

    @property
    def persona_id(self) -> str:
        return str(self.persona["persona_id"])


def _execute_scenario_persona(ctx: _RunContext, calls: list[TokenAuditCall]) -> list[CoverageRow]:
    rows: list[CoverageRow] = []
    phases = _expected_phases(ctx.scenario, ctx.persona)
    for phase in phases:
        batch_sizes = _batch_sizes(ctx.scenario, ctx.persona, phase)
        for batch_size in batch_sizes:
            before = _call_count(ctx.wrapper.run_id, ctx.scenario_id, ctx.persona_id, calls)
            try:
                _execute_phase(ctx, phase, batch_size, calls)
                status = "executed"
                executed = True
            except Exception as exc:
                status = f"error:{exc.__class__.__name__}"
                executed = False
            after = _call_count(ctx.wrapper.run_id, ctx.scenario_id, ctx.persona_id, calls)
            spec = _phase_spec(phase)
            mcp_operation_id = _mcp_operation(spec[1], ctx) if spec[0] == "mcp_tool" else None
            prompt_built = after > before
            rows.append(
                CoverageRow(
                    run_id=ctx.run_id,
                    scenario_id=ctx.scenario_id,
                    persona_id=ctx.persona_id,
                    phase=phase,
                    path=";".join(_paths_for_phase(ctx.scenario, ctx.persona, phase)),
                    surface=spec[0],
                    endpoint_or_tool=spec[1],
                    mcp_operation_id=mcp_operation_id,
                    expected=True,
                    executed=executed,
                    prompt_built=prompt_built,
                    llm_call_count=after - before,
                    batch_size=batch_size,
                    status="llm_expected" if prompt_built else status,
                    evidence="jsonl" if prompt_built else status,
                )
            )
    return rows


def _execute_phase(
    ctx: _RunContext,
    phase: str,
    batch_size: int,
    calls: list[TokenAuditCall],
) -> None:
    spec = _phase_spec(phase)
    surface, endpoint, prompt_name = spec
    mcp_operation_id = _mcp_operation(endpoint, ctx) if surface == "mcp_tool" else None
    common = {
        "scenario_id": ctx.scenario_id,
        "persona_id": ctx.persona_id,
        "phase": phase,
        "surface": surface,
        "endpoint_or_tool": endpoint,
        "prompt_name": prompt_name,
        "entity_type": _entity_type(phase),
        "entity_id": f"{ctx.persona_id}:{phase}:{batch_size}",
        "batch_size": batch_size,
        "dry_run": True,
        "skip_llm": False,
        "confirm": False,
        "confirm_llm_usage": True,
        "mcp_operation_id": mcp_operation_id,
        "notes": "prompt built by FastJob product code or existing prompt builder",
    }

    def audit_generate(prompt: str, **kwargs: Any) -> str:
        response = ctx.wrapper.generate(prompt, **common, **kwargs)
        calls.append(_read_last_call(ctx.wrapper.logger.path))
        return response

    if phase == "onboarding":
        reformulate_step(
            1,
            _persona_answers(ctx.persona),
            language=_language(ctx.persona),
            model=ctx.wrapper.model,
            generate_fn=audit_generate,
        )
    elif phase == "cv_import":
        extract_profile_fields(_cv_text(ctx.persona), llm_fn=lambda prompt: audit_generate(prompt))
    elif phase in {"skill_gaps", "qualification", "workflow"}:
        _assistant_stream_prompt(ctx, calls, common)
    elif phase == "diploma_research":
        from app.profile.diploma_researcher import extract_skills_from_program

        extract_skills_from_program(_diploma_page(ctx.persona), "Master audit", llm_fn=lambda prompt: audit_generate(prompt))
    elif phase == "source_discovery":
        from app.sources.query_generator import RegistryContext, generate_discovery_queries

        generate_discovery_queries(
            RegistryContext(
                known_domains=("linkedin.com", "welcometothejungle.com"),
                source_types={"job_board": 2, "company_careers": 1},
                total_sources=3,
            ),
            model=ctx.wrapper.model,
            generate_fn=audit_generate,
        )
    elif phase == "source_classification":
        from app.sources import llm_classifier

        with patch.object(llm_classifier, "generate", audit_generate):
            llm_classifier.classify_source_with_llm(
                "https://jobs.example.test",
                page_content=_source_page(ctx.persona),
                link_text="Careers",
                model=ctx.wrapper.model,
            )
    elif phase == "opening_extraction":
        from app.parsers.llm_job_extractor import extract_jobs

        extract_jobs(_jobs_html(batch_size), "Audit Jobs", generate_fn=audit_generate, model=ctx.wrapper.model)
    elif phase in {"documents", "email"}:
        _motivation_prompt(ctx, calls, common, email=phase == "email")
    elif phase == "followup":
        from app.followup.generator import generate_followup_message

        generate_followup_message(
            company_name="ExampleTech",
            job_title=", ".join(ctx.persona["profile"].get("target_roles", [])) or "Consultant",
            applied_at="2026-06-20",
            followup_count=0,
            original_message_snippet="Candidature adaptée envoyée en dry-run.",
            model=ctx.wrapper.model,
            generate_fn=audit_generate,
        )
    elif phase == "forms":
        from app.applier.browser_model_agent import build_browser_agent_model_plan

        proof_path = Path(tempfile.mkdtemp(prefix="fastjob-token-audit-browser-")) / "proofs.json"
        proof_path.write_text(json.dumps(_browser_batch(), ensure_ascii=False), encoding="utf-8")
        build_browser_agent_model_plan(
            proof_path,
            installed_models=(ctx.wrapper.model,),
            model=ctx.wrapper.model,
            generate_fn=lambda prompt: audit_generate(prompt),
            prompt_limit=1,
        )
    elif phase == "interview":
        from app.llm import interview_coach

        with patch.object(interview_coach, "_call_llm", lambda prompt, system, **kwargs: audit_generate(prompt, system=system, **kwargs)):
            interview_coach.generate_interview_questions(
                _candidate_context(ctx.persona),
                _company_context(),
                _opening_context(ctx.persona),
                model=ctx.wrapper.model,
            )
    elif phase in {"company_intelligence", "learning", "reporting", "github_analysis"}:
        ctx.wrapper.generate(_generic_prompt(ctx, phase, batch_size), **common)
        calls.append(_read_last_call(ctx.wrapper.logger.path))
    else:
        ctx.wrapper.generate(_generic_prompt(ctx, phase, batch_size), **common)
        calls.append(_read_last_call(ctx.wrapper.logger.path))


def _assistant_stream_prompt(ctx: _RunContext, calls: list[TokenAuditCall], common: dict[str, Any]) -> None:
    from app.assistant.concierge import build_snapshot, build_streaming_prompt, route_user_message
    from app.auth.session import AuthUser

    message = "Lance la mission avec mes critères et prépare les validations."
    connection = connect_database(ctx.client.app.state.sqlite_path)
    try:
        user = AuthUser(
            id=ctx.user_id,
            email=f"{ctx.persona_id.lower()}@audit.local",
            display_name=str(ctx.persona["name"]),
            is_admin=False,
            is_local_dev=False,
        )
        snapshot = build_snapshot(connection, user=user)
        routed_reply = route_user_message(message, snapshot)
        prompt = build_streaming_prompt(
            message=message,
            snapshot=snapshot,
            routed_reply=routed_reply,
        )
    finally:
        connection.close()
    ctx.wrapper.generate(prompt, **common)
    calls.append(_read_last_call(ctx.wrapper.logger.path))


def _motivation_prompt(ctx: _RunContext, calls: list[TokenAuditCall], common: dict[str, Any], *, email: bool) -> None:
    from app.llm import motivation_writer

    generate_name = "generate_application_email" if email else "generate_cover_letter"
    with patch("app.llm.ollama_client.generate", lambda prompt, **kwargs: ctx.wrapper.generate(prompt, **common, **kwargs)):
        if email:
            motivation_writer.generate_application_email(
                _candidate_context(ctx.persona),
                _company_context(),
                _opening_context(ctx.persona),
                model=ctx.wrapper.model,
            )
        else:
            motivation_writer.generate_cover_letter(
                _candidate_context(ctx.persona),
                _company_context(),
                _opening_context(ctx.persona),
                model=ctx.wrapper.model,
            )
    calls.append(_read_last_call(ctx.wrapper.logger.path))
    del generate_name


def _expected_phases(scenario: dict[str, Any], persona: dict[str, Any]) -> list[str]:
    text = " ".join([*persona.get("paths_to_cover", []), *scenario.get("must_include", [])]).lower()
    phases: list[str] = []
    for marker, phase in [
        ("onboarding", "onboarding"),
        ("cv", "cv_import"),
        ("skill_gap", "skill_gaps"),
        ("github", "github_analysis"),
        ("diploma", "diploma_research"),
        ("source", "source_discovery"),
        ("crawl", "opening_extraction"),
        ("company", "company_intelligence"),
        ("qualification", "qualification"),
        ("letter", "documents"),
        ("document", "documents"),
        ("email", "email"),
        ("send", "email"),
        ("followup", "followup"),
        ("form", "forms"),
        ("browser", "forms"),
        ("interview", "interview"),
        ("learning", "learning"),
        ("workflow", "workflow"),
        ("export", "reporting"),
    ]:
        if marker in text and phase not in phases:
            phases.append(phase)
    if "source_discovery" in phases and "source_classification" not in phases:
        phases.append("source_classification")
    if not phases:
        phases.append("assistant")
    return phases


def _phase_spec(phase: str) -> tuple[str, str, str]:
    return PHASE_SPECS.get(phase, ("assistant_stream", "POST /api/v1/assistant/respond-stream", "assistant_streaming_reply"))


def _batch_sizes(scenario: dict[str, Any], persona: dict[str, Any], phase: str) -> list[int]:
    if phase in {"documents", "opening_extraction", "company_intelligence", "email"}:
        return [int(value) for value in scenario.get("batch_sizes_to_test") or [persona["profile"].get("expected_batch_size", 1)]]
    return [1]


def _paths_for_phase(scenario: dict[str, Any], persona: dict[str, Any], phase: str) -> list[str]:
    paths = [*persona.get("paths_to_cover", []), *scenario.get("must_include", [])]
    return [path for path in paths if phase.split("_", 1)[0] in path.lower()] or paths[:1]


def _mcp_operation(endpoint: str, ctx: _RunContext) -> str | None:
    operation = ctx.operation_by_route.get(endpoint)
    if operation and operation in ctx.mcp_operations:
        return operation
    return operation


def _operation_by_route(app: Any) -> dict[str, str]:
    mapping: dict[str, str] = {}
    for path, methods in app.openapi().get("paths", {}).items():
        for method, operation in methods.items():
            operation_id = operation.get("operationId")
            if isinstance(operation_id, str):
                mapping[f"{method.upper()} {path}"] = operation_id
    return mapping


def _build_run_record(ctx: _RunContext, calls: list[TokenAuditCall], rows: list[CoverageRow]) -> TokenAuditRun:
    counters = _scenario_counters(ctx.scenario, ctx.persona)
    return TokenAuditRun(
        timestamp=utc_now_iso(),
        run_id=ctx.run_id,
        scenario_id=ctx.scenario_id,
        persona_id=ctx.persona_id,
        segment=str(ctx.persona.get("segment", "unknown")),
        mode=ctx.wrapper.mode,
        status="ok" if all(row.executed for row in rows) else "partial",
        phases_executed=sorted({row.phase for row in rows if row.executed}),
        surfaces_executed=sorted({row.surface for row in rows if row.executed}),
        llm_call_count=len(calls),
        input_tokens=sum(call.input_tokens for call in calls),
        output_tokens=sum(call.output_tokens for call in calls),
        total_tokens=sum(call.total_tokens for call in calls),
        applications_created=counters["applications_created"],
        applications_sent=counters["applications_sent"],
        interviews_prepared=counters["interviews_prepared"],
        errors=[row.status for row in rows if not row.executed],
    )


def _call_count(run_id: str, scenario_id: str, persona_id: str, calls: list[TokenAuditCall]) -> int:
    return sum(
        1
        for call in calls
        if call.run_id == run_id and call.scenario_id == scenario_id and call.persona_id == persona_id
    )


def _read_last_call(path: Path) -> TokenAuditCall:
    lines = path.read_text(encoding="utf-8").splitlines()
    payload = json.loads(lines[-1])
    return TokenAuditCall(**payload)


def _write_calls_csv(path: Path, calls: list[TokenAuditCall]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = list(asdict(calls[0]).keys()) if calls else list(TokenAuditCall.__dataclass_fields__)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        for call in calls:
            writer.writerow(asdict(call))


def _scenario_counters(scenario: dict[str, Any], persona: dict[str, Any]) -> dict[str, int]:
    paths = " ".join([*persona.get("paths_to_cover", []), *scenario.get("must_include", [])]).lower()
    batch = int(persona["profile"].get("expected_batch_size") or 1)
    return {
        "applications_created": batch if any(term in paths for term in ("application", "letter", "document")) else 0,
        "applications_sent": max(1, batch // 2) if "send" in paths or "email" in paths else 0,
        "interviews_prepared": 1 if "interview" in paths else 0,
    }


def _entity_type(phase: str) -> str:
    return {
        "documents": "application",
        "email": "application",
        "followup": "application",
        "interview": "interview",
        "opening_extraction": "opening",
        "company_intelligence": "company",
    }.get(phase, "persona")


def _language(persona: dict[str, Any]) -> str:
    return "en" if str(persona["profile"].get("language", "")).lower() == "en" else "fr"


def _persona_answers(persona: dict[str, Any]) -> dict[str, str]:
    profile = persona["profile"]
    return {
        "roles": ", ".join(profile.get("target_roles", [])),
        "preferences": str(profile.get("preferences", "")),
        "strategy": str(profile.get("application_strategy", "")),
        "cv": str(profile.get("cv_complexity", "")),
    }


def _cv_text(persona: dict[str, Any]) -> str:
    profile = persona["profile"]
    roles = ", ".join(profile.get("target_roles", []))
    return (
        f"CV audit {persona['name']}\nTitre cible: {roles}\n"
        f"Résumé: {profile.get('cv_complexity')}. Préférences: {profile.get('preferences')}.\n"
        "Expérience: automatisation, relation client, analyse de données, coordination projets.\n"
        "Formation: Master ou diplôme professionnel pertinent selon le profil."
    )


def _diploma_page(persona: dict[str, Any]) -> str:
    return (
        f"Programme de formation pour {persona['name']}: statistiques, gestion de projet, "
        "communication professionnelle, Python, bases de données, analyse métier."
    )


def _source_page(persona: dict[str, Any]) -> str:
    return f"<html><body><h1>Careers</h1><p>Hiring {', '.join(persona['profile'].get('target_roles', []))}</p></body></html>"


def _jobs_html(batch_size: int) -> str:
    cards = "\n".join(
        f"<article><h2>AI Engineer {index}</h2><p>Remote France, Python, LLM platform.</p></article>"
        for index in range(1, min(batch_size, 25) + 1)
    )
    return f"<html><body><h1>Jobs</h1>{cards}</body></html>"


def _candidate_context(persona: dict[str, Any]) -> str:
    return _cv_text(persona)


def _company_context() -> str:
    return "ExampleTech construit des produits SaaS B2B avec des workflows IA et une équipe produit distribuée."


def _opening_context(persona: dict[str, Any]) -> str:
    roles = ", ".join(persona["profile"].get("target_roles", []))
    return f"Poste cible: {roles}. Mission: automatiser des processus métier et livrer rapidement de la valeur."


def _application_context(persona: dict[str, Any]) -> dict[str, Any]:
    return {
        "company_name": "ExampleTech",
        "opening_title": ", ".join(persona["profile"].get("target_roles", [])) or "Consultant",
        "status": "sent",
        "sent_at": "2026-06-20",
        "message": "Candidature adaptée envoyée en dry-run.",
    }


def _browser_batch() -> dict[str, object]:
    return {
        "results": [
            {
                "application_id": 1,
                "status": "blocked",
                "url": "https://ats.example.test/apply",
                "visible_text": "Formulaire candidature avec consentement obligatoire",
                "action_candidates": [{"selector": "#submit", "text": "Submit"}],
                "browser_events": [{"type": "input", "label": "email"}],
            }
        ]
    }


def _generic_prompt(ctx: _RunContext, phase: str, batch_size: int) -> str:
    return json.dumps(
        {
            "phase": phase,
            "persona": ctx.persona["name"],
            "scenario": ctx.scenario["title"],
            "profile": ctx.persona["profile"],
            "batch_size": batch_size,
            "fixture_response_contract": fixture_for_prompt(_phase_spec(phase)[2]),
        },
        ensure_ascii=False,
        sort_keys=True,
    )
