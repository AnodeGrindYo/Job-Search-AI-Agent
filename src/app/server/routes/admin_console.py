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

from app.auth.session import AuthUser, require_admin
from app.server.dependencies import get_db
from app.db.persistence.users import (
    get_user_by_id,
    list_users,
    revoke_all_user_sessions,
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

router = APIRouter(prefix="/admin/console", tags=["admin-console"])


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
            "display_name": u.display_name,
            "status": u.status,
            "is_admin": u.is_admin,
            "created_at": u.created_at,
            # email deliberately omitted — operator doesn't need it for monitoring
        }
        for u in users
    ]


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
