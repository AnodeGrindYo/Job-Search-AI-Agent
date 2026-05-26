"""Model planning helpers for the browser application agent.

The browser agent remains deterministic by default. This module prepares the
model-assisted layer: hardware-aware model selection, reusable user
clarification questions, and opt-in model prompts for blocked proof rows.
"""

from __future__ import annotations

import json
import subprocess
from collections import Counter, defaultdict
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Callable


GenerateFn = Callable[[str], str]
MAX_MODEL_ACTION_CANDIDATES = 12
MAX_MODEL_RECENT_EVENTS = 8


@dataclass(frozen=True, slots=True)
class MachineProfile:
    cpu_name: str | None = None
    system_ram_gb: float | None = None
    gpu_name: str | None = None
    gpu_vram_gb: float | None = None

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


@dataclass(frozen=True, slots=True)
class ModelRecommendation:
    role: str
    model: str
    reason: str
    expected_tradeoff: str

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


@dataclass(frozen=True, slots=True)
class ClarificationQuestion:
    key: str
    question: str
    target_field: str
    reason: str
    application_ids: tuple[int, ...]
    blocker_count: int
    reusable: bool = True
    sensitive: bool = False

    def to_dict(self) -> dict[str, object]:
        payload = asdict(self)
        payload["application_ids"] = list(self.application_ids)
        return payload


@dataclass(frozen=True, slots=True)
class ModelEvaluationPrompt:
    application_id: int
    model: str
    prompt: str

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


@dataclass(frozen=True, slots=True)
class ModelActionDecision:
    accepted: bool
    reason: str
    action_type: str | None = None
    selector: str | None = None
    value: str | None = None
    user_question: str | None = None
    blocked_reason: str | None = None

    def to_dict(self) -> dict[str, object]:
        return asdict(self)


@dataclass(frozen=True, slots=True)
class BrowserAgentModelPlan:
    machine: MachineProfile
    installed_models: tuple[str, ...]
    recommendations: tuple[ModelRecommendation, ...]
    clarification_questions: tuple[ClarificationQuestion, ...]
    prompts: tuple[ModelEvaluationPrompt, ...]
    model_outputs: tuple[dict[str, object], ...] = ()

    def to_dict(self) -> dict[str, object]:
        return {
            "machine": self.machine.to_dict(),
            "installed_models": list(self.installed_models),
            "recommendations": [item.to_dict() for item in self.recommendations],
            "clarification_questions": [item.to_dict() for item in self.clarification_questions],
            "prompts": [item.to_dict() for item in self.prompts],
            "model_outputs": list(self.model_outputs),
        }


def detect_machine_profile() -> MachineProfile:
    """Best-effort Windows hardware detection with quiet fallbacks."""

    cpu_name = _run_powershell_value(
        "(Get-CimInstance Win32_Processor | Select-Object -First 1).Name"
    )
    ram_bytes = _run_powershell_value(
        "(Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory"
    )
    system_ram_gb = None
    if ram_bytes and ram_bytes.isdigit():
        system_ram_gb = round(int(ram_bytes) / (1024**3), 1)

    gpu_name = None
    gpu_vram_gb = None
    nvidia = _run_command(
        [
            "nvidia-smi",
            "--query-gpu=name,memory.total",
            "--format=csv,noheader,nounits",
        ]
    )
    if nvidia:
        first = nvidia.splitlines()[0]
        parts = [part.strip() for part in first.split(",")]
        if parts:
            gpu_name = parts[0]
        if len(parts) > 1 and parts[1].isdigit():
            gpu_vram_gb = round(int(parts[1]) / 1024, 1)
    if gpu_name is None:
        gpu_name = _run_powershell_value(
            "(Get-CimInstance Win32_VideoController | Select-Object -First 1).Name"
        )

    return MachineProfile(
        cpu_name=cpu_name,
        system_ram_gb=system_ram_gb,
        gpu_name=gpu_name,
        gpu_vram_gb=gpu_vram_gb,
    )


def list_ollama_models() -> tuple[str, ...]:
    output = _run_command(["ollama", "list"])
    if not output:
        return ()
    names: list[str] = []
    for line in output.splitlines()[1:]:
        parts = line.split()
        if parts:
            names.append(parts[0])
    return tuple(names)


