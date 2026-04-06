"""CLI handler for ``workflow recurring-proof-run``.

Executes the existing proof-oriented pipeline in a bounded recurring loop,
recording each iteration and its steps in the durable workflow run ledger.
"""

from __future__ import annotations

import argparse
import json
import sys
import time


_WORKFLOW_NAME = "build-proof-tracker"

_STEP_NAMES = [
    "source_expansion",
    "candidate_promotion",
    "yield_computation",
    "company_evidence_harvest",
    "company_intelligence",
    "master_tracker_sync",
]

_sleep = time.sleep


def _run_single_iteration(connection, args, iteration_index: int) -> dict:
    """Run one proof-tracker iteration, recording steps in the ledger.

    Returns a dict with run_id, status, step_results, and error info.
    """
    from app.db.persistence.workflow_runs import (
        create_workflow_run,
        create_workflow_run_step,
        finish_workflow_run,
        finish_workflow_run_step,
    )
    from app.cli.workflow_build_proof_tracker import (
        _STEPS,
        _run_candidate_promotion,
        _run_company_evidence_harvest,
        _run_company_intelligence,
        _run_master_tracker_sync,
        _run_source_expansion,
        _run_yield_computation,
    )
    _this = sys.modules[__name__]

    dry_run = getattr(args, "dry_run", False)
    t_start = time.monotonic()
    started_at = _now_iso()

    run_record = create_workflow_run(
        connection,
        workflow_name=_WORKFLOW_NAME,
        triggered_by="recurring-proof-run",
        dry_run=dry_run,
        started_at=started_at,
    )
    connection.commit()

    step_results: dict[str, object] = {}
    step_failed: str | None = None
    step_error_msg: str | None = None

    step_fns = {
        "source_expansion": _run_source_expansion,
        "candidate_promotion": _run_candidate_promotion,
        "yield_computation": _run_yield_computation,
        "company_evidence_harvest": _run_company_evidence_harvest,
        "company_intelligence": _run_company_intelligence,
        "master_tracker_sync": _run_master_tracker_sync,
    }

    for step_name, fn_name in _STEPS:
        step_fn = step_fns[step_name]
        step_started = _now_iso()
        step_t0 = time.monotonic()

        step_record = create_workflow_run_step(
            connection,
            workflow_run_id=run_record.id,
            step_name=step_name,
            started_at=step_started,
        )
        connection.commit()

        try:
            result = step_fn(connection, args)
            step_results[step_name] = result
            step_elapsed = time.monotonic() - step_t0
            finish_workflow_run_step(
                connection,
                step_record.id,
                status="ok",
                finished_at=_now_iso(),
                duration_seconds=round(step_elapsed, 3),
                summary_json=json.dumps(result, sort_keys=True) if result is not None else None,
            )
            connection.commit()
        except Exception as exc:
            step_failed = step_name
            step_error_msg = str(exc)
            step_elapsed = time.monotonic() - step_t0
            step_results[step_name] = {"error": step_error_msg}
            finish_workflow_run_step(
                connection,
                step_record.id,
                status="error",
                finished_at=_now_iso(),
                duration_seconds=round(step_elapsed, 3),
                error_message=step_error_msg,
            )
            connection.commit()
            break

    for sn, _ in _STEPS:
        if sn not in step_results:
            step_results[sn] = None

    t_total = time.monotonic() - t_start
    run_status = "error" if step_failed else "ok"
    run_summary = {
        "iteration": iteration_index,
        "status": run_status,
        "step_failed": step_failed,
        "steps": step_results,
    }

    finish_workflow_run(
        connection,
        run_record.id,
        status=run_status,
        finished_at=_now_iso(),
        duration_seconds=round(t_total, 3),
        summary_json=json.dumps(run_summary, sort_keys=True),
        error_message=step_error_msg,
    )
    connection.commit()

    return {
        "run_id": run_record.id,
        "iteration": iteration_index,
        "status": run_status,
        "step_failed": step_failed,
        "error_message": step_error_msg,
        "duration_seconds": round(t_total, 3),
    }


def _now_iso() -> str:
    """Return current UTC time as ISO-8601 string."""
    import datetime
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M:%S")


def handle_workflow_recurring_proof_run(args: argparse.Namespace) -> int:
    """Orchestrate bounded recurring proof-tracker iterations."""
    from app.config import load_config
    from app.db import bootstrap_from_config, connect_database

    spreadsheet_id = getattr(args, "spreadsheet_id", None)
    if not spreadsheet_id:
        print("Missing required argument: --spreadsheet-id", file=sys.stderr)
        return 2

    iterations = getattr(args, "iterations", 1) or 1
    interval_seconds = getattr(args, "interval_seconds", 0) or 0
    continue_on_error = getattr(args, "continue_on_error", False)
    dry_run = getattr(args, "dry_run", False)
    worksheet_name = getattr(args, "worksheet_name", None) or "master_tracker"

    config = load_config(args.root_dir)
    sqlite_path = bootstrap_from_config(config)
    connection = connect_database(sqlite_path)

    run_ids: list[int] = []
    iterations_completed = 0
    iterations_failed = 0
    final_status = "ok"

    try:
        for i in range(iterations):
            if i > 0 and interval_seconds > 0:
                _sleep(interval_seconds)

            result = _run_single_iteration(connection, args, i)
            run_ids.append(result["run_id"])

            if result["status"] == "ok":
                iterations_completed += 1
            else:
                iterations_failed += 1
                if not continue_on_error:
                    final_status = "error"
                    break

        if iterations_failed > 0 and final_status != "error":
            final_status = "partial"
    finally:
        connection.close()

    summary = {
        "dry_run": dry_run,
        "final_status": final_status,
        "iterations_completed": iterations_completed,
        "iterations_failed": iterations_failed,
        "iterations_requested": iterations,
        "run_ids": run_ids,
        "spreadsheet_id": spreadsheet_id,
        "workflow_name": _WORKFLOW_NAME,
        "worksheet_name": worksheet_name,
    }

    print(json.dumps(summary, sort_keys=True))
    return 2 if final_status == "error" else 0
