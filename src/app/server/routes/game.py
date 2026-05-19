"""Game state snapshot API.

GET /api/v1/game/state

Returns a compact, read-only JSON snapshot of the local backend state,
translated to game-readable concepts for the Godot client.

This endpoint never triggers workflows or writes to the database.
"""

from __future__ import annotations

import asyncio
import sqlite3
from typing import Any

from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from app.qualification.profile import UserProfileRecord, get_profile
from app.server.dependencies import get_db, get_event_bus, get_runtime_config, get_workflow_controller
from app.server.services import EventBus
from app.server.websocket.events import EventType
from app.workers.continuous import WorkerConfig, is_stop_requested, read_lock

router = APIRouter(tags=["game"])

# Profile fields that determine player readiness
_IDENTITY_FIELDS = ("first_name", "last_name", "email", "phone")
_PREFERENCE_FIELDS = ("onsite_zones", "remote_level", "skills_required")


def _emit_sync(event_bus: EventBus, event_type: EventType, data: dict[str, Any]) -> None:
    """Emit a game event from a synchronous route handler via a transient event loop."""
    asyncio.run(event_bus.emit(event_type, data))


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _player_readiness(profile: UserProfileRecord) -> dict[str, Any]:
    """Map profile completeness to game player-readiness concept."""
    identity_filled = sum(
        1 for f in _IDENTITY_FIELDS if getattr(profile, f, None)
    )
    prefs_filled = sum(
        1 for f in _PREFERENCE_FIELDS if getattr(profile, f, None)
    )
    total = len(_IDENTITY_FIELDS) + len(_PREFERENCE_FIELDS)
    filled = identity_filled + prefs_filled
    completeness = round(filled / total, 2) if total > 0 else 0.0

    has_name = bool(profile.first_name or profile.last_name)
    has_email = bool(profile.email)
    has_skills = bool(profile.skills_required)

    if has_name and has_email and has_skills:
        status = "ready"
    elif has_name or has_email:
        status = "partial"
    else:
        status = "empty"

    return {
        "status": status,
        "completeness": completeness,
        "has_name": has_name,
        "has_email": has_email,
        "has_skills": has_skills,
    }


def _building_state(runtime_config: Any) -> dict[str, Any]:
    """Map worker lock state to building machine concept."""
    data_dir = runtime_config.paths.data_dir
    lock_info = read_lock(data_dir)
    stop_requested = is_stop_requested(data_dir)

    if lock_info and stop_requested:
        machine_state = "stopping"
    elif lock_info:
        machine_state = "running"
    elif stop_requested:
        machine_state = "stopping"
    else:
        machine_state = "idle"

    return {
        "machine_state": machine_state,
        "worker_running": bool(lock_info),
        "stop_requested": stop_requested,
    }


def _workflow_snapshot(connection: sqlite3.Connection) -> dict[str, Any]:
    """Return last completed workflow run summary and current active step."""
    last_run_row = connection.execute(
        """
        SELECT id, status, started_at, finished_at
        FROM workflow_runs
        ORDER BY id DESC
        LIMIT 1;
        """
    ).fetchone()

    if last_run_row is None:
        return {
            "last_run_id": None,
            "last_run_status": None,
            "last_run_started_at": None,
            "last_run_finished_at": None,
            "active_step": None,
            "total_runs": 0,
        }

    total_row = connection.execute("SELECT COUNT(*) FROM workflow_runs;").fetchone()
    total_runs = int(total_row[0]) if total_row else 0

    active_step_row = connection.execute(
        """
        SELECT step_name
        FROM workflow_run_steps
        WHERE workflow_run_id = ? AND finished_at IS NULL
        ORDER BY id DESC
        LIMIT 1;
        """,
        (last_run_row[0],),
    ).fetchone()

    return {
        "last_run_id": last_run_row[0],
        "last_run_status": last_run_row[1],
        "last_run_started_at": last_run_row[2],
        "last_run_finished_at": last_run_row[3],
        "active_step": active_step_row[0] if active_step_row else None,
        "total_runs": total_runs,
    }


def _opportunities_snapshot(connection: sqlite3.Connection) -> dict[str, Any]:
    """Map qualified openings to quest-board concept."""
    row = connection.execute(
        "SELECT COUNT(*) FROM job_openings WHERE status = 'qualified';"
    ).fetchone()
    qualified = int(row[0]) if row else 0

    total_row = connection.execute("SELECT COUNT(*) FROM job_openings;").fetchone()
    total = int(total_row[0]) if total_row else 0

    return {
        "quest_board_count": qualified,
        "total_openings": total,
    }