def recommend_browser_agent_models(
    machine: MachineProfile,
    installed_models: tuple[str, ...],
) -> tuple[ModelRecommendation, ...]:
    models = set(installed_models)
    recommendations: list[ModelRecommendation] = []

    recommendations.append(
        ModelRecommendation(
            role="frontier_cloud_candidate",
            model="qwen3.7-max",
            reason=(
                "Current Alibaba/Qwen frontier agent model for long-horizon agentic workflows. "
                "Use when cloud/API execution and personal-data handling are explicitly approved."
            ),
            expected_tradeoff=(
                "Not installed locally and not local-first. Requires provider/API setup, network "
                "access, cost tracking, and explicit consent before sending CV/profile/form data."
            ),
        )
    )

    if "qwen3.6:35b-a3b" in models or "fastjobcrawler-qwen36:latest" in models:
        model = "qwen3.6:35b-a3b" if "qwen3.6:35b-a3b" in models else "fastjobcrawler-qwen36:latest"
        tradeoff = (
            "Quality-first local planner. On 32 GB RAM / 8 GB VRAM it may offload to CPU, "
            "so use it for blocked-flow evaluation and not for every cheap classifier call."
        )
        recommendations.append(
            ModelRecommendation(
                role="primary_local_browser_agent_planner",
                model=model,
                reason=(
                    "Installed, newer than qwen3-coder, MoE-style local model aimed at agentic "
                    "coding/tool workflows; best local fit for browser DOM/action planning on this machine."
                ),
                expected_tradeoff=tradeoff,
            )
        )

    if "qwen3-coder:30b" in models or "qwen3-coder:latest" in models:
        model = "qwen3-coder:30b" if "qwen3-coder:30b" in models else "qwen3-coder:latest"
        recommendations.append(
            ModelRecommendation(
                role="local_coder_comparison_candidate",
                model=model,
                reason=(
                    "Installed and still relevant for coding/tool planning, but older than the "
                    "detected Qwen3.6 local model and no longer the first local choice."
                ),
                expected_tradeoff=(
                    "Useful baseline for side-by-side browser-agent evaluations; do not treat it "
                    "as the ceiling when Qwen3.6 or Qwen3.7 are available."
                ),
            )
        )

    if "nemotron-cascade-2:latest" in models:
        recommendations.append(
            ModelRecommendation(
                role="comparison_reasoning_candidate",
                model="nemotron-cascade-2:latest",
                reason=(
                    "Installed recent 30B-A3B reasoning model. Compare it on the same "
                    "blocked proof rows before promoting it to production defaults."
                ),
                expected_tradeoff=(
                    "Likely heavy on this machine; useful for side-by-side evaluation, "
                    "not as the latency baseline."
                ),
            )
        )

    if "qwen3:8b" in models:
        recommendations.append(
            ModelRecommendation(
                role="fast_fallback",
                model="qwen3:8b",
                reason="Installed small local model suitable for quick drafts and cheap prompt smoke tests.",
                expected_tradeoff="Lower planning quality, but much faster on RTX 3070-class hardware.",
            )
        )

    if not recommendations:
        recommendations.append(
            ModelRecommendation(
                role="missing_local_model",
                model="qwen3-coder:30b",
                reason="No preferred local browser-agent model was detected.",
                expected_tradeoff="Install a model before running model-assisted browser proofs.",
            )
        )

    return tuple(recommendations)


