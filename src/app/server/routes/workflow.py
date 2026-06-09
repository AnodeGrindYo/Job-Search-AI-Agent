from __future__ import annotations

import datetime as dt
import json
import sqlite3
from dataclasses import asdict
from typing import Any

from fastapi import APIRouter, Depends, Header, Query
from pydantic import BaseModel, Field
from fastapi.responses import JSONResponse

from app.auth.session import AuthUser, get_current_user
from app.db.persistence import (
    WorkflowRunRecord,
    WorkflowRunStepRecord,
    get_api_idempotency_record,
    get_workflow_run_by_id,
    list_workflow_run_steps,
    store_api_idempotency_record,
)
from app.profile.target_profile import summarize_target_profile
from app.server.api_contract import (
    APIErrorEnvelope,
    PaginatedResponse,
    STANDARD_ERROR_RESPONSES,
    api_error_response,
    build_idempotency_request,
    idempotency_conflict_response,
    normalize_async_status,
    paginated_response,
    replay_idempotency_response,
)
from app.server.dependencies import get_db, get_runtime_config, get_workflow_controller
from app.server.services import SUPPORTED_WORKFLOW_STEPS, WorkflowController
from app.server.services.live_action_safety import (
    check_automation_consent_flag,
    require_automation_consent,
)
from app.server.services.target_profile_guard import (
    load_active_target_profile_for_user,
    require_active_target_profile_for_user,
)
from app.db.persistence.workflow_runs import WORKFLOW_RUN_SELECT
from app.workers.continuous import _WORKFLOW_NAME, CycleBudget, WorkerConfig, is_stop_requested, read_lock


router = APIRouter(tags=["workflow"], dependencies=[Depends(get_current_user)])

DEFAULT_LIMIT = 50
MAX_LIMIT = 500
WORKFLOW_START_ROUTE_KEY = "POST /api/v1/workflow/start"


class WorkflowControlPayload(BaseModel):
    once: bool = False
    max_cycles: int | None = Field(default=None, ge=1)
    sleep_seconds: int = Field(default=300, ge=0)
    continue_on_error: bool = False
    dry_run: bool = True
    spreadsheet_id: str | None = None
    worksheet_name: str | None = None
    max_sources_expand: int | None = Field(default=None, ge=1)
    max_candidate_promotions: int | None = Field(default=None, ge=1)
    max_sources_crawl: int | None = Field(default=None, ge=1)
    max_cv_generations: int | None = Field(default=None, ge=1)
    max_companies_harvest: int | None = Field(default=None, ge=1)
    max_companies_intelligence: int | None = Field(default=None, ge=1)
    max_motivation_letters: int | None = Field(default=None, ge=1)
    max_auto_applications: int | None = Field(default=None, ge=1)
    page_limit: int | None = Field(default=None, ge=1)
    links_per_page_limit: int | None = Field(default=None, ge=1)
    min_confidence: float = Field(default=0.0, ge=0.0, le=1.0)


class WorkflowStepPayload(WorkflowControlPayload):
    step_name: str


def _error_response(status_code: int, *, error: str, code: str) -> JSONResponse:
    return api_error_response(status_code, code=code, message=error)


def _workflow_run_not_found(workflow_run_id: int) -> JSONResponse:
    return _error_response(
        404,
        error=f"Workflow run not found: {workflow_run_id}",
        code="WORKFLOW_RUN_NOT_FOUND",
    )


def _workflow_already_running(lock_info: dict[str, Any] | None) -> JSONResponse:
    return api_error_response(
        409,
        code="WORKFLOW_ALREADY_RUNNING",
        message="Workflow worker is already running",
        details={"lock_info": lock_info},
    )


def _workflow_not_running() -> JSONResponse:
    return _error_response(
        409,
        error="Workflow worker is not running",
        code="WORKFLOW_NOT_RUNNING",
    )


def _invalid_workflow_step(step_name: str) -> JSONResponse:
    return api_error_response(
        400,
        code="WORKFLOW_STEP_INVALID",
        message=f"Unsupported workflow step: {step_name}",
        details={"supported_steps": list(SUPPORTED_WORKFLOW_STEPS)},
    )


def _workflow_step_failed(step_name: str, error: str) -> JSONResponse:
    return api_error_response(
        500,
        code="WORKFLOW_STEP_FAILED",
        message=f"Workflow step failed: {step_name}",
        details={"step_name": step_name, "reason": error},
    )


def _load_summary_json(summary_json: str | None) -> dict[str, Any] | None:
    if not summary_json:
        return None
    try:
        loaded = json.loads(summary_json)
    except json.JSONDecodeError:
        return None
    return loaded if isinstance(loaded, dict) else None


