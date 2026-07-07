from __future__ import annotations

import json
import sqlite3
from typing import Any

from fastapi import APIRouter, Depends, Request
from pydantic import BaseModel, ConfigDict, Field

from app.auth.session import AuthUser, get_current_user
from app.observability.diagnostics import ensure_diagnostics_table
from app.observability.telemetry import emit
from app.server.dependencies import get_db


router = APIRouter(prefix="/telemetry", tags=["telemetry"])


class TelemetryEventPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    event: str = Field(min_length=1, max_length=80)
    path: str | None = Field(default=None, max_length=160)
    target: str | None = Field(default=None, max_length=80)
    value: str | None = Field(default=None, max_length=120)
    duration_ms: float | None = Field(default=None, ge=0, le=600_000)
    properties: dict[str, Any] = Field(default_factory=dict)


_ALLOWED_EVENTS = {
    "ui.page_view",
    "ui.action",
    "ui.navigation",
    "ui.error",
    "ui.session",
}


def _safe_event_name(raw: str) -> str:
    normalized = raw.strip().lower()
    return normalized if normalized in _ALLOWED_EVENTS else "ui.action"


def _safe_properties(payload: TelemetryEventPayload) -> dict[str, Any]:
    props: dict[str, Any] = {}
    if payload.path:
        props["path"] = payload.path[:160]
    if payload.target:
        props["target"] = payload.target[:80]
    if payload.value:
        props["value"] = payload.value[:120]
    for key, value in payload.properties.items():
        if key not in {"path", "target", "value", "email", "token", "password", "secret"}:
            props[str(key)[:60]] = value
    return props


def _has_telemetry_consent(connection: sqlite3.Connection, user_id: int) -> bool:
    row = connection.execute(
        "SELECT consent_json FROM user_onboarding WHERE user_id = ?;",
        (user_id,),
    ).fetchone()
    if not row or not row[0]:
        return False
    try:
        consent = json.loads(str(row[0]))
    except (TypeError, json.JSONDecodeError):
        return False
    return isinstance(consent, dict) and bool(consent.get("consent_telemetry"))


@router.post("/events", status_code=202)
def record_frontend_telemetry_event(
    payload: TelemetryEventPayload,
    request: Request,
    connection: sqlite3.Connection = Depends(get_db),
    user: AuthUser = Depends(get_current_user),
) -> dict:
    """Record one consent-gated, PII-free UI behavior event."""
    consented = False
    try:
        connection.execute("PRAGMA busy_timeout = 100;")
        consented = _has_telemetry_consent(connection, user.id)
        if not consented:
            return {"recorded": False, "consented": False}
        ensure_diagnostics_table(connection)
        event_id = emit(
            connection,
            user_id=user.id,
            event=_safe_event_name(payload.event),
            is_consented=consented,
            properties=_safe_properties(payload),
            duration_ms=payload.duration_ms,
            correlation_id=getattr(request.state, "correlation_id", None),
        )
        if event_id is not None:
            connection.commit()
    except sqlite3.OperationalError as exc:
        if "locked" not in str(exc).lower():
            raise
        connection.rollback()
        return {
            "recorded": False,
            "consented": consented,
            "degraded": "telemetry_store_busy",
        }
    return {"recorded": event_id is not None, "consented": consented}
