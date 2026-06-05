"""Live automation consent gate.

Raises HTTP 403 when a live (dry_run=False) action is attempted without
the required consent flag. Dry-run actions are always allowed.
"""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from fastapi import HTTPException

from app.db.persistence.live_action_audit import (
    count_allowed_email_sends_since,
    record_live_action_attempt,
)

_GAME_PREFERENCES_DIRNAME = "game_preferences"
_GAME_PREFERENCES_LEGACY_FILENAME = "game_preferences.json"
_DAILY_EMAIL_SEND_QUOTA_DEFAULT = 10


def _read_consent_flag(runtime_config: Any, *, user_id: int, key: str) -> bool:
    pref_path = (
        Path(runtime_config.paths.data_dir)
        / _GAME_PREFERENCES_DIRNAME
        / f"user_{user_id}.json"
    )
    try:
        raw = json.loads(pref_path.read_text(encoding="utf-8"))
        if isinstance(raw, dict):
            consent = raw.get("consent")
            if isinstance(consent, dict):
                return bool(consent.get(key, False))
    except (FileNotFoundError, json.JSONDecodeError, OSError):
        pass

    if user_id == 1:
        legacy_path = (
            Path(runtime_config.paths.data_dir) / _GAME_PREFERENCES_LEGACY_FILENAME
        )
        try:
            raw = json.loads(legacy_path.read_text(encoding="utf-8"))
            if isinstance(raw, dict):
                consent = raw.get("consent")
                if isinstance(consent, dict):
                    return bool(consent.get(key, False))
        except (FileNotFoundError, json.JSONDecodeError, OSError):
            pass

    return False


def _read_automation_permission(runtime_config: Any, *, user_id: int) -> bool:
    return _read_consent_flag(runtime_config, user_id=user_id, key="automation_permission")


def check_automation_consent_flag(runtime_config: Any, *, user_id: int) -> bool:
    """Return True if the user has granted automation_permission.

    Process-safe: returns a bool, never raises HTTPException.
    Use this in worker code outside the request/response cycle.
    """
    return _read_consent_flag(runtime_config, user_id=user_id, key="automation_permission")


def check_send_consent_flag(runtime_config: Any, *, user_id: int) -> bool:
    """Return True if the user has granted send_permission.

    Process-safe: returns a bool, never raises HTTPException.
    Use this in worker code outside the request/response cycle.
    """
    return _read_consent_flag(runtime_config, user_id=user_id, key="send_permission")


def check_email_send_quota(
    connection: sqlite3.Connection,
    runtime_config: Any,
    *,
    user_id: int,
) -> bool:
    """Return True if the user has remaining daily email send quota.

    Process-safe: returns a bool, never raises HTTPException.
    quota <= 0 means unlimited (returns True).
    Use this in worker code outside the request/response cycle.
    """
    quota = _read_email_send_quota(runtime_config, user_id=user_id)
    if quota <= 0:
        return True
    current_count = count_email_sends_for_quota(connection, user_id=user_id)
    return current_count < quota


def _write_consent_audit(
    connection: sqlite3.Connection,
    *,
    user_id: int,
    action_type: str,
    dry_run: bool,
    allowed: bool,
    status: str,
    consent_key: str,
    consent_value: bool | None,
    target_type: str | None = None,
    target_id: str | None = None,
    error_code: str | None = None,
    error_detail: str | None = None,
    metadata: dict[str, Any] | None = None,
) -> None:
    record_live_action_attempt(
        connection,
        user_id=user_id,
        action_type=action_type,
        dry_run=dry_run,
        allowed=allowed,
        status=status,
        target_type=target_type,
        target_id=target_id,
        consent_key=consent_key,
        consent_value=consent_value,
        error_code=error_code,
        error_detail=error_detail,
        metadata=metadata,
    )
    connection.commit()


def require_automation_consent(
    runtime_config: Any,
    *,
    user_id: int,
    dry_run: bool,
    connection: sqlite3.Connection | None = None,
    action_type: str | None = None,
    target_type: str | None = None,
    target_id: str | None = None,
    metadata: dict[str, Any] | None = None,
) -> None:
    """Raise HTTP 403 if live automation is requested without user consent.

    If connection and action_type are provided, records a consent-gate audit row.
    Dry-run actions are always allowed; their audit row records the observed consent value.
    """
    consent_key = "automation_permission"

    if dry_run:
        if connection is not None and action_type is not None:
            consent_val = _read_consent_flag(runtime_config, user_id=user_id, key=consent_key)
            _write_consent_audit(
                connection,
                user_id=user_id,
                action_type=action_type,
                dry_run=True,
                allowed=True,
                status="allowed",
                consent_key=consent_key,
                consent_value=consent_val,
                target_type=target_type,
                target_id=target_id,
                metadata=metadata,
            )
        return

    consent_val = _read_consent_flag(runtime_config, user_id=user_id, key=consent_key)

    if consent_val:
        if connection is not None and action_type is not None:
            _write_consent_audit(
                connection,
                user_id=user_id,
                action_type=action_type,
                dry_run=False,
                allowed=True,
                status="allowed",
                consent_key=consent_key,
                consent_value=True,
                target_type=target_type,
                target_id=target_id,
                metadata=metadata,
            )
        return

    if connection is not None and action_type is not None:
        _write_consent_audit(
            connection,
            user_id=user_id,
            action_type=action_type,
            dry_run=False,
            allowed=False,
            status="blocked",
            consent_key=consent_key,
            consent_value=False,
            target_type=target_type,
            target_id=target_id,
            error_code="AUTOMATION_CONSENT_REQUIRED",
            error_detail="AUTOMATION_CONSENT_REQUIRED",
            metadata=metadata,
        )

    raise HTTPException(status_code=403, detail="AUTOMATION_CONSENT_REQUIRED")