def _dump_json_object(value: dict[str, Any] | None) -> str | None:
    if value is None:
        return None
    return json.dumps(value, sort_keys=True)


def _serialize_run(run: WorkflowRunRecord) -> dict[str, Any]:
    record = asdict(run)
    record["dry_run"] = bool(run.dry_run)
    record["limits"] = _load_summary_json(run.limits_json)
    record["consent_snapshot"] = _load_summary_json(run.consent_snapshot_json)
    record["summary"] = _load_summary_json(run.summary_json)
    record["artifact_links"] = _load_summary_json(run.artifact_links_json)
    record["contract_status"] = normalize_async_status(run.status)
    return record


def _serialize_step(step: WorkflowRunStepRecord) -> dict[str, Any]:
    record = asdict(step)
    record["progress"] = _load_summary_json(step.progress_json)
    record["summary"] = _load_summary_json(step.summary_json)
    record["artifact_links"] = _load_summary_json(step.artifact_links_json)
    return record


def _serialize_run_detail(
    connection: sqlite3.Connection,
    run: WorkflowRunRecord,
    steps: list[WorkflowRunStepRecord],
) -> dict[str, Any]:
    record = _serialize_run(run)
    record["steps"] = [_serialize_step(step) for step in steps]
    # Safe profile metadata showing which active profile drove this run
    # (INIT-0154-C) — never CV text, contact details, or other private data.
    record["target_profile_summary"] = summarize_target_profile(
        load_active_target_profile_for_user(connection, user_id=run.user_id)
    )
    return record


def _build_workflow_filters(
    *,
    user_id: int,
    workflow_name: str | None,
    status: str | None,
) -> tuple[list[str], list[object]]:
    filters: list[str] = ["user_id = ?"]
    params: list[object] = [user_id]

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
    user_id: int,
    workflow_name: str | None,
    status: str | None,
    limit: int,
    offset: int,
) -> tuple[list[dict[str, Any]], int]:
    filters, params = _build_workflow_filters(
        user_id=user_id,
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
        SELECT {WORKFLOW_RUN_SELECT}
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
    *,
    user_id: int,
) -> str | None:
    row = connection.execute(
        """
        SELECT s.step_name
        FROM workflow_run_steps s
        JOIN workflow_runs wr ON wr.id = s.workflow_run_id
        WHERE s.workflow_run_id = ?
          AND wr.user_id = ?
          AND s.status = 'running'
        ORDER BY s.id DESC
        LIMIT 1;
        """,
        (workflow_run_id, user_id),
    ).fetchone()
    if row is not None:
        return row[0]

    fallback = connection.execute(
        """
        SELECT s.step_name
        FROM workflow_run_steps s
        JOIN workflow_runs wr ON wr.id = s.workflow_run_id
        WHERE s.workflow_run_id = ?
          AND wr.user_id = ?
        ORDER BY s.id DESC
        LIMIT 1;
        """,
        (workflow_run_id, user_id),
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
    *,
    user_id: int,
) -> dict[str, Any]:
    data_dir = runtime_config.paths.data_dir
    lock_info = read_lock(data_dir, user_id=user_id)
    stop_requested = is_stop_requested(data_dir, user_id=user_id)
    if lock_info is None and user_id != 1:
        lock_info = read_lock(data_dir)
        stop_requested = stop_requested or is_stop_requested(data_dir)

    running_run_row = connection.execute(
        f"""
        SELECT {WORKFLOW_RUN_SELECT}
        FROM workflow_runs
        WHERE workflow_name = ?
          AND user_id = ?
          AND status = 'running'
        ORDER BY id DESC
        LIMIT 1;
        """,
        (_WORKFLOW_NAME, user_id),
    ).fetchone()
    current_run = (
        WorkflowRunRecord.from_row(running_run_row)
        if running_run_row is not None
        else None
    )

    latest_run_row = connection.execute(
        f"""
        SELECT {WORKFLOW_RUN_SELECT}
        FROM workflow_runs
        WHERE workflow_name = ?
          AND user_id = ?
        ORDER BY id DESC
        LIMIT 1;
        """,
        (_WORKFLOW_NAME, user_id),
    ).fetchone()
    latest_run = (
        WorkflowRunRecord.from_row(latest_run_row)
        if latest_run_row is not None
        else None
    )

    current_cycle = current_run.id if current_run is not None else (latest_run.id if latest_run is not None else None)
    current_step = (
        _find_current_step(connection, current_run.id, user_id=user_id)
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
        "contract_status": normalize_async_status(
            current_run.status if current_run is not None else (latest_run.status if latest_run is not None else None)
        ),
    }