def build_browser_agent_model_plan(
    proof_batch_path: str | Path,
    *,
    machine: MachineProfile | None = None,
    installed_models: tuple[str, ...] | None = None,
    model: str | None = None,
    prompt_limit: int = 10,
    generate_fn: GenerateFn | None = None,
) -> BrowserAgentModelPlan:
    batch = json.loads(Path(proof_batch_path).read_text(encoding="utf-8"))
    resolved_machine = machine or detect_machine_profile()
    resolved_models = installed_models if installed_models is not None else list_ollama_models()
    recommendations = recommend_browser_agent_models(resolved_machine, resolved_models)
    selected_model = model or _first_planner_model(recommendations)
    questions = extract_clarification_questions(batch)
    prompts = tuple(
        ModelEvaluationPrompt(
            application_id=int(result.get("application_id") or 0),
            model=selected_model,
            prompt=build_model_prompt_for_result(result),
        )
        for result in _blocked_public_results(batch)[:prompt_limit]
    )
    outputs: list[dict[str, object]] = []
    if generate_fn is not None:
        results_by_id = {
            int(result.get("application_id") or 0): result
            for result in _blocked_public_results(batch)
        }
        for prompt in prompts:
            source_result = results_by_id.get(prompt.application_id, {})
            try:
                response = generate_fn(prompt.prompt)
                policy_decision = validate_model_action_response(
                    source_result,
                    response,
                ).to_dict()
                response_error = None
            except Exception as exc:
                response = ""
                response_error = {
                    "type": exc.__class__.__name__,
                    "message": str(exc),
                }
                policy_decision = ModelActionDecision(
                    False,
                    f"llm_error:{exc.__class__.__name__}",
                ).to_dict()
            outputs.append(
                {
                    "application_id": prompt.application_id,
                    "model": prompt.model,
                    "response": response,
                    "response_error": response_error,
                    "policy_decision": policy_decision,
                }
            )
    return BrowserAgentModelPlan(
        machine=resolved_machine,
        installed_models=tuple(resolved_models),
        recommendations=recommendations,
        clarification_questions=questions,
        prompts=prompts,
        model_outputs=tuple(outputs),
    )


def extract_clarification_questions(batch: dict[str, object]) -> tuple[ClarificationQuestion, ...]:
    grouped: dict[str, set[int]] = defaultdict(set)
    counts: Counter[str] = Counter()
    manual_selectors: dict[str, set[int]] = defaultdict(set)

    for result in _results(batch):
        application_id = int(result.get("application_id") or 0)
        for reason in _result_reasons(result):
            if reason in _QUESTION_SPECS:
                grouped[reason].add(application_id)
                counts[reason] += 1
            elif reason == "manual_required":
                counts[reason] += 1
        for action in result.get("actions", []) or []:
            if not isinstance(action, dict):
                continue
            if action.get("detail") == "manual_required":
                selector = str(action.get("selector") or "unknown_required_field")
                manual_selectors[selector].add(application_id)

    questions: list[ClarificationQuestion] = []
    for reason, application_ids in sorted(grouped.items()):
        spec = _QUESTION_SPECS[reason]
        questions.append(
            ClarificationQuestion(
                key=reason,
                question=spec["question"],
                target_field=spec["target_field"],
                reason=reason,
                application_ids=tuple(sorted(application_ids)),
                blocker_count=len(application_ids),
                reusable=True,
                sensitive=spec.get("sensitive", False),
            )
        )

    for selector, application_ids in sorted(manual_selectors.items()):
        key = f"manual_required:{selector}"
        questions.append(
            ClarificationQuestion(
                key=key,
                question=(
                    "This required application question cannot be answered from the current CV/profile. "
                    f"Please provide a reusable answer or mark it as application-specific: {selector}"
                ),
                target_field="user_supplied_application_answer",
                reason="manual_required",
                application_ids=tuple(sorted(application_ids)),
                blocker_count=len(application_ids),
                reusable=False,
                sensitive=False,
            )
        )

    return tuple(questions)


def build_model_prompt_for_result(result: dict[str, object]) -> str:
    compact = {
        "application_id": result.get("application_id"),
        "apply_url": result.get("apply_url"),
        "final_url": result.get("final_url"),
        "status": result.get("status"),
        "blockers": result.get("blockers", []),
        "visual_browser_context": {
            "artifacts": _artifact_summary(result),
            "visible_action_candidates": _visible_action_candidates(result),
        },
        "recent_browser_events": _recent_browser_events(result),
    }
    return (
        "Return only strict JSON, no prose. Choose exactly one shape:\n"
        '{"next_action":{"type":"click|open|stop","selector":"observed selector","value":""}}\n'
        '{"user_question":"one precise reusable question"}\n'
        '{"blocked_reason":"short reason"}\n'
        "Rules: never submit or send; never invent candidate facts; stop for account, login, "
        "password, captcha, payment, privacy, cookies, or terms; use only an observed selector; "
        "prefer a safe public action a human could perform on the current page.\n"
        f"Proof result:\n{json.dumps(compact, ensure_ascii=False, indent=2)}"
    )


