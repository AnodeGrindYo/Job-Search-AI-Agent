from __future__ import annotations

import datetime as dt
import json
import sqlite3
from dataclasses import asdict
from typing import Any

from fastapi import APIRouter, Depends, Query
from fastapi.responses import JSONResponse

from app.db.persistence import (
    WorkflowRunRecord,
    WorkflowRunStepRecord,
    get_workflow_run_by_id,
    list_workflow_run_steps,
)
from app.server.dependencies import get_db, get_runtime_config
from app.workers.continuous import _WORKFLOW_NAME, is_stop_requested, read_lock


router = APIRouter(tags=["workflow"])

DEFAULT_LIMIT = 50
MAX_LIMIT = 500


def _error_response(status_code: int, *, error: str, code: str) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content={"error": error, "code": code},
    )


def _workflow_run_not_found(workflow_run_id: int) -> JSONResponse:
    return _error_response(
        404,
        error=f"Workflow run not found: {workflow_run_id}",
        code="WORKFLOW_RUN_NOT_FOUND",
    )


def _load_summary_json(summary_json: str | None) -> dict[str, Any] | None:
    if not summary_json:
        return None
    try:
        loaded = json.loads(summary_json)
    except json.JSONDecodeError:
        return None
    return loaded if isinstance(loaded, dict) else None


def _serialize_run(run: WorkflowRunRecord) -> dict[str, Any]:
    record = asdict(run)
    record["dry_run"] = bool(run.dry_run)
    record["summary"] = _load_summary_json(run.summary_json)
    return record


def _serialize_step(step: WorkflowRunStepRecord) -> dict[str, Any]:
    record = asdict(step)
    record["summary"] = _load_summary_json(step.summary_json)
    return record


def _serialize_run_detail(
    run: WorkflowRunRecord,
    steps: list[WorkflowRunStepRecord],
) -> dict[str, Any]:
    record = _serialize_run(run)
    record["steps"] = [_serialize_step(step) for step in steps]
    return record


def _build_workflow_filters(
    *,
    workflow_name: str | None,
    status: str | None,
) -> tuple[list[str], list[object]]:
    filters: list[str] = []
    params: list[object] = []

    if workflow_name:
        filters.append("workflow_name = ?")
        params.append(workflow_name)

    if status:
        filters.append("status = ?")
        params.append(status)

    return filters, params


def _list_workflow_runs(
    connection: sqlite3.Connection,
    *,
    workflow_name: str | None,
    status: str | None,
    limit: int,
    offset: int,
) -> tuple[list[dict[str, Any]], int]:
    filters, params = _build_workflow_filters(
        workflow_name=workflow_name,
        status=status,
    )
    where_clause = f" WHERE {' AND '.join(filters)}" if filters else ""

    count_row = connection.execute(
        f"SELECT COUNT(*) FROM workflow_runs{where_clause};",
        params,
    ).fetchone()
    total = int(count_row[0]) if count_row is not None else 0

    rows = connection.execute(
        f"""
        SELECT
            id,
            workflow_name,
            status,
            started_at,
            finished_at,
            duration_seconds,
            triggered_by,
            dry_run,
            summary_json,
            error_message
        FROM workflow_runs
        {where_clause}
        ORDER BY id DESC
        LIMIT ? OFFSET ?;
        """,
        [*params, limit, offset],
    ).fetchall()

    runs = [WorkflowRunRecord.from_row(row) for row in rows]
    return ([_serialize_run(run) for run in runs], total)


def _find_current_step(
    connection: sqlite3.Connection,
    workflow_run_id: int,
) -> str | None:
    row = connection.execute(
        """
        SELECT step_name
        FROM workflow_run_steps
        WHERE workflow_run_id = ? AND status = 'running'
        ORDER BY id DESC
        LIMIT 1;
        """,
        (workflow_run_id,),
    ).fetchone()
    if row is not None:
        return row[0]

    fallback = connection.execute(
        """
        SELECT step_name
        FROM workflow_run_steps
        WHERE workflow_run_id = ?
        ORDER BY id DESC
        LIMIT 1;
        """,
        (workflow_run_id,),
    ).fetchone()
    return fallback[0] if fallback is not None else None


def _compute_uptime_seconds(started_at: str | None) -> int | None:
    if not started_at:
        return None
    try:
        started_dt = dt.datetime.strptime(started_at, "%Y-%m-%d %H:%M:%S").replace(
            tzinfo=dt.timezone.utc
        )
    except ValueError:
        return None

    delta = dt.datetime.now(dt.timezone.utc) - started_dt
    return max(int(delta.total_seconds()), 0)


