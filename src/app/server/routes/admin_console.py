"""Operator/admin console routes for FastJobCrawler beta (INIT-0138).

All routes require is_admin=True (enforced by require_admin dependency).
Every admin action is audit-logged to diagnostics_log.
No raw CV/application content is exposed.

Routes:
  GET  /admin/console/health        - server health + recent errors
  GET  /admin/console/users         - list beta users (sanitized)
  GET  /admin/console/bug-reports   - list open bug reports
  GET  /admin/console/diagnostics   - recent sanitized log events
  GET  /admin/console/funnel        - product funnel metrics
  POST /admin/console/users/{id}/disable         - disable user account
  POST /admin/console/users/{id}/enable          - re-enable user account
  POST /admin/console/users/{id}/revoke-sessions - revoke all sessions
  GET  /admin/console/export-diagnostics         - download sanitized dump
"""

from __future__ import annotations

import json
from datetime import datetime, timezone

import sqlite3

from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel, ConfigDict, Field

from app.auth.session import AuthUser, require_admin
from app.server.dependencies import get_db
from app.db.persistence.users import (
    create_session,
    get_session_by_id,
    get_user_by_id,
    list_user_sessions,
    list_users,
    revoke_all_user_sessions,
    revoke_session,
    update_user,
)
from app.observability.bug_report import (
    ensure_bug_reports_table,
    list_bug_reports,
)
from app.observability.diagnostics import (
    DiagEvent,
    ensure_diagnostics_table,
    list_recent_events,
    log_event,
)
from app.observability.telemetry import (
    list_event_counts,
    list_recent_telemetry_events,
    query_behavior_summary,
    query_funnel_metrics,
)
from app.usage.ledger import summarize_usage_for_user
from app.security.gdpr import purge_user_workspace_data

router = APIRouter(prefix="/admin/console", tags=["admin-console"])


class AdminUserUpdatePayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    email: str | None = Field(default=None, min_length=3, max_length=320)
    display_name: str | None = Field(default=None, min_length=1, max_length=160)
    status: str | None = Field(default=None, pattern="^(active|suspended|pending)$")
    is_admin: bool | None = None
    account_kind: str | None = Field(default=None, min_length=1, max_length=80)


class AdminCreateSessionPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    label: str | None = Field(default="admin-created", max_length=120)
    expires_at: str | None = Field(default=None, max_length=80)


class AdminWorkspacePurgePayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    confirm: bool = False


# ---------------------------------------------------------------------------
# Audit helper
# ---------------------------------------------------------------------------

def _audit(
    connection,
    admin: AuthUser,
    action: str,
    detail: dict | None = None,
    status: str = "ok",
) -> None:
    """Audit-log an admin action to diagnostics."""
    log_event(
        connection,
        DiagEvent(
            event_type="auth_event",
            level="info",
            route=f"/admin/console/{action}",
            user_id=admin.id,
            status=status,
            detail={
                "admin_action": action,
                "admin_user_id": admin.id,
                **(detail or {}),
            },
        ),
        auto_create_table=True,
    )
    connection.commit()


# ---------------------------------------------------------------------------
# Health
# ---------------------------------------------------------------------------

@router.get("/health")
def admin_health(
    request: Request,
    connection: sqlite3.Connection = Depends(get_db),
    admin: AuthUser = Depends(require_admin),
) -> dict:
    """Sanitized server health: schema version, recent errors, uptime."""
    # connection is injected via Depends(get_db)

    from app.db.bootstrap import SCHEMA_VERSION
    import sys

    recent_errors: list[dict] = []
    diagnostics_log_path = getattr(request.app.state, "diagnostics_log_path", None)
    if connection is not None:
        ensure_diagnostics_table(connection)
        recent_errors = list_recent_events(
            connection, level="error", limit=10
        )
        _audit(connection, admin, "health_check")

    return {
        "status": "ok",
        "schema_version": SCHEMA_VERSION,
        "python_version": sys.version.split()[0],
        "admin_user": admin.email,
        "diagnostics_log_path": str(diagnostics_log_path) if diagnostics_log_path else None,
        "recent_errors_count": len(recent_errors),
        "recent_errors": [
            {
                "id": e["id"],
                "event_type": e["event_type"],
                "route": e["route"],
                "error_class": e["error_class"],
                "error_summary": e["error_summary"],
                "created_at": e["created_at"],
            }
            for e in recent_errors
        ],
    }


# ---------------------------------------------------------------------------
# Users
# ---------------------------------------------------------------------------

