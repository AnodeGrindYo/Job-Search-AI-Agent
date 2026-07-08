"""Game state snapshot API.

GET /api/v1/game/state

Returns a compact, read-only JSON snapshot of the local backend state,
translated to game-readable concepts for the Godot client.

This endpoint never triggers workflows or writes to the database.
"""

from __future__ import annotations

import asyncio
import json
import sqlite3
from pathlib import Path
from typing import Any, Literal

from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict

from app.auth.session import AuthUser, get_current_user
from app.cv_profile import get_cv_profile
from app.qualification.profile import UserProfileRecord, get_profile
from app.server.dependencies import get_db, get_event_bus, get_runtime_config, get_workflow_controller
from app.server.routes.openings import _list_openings
from app.server.services import EventBus
from app.server.services.live_action_safety import require_automation_consent
from app.server.websocket.events import EventType
from app.workers.continuous import WorkerConfig, is_stop_requested, read_lock

router = APIRouter(tags=["game"], dependencies=[Depends(get_current_user)])

# Profile fields that determine player readiness
_IDENTITY_FIELDS = ("first_name", "last_name", "email", "phone")
_PREFERENCE_FIELDS = ("onsite_zones", "remote_level", "skills_required")
_GAME_PREFERENCES_FILENAME = "game_preferences.json"
_GAME_PREFERENCES_DIRNAME = "game_preferences"

_DEFAULT_SESSION_PREFERENCES: dict[str, Any] = {
    "first_launch": True,
    "mode": "demo",
}
_DEFAULT_CONSENT_PREFERENCES: dict[str, Any] = {
    "automation_permission": False,
    "send_permission": False,
    "real_data_permission": False,
}


def _emit_sync(event_bus: EventBus, event_type: EventType, data: dict[str, Any]) -> None:
    """Emit a game event from a synchronous route handler via a transient event loop."""
    asyncio.run(event_bus.emit(event_type, data))


def _legacy_game_preferences_path(runtime_config: Any) -> Path:
    return Path(runtime_config.paths.data_dir) / _GAME_PREFERENCES_FILENAME


def _game_preferences_path(runtime_config: Any, *, user_id: int = 1) -> Path:
    return (
        Path(runtime_config.paths.data_dir)
        / _GAME_PREFERENCES_DIRNAME
        / f"user_{user_id}.json"
    )


def _default_game_preferences() -> dict[str, Any]:
    return {
        "session": dict(_DEFAULT_SESSION_PREFERENCES),
        "consent": dict(_DEFAULT_CONSENT_PREFERENCES),
    }


def _read_game_preferences(runtime_config: Any, *, user_id: int = 1) -> dict[str, Any]:
    path = _game_preferences_path(runtime_config, user_id=user_id)
    legacy_path = _legacy_game_preferences_path(runtime_config)
    defaults = _default_game_preferences()
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        if user_id != 1:
            return defaults
        try:
            raw = json.loads(legacy_path.read_text(encoding="utf-8"))
        except (FileNotFoundError, json.JSONDecodeError, OSError):
            return defaults
    except (FileNotFoundError, json.JSONDecodeError, OSError):
        return defaults
    if not isinstance(raw, dict):
        return defaults

    session = raw.get("session")
    consent = raw.get("consent")
    if isinstance(session, dict):
        defaults["session"].update(
            {
                key: value
                for key, value in session.items()
                if key in _DEFAULT_SESSION_PREFERENCES
            }
        )
    if isinstance(consent, dict):
        defaults["consent"].update(
            {
                key: value
                for key, value in consent.items()
                if key in _DEFAULT_CONSENT_PREFERENCES
            }
        )
    if defaults["session"]["mode"] not in {"demo", "real"}:
        defaults["session"]["mode"] = "demo"
    for key in _DEFAULT_CONSENT_PREFERENCES:
        defaults["consent"][key] = bool(defaults["consent"][key])
    defaults["session"]["first_launch"] = bool(defaults["session"]["first_launch"])
    if not defaults["consent"]["automation_permission"]:
        defaults["consent"]["send_permission"] = False
    return defaults


