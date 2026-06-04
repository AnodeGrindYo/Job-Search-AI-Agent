"""Live automation consent gate.

Raises HTTP 403 when a live (dry_run=False) action is attempted without
the required consent flag. Dry-run actions are always allowed.
"""

from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any

from fastapi import HTTPException

from app.db.persistence.live_action_audit import record_live_action_attempt

_GAME_PREFERENCES_DIRNAME = "game_preferences"
_GAME_PREFERENCES_LEGACY_FILENAME = "game_preferences.json"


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
