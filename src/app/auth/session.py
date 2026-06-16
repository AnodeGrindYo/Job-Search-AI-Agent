"""Auth session resolution for FastJobCrawler (INIT-0131).

Two modes:

LOCAL_DEV_MODE  (FASTJOBCRAWLER_LOCAL_DEV_MODE=1 or FASTJOBCRAWLER_LOCAL_DEV_MODE=true)
    No token required. All requests are resolved to user id=1 (local-dev user).
    Suitable for single-developer local workflows. Must NOT be used in production.

BETA_MODE  (default)
    Requests must supply a valid Bearer token in the Authorization header.
    The token is hashed and looked up in user_sessions. Expired or revoked
    sessions are rejected. Unauthenticated write requests return HTTP 401.

Usage in FastAPI routes::

    from app.auth.session import get_current_user, AuthUser

    @router.get("/my-resource")
    def my_route(user: AuthUser = Depends(get_current_user)):
        ...
"""

from __future__ import annotations

import os
import sqlite3
from dataclasses import dataclass
from datetime import datetime, timezone

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.db import connect_database
from app.db.persistence.users import (
    UserRecord,
    get_session_by_token,
    get_user_by_id,
)


# ---------------------------------------------------------------------------
# Local dev mode detection
# ---------------------------------------------------------------------------

_LOCAL_DEV_ENV_VAR = "FASTJOBCRAWLER_LOCAL_DEV_MODE"
_LOCAL_DEV_USER_ID = 1


def is_local_dev_mode() -> bool:
    """Return True when the local single-user dev mode is enabled."""
    val = os.environ.get(_LOCAL_DEV_ENV_VAR, "").strip().lower()
    return val in ("1", "true", "yes")


# ---------------------------------------------------------------------------
# Auth user dataclass
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class AuthUser:
    """Resolved current user, injected via Depends(get_current_user)."""

    id: int
    email: str
    display_name: str
    is_admin: bool
    is_local_dev: bool  # True when resolved from local-dev bypass


def _user_record_to_auth(record: UserRecord, *, is_local_dev: bool = False) -> AuthUser:
    _attribute_usage(record.id)
    return AuthUser(
        id=record.id,
        email=record.email,
        display_name=record.display_name,
        is_admin=record.is_admin,
        is_local_dev=is_local_dev,
    )


def _attribute_usage(user_id: int | None) -> None:
    """Attribute subsequent LLM token usage in this request to ``user_id``."""
    try:
        from app.usage.context import set_current_user_id

        set_current_user_id(user_id)
    except Exception:
        pass


# ---------------------------------------------------------------------------
# FastAPI dependency
# ---------------------------------------------------------------------------

_bearer_scheme = HTTPBearer(auto_error=False)


def _resolve_auth_user(
    connection: sqlite3.Connection | None,
    raw_token: str | None,
) -> AuthUser:
    # Local dev bypass
    if is_local_dev_mode():
        if connection is not None:
            user = get_user_by_id(connection, _LOCAL_DEV_USER_ID)
            if user and user.status == "active":
                return _user_record_to_auth(user, is_local_dev=True)
        # Graceful fallback when no DB in test context
        _attribute_usage(_LOCAL_DEV_USER_ID)
        return AuthUser(
            id=_LOCAL_DEV_USER_ID,
            email="local@dev",
            display_name="Local Dev User",
            is_admin=True,
            is_local_dev=True,
        )

    # Beta mode: require Bearer token
    if not raw_token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required. Provide a Bearer token.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if connection is None:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="No database connection available for auth.",
        )

    session = get_session_by_token(connection, raw_token)

    if session is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or unknown token.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if session.revoked:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token has been revoked.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if session.expires_at is not None:
        try:
            expiry = datetime.fromisoformat(session.expires_at)
            if expiry.tzinfo is None:
                expiry = expiry.replace(tzinfo=timezone.utc)
            if datetime.now(timezone.utc) > expiry:
                raise HTTPException(
                    status_code=status.HTTP_401_UNAUTHORIZED,
                    detail="Token has expired.",
                    headers={"WWW-Authenticate": "Bearer"},
                )
        except ValueError:
            pass  # malformed expiry -> treat as no expiry

    user = get_user_by_id(connection, session.user_id)
    if user is None or user.status != "active":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User account is inactive or does not exist.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return _user_record_to_auth(user)


def resolve_current_user_from_token(
    raw_token: str | None,
    *,
    sqlite_path: object | None = None,
) -> AuthUser:
    """Resolve the current user from a raw bearer token.

    WebSocket handlers cannot use the HTTP bearer dependency directly, so this
    helper keeps token/session validation shared with get_current_user.
    """
    connection = connect_database(sqlite_path) if sqlite_path is not None else None
    try:
        return _resolve_auth_user(connection, raw_token)
    finally:
        if connection is not None:
            connection.close()


def get_current_user(
    request: Request,
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer_scheme),
) -> AuthUser:
    """FastAPI dependency that resolves the current authenticated user.

    - In LOCAL_DEV_MODE: returns the local-dev user without token validation.
    - In BETA_MODE: validates the Bearer token against user_sessions.
      Raises HTTP 401 if absent, invalid, revoked or expired.
    """
    # Get DB connection via app state (same pattern as get_db dependency)
    sqlite_path = getattr(getattr(request, "app", None), "state", None)
    if sqlite_path is not None:
        sqlite_path = getattr(sqlite_path, "sqlite_path", None)
    connection = connect_database(sqlite_path) if sqlite_path is not None else None

    try:
        raw_token = credentials.credentials if credentials is not None else None
        auth_user = _resolve_auth_user(connection, raw_token)
        try:
            request.state.auth_user = auth_user
        except Exception:
            pass
        return auth_user
    finally:
        if connection is not None:
            connection.close()


def require_admin(user: AuthUser = Depends(get_current_user)) -> AuthUser:
    """FastAPI dependency that additionally requires admin status."""
    if not user.is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Admin access required.",
        )
    return user
