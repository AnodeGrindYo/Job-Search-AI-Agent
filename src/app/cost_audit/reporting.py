from __future__ import annotations

import csv
import json
from dataclasses import asdict
from pathlib import Path
from statistics import mean, median
from typing import Any, Iterable

from app.cost_audit.instrumentation import CoverageRow, TokenAuditCall, TokenAuditRun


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


def write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False, sort_keys=True), encoding="utf-8")


def write_coverage_csv(path: Path, rows: list[CoverageRow]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = list(asdict(rows[0]).keys()) if rows else list(CoverageRow.__dataclass_fields__)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow(asdict(row))


def build_token_audit_report(
    *,
    calls: list[TokenAuditCall],
    runs: list[TokenAuditRun],
    coverage: list[CoverageRow],
    scenario_count: int,
    persona_count: int,
    mode: str,
    run_id: str,
) -> dict[str, Any]:
    calls_by_run: dict[tuple[str, str], list[TokenAuditCall]] = {}
    for call in calls:
        calls_by_run.setdefault((call.scenario_id, call.persona_id), []).append(call)

    by_phase: dict[str, list[int]] = {}
    by_surface: dict[str, list[int]] = {}
    by_endpoint: dict[str, list[int]] = {}
    by_batch: dict[int, list[int]] = {}
    by_segment: dict[str, list[int]] = {}
    segment_by_persona = {run.persona_id: run.segment for run in runs}
    for call in calls:
        by_phase.setdefault(call.phase, []).append(call.total_tokens)
        by_surface.setdefault(call.surface, []).append(call.total_tokens)
        by_endpoint.setdefault(call.endpoint_or_tool, []).append(call.total_tokens)
        by_batch.setdefault(call.batch_size, []).append(call.total_tokens)
        by_segment.setdefault(segment_by_persona.get(call.persona_id, "unknown"), []).append(call.total_tokens)

    run_totals = [run.total_tokens for run in runs]
    invalid_rows = [
        row
        for row in coverage
        if row.expected and (not row.executed or (row.status == "llm_expected" and not row.prompt_built))
    ]
    return {
        "run_id": run_id,
        "mode": mode,
        "valid": not invalid_rows,
        "scenario_count": scenario_count,
        "persona_count": persona_count,
        "scenario_persona_run_count": len(runs),
        "llm_call_count": len(calls),
        "coverage_row_count": len(coverage),
        "total_input_tokens": sum(call.input_tokens for call in calls),
        "total_output_tokens": sum(call.output_tokens for call in calls),
        "total_tokens": sum(call.total_tokens for call in calls),
        "tokenizer": calls[0].tokenizer if calls else None,
        "distributions": {
            "tokens_per_user_run": distribution(run_totals),
            "tokens_per_llm_call": distribution(call.total_tokens for call in calls),
        },
        "by_phase": {key: distribution(values) for key, values in sorted(by_phase.items())},
        "by_surface": {key: distribution(values) for key, values in sorted(by_surface.items())},
        "by_endpoint_or_tool": {
            key: distribution(values) for key, values in sorted(by_endpoint.items())
        },
        "by_batch_size": {
            str(key): distribution(values) for key, values in sorted(by_batch.items())
        },
        "by_business_plan_segment": {
            key: distribution(values) for key, values in sorted(by_segment.items())
        },
        "business_plan_token_summary": _business_plan_summary(runs),
        "invalid_coverage_rows": [asdict(row) for row in invalid_rows],
        "source_artifacts": {
            "llm_calls": "token_audit_llm_calls.jsonl",
            "runs": "token_audit_runs.jsonl",
            "coverage_matrix": "token_audit_coverage_matrix.csv",
        },
        "limitations": [
            "tokenizer_only does not call a model; it tokenizes final prompts built by product code.",
            "External email, Google Sheets, browser and network actions stay mocked unless explicitly enabled.",
            "No monetary cost is reported in this audit version.",
        ],
    }


def write_report_markdown(report: dict[str, Any], path: Path) -> None:
    lines = [
        "# FastJobCrawler Token Audit",
        "",
        f"- Run id: `{report['run_id']}`",
        f"- Mode: `{report['mode']}`",
        f"- Valid coverage: `{report['valid']}`",
        f"- Scenarios: {report['scenario_count']}",
        f"- Scenario/persona runs: {report['scenario_persona_run_count']}",
        f"- LLM calls logged: {report['llm_call_count']}",
        f"- Total input tokens: {report['total_input_tokens']}",
        f"- Total output tokens: {report['total_output_tokens']}",
        f"- Total tokens: {report['total_tokens']}",
        "",
        "## Surfaces",
        "",
    ]
    for surface, stats in sorted(report["by_surface"].items()):
        lines.append(f"- `{surface}`: calls={stats['count']} median={stats['median']} p95={stats['p95']} max={stats['max']}")
    lines.extend(["", "## Phases", ""])
    for phase, stats in sorted(report["by_phase"].items()):
        lines.append(f"- `{phase}`: calls={stats['count']} median={stats['median']} p95={stats['p95']} max={stats['max']}")
    lines.extend(["", "## Business Plan Tokens", ""])
    for segment, stats in sorted(report["business_plan_token_summary"]["by_segment"].items()):
        lines.append(
            f"- `{segment}`: runs={stats['runs']} avg/user={stats['avg_tokens_per_user']} "
            f"median/user={stats['median_tokens_per_user']}"
        )
    unit = report["business_plan_token_summary"]["unit_tokens"]
    lines.extend(["", "## Unit Tokens", ""])
    for key, value in sorted(unit.items()):
        lines.append(f"- `{key}`: {value}")
    if report["invalid_coverage_rows"]:
        lines.extend(["", "## Invalid Coverage", ""])
        for row in report["invalid_coverage_rows"][:25]:
            lines.append(
                f"- `{row['scenario_id']}` / `{row['persona_id']}` / `{row['phase']}`: {row['status']}"
            )
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def write_business_summary(report: dict[str, Any], path: Path) -> None:
    summary = report["business_plan_token_summary"]
    lines = ["# FastJobCrawler Business Plan Token Summary", ""]
    for segment, stats in sorted(summary["by_segment"].items()):
        lines.append(
            f"- `{segment}`: avg/user {stats['avg_tokens_per_user']}, "
            f"median/user {stats['median_tokens_per_user']}, p95/user {stats['p95_tokens_per_user']}"
        )
    lines.extend(["", "## Unit Tokens", ""])
    for key, value in sorted(summary["unit_tokens"].items()):
        lines.append(f"- `{key}`: {value}")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _business_plan_summary(runs: list[TokenAuditRun]) -> dict[str, Any]:
    by_segment_runs: dict[str, list[TokenAuditRun]] = {}
    for run in runs:
        by_segment_runs.setdefault(run.segment, []).append(run)
    by_segment = {}
    for segment, segment_runs in sorted(by_segment_runs.items()):
        tokens = [run.total_tokens for run in segment_runs]
        by_segment[segment] = {
            "runs": len(segment_runs),
            "avg_tokens_per_user": round(mean(tokens), 4) if tokens else 0,
            "median_tokens_per_user": round(median(tokens), 4) if tokens else 0,
            "p95_tokens_per_user": distribution(tokens)["p95"],
            "max_tokens_per_user": max(tokens) if tokens else 0,
        }
    total_tokens = sum(run.total_tokens for run in runs)
    applications_created = sum(run.applications_created for run in runs)
    applications_sent = sum(run.applications_sent for run in runs)
    interviews_prepared = sum(run.interviews_prepared for run in runs)
    return {
        "by_segment": by_segment,
        "unit_tokens": {
            "tokens_per_application_created": _per_unit(total_tokens, applications_created),
            "tokens_per_application_sent": _per_unit(total_tokens, applications_sent),
            "tokens_per_interview_prepared": _per_unit(total_tokens, interviews_prepared),
        },
        "unit_counts": {
            "applications_created": applications_created,
            "applications_sent": applications_sent,
            "interviews_prepared": interviews_prepared,
        },
    }


def _per_unit(value: int, count: int) -> float | None:
    if count <= 0:
        return None
    return round(value / count, 4)
