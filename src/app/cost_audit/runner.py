from __future__ import annotations

import json
import uuid
from pathlib import Path
from typing import Any

from app.cost_audit.instrumentation import CostAuditJSONLLogger, CostAuditLLMWrapper
from app.cost_audit.reporting import (
    build_report,
    export_calls_csv,
    write_report_json,
    write_report_markdown,
)


DEFAULT_SCENARIO_PATH = Path("docs/audit_scenario/fastjob_llm_cost_audit_scenarios.json")
GAP_PATH_MARKERS = {
    "browser_agent_gap": "visible browser-agent execution is not covered by current safe audit harness",
    "pure_company_discovery_gap": "pure spontaneous company discovery has no dedicated route in the current contract",
    "france_travail_gap": "France Travail proof export is tracked as a product gap in this scenario",
}

PATH_TO_CALLS: dict[str, tuple[str, str, str]] = {
    "onboarding": ("onboarding", "POST /api/v1/onboarding/step/{step}", "onboarding_reformulator"),
    "cv": ("cv_import", "POST /api/v1/profile/import-cv", "cv_importer_text"),
    "github": ("github_analysis", "github-skills extract", "github_skills_extractor"),
    "diploma": ("diploma_research", "POST /api/v1/profile/research-diplomas", "diploma_research_extractor"),
    "source": ("source_discovery", "POST /api/v1/admin/sources/discover-active", "active_source_discovery"),
    "crawl": ("opening_extraction", "POST /api/v1/sources/{source_id}/crawl", "crawl_llm_extraction"),
    "company": ("company_intelligence", "POST /api/v1/companies/batch/build-intelligence", "company_build_intelligence"),
    "qualification": ("qualification", "POST /api/v1/qualification/run", "qualification_reviewer"),
    "letter": ("documents", "POST /api/v1/workflow/artifacts/generate-letters", "application_materials_combined"),
    "document": ("documents", "POST /api/v1/workflow/artifacts/generate-letters", "application_materials_combined"),
    "email": ("email", "POST /api/v1/applications/{application_id}/send", "email_preflight"),
    "send": ("email", "POST /api/v1/applications/{application_id}/send", "email_preflight"),
    "followup": ("followup", "POST /api/v1/applications/{application_id}/followup", "followup_generator_if_enabled"),
    "forms": ("forms", "POST /api/v1/forms/fill-plan", "form_analyze_or_fill_plan_if_llm"),
    "interview": ("interview", "POST /api/v1/interview/{id}/simulate", "interview_prep_simulation"),
    "learning": ("learning", "POST /api/v1/learning/feedback", "feedback_summary"),
    "export": ("reporting", "GET /api/v1/reports/*", "export_reporting"),
    "workflow": ("workflow", "POST /api/v1/workflow/*", "workflow_control"),
}