def _build_cycle_budget(payload: WorkflowControlPayload) -> CycleBudget:
    return CycleBudget(
        max_sources_to_expand=payload.max_sources_expand,
        max_candidate_promotions=payload.max_candidate_promotions,
        max_sources_to_crawl=payload.max_sources_crawl,
        max_cv_generations=payload.max_cv_generations,
        max_companies_to_harvest=payload.max_companies_harvest,
        max_companies_to_build_intelligence=payload.max_companies_intelligence,
        max_motivation_letters=payload.max_motivation_letters,
        max_auto_applications=payload.max_auto_applications,
        page_limit=payload.page_limit,
        links_per_page_limit=payload.links_per_page_limit,
        min_confidence=payload.min_confidence,
    )


def _build_worker_config(payload: WorkflowControlPayload, *, user_id: int) -> WorkerConfig:
    mode = "once" if payload.once else "loop"
    worksheet_name = payload.worksheet_name or "master_tracker"
    return WorkerConfig(
        mode=mode,
        max_cycles=payload.max_cycles,
        sleep_seconds=payload.sleep_seconds,
        continue_on_error=payload.continue_on_error,
        dry_run=payload.dry_run,
        user_id=user_id,
        workspace_id="default",
        spreadsheet_id=payload.spreadsheet_id,
        worksheet_name=worksheet_name,
        budget=_build_cycle_budget(payload),
    )


def _workflow_limits_snapshot(payload: WorkflowControlPayload) -> dict[str, Any]:
    return payload.model_dump(mode="json")


def _workflow_consent_snapshot(runtime_config: Any, *, user_id: int) -> dict[str, Any]:
    return {
        "automation_permission": check_automation_consent_flag(
            runtime_config,
            user_id=user_id,
        )
    }


def _start_controller(
    workflow_controller: WorkflowController,
    config: WorkerConfig,
    *,
    connection: sqlite3.Connection,
    limits_json: str,
    consent_snapshot_json: str,
    retry_of_run_id: int | None = None,
    resume_of_run_id: int | None = None,
) -> dict[str, Any]:
    try:
        return workflow_controller.start(
            config,
            connection=connection,
            limits_json=limits_json,
            consent_snapshot_json=consent_snapshot_json,
            retry_of_run_id=retry_of_run_id,
            resume_of_run_id=resume_of_run_id,
        )
    except TypeError:
        return workflow_controller.start(config)


def _resume_controller(
    workflow_controller: WorkflowController,
    config: WorkerConfig,
    *,
    connection: sqlite3.Connection,
    limits_json: str,
    consent_snapshot_json: str,
    resume_of_run_id: int | None = None,
) -> dict[str, Any]:
    try:
        return workflow_controller.resume(
            config,
            connection=connection,
            limits_json=limits_json,
            consent_snapshot_json=consent_snapshot_json,
            resume_of_run_id=resume_of_run_id,
        )
    except TypeError:
        return workflow_controller.resume(config)


@router.get("/workflow/status")
def get_workflow_status(
    current_user: AuthUser = Depends(get_current_user),
    connection: sqlite3.Connection = Depends(get_db),
    runtime_config: Any = Depends(get_runtime_config),
) -> dict[str, Any]:
    return {
        "data": _build_workflow_status(
            connection,
            runtime_config,
            user_id=current_user.id,
        )
    }