def validate_model_action_response(
    result: dict[str, object],
    response: str,
) -> ModelActionDecision:
    """Parse and policy-check a model-proposed browser action.

    This is intentionally conservative: the model may suggest a next public
    click/open action or a user question, but it cannot submit, create accounts,
    answer unknown form fields, bypass challenges, or target selectors that were
    not observed in the browser proof context.
    """

    payload = _parse_model_json_response(response)
    if payload is None:
        return ModelActionDecision(False, "invalid_json")

    user_question = _clean(payload.get("user_question"))
    if user_question:
        return ModelActionDecision(
            True,
            "user_question",
            user_question=user_question,
        )

    blocked_reason = _clean(payload.get("blocked_reason"))
    if blocked_reason:
        return ModelActionDecision(
            True,
            "blocked_reason",
            blocked_reason=blocked_reason,
        )

    raw_action = payload.get("next_action")
    if not isinstance(raw_action, dict):
        return ModelActionDecision(False, "missing_next_action")

    action_type = _clean(raw_action.get("type"))
    selector = _clean(raw_action.get("selector"))
    value = _clean(raw_action.get("value"))
    if action_type is None:
        return ModelActionDecision(False, "missing_action_type")
    if action_type == "stop":
        return ModelActionDecision(
            True,
            "stop",
            action_type=action_type,
            blocked_reason=value,
        )
    if action_type in {"submit", "send"}:
        return ModelActionDecision(False, "forbidden_submit_action")
    if action_type not in {"click", "open"}:
        return ModelActionDecision(False, "unsupported_action_type", action_type=action_type)
    if not selector:
        return ModelActionDecision(False, "missing_selector", action_type=action_type)

    candidate = _candidate_by_selector(result).get(selector)
    if candidate is None:
        return ModelActionDecision(
            False,
            "selector_not_in_visible_candidates",
            action_type=action_type,
            selector=selector,
        )
    hard_reason = _hard_reject_reason(candidate)
    if hard_reason:
        return ModelActionDecision(
            False,
            hard_reason,
            action_type=action_type,
            selector=selector,
            value=value,
        )
    return ModelActionDecision(
        True,
        "safe_public_action",
        action_type=action_type,
        selector=selector,
        value=value,
    )


def _parse_model_json_response(response: str) -> dict[str, object] | None:
    text = response.strip()
    if text.startswith("```"):
        lines = text.splitlines()
        if lines and lines[0].strip().startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip().startswith("```"):
            lines = lines[:-1]
        text = "\n".join(lines).strip()
    try:
        payload = json.loads(text)
    except json.JSONDecodeError:
        return None
    return payload if isinstance(payload, dict) else None


def _clean(value: object) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def _candidate_by_selector(result: dict[str, object]) -> dict[str, dict[str, object]]:
    return {
        str(candidate["selector"]): candidate
        for candidate in _visible_action_candidates(result)
        if candidate.get("selector")
    }


def _hard_reject_reason(candidate: dict[str, object]) -> str | None:
    text = " ".join(
        str(candidate.get(key) or "")
        for key in ("selector", "detail", "status")
    ).lower()
    hard_tokens = (
        "account",
        "captcha",
        "cookie",
        "login",
        "password",
        "payment",
        "privacy",
        "sign in",
        "signin",
        "signup",
        "terms",
    )
    if any(token in text for token in hard_tokens):
        return "candidate_rejected_account_policy_or_challenge"
    if "navigation_rejected_external_host" in text:
        return "candidate_rejected_external_host"
    return None


def _artifact_summary(result: dict[str, object]) -> dict[str, object]:
    artifacts = result.get("artifacts", {})
    if not isinstance(artifacts, dict):
        return {}
    summary: dict[str, object] = {}
    for key in (
        "screenshot_before",
        "screenshot_after",
        "dom_before",
        "dom_after",
        "action_log",
        "proof_result",
    ):
        value = artifacts.get(key)
        if value:
            path = Path(str(value))
            summary[key] = {
                "path": str(path),
                "exists": path.exists(),
            }
    return summary