@router.get("/users")
def admin_list_users(
    request: Request,
    connection: sqlite3.Connection = Depends(get_db),
    admin: AuthUser = Depends(require_admin),
) -> list[dict]:
    """List all beta users (sanitized — no raw profile/CV content)."""
    # connection is injected via Depends(get_db)
    if connection is None:
        raise HTTPException(status_code=503, detail="Database unavailable")

    _audit(connection, admin, "list_users")

    users = list_users(connection)
    return [
        {
            "user_id": u.id,
            "email": u.email,
            "display_name": u.display_name,
            "status": u.status,
            "is_admin": u.is_admin,
            "account_kind": u.account_kind,
            "created_at": u.created_at,
            "updated_at": u.updated_at,
            "sessions_count": len(list_user_sessions(connection, u.id)),
        }
        for u in users
    ]


@router.patch("/users/{user_id}", status_code=200)
def admin_update_user(
    user_id: int,
    payload: AdminUserUpdatePayload,
    request: Request,
    connection: sqlite3.Connection = Depends(get_db),
    admin: AuthUser = Depends(require_admin),
) -> dict:
    """Update account metadata needed for beta-user administration."""
    if connection is None:
        raise HTTPException(status_code=503, detail="Database unavailable")

    existing = get_user_by_id(connection, user_id)
    if existing is None:
        raise HTTPException(status_code=404, detail=f"User {user_id} not found")
    if user_id == admin.id and payload.status == "suspended":
        raise HTTPException(status_code=400, detail="Cannot suspend your own account")
    if user_id == admin.id and payload.is_admin is False:
        raise HTTPException(status_code=400, detail="Cannot remove your own admin role")

    try:
        user = update_user(
            connection,
            user_id,
            email=payload.email,
            display_name=payload.display_name,
            status=payload.status,
            is_admin=payload.is_admin,
            account_kind=payload.account_kind,
        )
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    connection.commit()
    _audit(
        connection,
        admin,
        "update_user",
        {
            "target_user_id": user_id,
            "updated_fields": sorted(payload.model_dump(exclude_none=True).keys()),
        },
    )
    return {
        "user_id": user.id,
        "email": user.email,
        "display_name": user.display_name,
        "status": user.status,
        "is_admin": user.is_admin,
        "account_kind": user.account_kind,
        "created_at": user.created_at,
        "updated_at": user.updated_at,
    }


@router.post("/users/{user_id}/disable", status_code=200)
def admin_disable_user(
    user_id: int,
    request: Request,
    connection: sqlite3.Connection = Depends(get_db),
    admin: AuthUser = Depends(require_admin),
) -> dict:
    """Disable a beta user account and revoke all their sessions."""
    # connection is injected via Depends(get_db)
    if connection is None:
        raise HTTPException(status_code=503, detail="Database unavailable")

    if user_id == admin.id:
        raise HTTPException(status_code=400, detail="Cannot disable your own account")

    user = get_user_by_id(connection, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail=f"User {user_id} not found")

    now = datetime.now(timezone.utc).isoformat()
    connection.execute(
        "UPDATE users SET status = 'suspended', updated_at = ? WHERE id = ?;",
        (now, user_id),
    )
    revoke_all_user_sessions(connection, user_id)

    _audit(connection, admin, "disable_user", {"target_user_id": user_id, "target_status": "suspended"})

    return {
        "user_id": user_id,
        "status": "suspended",
        "sessions_revoked": True,
        "acted_by": admin.id,
    }


@router.post("/users/{user_id}/enable", status_code=200)
def admin_enable_user(
    user_id: int,
    request: Request,
    connection: sqlite3.Connection = Depends(get_db),
    admin: AuthUser = Depends(require_admin),
) -> dict:
    """Re-enable a suspended beta user account."""
    # connection is injected via Depends(get_db)
    if connection is None:
        raise HTTPException(status_code=503, detail="Database unavailable")

    user = get_user_by_id(connection, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail=f"User {user_id} not found")

    now = datetime.now(timezone.utc).isoformat()
    connection.execute(
        "UPDATE users SET status = 'active', updated_at = ? WHERE id = ?;",
        (now, user_id),
    )
    _audit(connection, admin, "enable_user", {"target_user_id": user_id, "target_status": "active"})

    return {"user_id": user_id, "status": "active", "acted_by": admin.id}


