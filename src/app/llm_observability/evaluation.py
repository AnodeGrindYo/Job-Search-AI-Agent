"""Prompt and answer evaluation helpers.

External evaluators are optional. The built-in heuristic score gives the admin
panel useful local-first signal even when Promptfoo, DeepEval and Ragas are not
installed or running.
"""

from __future__ import annotations

import shutil
import sqlite3
import subprocess
from typing import Any

from app.llm_observability.persistence import (
    list_prompt_evaluations,
    record_prompt_evaluation,
)
from app.llm_observability.privacy import fingerprint_text, summarize_text


def heuristic_answer_score(*, answer: str, expected_terms: list[str] | None = None) -> float:
    """Return a simple local score from 0 to 1 for admin trend monitoring."""
    if not answer or not answer.strip():
        return 0.0
    score = 0.55
    stripped = answer.strip()
    if len(stripped) >= 240:
        score += 0.15
    if any(marker in stripped.lower() for marker in ("je ne sais pas", "impossible", "erreur")):
        score -= 0.15
    terms = [term.lower() for term in (expected_terms or []) if term.strip()]
    if terms:
        hits = sum(1 for term in terms if term in stripped.lower())
        score += min(0.25, 0.25 * hits / max(len(terms), 1))
    return max(0.0, min(1.0, round(score, 3)))


def evaluate_answer_locally(
    connection: sqlite3.Connection,
    *,
    prompt_name: str,
    prompt_version: str | None,
    answer: str,
    expected_terms: list[str] | None = None,
    notes: str | None = None,
) -> int:
    """Persist a local heuristic evaluation without storing raw answer text."""
    score = heuristic_answer_score(answer=answer, expected_terms=expected_terms)
    label = "pass" if score >= 0.7 else "review"
    metadata = {
        "answer_fingerprint": fingerprint_text(answer),
        "answer_length": len(answer),
        "expected_terms": expected_terms or [],
    }
    return record_prompt_evaluation(
        connection,
        prompt_name=prompt_name,
        prompt_version=prompt_version,
        evaluator="fastjob-local-heuristic",
        score=score,
        label=label,
        notes=notes,
        metadata=metadata,
    )


def get_prompt_evaluations(
    connection: sqlite3.Connection,
    *,
    limit: int = 100,
) -> list[dict[str, Any]]:
    return list_prompt_evaluations(connection, limit=limit)


def external_evaluator_status() -> dict[str, dict[str, Any]]:
    """Report whether optional local evaluator CLIs/libraries are available."""
    promptfoo = shutil.which("promptfoo") is not None
    deepeval = shutil.which("deepeval") is not None
    ragas = False
    try:
        import ragas as _ragas  # type: ignore  # noqa: F401

        ragas = True
    except Exception:
        ragas = False
    return {
        "promptfoo": {
            "available": promptfoo,
            "mode": "cli",
            "note": "Promptfoo can run prompt regression suites when installed.",
        },
        "deepeval": {
            "available": deepeval,
            "mode": "cli",
            "note": "DeepEval can run local quality tests when installed.",
        },
        "ragas": {
            "available": ragas,
            "mode": "python",
            "note": "Ragas can evaluate RAG/document answers when installed.",
        },
    }


def run_promptfoo_config(config_path: str, *, timeout: int = 300) -> dict[str, Any]:
    """Run Promptfoo if the CLI is available; never shell through user input."""
    executable = shutil.which("promptfoo")
    if executable is None:
        return {"status": "disabled", "reason": "promptfoo CLI is not installed."}
    completed = subprocess.run(
        [executable, "eval", "-c", config_path, "--no-progress-bar"],
        capture_output=True,
        text=True,
        timeout=timeout,
        check=False,
    )
    return {
        "status": "ok" if completed.returncode == 0 else "failed",
        "returncode": completed.returncode,
        "stdout_preview": summarize_text(completed.stdout),
        "stderr_preview": summarize_text(completed.stderr),
    }