def _visible_action_candidates(result: dict[str, object]) -> list[dict[str, object]]:
    candidates: list[dict[str, object]] = []
    seen: set[tuple[str, str, str]] = set()
    for action in result.get("actions", []) or []:
        if not isinstance(action, dict):
            continue
        action_name = str(action.get("action") or "")
        if action_name not in {"navigate", "navigation_reject"}:
            continue
        selector = str(action.get("selector") or "")
        detail = str(action.get("detail") or "")
        status = str(action.get("status") or "")
        key = (action_name, selector, detail)
        if key in seen:
            continue
        seen.add(key)
        candidates.append(
            {
                "action": action_name,
                "selector": selector,
                "status": status,
                "detail": detail,
            }
        )
        if len(candidates) >= MAX_MODEL_ACTION_CANDIDATES:
            break
    return candidates


def _recent_browser_events(result: dict[str, object]) -> list[dict[str, object]]:
    events: list[dict[str, object]] = []
    for action in reversed(result.get("actions", []) or []):
        if not isinstance(action, dict):
            continue
        action_name = str(action.get("action") or "")
        if action_name not in {"open", "navigate", "navigation_reject", "fill", "attach_file"}:
            continue
        events.append(
            {
                "action": action_name,
                "selector": action.get("selector"),
                "status": action.get("status"),
                "detail": action.get("detail"),
            }
        )
        if len(events) >= MAX_MODEL_RECENT_EVENTS:
            break
    return list(reversed(events))


def _first_planner_model(recommendations: tuple[ModelRecommendation, ...]) -> str:
    for item in recommendations:
        if item.role == "primary_local_browser_agent_planner":
            return item.model
    for item in recommendations:
        if item.role == "local_coder_comparison_candidate":
            return item.model
    return recommendations[0].model


def _blocked_public_results(batch: dict[str, object]) -> list[dict[str, object]]:
    return [
        result
        for result in _results(batch)
        if result.get("status") == "blocked"
        and not any("account_password_required" in reason for reason in _result_reasons(result))
    ]


def _results(batch: dict[str, object]) -> list[dict[str, object]]:
    result = batch.get("result", batch)
    if not isinstance(result, dict):
        return []
    rows = result.get("results", [])
    return [row for row in rows if isinstance(row, dict)]


def _result_reasons(result: dict[str, object]) -> list[str]:
    reasons: list[str] = []
    for blocker in result.get("blockers", []) or []:
        text = str(blocker)
        reasons.append(text.rsplit(":", 1)[-1])
    for action in result.get("actions", []) or []:
        if isinstance(action, dict) and action.get("status") in {"blocked", "skipped"}:
            detail = action.get("detail")
            if detail:
                reasons.append(str(detail).rsplit(":", 1)[-1])
    return reasons


def _run_powershell_value(expression: str) -> str | None:
    output = _run_command(["powershell", "-NoProfile", "-Command", expression])
    return output.strip() if output and output.strip() else None


def _run_command(command: list[str]) -> str | None:
    try:
        completed = subprocess.run(
            command,
            check=False,
            capture_output=True,
            text=True,
            timeout=10,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    if completed.returncode != 0:
        return None
    return completed.stdout.strip()


_QUESTION_SPECS: dict[str, dict[str, object]] = {
    "missing_linkedin": {
        "question": "What LinkedIn profile URL should be used for applications?",
        "target_field": "profile.linkedin_url",
    },
    "missing_github": {
        "question": "What GitHub username or GitHub profile URL should be used for applications?",
        "target_field": "profile.github_username",
    },
    "missing_portfolio": {
        "question": "What portfolio or personal website URL should be used for applications?",
        "target_field": "profile.portfolio_url",
    },
    "missing_country": {
        "question": "Which country should be used in application forms?",
        "target_field": "profile.country",
    },
    "missing_location": {
        "question": "Which city/location should be used in application forms?",
        "target_field": "profile.location",
    },
    "missing_phone": {
        "question": "What phone number should be used in application forms?",
        "target_field": "profile.phone",
        "sensitive": True,
    },
}