@router.post("/users/{user_id}/revoke-sessions", status_code=200)
def admin_revoke_user_sessions(
    user_id: int,
    request: Request,
    connection: sqlite3.Connection = Depends(get_db),
    admin: AuthUser = Depends(require_admin),
) -> dict:
    """Revoke all sessions for a user (forces re-login)."""
    # connection is injected via Depends(get_db)
    if connection is None:
        raise HTTPException(status_code=503, detail="Database unavailable")

    revoke_all_user_sessions(connection, user_id)
    _audit(connection, admin, "revoke_sessions", {"target_user_id": user_id})

    return {"user_id": user_id, "sessions_revoked": True, "acted_by": admin.id}


@router.get("/users/{user_id}/sessions")
def admin_list_user_sessions(
    user_id: int,
    request: Request,
    connection: sqlite3.Connection = Depends(get_db),
    admin: AuthUser = Depends(require_admin),
) -> dict:
    """List hashed session metadata for one account. Raw tokens are never exposed."""
    if connection is None:
        raise HTTPException(status_code=503, detail="Database unavailable")

    user = get_user_by_id(connection, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail=f"User {user_id} not found")

    _audit(connection, admin, "list_user_sessions", {"target_user_id": user_id})
    sessions = list_user_sessions(connection, user_id)
    return {
        "user_id": user_id,
        "sessions": [
            {
                "session_id": session.id,
                "label": session.label,
                "expires_at": session.expires_at,
                "revoked": session.revoked,
                "created_at": session.created_at,
                "token_fingerprint": session.token_hash[:12],
            }
            for session in sessions
        ],
        "privacy_note": "Only token hashes/fingerprints are stored; raw tokens cannot be retrieved.",
    }


@router.post("/users/{user_id}/sessions", status_code=201)
def admin_create_user_session(
    user_id: int,
    payload: AdminCreateSessionPayload,
    request: Request,
    connection: sqlite3.Connection = Depends(get_db),
    admin: AuthUser = Depends(require_admin),
) -> dict:
    """Create a user access token and return the raw token once."""
    if connection is None:
        raise HTTPException(status_code=503, detail="Database unavailable")

    user = get_user_by_id(connection, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail=f"User {user_id} not found")
    if user.status != "active":
        raise HTTPException(status_code=403, detail=f"User account is not active: {user_id}")

    raw_token, session = create_session(
        connection,
        user_id,
        label=payload.label or "admin-created",
        expires_at=payload.expires_at,
    )
    connection.commit()
    _audit(
        connection,
        admin,
        "create_user_session",
        {"target_user_id": user_id, "session_id": session.id},
    )
    return {
        "token": raw_token,
        "session_id": session.id,
        "user_id": user_id,
        "label": session.label,
        "expires_at": session.expires_at,
        "created_at": session.created_at,
        "warning": "Store this token securely; it cannot be retrieved again.",
    }


@router.post("/users/{user_id}/sessions/{session_id}/revoke", status_code=200)
def admin_revoke_single_user_session(
    user_id: int,
    session_id: int,
    request: Request,
    connection: sqlite3.Connection = Depends(get_db),
    admin: AuthUser = Depends(require_admin),
) -> dict:
    """Revoke one user session by id."""
    if connection is None:
        raise HTTPException(status_code=503, detail="Database unavailable")

    session = get_session_by_id(connection, session_id)
    if session is None or session.user_id != user_id:
        raise HTTPException(status_code=404, detail=f"Session {session_id} not found for user {user_id}")
    revoke_session(connection, session_id)
    connection.commit()
    _audit(
        connection,
        admin,
        "revoke_user_session",
        {"target_user_id": user_id, "session_id": session_id},
    )
    return {"user_id": user_id, "session_id": session_id, "revoked": True}


@router.get("/users/{user_id}/data-inventory")
def admin_user_data_inventory(
    user_id: int,
    request: Request,
    connection: sqlite3.Connection = Depends(get_db),
    admin: AuthUser = Depends(require_admin),
) -> dict:
    """Count user-owned rows by table without exposing row content."""
    if connection is None:
        raise HTTPException(status_code=503, detail="Database unavailable")
    user = get_user_by_id(connection, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail=f"User {user_id} not found")

    tables: list[dict] = []
    for (table_name,) in connection.execute(
        """
        SELECT name FROM sqlite_master
        WHERE type = 'table' AND name NOT LIKE 'sqlite_%'
        ORDER BY name ASC;
        """
    ).fetchall():
        columns = connection.execute(f'PRAGMA table_info("{table_name}");').fetchall()
        if not any(column[1] == "user_id" for column in columns):
            continue
        row = connection.execute(
            f'SELECT COUNT(*) FROM "{table_name}" WHERE user_id = ?;',
            (user_id,),
        ).fetchone()
        tables.append({"table": table_name, "rows": int(row[0] if row else 0)})

    _audit(connection, admin, "view_user_data_inventory", {"target_user_id": user_id})
    return {
        "user_id": user_id,
        "tables": tables,
        "total_rows": sum(item["rows"] for item in tables),
        "privacy_note": "Inventory exposes counts only, not private row content.",
    }