def require_send_consent(
    runtime_config: Any,
    *,
    user_id: int,
    dry_run: bool,
    connection: sqlite3.Connection | None = None,
    action_type: str | None = None,
    target_type: str | None = None,
    target_id: str | None = None,
    metadata: dict[str, Any] | None = None,
) -> None:
    """Raise HTTP 403 if live email send is requested without send_permission consent.

    If connection and action_type are provided, records a consent-gate audit row.
    Dry-run send actions bypass consent; their audit row records the observed consent value.
    """
    consent_key = "send_permission"

    if dry_run:
        if connection is not None and action_type is not None:
            consent_val = _read_consent_flag(runtime_config, user_id=user_id, key=consent_key)
            _write_consent_audit(
                connection,
                user_id=user_id,
                action_type=action_type,
                dry_run=True,
                allowed=True,
                status="allowed",
                consent_key=consent_key,
                consent_value=consent_val,
                target_type=target_type,
                target_id=target_id,
                metadata=metadata,
            )
        return

    consent_val = _read_consent_flag(runtime_config, user_id=user_id, key=consent_key)

    if consent_val:
        if connection is not None and action_type is not None:
            _write_consent_audit(
                connection,
                user_id=user_id,
                action_type=action_type,
                dry_run=False,
                allowed=True,
                status="allowed",
                consent_key=consent_key,
                consent_value=True,
                target_type=target_type,
                target_id=target_id,
                metadata=metadata,
            )
        return

    if connection is not None and action_type is not None:
        _write_consent_audit(
            connection,
            user_id=user_id,
            action_type=action_type,
            dry_run=False,
            allowed=False,
            status="blocked",
            consent_key=consent_key,
            consent_value=False,
            target_type=target_type,
            target_id=target_id,
            error_code="SEND_CONSENT_REQUIRED",
            error_detail="SEND_CONSENT_REQUIRED",
            metadata=metadata,
        )

    raise HTTPException(status_code=403, detail="SEND_CONSENT_REQUIRED")


def _read_email_send_quota(runtime_config: Any, *, user_id: int) -> int:
    """Return the configured daily email send quota for the user.

    Reads quotas.daily_email_send_quota from the per-user game preferences file.
    Falls back to _DAILY_EMAIL_SEND_QUOTA_DEFAULT when the field is absent or unreadable.
    """
    pref_path = (
        Path(runtime_config.paths.data_dir)
        / _GAME_PREFERENCES_DIRNAME
        / f"user_{user_id}.json"
    )
    try:
        raw = json.loads(pref_path.read_text(encoding="utf-8"))
        if isinstance(raw, dict):
            quotas = raw.get("quotas")
            if isinstance(quotas, dict):
                val = quotas.get("daily_email_send_quota")
                if isinstance(val, int):
                    return val
    except (FileNotFoundError, json.JSONDecodeError, OSError):
        pass
    return _DAILY_EMAIL_SEND_QUOTA_DEFAULT


def count_email_sends_for_quota(
    connection: sqlite3.Connection,
    *,
    user_id: int,
) -> int:
    """Count allowed live email sends in the last 24 h for quota enforcement.

    Must be called BEFORE require_send_consent so the current request's
    consent-gate row is not included in the count.
    """
    cutoff = (datetime.now(timezone.utc) - timedelta(hours=24)).strftime("%Y-%m-%d %H:%M:%S")
    return count_allowed_email_sends_since(connection, user_id=user_id, since_utc=cutoff)


def require_email_send_quota(
    connection: sqlite3.Connection,
    runtime_config: Any,
    *,
    user_id: int,
    dry_run: bool,
    prior_send_count: int | None = None,
    target_id: str | None = None,
    metadata: dict[str, Any] | None = None,
) -> None:
    """Raise HTTP 403 if the user has reached their daily email send quota.

    Only enforced for live (dry_run=False) sends. quota <= 0 means unlimited.
    Records a blocked audit row when quota is exceeded, then raises HTTPException.
    Consent gate must be enforced before this function is called.

    prior_send_count: pre-computed count from count_email_sends_for_quota().
    Pass this value when the count was snapshotted before the consent-gate row
    was written, so the current request's consent row is not counted twice.
    If None, the count is recomputed from the database (includes consent-gate row).
    """
    if dry_run:
        return

    quota = _read_email_send_quota(runtime_config, user_id=user_id)
    if quota <= 0:
        return

    if prior_send_count is None:
        current_count = count_email_sends_for_quota(connection, user_id=user_id)
    else:
        current_count = prior_send_count

    if current_count < quota:
        return

    record_live_action_attempt(
        connection,
        user_id=user_id,
        action_type="application_email_send",
        dry_run=False,
        allowed=False,
        status="blocked",
        target_type="application",
        target_id=target_id,
        consent_key="daily_email_send_quota",
        consent_value=None,
        error_code="EMAIL_QUOTA_EXCEEDED",
        error_detail="EMAIL_QUOTA_EXCEEDED",
        metadata={
            **(metadata or {}),
            "quota": quota,
            "current_count": current_count,
        },
    )
    connection.commit()
    raise HTTPException(status_code=403, detail="EMAIL_QUOTA_EXCEEDED")