def _build_workflow_status(
    connection: sqlite3.Connection,
    runtime_config: Any,
) -> dict[str, Any]:
    data_dir = runtime_config.paths.data_dir
    lock_info = read_lock(data_dir)
    stop_requested = is_stop_requested(data_dir)

    running_run_row = connection.execute(
        """
        SELECT
            id,
            workflow_name,
            status,
            started_at,
            finished_at,
            duration_seconds,
            triggered_by,
            dry_run,
            summary_json,
            error_message
        FROM workflow_runs
        WHERE workflow_name = ? AND status = 'running'
        ORDER BY id DESC
        LIMIT 1;
        """,
        (_WORKFLOW_NAME,),
    ).fetchone()
    current_run = (
        WorkflowRunRecord.from_row(running_run_row)
        if running_run_row is not None
        else None
    )

    latest_run_row = connection.execute(
        """
        SELECT
            id,
            workflow_name,
            status,
            started_at,
            finished_at,
            duration_seconds,
            triggered_by,
            dry_run,
            summary_json,
            error_message
        FROM workflow_runs
        WHERE workflow_name = ?
        ORDER BY id DESC
        LIMIT 1;
        """,
        (_WORKFLOW_NAME,),
    ).fetchone()
    latest_run = (
        WorkflowRunRecord.from_row(latest_run_row)
        if latest_run_row is not None
        else None
    )

    current_cycle = current_run.id if current_run is not None else (latest_run.id if latest_run is not None else None)
    current_step = (
        _find_current_step(connection, current_run.id)
        if current_run is not None
        else None
    )

    pid = None
    started_at = None
    uptime_seconds = None
    if isinstance(lock_info, dict):
        pid = lock_info.get("pid")
        started_at = lock_info.get("started_at")
        uptime_seconds = _compute_uptime_seconds(started_at)

    return {
        "running": lock_info is not None,
        "pid": pid,
        "started_at": started_at,
        "stop_requested": stop_requested,
        "current_cycle": current_cycle,
        "current_step": current_step,
        "uptime_seconds": uptime_seconds,
        "workflow_run_status": current_run.status if current_run is not None else (latest_run.status if latest_run is not None else None),
    }


@router.get("/workflow/status")
def get_workflow_status(
    connection: sqlite3.Connection = Depends(get_db),
    runtime_config: Any = Depends(get_runtime_config),
) -> dict[str, Any]:
    return {"data": _build_workflow_status(connection, runtime_config)}


@router.get("/workflow/runs")
def list_workflow_runs_route(
    workflow_name: str | None = Query(default=None),
    status: str | None = Query(default=None),
    limit: int = Query(default=DEFAULT_LIMIT, ge=1, le=MAX_LIMIT),
    offset: int = Query(default=0, ge=0),
    connection: sqlite3.Connection = Depends(get_db),
) -> dict[str, Any]:
    data, total = _list_workflow_runs(
        connection,
        workflow_name=workflow_name,
        status=status,
        limit=limit,
        offset=offset,
    )
    return {"data": data, "total": total, "limit": limit, "offset": offset}


@router.get("/workflow/runs/latest")
def get_latest_workflow_run(
    workflow_name: str | None = Query(default=None),
    connection: sqlite3.Connection = Depends(get_db),
) -> dict[str, Any]:
    filters, params = _build_workflow_filters(
        workflow_name=workflow_name,
        status=None,
    )
    where_clause = f" WHERE {' AND '.join(filters)}" if filters else ""
    row = connection.execute(
        f"""
        SELECT
            id,
            workflow_name,
            status,
            started_at,
            finished_at,
            duration_seconds,
            triggered_by,
            dry_run,
            summary_json,
            error_message
        FROM workflow_runs
        {where_clause}
        ORDER BY id DESC
        LIMIT 1;
        """,
        params,
    ).fetchone()
    if row is None:
        return _error_response(
            404,
            error="No workflow runs found",
            code="WORKFLOW_RUN_NOT_FOUND",
        )

    run = WorkflowRunRecord.from_row(row)
    steps = list_workflow_run_steps(connection, run.id)
    return {"data": _serialize_run_detail(run, steps)}


@router.get("/workflow/runs/{workflow_run_id}")
def get_workflow_run(
    workflow_run_id: int,
    connection: sqlite3.Connection = Depends(get_db),
) -> dict[str, Any]:
    run = get_workflow_run_by_id(connection, workflow_run_id)
    if run is None:
        return _workflow_run_not_found(workflow_run_id)

    steps = list_workflow_run_steps(connection, workflow_run_id)
    return {"data": _serialize_run_detail(run, steps)}