def _write_game_preferences(
    runtime_config: Any,
    preferences: dict[str, Any],
    *,
    user_id: int = 1,
) -> None:
    path = _game_preferences_path(runtime_config, user_id=user_id)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(preferences, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )


def _serialize_game_session(
    runtime_config: Any,
    preferences: dict[str, Any],
    *,
    user_id: int = 1,
) -> dict[str, Any]:
    session = preferences["session"]
    consent = preferences["consent"]
    return {
        "first_launch": bool(session["first_launch"]),
        "mode": session["mode"],
        "demo_mode": session["mode"] == "demo",
        "real_mode": session["mode"] == "real",
        "automation_permission": bool(consent["automation_permission"]),
        "send_permission": bool(consent["send_permission"]),
        "real_data_permission": bool(consent["real_data_permission"]),
        "local_data": {
            "visible": True,
            "data_dir": str(runtime_config.paths.data_dir),
            "preferences_path": str(_game_preferences_path(runtime_config, user_id=user_id)),
        },
        "game_preferences_reset_available": True,
    }


def _serialize_game_consent(preferences: dict[str, Any]) -> dict[str, Any]:
    consent = preferences["consent"]
    return {
        "automation_permission": bool(consent["automation_permission"]),
        "send_permission": bool(consent["send_permission"]),
        "real_data_permission": bool(consent["real_data_permission"]),
        "send_requires_explicit_consent": True,
        "automation_requires_explicit_consent": True,
    }


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _player_readiness(profile: UserProfileRecord, cv_profile: Any | None = None) -> dict[str, Any]:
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
    has_cv_roles = bool(getattr(cv_profile, "target_roles", None))
    has_cv_skills = bool(getattr(cv_profile, "core_skills", None))
    has_locations = bool(profile.onsite_zones)
    has_remote_policy = bool(profile.remote_level and profile.remote_level != "any")
    has_mission_profile = bool(has_cv_roles and (has_locations or has_remote_policy) and (has_skills or has_cv_skills))
    if has_mission_profile:
        completeness = max(completeness, 0.75)

    if has_name and has_email and (has_skills or has_cv_skills):
        status = "ready"
    elif has_mission_profile or has_name or has_email:
        status = "partial"
    else:
        status = "empty"

    return {
        "status": status,
        "completeness": completeness,
        "has_name": has_name,
        "has_email": has_email,
        "has_skills": has_skills,
        "has_target_roles": has_cv_roles,
        "has_mission_profile": has_mission_profile,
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


def _workflow_snapshot(connection: sqlite3.Connection, *, user_id: int) -> dict[str, Any]:
    """Return last completed workflow run summary and current active step."""
    last_run_row = connection.execute(
        """
        SELECT id, status, started_at, finished_at
        FROM workflow_runs
        WHERE user_id = ?
        ORDER BY id DESC
        LIMIT 1;
        """,
        (user_id,),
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

    total_row = connection.execute(
        "SELECT COUNT(*) FROM workflow_runs WHERE user_id = ?;",
        (user_id,),
    ).fetchone()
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


def _opportunities_snapshot(
    connection: sqlite3.Connection,
    *,
    user_id: int,
    profile_ready: bool,
) -> dict[str, Any]:
    """Map profile-scoped openings to quest-board concept."""
    if not profile_ready:
        return {
            "quest_board_count": 0,
            "total_openings": 0,
        }

    _, qualified = _list_openings(
        connection,
        user_id=user_id,
        company_id=None,
        remote_type=None,
        contract_type=None,
        min_relevance=None,
        status="qualified",
        search=None,
        sort="relevance_score",
        order="desc",
        limit=1,
        offset=0,
    )
    _, total = _list_openings(
        connection,
        user_id=user_id,
        company_id=None,
        remote_type=None,
        contract_type=None,
        min_relevance=None,
        status=None,
        search=None,
        sort="relevance_score",
        order="desc",
        limit=1,
        offset=0,
    )

    return {
        "quest_board_count": qualified,
        "total_openings": total,
    }


def _applications_snapshot(connection: sqlite3.Connection, *, user_id: int) -> dict[str, Any]:
    """Map application statuses to forge/campaign/journal concepts."""
    rows = connection.execute(
        "SELECT status, COUNT(*) FROM applications WHERE user_id = ? GROUP BY status;",
        (user_id,),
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


def _notifications_snapshot(connection: sqlite3.Connection, *, user_id: int) -> dict[str, Any]:
    """Surface due followups as game notifications."""
    due_followup_row = connection.execute(
        """
        SELECT COUNT(*)
        FROM applications
        WHERE user_id = ?
          AND next_followup_at IS NOT NULL
          AND followup_count < 2
          AND status IN ('sent', 'submitted', 'applied');
        """,
        (user_id,),
    ).fetchone()
    due_followups = int(due_followup_row[0]) if due_followup_row else 0

    sent_followups_row = connection.execute(
        """
        SELECT COUNT(*)
        FROM application_followup_attempts afa
        INNER JOIN applications a ON a.id = afa.application_id
        WHERE a.user_id = ? AND afa.status = 'sent';
        """,
        (user_id,),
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


class _GameSessionPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    first_launch: bool | None = None
    mode: Literal["demo", "real"] | None = None
    reset_game_preferences: bool = False


class _GameConsentPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    automation_permission: bool | None = None
    send_permission: bool | None = None
    real_data_permission: bool | None = None


def _invalid_game_consent_response(message: str) -> JSONResponse:
    return JSONResponse(
        status_code=400,
        content={
            "status": "error",
            "code": "INVALID_GAME_CONSENT",
            "message": message,
        },
    )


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


# ---------------------------------------------------------------------------
# Game session and consent
# ---------------------------------------------------------------------------


@router.get("/game/session")
def get_game_session(
    runtime_config: Any = Depends(get_runtime_config),
    current_user: AuthUser = Depends(get_current_user),
) -> dict[str, Any]:
    """Return local game session preferences and visibility metadata."""
    preferences = _read_game_preferences(runtime_config, user_id=current_user.id)
    return _serialize_game_session(
        runtime_config,
        preferences,
        user_id=current_user.id,
    )


@router.put("/game/session", response_model=None)
def put_game_session(
    payload: _GameSessionPayload,
    runtime_config: Any = Depends(get_runtime_config),
    event_bus: EventBus = Depends(get_event_bus),
    current_user: AuthUser = Depends(get_current_user),
) -> dict[str, Any]:
    """Update or reset game-only session preferences without mutating core data."""
    if payload.reset_game_preferences:
        preferences = _default_game_preferences()
    else:
        preferences = _read_game_preferences(runtime_config, user_id=current_user.id)
    if payload.first_launch is not None:
        preferences["session"]["first_launch"] = payload.first_launch
    if payload.mode is not None:
        preferences["session"]["mode"] = payload.mode
    _write_game_preferences(runtime_config, preferences, user_id=current_user.id)
    _emit_sync(
        event_bus,
        EventType.GAME_STATE_CHANGED,
        {"trigger": "session", "user_id": current_user.id},
    )
    return _serialize_game_session(
        runtime_config,
        preferences,
        user_id=current_user.id,
    )


@router.get("/game/consent")
def get_game_consent(
    runtime_config: Any = Depends(get_runtime_config),
    current_user: AuthUser = Depends(get_current_user),
) -> dict[str, Any]:
    """Return explicit local permissions required by a packaged game client."""
    preferences = _read_game_preferences(runtime_config, user_id=current_user.id)
    return _serialize_game_consent(preferences)


@router.put("/game/consent", response_model=None)
def put_game_consent(
    payload: _GameConsentPayload,
    runtime_config: Any = Depends(get_runtime_config),
    event_bus: EventBus = Depends(get_event_bus),
    current_user: AuthUser = Depends(get_current_user),
) -> dict[str, Any] | JSONResponse:
    """Update explicit consent flags for automation and real sending."""
    preferences = _read_game_preferences(runtime_config, user_id=current_user.id)
    consent = preferences["consent"]

    if payload.automation_permission is not None:
        consent["automation_permission"] = payload.automation_permission
        if not payload.automation_permission:
            consent["send_permission"] = False
    if payload.real_data_permission is not None:
        consent["real_data_permission"] = payload.real_data_permission
    if payload.send_permission is not None:
        if payload.send_permission and not consent["automation_permission"]:
            return _invalid_game_consent_response(
                "send_permission requires automation_permission."
            )
        consent["send_permission"] = payload.send_permission

    _write_game_preferences(runtime_config, preferences, user_id=current_user.id)
    _emit_sync(
        event_bus,
        EventType.GAME_STATE_CHANGED,
        {"trigger": "consent", "user_id": current_user.id},
    )
    return _serialize_game_consent(preferences)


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
    runtime_config: Any = Depends(get_runtime_config),
    current_user: AuthUser = Depends(get_current_user),
) -> "dict[str, Any] | JSONResponse":
    """Trigger a job-board scan (crawl_openings step)."""
    require_automation_consent(
        runtime_config,
        user_id=current_user.id,
        dry_run=payload.dry_run,
        connection=connection,
        action_type="game_command_scan",
        target_type="game_command",
        target_id="scan",
        metadata={"route": "game.commands.scan"},
    )
    result = _run_step_command("scan", "crawl_openings", payload, connection, workflow_controller)
    if isinstance(result, dict):
        _emit_sync(event_bus, EventType.GAME_SCAN_STARTED, {"dry_run": payload.dry_run, "user_id": current_user.id})
        _emit_sync(event_bus, EventType.GAME_SCAN_COMPLETED, {"dry_run": payload.dry_run, "result": result.get("result"), "user_id": current_user.id})
        _emit_sync(event_bus, EventType.GAME_STATE_CHANGED, {"trigger": "scan", "user_id": current_user.id})
    return result


@router.post("/game/commands/qualify", response_model=None)
def game_command_qualify(
    payload: _GameCommandPayload,
    connection: sqlite3.Connection = Depends(get_db),
    workflow_controller: Any = Depends(get_workflow_controller),
    event_bus: EventBus = Depends(get_event_bus),
    runtime_config: Any = Depends(get_runtime_config),
    current_user: AuthUser = Depends(get_current_user),
) -> "dict[str, Any] | JSONResponse":
    """Trigger a qualification pass (qualification step)."""
    require_automation_consent(
        runtime_config,
        user_id=current_user.id,
        dry_run=payload.dry_run,
        connection=connection,
        action_type="game_command_qualify",
        target_type="game_command",
        target_id="qualify",
        metadata={"route": "game.commands.qualify"},
    )
    result = _run_step_command("qualify", "qualification", payload, connection, workflow_controller)
    if isinstance(result, dict):
        _emit_sync(event_bus, EventType.GAME_OPPORTUNITY_FOUND, {"dry_run": payload.dry_run, "result": result.get("result"), "user_id": current_user.id})
        _emit_sync(event_bus, EventType.GAME_STATE_CHANGED, {"trigger": "qualify", "user_id": current_user.id})
    return result


@router.post("/game/commands/build-drafts", response_model=None)
def game_command_build_drafts(
    payload: _GameCommandPayload,
    connection: sqlite3.Connection = Depends(get_db),
    workflow_controller: Any = Depends(get_workflow_controller),
    event_bus: EventBus = Depends(get_event_bus),
    runtime_config: Any = Depends(get_runtime_config),
    current_user: AuthUser = Depends(get_current_user),
) -> "dict[str, Any] | JSONResponse":
    """Trigger draft generation (candidate_generation step)."""
    require_automation_consent(
        runtime_config,
        user_id=current_user.id,
        dry_run=payload.dry_run,
        connection=connection,
        action_type="game_command_build_drafts",
        target_type="game_command",
        target_id="build-drafts",
        metadata={"route": "game.commands.build_drafts"},
    )
    result = _run_step_command("build-drafts", "candidate_generation", payload, connection, workflow_controller)
    if isinstance(result, dict):
        _emit_sync(event_bus, EventType.GAME_DRAFT_CREATED, {"dry_run": payload.dry_run, "result": result.get("result"), "user_id": current_user.id})
        _emit_sync(event_bus, EventType.GAME_STATE_CHANGED, {"trigger": "build-drafts", "user_id": current_user.id})
    return result


@router.post("/game/commands/pause", response_model=None)
def game_command_pause(
    workflow_controller: Any = Depends(get_workflow_controller),
    event_bus: EventBus = Depends(get_event_bus),
    current_user: AuthUser = Depends(get_current_user),
) -> "dict[str, Any] | JSONResponse":
    """Request the running worker to pause gracefully."""
    result = workflow_controller.pause()
    if result["status"] == "no_worker":
        return _game_no_worker_response()
    _emit_sync(event_bus, EventType.GAME_STATE_CHANGED, {"trigger": "pause", "user_id": current_user.id})
    return {"status": "accepted", "command": "pause"}


@router.post("/game/commands/resume", response_model=None)
def game_command_resume(
    payload: _GameCommandPayload,
    connection: sqlite3.Connection = Depends(get_db),
    workflow_controller: Any = Depends(get_workflow_controller),
    event_bus: EventBus = Depends(get_event_bus),
    runtime_config: Any = Depends(get_runtime_config),
    current_user: AuthUser = Depends(get_current_user),
) -> "dict[str, Any] | JSONResponse":
    """Resume (re-start) the worker in once mode."""
    require_automation_consent(
        runtime_config,
        user_id=current_user.id,
        dry_run=payload.dry_run,
        connection=connection,
        action_type="game_command_resume",
        target_type="game_command",
        target_id="resume",
        metadata={"route": "game.commands.resume"},
    )
    config = WorkerConfig(mode="once", dry_run=payload.dry_run)
    result = workflow_controller.start(config)
    if result["status"] == "rejected":
        return _game_busy_response()
    _emit_sync(event_bus, EventType.GAME_STATE_CHANGED, {"trigger": "resume", "user_id": current_user.id})
    return {"status": "accepted", "command": "resume", "dry_run": payload.dry_run}


# ---------------------------------------------------------------------------
# Game state snapshot
# ---------------------------------------------------------------------------


@router.get("/game/state")
def get_game_state(
    connection: sqlite3.Connection = Depends(get_db),
    runtime_config: Any = Depends(get_runtime_config),
    current_user: AuthUser = Depends(get_current_user),
) -> dict[str, Any]:
    """Return a compact read-only snapshot of local state for the Godot client."""
    profile = get_profile(connection, user_id=current_user.id) or UserProfileRecord(
        user_id=current_user.id,
    )
    cv_profile = get_cv_profile(connection, user_id=current_user.id)

    player = _player_readiness(profile, cv_profile)
    profile_ready = bool(player.get("has_mission_profile") or player.get("has_skills"))
    building = _building_state(runtime_config)
    workflow = _workflow_snapshot(connection, user_id=current_user.id)
    opportunities = _opportunities_snapshot(
        connection,
        user_id=current_user.id,
        profile_ready=profile_ready,
    )
    applications = _applications_snapshot(connection, user_id=current_user.id)
    sources = _sources_snapshot(connection)
    notifications = _notifications_snapshot(connection, user_id=current_user.id)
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
