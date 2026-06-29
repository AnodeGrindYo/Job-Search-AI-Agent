from __future__ import annotations

import csv
import json
from dataclasses import asdict
from pathlib import Path
from statistics import mean, median
from typing import Any, Iterable

from app.cost_audit.instrumentation import CostAuditCall


STAT_KEYS = ("mean", "median", "p75", "p90", "p95", "p99", "max")


def percentile(values: list[float], p: float) -> float:
    if not values:
        return 0
    ordered = sorted(values)
    if len(ordered) == 1:
        return ordered[0]
    index = round((len(ordered) - 1) * p)
    return ordered[index]


def distribution(values: Iterable[float]) -> dict[str, float]:
    data = [float(value) for value in values]
    if not data:
        return {key: 0 for key in ("count", *STAT_KEYS)}
    return {
        "count": len(data),
        "mean": round(mean(data), 4),
        "median": round(median(data), 4),
        "p75": round(percentile(data, 0.75), 4),
        "p90": round(percentile(data, 0.90), 4),
        "p95": round(percentile(data, 0.95), 4),
        "p99": round(percentile(data, 0.99), 4),
        "max": round(max(data), 4),
    }


def export_calls_csv(calls: list[CostAuditCall], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    rows = [asdict(call) for call in calls]
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    fieldnames = list(rows[0].keys())
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            row = dict(row)
            row["cost"] = json.dumps(row["cost"], sort_keys=True)
            writer.writerow(row)


def build_report(
    *,
    calls: list[CostAuditCall],
    scenario_runs: list[dict[str, Any]],
    personas: list[dict[str, Any]],
    run_id: str,
    mode: str,
    gaps: list[dict[str, Any]],
    counters: dict[tuple[str, str], dict[str, int]],
) -> dict[str, Any]:
    persona_by_id = {p["persona_id"]: p for p in personas}
    by_run_totals: dict[tuple[str, str], int] = {key: 0 for key in counters}
    by_run_costs_eur: dict[tuple[str, str], float] = {key: 0.0 for key in counters}
    by_phase: dict[str, list[int]] = {}
    by_endpoint: dict[str, list[int]] = {}
    by_batch: dict[int, list[int]] = {}
    by_segment: dict[str, list[int]] = {}
    by_scenario: dict[str, list[int]] = {}

    for call in calls:
        run_key = (call.scenario_id, call.persona_id)
        by_run_totals[run_key] = by_run_totals.get(run_key, 0) + call.total_tokens
        by_run_costs_eur[run_key] = by_run_costs_eur.get(run_key, 0.0) + (
            call.estimated_cost_eur or 0.0
        )
        if call.skip_llm:
            continue
        by_phase.setdefault(call.phase, []).append(call.total_tokens)
        by_endpoint.setdefault(call.endpoint_or_tool, []).append(call.total_tokens)
        by_batch.setdefault(call.batch_size, []).append(call.total_tokens)
        segment = persona_by_id.get(call.persona_id, {}).get("segment", "unknown")
        by_segment.setdefault(segment, []).append(call.total_tokens)
        by_scenario.setdefault(call.scenario_id, []).append(call.total_tokens)

    recommendations = _business_recommendations(
        by_run_totals=by_run_totals,
        by_run_costs_eur=by_run_costs_eur,
        personas=persona_by_id,
        counters=counters,
    )
    return {
        "run_id": run_id,
        "mode": mode,
        "scenario_count": len(scenario_runs),
        "persona_count": len(personas),
        "llm_call_count": len(calls),
        "total_tokens": sum(call.total_tokens for call in calls),
        "total_input_tokens": sum(call.input_tokens for call in calls),
        "total_output_tokens": sum(call.output_tokens for call in calls),
        "total_estimated_cost_eur": round(sum(call.estimated_cost_eur or 0 for call in calls), 6),
        "distributions": {
            "tokens_per_user_run": distribution(by_run_totals.values()),
            "cost_eur_per_user_run": distribution(by_run_costs_eur.values()),
            "tokens_per_llm_call": distribution(call.total_tokens for call in calls if not call.skip_llm),
        },
        "by_phase": {phase: distribution(values) for phase, values in sorted(by_phase.items())},
        "by_endpoint_or_tool": {
            endpoint: distribution(values) for endpoint, values in sorted(by_endpoint.items())
        },
        "by_batch_size": {
            str(batch_size): distribution(values) for batch_size, values in sorted(by_batch.items())
        },
        "by_scenario": {
            scenario_id: distribution(values) for scenario_id, values in sorted(by_scenario.items())
        },
        "by_business_plan_segment": {
            segment: distribution(values) for segment, values in sorted(by_segment.items())
        },
        "gap_observations": gaps,
        "business_plan_recommendations": recommendations,
        "limitations": [
            "Fake-tokenizer mode estimates tokens and does not call a model.",
            "External effects are not performed by the audit harness.",
            "Costs in EUR are null unless the selected verified pricing profile is EUR.",
        ],
    }


def write_report_json(report: dict[str, Any], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(report, indent=2, ensure_ascii=False, sort_keys=True), encoding="utf-8")


def write_report_markdown(report: dict[str, Any], path: Path) -> None:
    lines = [
        "# FastJobCrawler LLM cost audit",
        "",
        f"- Run id: `{report['run_id']}`",
        f"- Mode: `{report['mode']}`",
        f"- Scenarios: {report['scenario_count']}",
        f"- Personas: {report['persona_count']}",
        f"- LLM calls logged: {report['llm_call_count']}",
        f"- Total tokens: {report['total_tokens']}",
        f"- Total estimated cost EUR: {report['total_estimated_cost_eur']}",
        "",
        "## Segment recommendations",
        "",
    ]
    for segment, data in sorted(report["business_plan_recommendations"]["by_segment"].items()):
        lines.append(
            f"- `{segment}`: avg tokens/user {data['avg_tokens_per_user']}, "
            f"avg EUR/user {data['avg_cost_eur_per_user']} across {data['user_runs']} runs"
        )
    lines.extend(
        [
            "",
            "## Unit economics",
            "",
        ]
    )
    unit = report["business_plan_recommendations"]["unit_economics"]
    for key, value in sorted(unit.items()):
        lines.append(f"- `{key}`: {value}")
    if report["gap_observations"]:
        lines.extend(["", "## Product gaps observed", ""])
        for gap in report["gap_observations"]:
            lines.append(
                f"- `{gap['scenario_id']}` / `{gap['persona_id']}`: {gap['path']} ({gap['reason']})"
            )
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _business_recommendations(
    *,
    by_run_totals: dict[tuple[str, str], int],
    by_run_costs_eur: dict[tuple[str, str], float],
    personas: dict[str, dict[str, Any]],
    counters: dict[tuple[str, str], dict[str, int]],
) -> dict[str, Any]:
    segment_runs: dict[str, list[tuple[str, str]]] = {}
    for run_key in by_run_totals:
        _, persona_id = run_key
        segment = personas.get(persona_id, {}).get("segment", "unknown")
        segment_runs.setdefault(segment, []).append(run_key)
    by_segment = {}
    for segment, run_keys in segment_runs.items():
        tokens = [by_run_totals[key] for key in run_keys]
        costs = [by_run_costs_eur.get(key, 0.0) for key in run_keys]
        by_segment[segment] = {
            "user_runs": len(run_keys),
            "avg_tokens_per_user": round(mean(tokens), 4) if tokens else 0,
            "median_tokens_per_user": round(median(tokens), 4) if tokens else 0,
            "avg_cost_eur_per_user": round(mean(costs), 6) if costs else 0,
            "median_cost_eur_per_user": round(median(costs), 6) if costs else 0,
        }
    totals = {
        "applications_created": sum(v.get("applications_created", 0) for v in counters.values()),
        "applications_sent": sum(v.get("applications_sent", 0) for v in counters.values()),
        "interviews_prepared": sum(v.get("interviews_prepared", 0) for v in counters.values()),
    }
    total_tokens = sum(by_run_totals.values())
    total_cost = sum(by_run_costs_eur.values())
    return {
        "by_segment": by_segment,
        "unit_economics": {
            "tokens_per_application_created": _per_unit(total_tokens, totals["applications_created"]),
            "cost_eur_per_application_created": _per_unit(total_cost, totals["applications_created"], digits=6),
            "tokens_per_application_sent": _per_unit(total_tokens, totals["applications_sent"]),
            "cost_eur_per_application_sent": _per_unit(total_cost, totals["applications_sent"], digits=6),
            "tokens_per_interview_prepared": _per_unit(total_tokens, totals["interviews_prepared"]),
            "cost_eur_per_interview_prepared": _per_unit(total_cost, totals["interviews_prepared"], digits=6),
        },
        "unit_counts": totals,
    }


def _per_unit(value: float, count: int, *, digits: int = 4) -> float | None:
    if count <= 0:
        return None
    return round(value / count, digits)