@router.post("/users/{user_id}/purge-workspace", status_code=200)
def admin_purge_user_workspace(
    user_id: int,
    payload: AdminWorkspacePurgePayload,
    request: Request,
    connection: sqlite3.Connection = Depends(get_db),
    admin: AuthUser = Depends(require_admin),
) -> dict:
    """Delete one user's workspace data while preserving account and sessions."""
    if connection is None:
        raise HTTPException(status_code=503, detail="Database unavailable")
    if not payload.confirm:
        raise HTTPException(status_code=422, detail="confirm is required")
    if get_user_by_id(connection, user_id) is None:
        raise HTTPException(status_code=404, detail=f"User {user_id} not found")

    result = purge_user_workspace_data(connection, user_id, confirm=True)
    _audit(
        connection,
        admin,
        "purge_user_workspace",
        {"target_user_id": user_id, "rows_affected": result.rows_affected},
    )
    return {
        "user_id": user_id,
        "deleted_at": result.deleted_at,
        "tables": result.tables_cleared,
        "rows_affected": result.rows_affected,
        "preserved": ["users", "user_sessions"],
        "note": result.note,
    }


@router.get("/users/{user_id}/activity")
def admin_user_activity(
    user_id: int,
    request: Request,
    connection: sqlite3.Connection = Depends(get_db),
    admin: AuthUser = Depends(require_admin),
    since: str | None = None,
) -> dict:
    """Return sanitized per-user interaction and token-consumption metrics."""
    if connection is None:
        raise HTTPException(status_code=503, detail="Database unavailable")

    user = get_user_by_id(connection, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail=f"User {user_id} not found")

    _audit(
        connection,
        admin,
        "view_user_activity",
        {"target_user_id": user_id},
    )
    funnel = query_funnel_metrics(connection, since=since, user_id=user_id)
    return {
        "user": {
            "user_id": user.id,
            "display_name": user.display_name,
            "status": user.status,
            "is_admin": user.is_admin,
            "account_kind": user.account_kind,
            "created_at": user.created_at,
        },
        "funnel": {
            "onboarding_started": funnel.onboarding_started,
            "onboarding_completed": funnel.onboarding_completed,
            "profiles_saved": funnel.profiles_saved,
            "workflows_started": funnel.workflows_started,
            "workflows_completed": funnel.workflows_completed,
            "letters_generated": funnel.letters_generated,
            "sends_attempted": funnel.sends_attempted,
            "sends_succeeded": funnel.sends_succeeded,
            "errors_recorded": funnel.errors_recorded,
            "since": since or "all_time",
        },
        "event_counts": list_event_counts(connection, since=since, user_id=user_id),
        "behavior": query_behavior_summary(connection, since=since, user_id=user_id),
        "recent_events": list_recent_telemetry_events(
            connection,
            since=since,
            user_id=user_id,
            limit=50,
        ),
        "usage": summarize_usage_for_user(connection, user_id=user_id),
        "privacy_note": "No raw CV, letter body, token or secret is exposed.",
    }


# ---------------------------------------------------------------------------
# Bug reports
# ---------------------------------------------------------------------------

@router.get("/bug-reports")
def admin_list_bug_reports(
    request: Request,
    connection: sqlite3.Connection = Depends(get_db),
    admin: AuthUser = Depends(require_admin),
    status_filter: str | None = None,
    limit: int = 50,
) -> list[dict]:
    """List bug reports for operator triage."""
    # connection is injected via Depends(get_db)
    if connection is None:
        raise HTTPException(status_code=503, detail="Database unavailable")

    ensure_bug_reports_table(connection)
    _audit(connection, admin, "list_bug_reports")

    reports = list_bug_reports(
        connection,
        status=status_filter,
        limit=min(limit, 200),
    )
    return [
        {
            "id": r.id,
            "title": r.title,
            "severity": r.severity,
            "status": r.status,
            "route": r.route,
            "visible_error": r.visible_error,
            "correlation_id": r.correlation_id,
            "user_id": r.user_id,
            "created_at": r.created_at,
        }
        for r in reports
    ]


# ---------------------------------------------------------------------------
# Diagnostics
# ---------------------------------------------------------------------------

