"""Auth routes for FastJobCrawler beta (INIT-0134).

GET  /auth/me           — resolve current user from Bearer token or local-dev mode
POST /auth/sessions     — create a session token (admin only in private beta)
DELETE /auth/sessions/current — revoke the current session
GET  /auth/onboarding   — return onboarding + automation gate for current user
"""

from __future__ import annotations

import os
import hmac
from datetime import datetime, timezone

import sqlite3

from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel, ConfigDict

from app.auth.session import AuthUser, get_current_user, require_admin
from app.server.dependencies import get_db
from app.db.persistence.users import (
    create_session,
    create_user,
    get_session_by_token,
    get_user_by_email,
    hash_token,
    list_users,
    revoke_session,
)
from app.onboarding.wizard import (
    check_automation_gate,
    get_onboarding_state,
)

router = APIRouter(prefix="/auth", tags=["auth"])
admin_auth_router = APIRouter(prefix="/admin/auth", tags=["admin-auth"])

_ADMIN_PASSWORD_ENV = "FASTJOBCRAWLER_ADMIN_PASSWORD"
_DEFAULT_ADMIN_PASSWORD = "JSUISPASLADMIN!"


class AdminPasswordLoginPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    password: str
    label: str = "admin-password-login"


# ---------------------------------------------------------------------------
# GET /auth/me
# ---------------------------------------------------------------------------

@router.get("/me")
def get_me(
    request: Request,
    connection: sqlite3.Connection = Depends(get_db),
    user: AuthUser = Depends(get_current_user),
) -> dict:
    """Return current authenticated user identity and connection mode."""
    return {
        "user_id": user.id,
        "email": user.email,
        "display_name": user.display_name,
        "is_admin": user.is_admin,
        "is_local_dev": user.is_local_dev,
        "auth_mode": "local_dev" if user.is_local_dev else "bearer_token",
        "onboarding_complete": None,
        "automation_allowed": None,
        "next_wizard_step": None,
        "profile_display_name": None,
        "consent_automation_send": None,
    }

    # connection is injected via Depends(get_db)

    # Onboarding gate (best-effort — no DB in some test contexts)
    onboarding_complete = None
    automation_allowed = None
    next_wizard_step = None
    profile_display_name = None
    consent_automation = None

    if connection is not None:
        try:
            ob_state = get_onboarding_state(connection, user.id)
            gate = check_automation_gate(ob_state)
            onboarding_complete = ob_state.is_complete
            automation_allowed = gate.allowed
            next_wizard_step = ob_state.next_step
            profile = ob_state.target_profile
            profile_display_name = (
                None if profile.is_compat_default else profile.display_name
            )
            consent_automation = ob_state.consent.consent_automation_send
        except Exception:
            pass

    return {
        "user_id": user.id,
        "email": user.email,
        "display_name": user.display_name,
        "is_admin": user.is_admin,
        "is_local_dev": user.is_local_dev,
        "auth_mode": "local_dev" if user.is_local_dev else "bearer_token",
        "onboarding_complete": onboarding_complete,
        "automation_allowed": automation_allowed,
        "next_wizard_step": next_wizard_step,
        "profile_display_name": profile_display_name,
        "consent_automation_send": consent_automation,
    }


# ---------------------------------------------------------------------------
# GET /auth/onboarding
# ---------------------------------------------------------------------------

@router.get("/onboarding")
def get_onboarding(
    request: Request,
    connection: sqlite3.Connection = Depends(get_db),
    user: AuthUser = Depends(get_current_user),
) -> dict:
    """Return detailed onboarding state and automation gate for current user."""
    # connection is injected via Depends(get_db)
    if connection is None:
        raise HTTPException(status_code=503, detail="Database unavailable")

    state = get_onboarding_state(connection, user.id)
    gate = check_automation_gate(state)

    profile = state.target_profile
    return {
        "user_id": user.id,
        "step_identity_done": state.step_identity_done,
        "step_profile_done": state.step_profile_done,
        "step_consent_done": state.step_consent_done,
        "is_complete": state.is_complete,
        "next_step": state.next_step,
        "wizard_completed_at": state.wizard_completed_at,
        "automation_gate": {
            "allowed": gate.allowed,
            "reason": gate.reason,
            "missing_steps": list(gate.missing_steps),
            "missing_consents": list(gate.missing_consents),
        },
        "profile": {
            "is_compat_default": profile.is_compat_default,
            "target_roles": list(profile.target_roles[:5]),
            "target_locations": list(profile.target_locations[:3]),
            "remote_policy": profile.remote_policy,
        },
        "consent": state.consent.to_dict(),
    }


# ---------------------------------------------------------------------------
# POST /admin/auth/password-login  (private beta bootstrap for admin UI)
# ---------------------------------------------------------------------------