@router.post(
    "/workflow/start",
    response_model=None,
    responses={400: {"model": APIErrorEnvelope}, 409: {"model": APIErrorEnvelope}},
)
def start_workflow(
    payload: WorkflowControlPayload,
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
    current_user: AuthUser = Depends(get_current_user),
    connection: sqlite3.Connection = Depends(get_db),
    runtime_config: Any = Depends(get_runtime_config),
    workflow_controller: WorkflowController = Depends(get_workflow_controller),
) -> dict[str, Any] | JSONResponse:
    try:
        idempotency_request = build_idempotency_request(
            key=idempotency_key,
            payload=payload.model_dump(mode="json"),
        )
    except ValueError as exc:
        return _error_response(
            400,
            error=str(exc),
            code="INVALID_IDEMPOTENCY_KEY",
        )
    if idempotency_request is not None:
        stored = get_api_idempotency_record(
            connection,
            user_id=current_user.id,
            method="POST",
            route_key=WORKFLOW_START_ROUTE_KEY,
            idempotency_key=idempotency_request.key,
        )
        if stored is not None:
            if stored.payload_hash != idempotency_request.payload_hash:
                return idempotency_conflict_response(
                    route_key=WORKFLOW_START_ROUTE_KEY,
                    request_hash=idempotency_request.payload_hash,
                    stored_hash=stored.payload_hash,
                )
            return replay_idempotency_response(
                status_code=stored.status_code,
                response_payload=stored.response_payload(),
            )

    require_active_target_profile_for_user(connection, user_id=current_user.id)
    require_automation_consent(
        runtime_config,
        user_id=current_user.id,
        dry_run=payload.dry_run,
        connection=connection,
        action_type="workflow_start",
        target_type="workflow",
        target_id="start",
        metadata={"route": "workflow.start"},
    )
    result = _start_controller(
        workflow_controller,
        _build_worker_config(payload, user_id=current_user.id),
        connection=connection,
        limits_json=_dump_json_object(_workflow_limits_snapshot(payload)) or "{}",
        consent_snapshot_json=_dump_json_object(
            _workflow_consent_snapshot(runtime_config, user_id=current_user.id)
        ) or "{}",
    )
    if result["status"] == "rejected":
        return _workflow_already_running(result.get("lock_info"))
    response = {"data": result}
    if idempotency_request is not None:
        store_api_idempotency_record(
            connection,
            user_id=current_user.id,
            method="POST",
            route_key=WORKFLOW_START_ROUTE_KEY,
            idempotency_key=idempotency_request.key,
            payload_hash=idempotency_request.payload_hash,
            status_code=200,
            response_payload=response,
        )
    return response


@router.post("/workflow/stop", response_model=None)
def stop_workflow(
    current_user: AuthUser = Depends(get_current_user),
    connection: sqlite3.Connection = Depends(get_db),
    workflow_controller: WorkflowController = Depends(get_workflow_controller),
) -> dict[str, Any] | JSONResponse:
    result = workflow_controller.stop(user_id=current_user.id, connection=connection)
    if result["status"] == "no_worker":
        return _workflow_not_running()
    return {"data": result}


@router.post("/workflow/pause", response_model=None)
def pause_workflow(
    current_user: AuthUser = Depends(get_current_user),
    connection: sqlite3.Connection = Depends(get_db),
    workflow_controller: WorkflowController = Depends(get_workflow_controller),
) -> dict[str, Any] | JSONResponse:
    result = workflow_controller.pause(user_id=current_user.id, connection=connection)
    if result["status"] == "no_worker":
        return _workflow_not_running()
    return {"data": result}


@router.post("/workflow/resume", response_model=None)
def resume_workflow(
    payload: WorkflowControlPayload,
    current_user: AuthUser = Depends(get_current_user),
    connection: sqlite3.Connection = Depends(get_db),
    runtime_config: Any = Depends(get_runtime_config),
    workflow_controller: WorkflowController = Depends(get_workflow_controller),
) -> dict[str, Any] | JSONResponse:
    require_active_target_profile_for_user(connection, user_id=current_user.id)
    require_automation_consent(
        runtime_config,
        user_id=current_user.id,
        dry_run=payload.dry_run,
        connection=connection,
        action_type="workflow_resume",
        target_type="workflow",
        target_id="resume",
        metadata={"route": "workflow.resume"},
    )
    result = _resume_controller(
        workflow_controller,
        _build_worker_config(payload, user_id=current_user.id),
        connection=connection,
        limits_json=_dump_json_object(_workflow_limits_snapshot(payload)) or "{}",
        consent_snapshot_json=_dump_json_object(
            _workflow_consent_snapshot(runtime_config, user_id=current_user.id)
        ) or "{}",
    )
    if result["status"] == "rejected":
        return _workflow_already_running(result.get("lock_info"))
    return {"data": result}