@router.get("/diagnostics")
def admin_diagnostics(
    request: Request,
    connection: sqlite3.Connection = Depends(get_db),
    admin: AuthUser = Depends(require_admin),
    level: str | None = None,
    event_type: str | None = None,
    limit: int = 100,
) -> list[dict]:
    """Recent sanitized diagnostic events (admin only)."""
    # connection is injected via Depends(get_db)
    if connection is None:
        raise HTTPException(status_code=503, detail="Database unavailable")

    ensure_diagnostics_table(connection)
    _audit(connection, admin, "view_diagnostics")

    events = list_recent_events(
        connection,
        level=level,
        event_type=event_type,
        limit=min(limit, 500),
    )
    return events


# ---------------------------------------------------------------------------
# Funnel metrics
# ---------------------------------------------------------------------------

@router.get("/funnel")
def admin_funnel_metrics(
    request: Request,
    connection: sqlite3.Connection = Depends(get_db),
    admin: AuthUser = Depends(require_admin),
    since: str | None = None,
) -> dict:
    """Aggregate product funnel metrics for operator review."""
    # connection is injected via Depends(get_db)
    if connection is None:
        raise HTTPException(status_code=503, detail="Database unavailable")

    ensure_diagnostics_table(connection)
    _audit(connection, admin, "view_funnel")

    metrics = query_funnel_metrics(connection, since=since)
    return {
        "onboarding_started": metrics.onboarding_started,
        "onboarding_completed": metrics.onboarding_completed,
        "profiles_saved": metrics.profiles_saved,
        "workflows_started": metrics.workflows_started,
        "workflows_completed": metrics.workflows_completed,
        "letters_generated": metrics.letters_generated,
        "sends_attempted": metrics.sends_attempted,
        "sends_succeeded": metrics.sends_succeeded,
        "errors_recorded": metrics.errors_recorded,
        "since": since or "all_time",
    }


@router.get("/behavior")
def admin_behavior_metrics(
    request: Request,
    connection: sqlite3.Connection = Depends(get_db),
    admin: AuthUser = Depends(require_admin),
    since: str | None = None,
    user_id: int | None = None,
    limit: int = 100,
) -> dict:
    """Aggregate UI behavior metrics and recent sanitized UI events."""
    if connection is None:
        raise HTTPException(status_code=503, detail="Database unavailable")

    ensure_diagnostics_table(connection)
    _audit(
        connection,
        admin,
        "view_behavior",
        {"target_user_id": user_id, "since": since or "all_time"},
    )
    return {
        "summary": query_behavior_summary(connection, since=since, user_id=user_id),
        "recent_events": list_recent_telemetry_events(
            connection,
            since=since,
            user_id=user_id,
            limit=limit,
        ),
        "privacy_note": "UI behavior events are local, consent-gated and contain no input values.",
    }


# ---------------------------------------------------------------------------
# Export diagnostics bundle
# ---------------------------------------------------------------------------

@router.get("/export-diagnostics")
def admin_export_diagnostics(
    request: Request,
    connection: sqlite3.Connection = Depends(get_db),
    admin: AuthUser = Depends(require_admin),
) -> dict:
    """Export a sanitized diagnostics bundle for Codex debugging."""
    # connection is injected via Depends(get_db)
    if connection is None:
        raise HTTPException(status_code=503, detail="Database unavailable")

    ensure_diagnostics_table(connection)
    ensure_bug_reports_table(connection)

    from app.db.bootstrap import SCHEMA_VERSION
    import sys

    events = list_recent_events(connection, limit=200)
    bug_reports = list_bug_reports(connection, limit=50)
    metrics = query_funnel_metrics(connection)
    diagnostics_log_path = getattr(request.app.state, "diagnostics_log_path", None)

    _audit(connection, admin, "export_diagnostics", {"events_count": len(events)})

    return {
        "exported_at": datetime.now(timezone.utc).isoformat(),
        "exported_by_admin_id": admin.id,
        "schema_version": SCHEMA_VERSION,
        "python_version": sys.version.split()[0],
        "summary": {
            "total_events": len(events),
            "total_bug_reports": len(bug_reports),
            "funnel": {
                "onboarding_completed": metrics.onboarding_completed,
                "workflows_started": metrics.workflows_started,
                "sends_attempted": metrics.sends_attempted,
            },
        },
        "diagnostics_log_path": str(diagnostics_log_path) if diagnostics_log_path else None,
        "recent_events": events[:100],
        "open_bug_reports": [
            {"id": r.id, "title": r.title, "severity": r.severity,
             "route": r.route, "created_at": r.created_at}
            for r in bug_reports if r.status == "open"
        ],
        "note": "All content sanitized — no raw CV, letter, token or PII data included.",
    }
