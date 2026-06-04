"""Live automation consent gate.

Raises HTTP 403 when a live (dry_run=False) action is attempted without
the required consent flag. Dry-run actions are always allowed.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from fastapi import HTTPException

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


def require_automation_consent(
    runtime_config: Any,
    *,
    user_id: int,
    dry_run: bool,
) -> None:
    """Raise HTTP 403 if live automation is requested without user consent."""
    if dry_run:
        return
    if _read_consent_flag(runtime_config, user_id=user_id, key="automation_permission"):
        return
    raise HTTPException(status_code=403, detail="AUTOMATION_CONSENT_REQUIRED")


def require_send_consent(
    runtime_config: Any,
    *,
    user_id: int,
    dry_run: bool,
) -> None:
    """Raise HTTP 403 if live email send is requested without send_permission consent."""
    if dry_run:
        return
    if _read_consent_flag(runtime_config, user_id=user_id, key="send_permission"):
        return
    raise HTTPException(status_code=403, detail="SEND_CONSENT_REQUIRED")