@router.post(
    "/workflow/runs/{workflow_run_id}/retry",
    response_model=None,
    responses={404: {"model": APIErrorEnvelope}, 409: {"model": APIErrorEnvelope}},
)
def retry_workflow_run(
    workflow_run_id: int,
    payload: WorkflowControlPayload,
    current_user: AuthUser = Depends(get_current_user),
    connection: sqlite3.Connection = Depends(get_db),
    runtime_config: Any = Depends(get_runtime_config),
    workflow_controller: WorkflowController = Depends(get_workflow_controller),
) -> dict[str, Any] | JSONResponse:
    source_run = get_workflow_run_by_id(
        connection,
        workflow_run_id,
        user_id=current_user.id,
    )
    if source_run is None:
        return _workflow_run_not_found(workflow_run_id)
    if source_run.status in {"queued", "running", "cancel_requested"}:
        return api_error_response(
            409,
            code="WORKFLOW_RUN_NOT_RETRYABLE",
            message="Only completed, stopped, cancelled, or failed workflow runs can be retried",
            details={"run_id": workflow_run_id, "status": source_run.status},
        )

    require_active_target_profile_for_user(connection, user_id=current_user.id)
    require_automation_consent(
        runtime_config,
        user_id=current_user.id,
        dry_run=payload.dry_run,
        connection=connection,
        action_type="workflow_retry",
        target_type="workflow",
        target_id=str(workflow_run_id),
        metadata={"route": "workflow.retry"},
    )
    result = _start_controller(
        workflow_controller,
        _build_worker_config(payload, user_id=current_user.id),
        connection=connection,
        limits_json=_dump_json_object(_workflow_limits_snapshot(payload)) or "{}",
        consent_snapshot_json=_dump_json_object(
            _workflow_consent_snapshot(runtime_config, user_id=current_user.id)
        ) or "{}",
        retry_of_run_id=workflow_run_id,
    )
    if result["status"] == "rejected":
        return _workflow_already_running(result.get("lock_info"))
    return {"data": result}


@router.post("/workflow/step", response_model=None)
def run_workflow_step(
    payload: WorkflowStepPayload,
    current_user: AuthUser = Depends(get_current_user),
    connection: sqlite3.Connection = Depends(get_db),
    runtime_config: Any = Depends(get_runtime_config),
    workflow_controller: WorkflowController = Depends(get_workflow_controller),
) -> dict[str, Any] | JSONResponse:
    require_active_target_profile_for_user(connection, user_id=current_user.id)
    require_automation_consent(
        runtime_config,
        user_id=current_user.id,
        dry_run=payload.dry_run,
        connection=connection,
        action_type="workflow_step",
        target_type="workflow",
        target_id="step",
        metadata={"route": "workflow.step"},
    )
    result = workflow_controller.run_step(
        connection,
        step_name=payload.step_name,
        config=_build_worker_config(payload, user_id=current_user.id),
    )
    if result["status"] == "rejected":
        return _workflow_already_running(result.get("lock_info"))
    if result["status"] == "invalid_step":
        return _invalid_workflow_step(payload.step_name)
    if result["status"] == "error":
        return _workflow_step_failed(payload.step_name, result["error"])
    return {"data": result}


@router.get(
    "/workflow/runs",
    response_model=PaginatedResponse,
    responses=STANDARD_ERROR_RESPONSES,
)
def list_workflow_runs_route(
    workflow_name: str | None = Query(default=None),
    status: str | None = Query(default=None),
    limit: int = Query(default=DEFAULT_LIMIT, ge=1, le=MAX_LIMIT),
    offset: int = Query(default=0, ge=0),
    current_user: AuthUser = Depends(get_current_user),
    connection: sqlite3.Connection = Depends(get_db),
) -> dict[str, Any]:
    data, total = _list_workflow_runs(
        connection,
        user_id=current_user.id,
        workflow_name=workflow_name,
        status=status,
        limit=limit,
        offset=offset,
    )
    return paginated_response(data, total=total, limit=limit, offset=offset)


@router.get(
    "/workflow/runs/latest",
    responses={404: {"model": APIErrorEnvelope}},
)
def get_latest_workflow_run(
    workflow_name: str | None = Query(default=None),
    current_user: AuthUser = Depends(get_current_user),
    connection: sqlite3.Connection = Depends(get_db),
) -> dict[str, Any]:
    filters, params = _build_workflow_filters(
        user_id=current_user.id,
        workflow_name=workflow_name,
        status=None,
    )
    where_clause = f" WHERE {' AND '.join(filters)}" if filters else ""
    row = connection.execute(
        f"""
        SELECT {WORKFLOW_RUN_SELECT}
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
    steps = list_workflow_run_steps(connection, run.id, user_id=current_user.id)
    return {"data": _serialize_run_detail(connection, run, steps)}


@router.get(
    "/workflow/runs/{workflow_run_id}",
    responses={404: {"model": APIErrorEnvelope}},
)
def get_workflow_run(
    workflow_run_id: int,
    current_user: AuthUser = Depends(get_current_user),
    connection: sqlite3.Connection = Depends(get_db),
) -> dict[str, Any]:
    run = get_workflow_run_by_id(
        connection,
        workflow_run_id,
        user_id=current_user.id,
    )
    if run is None:
        return _workflow_run_not_found(workflow_run_id)

    steps = list_workflow_run_steps(
        connection,
        workflow_run_id,
        user_id=current_user.id,
    )
    return {"data": _serialize_run_detail(connection, run, steps)}
