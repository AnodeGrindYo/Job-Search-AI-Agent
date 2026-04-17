"""World state snapshot and LLM cycle planner.

Provides ``build_world_state(connection)`` which returns a compact dict
summarising current system state: source health, opening freshness,
company intelligence gaps, application progress, and recent workflow runs.

This snapshot is designed as input context for an LLM planner that decides
which pipeline steps to prioritise in the next cycle.
"""

from __future__ import annotations

import json
import logging
import re
import sqlite3
from datetime import datetime, timezone
from typing import Callable

log = logging.getLogger(__name__)

GenerateFn = Callable[[str], str]


def _now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _scalar(connection: sqlite3.Connection, sql: str,
            params: tuple = ()) -> int:
    """Execute a COUNT or similar scalar query, returning 0 on failure."""
    row = connection.execute(sql, params).fetchone()
    return int(row[0]) if row and row[0] is not None else 0


def _avg(connection: sqlite3.Connection, sql: str,
         params: tuple = ()) -> float | None:
    """Execute an AVG query, returning None if no rows."""
    row = connection.execute(sql, params).fetchone()
    if row and row[0] is not None:
        return round(float(row[0]), 3)
    return None


def _status_counts(connection: sqlite3.Connection, table: str,
                   column: str = "status") -> dict[str, int]:
    """Return {status_value: count} for a given table and column."""
    rows = connection.execute(
        f"SELECT {column}, COUNT(*) FROM {table} GROUP BY {column};"
    ).fetchall()
    return {str(status or "unknown"): count for status, count in rows}


def _table_exists(connection: sqlite3.Connection, name: str) -> bool:
    row = connection.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name=?;",
        (name,),
    ).fetchone()
    return row is not None


# ---------------------------------------------------------------------------
# Section builders
# ---------------------------------------------------------------------------

def _sources_section(connection: sqlite3.Connection) -> dict:
    if not _table_exists(connection, "sources_registry"):
        return {}
    total = _scalar(connection, "SELECT COUNT(*) FROM sources_registry;")
    by_status = _status_counts(connection, "sources_registry")
    avg_yield = _avg(
        connection,
        "SELECT AVG(yield_score) FROM sources_registry "
        "WHERE yield_score IS NOT NULL;",
    )
    avg_success = _avg(
        connection,
        "SELECT AVG(success_rate) FROM sources_registry "
        "WHERE success_rate IS NOT NULL;",
    )
    with_yield = _scalar(
        connection,
        "SELECT COUNT(*) FROM sources_registry "
        "WHERE yield_score IS NOT NULL;",
    )
    return {
        "total": total,
        "by_status": by_status,
        "avg_yield_score": avg_yield,
        "avg_success_rate": avg_success,
        "with_yield_score": with_yield,
    }


def _candidates_section(connection: sqlite3.Connection) -> dict:
    if not _table_exists(connection, "source_candidates"):
        return {}
    total = _scalar(connection, "SELECT COUNT(*) FROM source_candidates;")
    promotable = _scalar(
        connection,
        "SELECT COUNT(*) FROM source_candidates WHERE is_promotable = 1;",
    )
    awaiting_llm = _scalar(
        connection,
        "SELECT COUNT(*) FROM source_candidates "
        "WHERE llm_assessed_at IS NULL;",
    )
    return {
        "total": total,
        "promotable": promotable,
        "awaiting_llm_assessment": awaiting_llm,
    }


def _companies_section(connection: sqlite3.Connection) -> dict:
    if not _table_exists(connection, "companies"):
        return {}
    total = _scalar(connection, "SELECT COUNT(*) FROM companies;")
    with_domain = _scalar(
        connection,
        "SELECT COUNT(*) FROM companies "
        "WHERE domain IS NOT NULL AND domain != '';",
    )
    without_careers = _scalar(
        connection,
        "SELECT COUNT(*) FROM companies "
        "WHERE domain IS NOT NULL AND domain != '' "
        "AND (careers_url IS NULL OR careers_url = '');",
    )
    avg_fit = _avg(
        connection,
        "SELECT AVG(fit_score) FROM companies WHERE fit_score IS NOT NULL;",
    )
    return {
        "total": total,
        "with_domain": with_domain,
        "without_careers_url": without_careers,
        "avg_fit_score": avg_fit,
    }


def _openings_section(connection: sqlite3.Connection) -> dict:
    if not _table_exists(connection, "job_openings"):
        return {}
    total = _scalar(connection, "SELECT COUNT(*) FROM job_openings;")
    by_status = _status_counts(connection, "job_openings")
    return {
        "total": total,
        "by_status": by_status,
    }


def _intelligence_section(connection: sqlite3.Connection) -> dict:
    if not _table_exists(connection, "company_intelligence"):
        return {}
    total = _scalar(connection, "SELECT COUNT(*) FROM company_intelligence;")
    by_status = _status_counts(
        connection, "company_intelligence", "investigation_status",
    )
    with_llm = _scalar(
        connection,
        "SELECT COUNT(*) FROM company_intelligence "
        "WHERE llm_analysis_at IS NOT NULL;",
    )
    return {
        "total": total,
        "by_status": by_status,
        "with_llm_analysis": with_llm,
    }


def _applications_section(connection: sqlite3.Connection) -> dict:
    if not _table_exists(connection, "applications"):
        return {}
    total = _scalar(connection, "SELECT COUNT(*) FROM applications;")
    by_status = _status_counts(connection, "applications")
    return {
        "total": total,
        "by_status": by_status,
    }