def _applications_snapshot(connection: sqlite3.Connection) -> dict[str, Any]:
    """Map application statuses to forge/campaign/journal concepts."""
    rows = connection.execute(
        "SELECT status, COUNT(*) FROM applications GROUP BY status;"
    ).fetchall()
    by_status: dict[str, int] = {row[0]: int(row[1]) for row in rows}

    drafts = by_status.get("draft", 0)
    queued = by_status.get("queued", 0)
    sent = by_status.get("sent", 0) + by_status.get("submitted", 0) + by_status.get("applied", 0)
    responses = (
        by_status.get("response", 0)
        + by_status.get("interview", 0)
        + by_status.get("offer", 0)
        + by_status.get("accepted", 0)
    )
    rejected = by_status.get("rejected", 0) + by_status.get("withdrawn", 0)
    total = sum(by_status.values())

    return {
        "forge_drafts": drafts,
        "forge_queued": queued,
        "campaigns_sent": sent,
        "journal_responses": responses,
        "journal_rejected": rejected,
        "total": total,
    }


def _sources_snapshot(connection: sqlite3.Connection) -> dict[str, Any]:
    """Map sources coverage to scanner/radar concept."""
    total_row = connection.execute("SELECT COUNT(*) FROM sources_registry;").fetchone()
    total = int(total_row[0]) if total_row else 0

    active_row = connection.execute(
        "SELECT COUNT(*) FROM sources_registry WHERE status = 'active';"
    ).fetchone()
    active = int(active_row[0]) if active_row else 0

    candidates_row = connection.execute(
        "SELECT COUNT(*) FROM source_candidates WHERE review_status = 'pending';"
    ).fetchone()
    pending_candidates = int(candidates_row[0]) if candidates_row else 0

    return {
        "radar_sources_total": total,
        "radar_sources_active": active,
        "scanner_pending_candidates": pending_candidates,
    }


def _notifications_snapshot(connection: sqlite3.Connection) -> dict[str, Any]:
    """Surface due followups as game notifications."""
    due_followup_row = connection.execute(
        """
        SELECT COUNT(*)
        FROM applications
        WHERE next_followup_at IS NOT NULL
          AND followup_count < 2
          AND status IN ('sent', 'submitted', 'applied');
        """
    ).fetchone()
    due_followups = int(due_followup_row[0]) if due_followup_row else 0

    sent_followups_row = connection.execute(
        "SELECT COUNT(*) FROM application_followup_attempts WHERE status = 'sent';"
    ).fetchone()
    sent_followups = int(sent_followups_row[0]) if sent_followups_row else 0

    return {
        "due_followups": due_followups,
        "sent_followups": sent_followups,
        "total_alerts": due_followups,
    }


def _is_degraded(
    player: dict[str, Any],
    workflow: dict[str, Any],
    sources: dict[str, Any],
) -> bool:
    """True when the local state has no usable data for a game session."""
    profile_empty = player["status"] == "empty"
    no_sources = sources["radar_sources_total"] == 0
    no_runs = workflow["total_runs"] == 0
    return profile_empty and no_sources and no_runs


# ---------------------------------------------------------------------------
# Route
# ---------------------------------------------------------------------------


# ---------------------------------------------------------------------------
# Game commands
# ---------------------------------------------------------------------------


class _GameCommandPayload(BaseModel):
    dry_run: bool = False


def _game_busy_response() -> JSONResponse:
    return JSONResponse(
        status_code=409,
        content={
            "status": "busy",
            "code": "GAME_WORKER_BUSY",
            "message": "Worker is already running.",
        },
    )


def _game_no_worker_response() -> JSONResponse:
    return JSONResponse(
        status_code=409,
        content={
            "status": "error",
            "code": "GAME_NO_WORKER",
            "message": "No worker is running.",
        },
    )


def _game_step_failed_response(command: str, message: str) -> JSONResponse:
    return JSONResponse(
        status_code=500,
        content={
            "status": "error",
            "code": "GAME_STEP_FAILED",
            "command": command,
            "message": message,
        },
    )


def _make_step_config(dry_run: bool) -> WorkerConfig:
    return WorkerConfig(mode="once", dry_run=dry_run)


def _run_step_command(
    command: str,
    step_name: str,
    payload: _GameCommandPayload,
    connection: sqlite3.Connection,
    workflow_controller: Any,
) -> "dict[str, Any] | JSONResponse":
    result = workflow_controller.run_step(
        connection,
        step_name=step_name,
        config=_make_step_config(payload.dry_run),
    )
    if result["status"] == "rejected":
        return _game_busy_response()
    if result["status"] == "error":
        return _game_step_failed_response(command, result.get("error", "Unknown error"))
    return {
        "status": "accepted",
        "command": command,
        "dry_run": payload.dry_run,
        "result": result.get("result"),
    }