def load_scenario_file(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def run_cost_audit(
    *,
    scenario_path: Path = DEFAULT_SCENARIO_PATH,
    output_dir: Path = Path(".tmp/cost-audit"),
    mode: str = "fake",
    model: str = "qwen3:8b",
    cost_profile_id: str | None = None,
) -> dict[str, Any]:
    data = load_scenario_file(scenario_path)
    personas = data["personas"]
    scenario_runs = data["scenario_runs"]
    persona_by_id = {persona["persona_id"]: persona for persona in personas}
    run_id = str(uuid.uuid4())
    output_dir.mkdir(parents=True, exist_ok=True)
    jsonl_path = output_dir / "cost_audit_llm_calls.jsonl"
    logger = CostAuditJSONLLogger(jsonl_path)
    wrapper = CostAuditLLMWrapper(
        logger=logger,
        run_id=run_id,
        model=model,
        mode=mode,
        cost_profile_id=cost_profile_id,
    )
    calls = []
    gaps: list[dict[str, Any]] = []
    counters: dict[tuple[str, str], dict[str, int]] = {}
    try:
        for scenario in scenario_runs:
            for persona_id in scenario["persona_ids"]:
                persona = persona_by_id[persona_id]
                key = (scenario["scenario_id"], persona_id)
                counters[key] = _scenario_counters(scenario, persona)
                for call_spec in _expand_calls(scenario, persona):
                    if call_spec["gap_reason"]:
                        gaps.append(
                            {
                                "scenario_id": scenario["scenario_id"],
                                "persona_id": persona_id,
                                "path": call_spec["path"],
                                "reason": call_spec["gap_reason"],
                            }
                        )
                        continue
                    calls.append(
                        wrapper.call(
                            _prompt_for(scenario, persona, call_spec),
                            scenario_id=scenario["scenario_id"],
                            persona_id=persona_id,
                            phase=call_spec["phase"],
                            endpoint_or_tool=call_spec["endpoint_or_tool"],
                            prompt_name=call_spec["prompt_name"],
                            entity_type=call_spec["entity_type"],
                            entity_id=call_spec["entity_id"],
                            batch_size=call_spec["batch_size"],
                            dry_run=call_spec["dry_run"],
                            skip_llm=call_spec["skip_llm"],
                            confirm=call_spec["confirm"],
                            confirm_llm_usage=call_spec["confirm_llm_usage"],
                            retry_count=call_spec["retry_count"],
                            notes=call_spec["path"],
                            output_hint=call_spec["output_hint"],
                        )
                    )
    finally:
        logger.close()

    export_calls_csv(calls, output_dir / "cost_audit_llm_calls.csv")
    report = build_report(
        calls=calls,
        scenario_runs=scenario_runs,
        personas=personas,
        run_id=run_id,
        mode=mode,
        gaps=gaps,
        counters=counters,
    )
    write_report_json(report, output_dir / "cost_audit_report.json")
    write_report_markdown(report, output_dir / "cost_audit_report.md")
    report["artifacts"] = {
        "jsonl": str(jsonl_path),
        "csv": str(output_dir / "cost_audit_llm_calls.csv"),
        "json_report": str(output_dir / "cost_audit_report.json"),
        "markdown_report": str(output_dir / "cost_audit_report.md"),
    }
    write_report_json(report, output_dir / "cost_audit_report.json")
    return report


def _expand_calls(scenario: dict[str, Any], persona: dict[str, Any]) -> list[dict[str, Any]]:
    paths = list(dict.fromkeys([*persona.get("paths_to_cover", []), *scenario.get("must_include", [])]))
    batch_sizes = scenario.get("batch_sizes_to_test") or [persona["profile"].get("expected_batch_size", 1)]
    result: list[dict[str, Any]] = []
    for path in paths:
        gap_reason = _gap_reason(path)
        phases = [_classify_path(path)]
        if "generate_250" in path:
            batch_sizes = [250]
        for phase, endpoint, prompt_name in phases:
            for batch_size in batch_sizes if _is_batch_path(path) else [1]:
                skip_llm = _skip_llm(scenario, persona, path)
                result.append(
                    {
                        "path": path,
                        "gap_reason": gap_reason,
                        "phase": phase,
                        "endpoint_or_tool": endpoint,
                        "prompt_name": prompt_name,
                        "entity_type": _entity_type_for_phase(phase),
                        "entity_id": f"{persona['persona_id']}:{path}:{batch_size}",
                        "batch_size": int(batch_size),
                        "dry_run": _dry_run(scenario, persona, path),
                        "skip_llm": skip_llm,
                        "confirm": not skip_llm,
                        "confirm_llm_usage": not skip_llm,
                        "retry_count": _retry_count(path),
                        "output_hint": _output_hint(path, batch_size),
                    }
                )
    return result


def _classify_path(path: str) -> tuple[str, str, str]:
    lowered = path.lower()
    for marker, spec in PATH_TO_CALLS.items():
        if marker in lowered:
            return spec
    return ("product_gap_or_deterministic", "existing deterministic abstraction", "no_llm_or_gap_check")


def _gap_reason(path: str) -> str | None:
    lowered = path.lower()
    for marker, reason in GAP_PATH_MARKERS.items():
        if marker in lowered:
            return reason
    return None


def _is_batch_path(path: str) -> bool:
    lowered = path.lower()
    return any(marker in lowered for marker in ("batch", "letters", "documents", "applications", "crawl_llm_large"))


def _skip_llm(scenario: dict[str, Any], persona: dict[str, Any], path: str) -> bool:
    lowered = " ".join([scenario.get("mode", ""), path, persona["profile"].get("application_strategy", "")]).lower()
    return "skip_llm" in lowered or "no_llm" in lowered or "manual_only" in lowered


def _dry_run(scenario: dict[str, Any], persona: dict[str, Any], path: str) -> bool:
    lowered = " ".join([scenario.get("mode", ""), path, persona["profile"].get("application_strategy", "")]).lower()
    return "dry_run" in lowered or "demo" in lowered or "send" in lowered or "external" in lowered


def _retry_count(path: str) -> int:
    lowered = path.lower()
    if "retry" in lowered or "errors" in lowered or "bad" in lowered:
        return 2
    if "pathological" in lowered or "correction" in lowered:
        return 1
    return 0


def _output_hint(path: str, batch_size: int) -> str:
    repeated = max(1, min(12, int(batch_size) // 10 or 1))
    return ("Synthetic result for " + path + ". ") * repeated


def _entity_type_for_phase(phase: str) -> str:
    return {
        "documents": "application",
        "email": "application",
        "followup": "application",
        "interview": "interview",
        "company_intelligence": "company",
        "opening_extraction": "opening",
        "source_discovery": "source",
    }.get(phase, "persona")


def _prompt_for(scenario: dict[str, Any], persona: dict[str, Any], call_spec: dict[str, Any]) -> str:
    profile = persona["profile"]
    return json.dumps(
        {
            "audit": "FastJobCrawler LLM cost audit synthetic prompt",
            "scenario_id": scenario["scenario_id"],
            "scenario_title": scenario["title"],
            "persona_id": persona["persona_id"],
            "segment": persona["segment"],
            "target_roles": profile.get("target_roles", []),
            "cv_complexity": profile.get("cv_complexity"),
            "preferences": profile.get("preferences"),
            "path": call_spec["path"],
            "batch_size": call_spec["batch_size"],
            "phase": call_spec["phase"],
        },
        ensure_ascii=False,
        sort_keys=True,
    )


def _scenario_counters(scenario: dict[str, Any], persona: dict[str, Any]) -> dict[str, int]:
    batch = int(persona["profile"].get("expected_batch_size") or 0)
    paths = " ".join([*persona.get("paths_to_cover", []), *scenario.get("must_include", [])]).lower()
    applications_created = batch if any(term in paths for term in ("application", "letters", "documents")) else 0
    applications_sent = max(0, batch // 2) if "send" in paths or "email" in paths else 0
    interviews = 1 if "interview" in paths or "simulate" in paths else 0
    return {
        "applications_created": applications_created,
        "applications_sent": applications_sent,
        "interviews_prepared": interviews,
    }