def _recent_runs_section(connection: sqlite3.Connection) -> dict:
    if not _table_exists(connection, "workflow_runs"):
        return {}
    rows = connection.execute(
        "SELECT workflow_name, MAX(started_at) "
        "FROM workflow_runs GROUP BY workflow_name;",
    ).fetchall()
    return {name: ts for name, ts in rows if name and ts}


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def build_world_state(connection: sqlite3.Connection) -> dict:
    """Build a compact snapshot of the current system state.

    Returns a dict suitable for JSON serialisation and LLM context
    injection.  All sections are optional — missing tables produce
    empty dicts rather than errors.
    """
    return {
        "snapshot_at": _now_iso(),
        "sources": _sources_section(connection),
        "source_candidates": _candidates_section(connection),
        "companies": _companies_section(connection),
        "openings": _openings_section(connection),
        "intelligence": _intelligence_section(connection),
        "applications": _applications_section(connection),
        "recent_runs": _recent_runs_section(connection),
    }


# ---------------------------------------------------------------------------
# Default step ordering (used as fallback when LLM planner fails)
# ---------------------------------------------------------------------------

DEFAULT_STEPS: list[str] = [
    "seed_discovery",
    "source_expansion",
    "candidate_promotion",
    "crawl_openings",
    "qualification",
    "cv_generation",
    "company_evidence_harvest",
    "company_intelligence",
    "motivation_letters",
    "master_tracker_refresh",
]

_SYSTEM_PROMPT = """\
You are a pipeline scheduler for a job-prospecting system.
You receive a JSON snapshot of the current system state and a list of
available pipeline steps.  Your job is to return a JSON object with:
- "steps": an ordered list of step names (most important first)
- "reasoning": a short explanation of why you chose this order

Rules:
- Return ONLY valid JSON, no markdown fences, no extra text.
- Every step in the available list must appear exactly once in your output.
- Prioritise steps that address the biggest gaps in the current state.
"""

_USER_TEMPLATE = """\
System state:
{state_json}

Available steps:
{steps_json}

Return the ordered plan as JSON.
"""


def _build_plan_prompt(world_state: dict, available_steps: list[str]) -> str:
    return _USER_TEMPLATE.format(
        state_json=json.dumps(world_state, indent=2),
        steps_json=json.dumps(available_steps),
    )


_THINKING_RE = re.compile(r"<think>.*?</think>", re.DOTALL)
_FENCE_RE = re.compile(r"```(?:json)?\s*\n?(.*?)\n?\s*```", re.DOTALL)


def _parse_plan_response(text: str, available_steps: list[str]) -> list[str] | None:
    """Extract an ordered step list from the LLM response.

    Returns None if the response cannot be parsed into a valid plan.
    """
    cleaned = _THINKING_RE.sub("", text).strip()
    fence_match = _FENCE_RE.search(cleaned)
    if fence_match:
        cleaned = fence_match.group(1).strip()

    try:
        data = json.loads(cleaned)
    except json.JSONDecodeError:
        return None

    if not isinstance(data, dict):
        return None

    steps = data.get("steps")
    if not isinstance(steps, list):
        return None

    # Validate: every step must be a known step, no duplicates, complete list
    step_set = set(available_steps)
    seen: set[str] = set()
    result: list[str] = []
    for s in steps:
        if not isinstance(s, str):
            return None
        if s not in step_set:
            return None
        if s in seen:
            return None
        seen.add(s)
        result.append(s)

    if seen != step_set:
        return None

    return result


def plan_cycle(
    world_state: dict,
    generate_fn: GenerateFn | None = None,
    available_steps: list[str] | None = None,
) -> dict:
    """Ask the LLM to prioritise pipeline steps for the next cycle.

    Returns a dict with:
    - ``steps``: ordered list of step names
    - ``reasoning``: LLM explanation (or fallback notice)
    - ``method``: ``"llm"`` or ``"fallback"``

    If the LLM is unavailable or returns an invalid plan, falls back
    to the default step order.
    """
    steps = list(available_steps) if available_steps else list(DEFAULT_STEPS)

    if generate_fn is None:
        return {
            "steps": steps,
            "reasoning": "No LLM generate function provided; using default order.",
            "method": "fallback",
        }

    prompt = _build_plan_prompt(world_state, steps)

    try:
        raw = generate_fn(prompt)
    except Exception as exc:
        log.warning("LLM planner call failed: %s", exc)
        return {
            "steps": steps,
            "reasoning": f"LLM call failed ({exc}); using default order.",
            "method": "fallback",
        }

    parsed = _parse_plan_response(raw, steps)
    if parsed is None:
        log.warning("LLM planner returned unparseable response")
        return {
            "steps": steps,
            "reasoning": "LLM response could not be parsed; using default order.",
            "method": "fallback",
        }

    # Extract reasoning from the parsed JSON
    cleaned = _THINKING_RE.sub("", raw).strip()
    fence_match = _FENCE_RE.search(cleaned)
    if fence_match:
        cleaned = fence_match.group(1).strip()
    try:
        data = json.loads(cleaned)
        reasoning = data.get("reasoning", "")
    except (json.JSONDecodeError, AttributeError):
        reasoning = ""

    return {
        "steps": parsed,
        "reasoning": reasoning,
        "method": "llm",
    }