@router.post("/game/commands/scan", response_model=None)
def game_command_scan(
    payload: _GameCommandPayload,
    connection: sqlite3.Connection = Depends(get_db),
    workflow_controller: Any = Depends(get_workflow_controller),
    event_bus: EventBus = Depends(get_event_bus),
) -> "dict[str, Any] | JSONResponse":
    """Trigger a job-board scan (crawl_openings step)."""
    result = _run_step_command("scan", "crawl_openings", payload, connection, workflow_controller)
    if isinstance(result, dict):
        _emit_sync(event_bus, EventType.GAME_SCAN_STARTED, {"dry_run": payload.dry_run})
        _emit_sync(event_bus, EventType.GAME_SCAN_COMPLETED, {"dry_run": payload.dry_run, "result": result.get("result")})
        _emit_sync(event_bus, EventType.GAME_STATE_CHANGED, {"trigger": "scan"})
    return result


@router.post("/game/commands/qualify", response_model=None)
def game_command_qualify(
    payload: _GameCommandPayload,
    connection: sqlite3.Connection = Depends(get_db),
    workflow_controller: Any = Depends(get_workflow_controller),
    event_bus: EventBus = Depends(get_event_bus),
) -> "dict[str, Any] | JSONResponse":
    """Trigger a qualification pass (qualification step)."""
    result = _run_step_command("qualify", "qualification", payload, connection, workflow_controller)
    if isinstance(result, dict):
        _emit_sync(event_bus, EventType.GAME_OPPORTUNITY_FOUND, {"dry_run": payload.dry_run, "result": result.get("result")})
        _emit_sync(event_bus, EventType.GAME_STATE_CHANGED, {"trigger": "qualify"})
    return result


@router.post("/game/commands/build-drafts", response_model=None)
def game_command_build_drafts(
    payload: _GameCommandPayload,
    connection: sqlite3.Connection = Depends(get_db),
    workflow_controller: Any = Depends(get_workflow_controller),
    event_bus: EventBus = Depends(get_event_bus),
) -> "dict[str, Any] | JSONResponse":
    """Trigger draft generation (candidate_generation step)."""
    result = _run_step_command("build-drafts", "candidate_generation", payload, connection, workflow_controller)
    if isinstance(result, dict):
        _emit_sync(event_bus, EventType.GAME_DRAFT_CREATED, {"dry_run": payload.dry_run, "result": result.get("result")})
        _emit_sync(event_bus, EventType.GAME_STATE_CHANGED, {"trigger": "build-drafts"})
    return result


@router.post("/game/commands/pause", response_model=None)
def game_command_pause(
    workflow_controller: Any = Depends(get_workflow_controller),
    event_bus: EventBus = Depends(get_event_bus),
) -> "dict[str, Any] | JSONResponse":
    """Request the running worker to pause gracefully."""
    result = workflow_controller.pause()
    if result["status"] == "no_worker":
        return _game_no_worker_response()
    _emit_sync(event_bus, EventType.GAME_STATE_CHANGED, {"trigger": "pause"})
    return {"status": "accepted", "command": "pause"}


@router.post("/game/commands/resume", response_model=None)
def game_command_resume(
    payload: _GameCommandPayload,
    workflow_controller: Any = Depends(get_workflow_controller),
    event_bus: EventBus = Depends(get_event_bus),
) -> "dict[str, Any] | JSONResponse":
    """Resume (re-start) the worker in once mode."""
    config = WorkerConfig(mode="once", dry_run=payload.dry_run)
    result = workflow_controller.start(config)
    if result["status"] == "rejected":
        return _game_busy_response()
    _emit_sync(event_bus, EventType.GAME_STATE_CHANGED, {"trigger": "resume"})
    return {"status": "accepted", "command": "resume", "dry_run": payload.dry_run}


# ---------------------------------------------------------------------------
# Game state snapshot
# ---------------------------------------------------------------------------


@router.get("/game/state")
def get_game_state(
    connection: sqlite3.Connection = Depends(get_db),
    runtime_config: Any = Depends(get_runtime_config),
) -> dict[str, Any]:
    """Return a compact read-only snapshot of local state for the Godot client."""
    profile = get_profile(connection) or UserProfileRecord()

    player = _player_readiness(profile)
    building = _building_state(runtime_config)
    workflow = _workflow_snapshot(connection)
    opportunities = _opportunities_snapshot(connection)
    applications = _applications_snapshot(connection)
    sources = _sources_snapshot(connection)
    notifications = _notifications_snapshot(connection)
    degraded = _is_degraded(player, workflow, sources)

    return {
        "player": player,
        "building": building,
        "workflow": workflow,
        "opportunities": opportunities,
        "applications": applications,
        "sources": sources,
        "notifications": notifications,
        "degraded": degraded,
    }