@admin_auth_router.post("/password-login", status_code=201)
def create_admin_session_from_password(
    payload: AdminPasswordLoginPayload,
    request: Request,
    connection: sqlite3.Connection = Depends(get_db),
) -> dict:
    """Create an admin token from the configured private-beta admin password.

    The password is never stored. The returned bearer token is shown once and
    then only its SHA-256 hash remains in ``user_sessions``.
    """
    if connection is None:
        raise HTTPException(status_code=503, detail="Database unavailable")

    expected_password = os.environ.get(_ADMIN_PASSWORD_ENV, _DEFAULT_ADMIN_PASSWORD)
    if not hmac.compare_digest(payload.password, expected_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid admin password.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    admin_user = get_user_by_email(connection, "admin@fastjob.local")
    if admin_user is None or not admin_user.is_admin or admin_user.status != "active":
        raise HTTPException(
            status_code=503,
            detail="Admin account is not available.",
        )

    raw_token, session = create_session(
        connection,
        admin_user.id,
        label=(payload.label or "admin-password-login")[:120],
    )
    connection.commit()
    return {
        "token": raw_token,
        "session_id": session.id,
        "user_id": admin_user.id,
        "email": admin_user.email,
        "is_admin": True,
        "warning": "Store this token securely; it cannot be retrieved again.",
    }


# ---------------------------------------------------------------------------
# POST /auth/sessions  (admin only — private beta, operator creates tokens)
# ---------------------------------------------------------------------------

@router.post("/sessions", status_code=201)
def create_beta_session(
    payload: dict,
    request: Request,
    connection: sqlite3.Connection = Depends(get_db),
    admin: AuthUser = Depends(require_admin),
) -> dict:
    """Create a new API session token for a user (admin only).

    Body: { "email": "...", "label": "..." }
    Returns the raw token ONCE — it cannot be retrieved later.
    """
    # connection is injected via Depends(get_db)
    if connection is None:
        raise HTTPException(status_code=503, detail="Database unavailable")

    email = (payload.get("email") or "").strip().lower()
    label = payload.get("label") or "beta-session"

    if not email:
        raise HTTPException(status_code=422, detail="email is required")

    user = get_user_by_email(connection, email)
    if user is None:
        raise HTTPException(status_code=404, detail=f"User not found: {email}")

    if user.status != "active":
        raise HTTPException(status_code=403, detail=f"User account is not active: {email}")

    raw_token, session = create_session(connection, user.id, label=label)
    connection.commit()

    return {
        "token": raw_token,  # shown ONCE — client must store it
        "session_id": session.id,
        "user_id": user.id,
        "email": user.email,
        "label": session.label,
        "created_at": session.created_at,
        "warning": "Store this token securely — it cannot be retrieved again.",
    }


# ---------------------------------------------------------------------------
# DELETE /auth/sessions/current
# ---------------------------------------------------------------------------

@router.delete("/sessions/current", status_code=200)
def revoke_current_session(
    request: Request,
    connection: sqlite3.Connection = Depends(get_db),
    user: AuthUser = Depends(get_current_user),
) -> dict:
    """Revoke the current Bearer token session."""
    if user.is_local_dev:
        return {"revoked": False, "reason": "local dev mode has no token to revoke"}

    # connection is injected via Depends(get_db)
    if connection is None:
        raise HTTPException(status_code=503, detail="Database unavailable")

    from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
    from fastapi import Header
    auth_header = request.headers.get("Authorization", "")
    if not auth_header.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="No Bearer token in request")

    raw_token = auth_header[len("Bearer "):]
    session = get_session_by_token(connection, raw_token)
    if session:
        revoke_session(connection, session.id)
        connection.commit()
        return {"revoked": True, "session_id": session.id}
    return {"revoked": False, "reason": "Session not found"}


# ---------------------------------------------------------------------------
# POST /auth/users  (admin only — create beta accounts)
# ---------------------------------------------------------------------------

@router.post("/users", status_code=201)
def create_beta_user(
    payload: dict,
    request: Request,
    connection: sqlite3.Connection = Depends(get_db),
    admin: AuthUser = Depends(require_admin),
) -> dict:
    """Create a new beta tester account (admin only).

    Body: { "email": "...", "display_name": "..." }
    """
    # connection is injected via Depends(get_db)
    if connection is None:
        raise HTTPException(status_code=503, detail="Database unavailable")

    email = (payload.get("email") or "").strip().lower()
    display_name = (payload.get("display_name") or "").strip()

    if not email:
        raise HTTPException(status_code=422, detail="email is required")
    if not display_name:
        raise HTTPException(status_code=422, detail="display_name is required")

    try:
        user = create_user(connection, email, display_name)
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    connection.commit()

    return {
        "user_id": user.id,
        "email": user.email,
        "display_name": user.display_name,
        "status": user.status,
        "created_at": user.created_at,
    }


# ---------------------------------------------------------------------------
# GET /auth/users  (admin only — list beta testers)
# ---------------------------------------------------------------------------

@router.get("/users")
def list_beta_users(
    request: Request,
    connection: sqlite3.Connection = Depends(get_db),
    admin: AuthUser = Depends(require_admin),
) -> list[dict]:
    """List all user accounts (admin only)."""
    # connection is injected via Depends(get_db)
    if connection is None:
        raise HTTPException(status_code=503, detail="Database unavailable")

    users = list_users(connection)
    return [
        {
            "user_id": u.id,
            "email": u.email,
            "display_name": u.display_name,
            "status": u.status,
            "is_admin": u.is_admin,
            "created_at": u.created_at,
        }
        for u in users
    ]
