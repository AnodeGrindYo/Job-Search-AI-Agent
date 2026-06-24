"""Privacy-aware local telemetry for FastJobCrawler (INIT-0136).

Telemetry is:
  - Consent-gated: only emitted when the user has given consent_telemetry=True
  - Local-only: stored in the diagnostics_log table (never uploaded silently)
  - PII-free: no raw CV, cover letter, email addresses, phone numbers or tokens
  - Pseudonymized: user_id is stored but no name/email in event payloads
  - Aggregate-queryable: helpers for funnel metrics without exposing raw content

Usage::

    from app.observability.telemetry import emit, TelemetryEvent

    emit(
        connection,
        user_id=1,
        event=TelemetryEvent.WORKFLOW_STEP_COMPLETED,
        profile_segment="fr_tech_hybrid",   # anonymized segment, not name
        properties={"step": "scoring", "openings_count": 42},
        is_consented=True,
    )

All properties are redacted through the INIT-0135 redaction layer before storage.
"""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from datetime import datetime, timezone
from enum import Enum
from typing import Any

from app.observability.correlation import get_correlation_id
from app.observability.diagnostics import DiagEvent, ensure_diagnostics_table, log_event, list_recent_events


# ---------------------------------------------------------------------------
# Telemetry event taxonomy
# ---------------------------------------------------------------------------

class TelemetryEvent(str, Enum):
    """Named telemetry events for funnel and product analytics."""
    # Onboarding funnel
    ONBOARDING_STARTED          = "onboarding.started"
    ONBOARDING_IDENTITY_DONE    = "onboarding.identity_done"
    ONBOARDING_PROFILE_DONE     = "onboarding.profile_done"
    ONBOARDING_CONSENT_DONE     = "onboarding.consent_done"
    ONBOARDING_COMPLETED        = "onboarding.completed"
    ONBOARDING_CONSENT_REVOKED  = "onboarding.consent_revoked"

    # Profile & CV
    PROFILE_SAVED               = "profile.saved"
    CV_IMPORTED                 = "cv.imported"
    CV_GENERATED                = "cv.generated"

    # Source discovery
    SOURCE_DISCOVERY_RUN        = "source.discovery_run"
    SOURCE_CRAWL_RUN            = "source.crawl_run"

    # Workflow
    WORKFLOW_STARTED            = "workflow.started"
    WORKFLOW_STEP_COMPLETED     = "workflow.step_completed"
    WORKFLOW_COMPLETED          = "workflow.completed"
    WORKFLOW_FAILED             = "workflow.failed"

    # Document generation
    LETTER_GENERATED            = "letter.generated"
    LETTER_GENERATION_FAILED    = "letter.generation_failed"

    # Application / send
    APPLICATION_CREATED         = "application.created"
    SEND_DRY_RUN                = "send.dry_run"
    SEND_ATTEMPTED              = "send.attempted"
    SEND_SUCCEEDED              = "send.succeeded"
    SEND_FAILED                 = "send.failed"
    FOLLOWUP_SENT               = "followup.sent"

    # Scoring / matching
    SCORING_RUN                 = "scoring.run"

    # Errors
    API_ERROR                   = "api.error"
    SYSTEM_ERROR                = "system.error"

    # Feedback
    USER_FEEDBACK               = "user.feedback"


# ---------------------------------------------------------------------------
# Profile segment helper (anonymized — no PII)
# ---------------------------------------------------------------------------

def build_profile_segment(
    target_countries: tuple[str, ...] | list[str] | None,
    remote_policy: str | None,
    target_industries: tuple[str, ...] | list[str] | None,
) -> str:
    """Build a short anonymized segment label from profile metadata.

    Example: "fr_tech_remote_ok" — no name, email or role text included.
    """
    parts: list[str] = []

    countries = list(target_countries or [])
    if "fr" in countries:
        parts.append("fr")
    elif "de" in countries:
        parts.append("de")
    elif "gb" in countries:
        parts.append("gb")
    elif countries:
        parts.append("intl")
    else:
        parts.append("no_country")

    industries = [i.lower() for i in (target_industries or [])]
    if any(i in industries for i in ("tech", "software", "ai", "data", "devops")):
        parts.append("tech")
    elif any(i in industries for i in ("finance", "accounting", "legal")):
        parts.append("finance")
    elif industries:
        parts.append("other")
    else:
        parts.append("no_industry")

    policy = (remote_policy or "any").lower()
    policy_map = {
        "remote_only": "remote_only",
        "remote_preferred": "remote_pref",
        "remote_ok": "remote_ok",
        "hybrid": "hybrid",
        "no_remote": "onsite",
    }
    parts.append(policy_map.get(policy, "any"))

    return "_".join(parts)


# ---------------------------------------------------------------------------
# Core emit function
# ---------------------------------------------------------------------------

def emit(
    connection: sqlite3.Connection,
    *,
    user_id: int,
    event: TelemetryEvent | str,
    is_consented: bool,
    profile_segment: str | None = None,
    properties: dict[str, Any] | None = None,
    correlation_id: str | None = None,
    level: str = "info",
    status: str = "ok",
    duration_ms: float | None = None,
) -> int | None:
    """Emit a telemetry event if the user has given consent.

    Returns the diagnostics_log row id, or None if consent is absent or write fails.

    Properties must NOT contain raw CV/letter text, email addresses, tokens or
    personal names. They go through the INIT-0135 redaction layer automatically.
    """
    if not is_consented:
        return None  # explicit consent required — no silent telemetry

    event_name = event.value if isinstance(event, TelemetryEvent) else str(event)

    detail: dict[str, Any] = {
        "telemetry_event": event_name,
        "profile_segment": profile_segment or "unknown",
    }
    if properties:
        # Exclude any key that looks like PII content
        safe_props = {
            k: v for k, v in properties.items()
            if k not in _TELEMETRY_BLOCKED_KEYS and v is not None
        }
        detail["properties"] = safe_props

    diag = DiagEvent(
        event_type="telemetry",
        level=level,
        user_id=user_id,
        correlation_id=correlation_id or get_correlation_id(),
        status=status,
        duration_ms=duration_ms,
        detail=detail,
    )
    return log_event(connection, diag)


# Keys explicitly blocked from telemetry properties (belt-and-suspenders on top of redaction)
_TELEMETRY_BLOCKED_KEYS: frozenset[str] = frozenset({
    "email", "phone", "address", "name", "first_name", "last_name",
    "cv_text", "cv_raw", "cover_letter", "letter_body", "token",
    "password", "secret", "api_key", "github_token", "linkedin_url",
    "raw_title", "raw_location", "description_text", "notes",
})


# ---------------------------------------------------------------------------
# Aggregate analytics queries (no raw content exposed)
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class FunnelMetrics:
    """Core product funnel metrics for a time window."""
    onboarding_started: int = 0
    onboarding_completed: int = 0
    profiles_saved: int = 0
    workflows_started: int = 0
    workflows_completed: int = 0
    letters_generated: int = 0
    sends_attempted: int = 0
    sends_succeeded: int = 0
    errors_recorded: int = 0


def query_funnel_metrics(
    connection: sqlite3.Connection,
    *,
    since: str | None = None,  # ISO datetime string
    user_id: int | None = None,
) -> FunnelMetrics:
    """Return aggregate funnel metrics from telemetry events.

    No raw event payload is returned — only counts per event type.
    """
    ensure_diagnostics_table(connection)

    where_parts = ["event_type = 'telemetry'"]
    params: list[Any] = []

    if since:
        where_parts.append("created_at >= ?")
        params.append(since)
    if user_id is not None:
        where_parts.append("user_id = ?")
        params.append(user_id)

    where = " AND ".join(where_parts)

    rows = connection.execute(
        f"""
        SELECT detail_json, COUNT(*) as cnt
        FROM diagnostics_log
        WHERE {where}
        GROUP BY detail_json
        """,
        params,
    ).fetchall()

    import json
    counts: dict[str, int] = {}
    for detail_json, cnt in rows:
        if not detail_json:
            continue
        try:
            detail = json.loads(detail_json)
            ev = detail.get("telemetry_event", "")
            if ev:
                counts[ev] = counts.get(ev, 0) + cnt
        except (json.JSONDecodeError, TypeError):
            pass

    def _c(ev: TelemetryEvent) -> int:
        return counts.get(ev.value, 0)

    return FunnelMetrics(
        onboarding_started=_c(TelemetryEvent.ONBOARDING_STARTED),
        onboarding_completed=_c(TelemetryEvent.ONBOARDING_COMPLETED),
        profiles_saved=_c(TelemetryEvent.PROFILE_SAVED),
        workflows_started=_c(TelemetryEvent.WORKFLOW_STARTED),
        workflows_completed=_c(TelemetryEvent.WORKFLOW_COMPLETED),
        letters_generated=_c(TelemetryEvent.LETTER_GENERATED),
        sends_attempted=_c(TelemetryEvent.SEND_ATTEMPTED),
        sends_succeeded=_c(TelemetryEvent.SEND_SUCCEEDED),
        errors_recorded=counts.get(TelemetryEvent.API_ERROR.value, 0) + counts.get(TelemetryEvent.SYSTEM_ERROR.value, 0),
    )


def list_event_counts(
    connection: sqlite3.Connection,
    *,
    since: str | None = None,
    user_id: int | None = None,
) -> dict[str, int]:
    """Return event-type → count dict for all telemetry events.

    No raw event detail is exposed.
    """
    ensure_diagnostics_table(connection)

    where_parts = ["event_type = 'telemetry'"]
    params: list[Any] = []

    if since:
        where_parts.append("created_at >= ?")
        params.append(since)
    if user_id is not None:
        where_parts.append("user_id = ?")
        params.append(user_id)

    import json
    rows = connection.execute(
        f"SELECT detail_json FROM diagnostics_log WHERE {' AND '.join(where_parts)}",
        params,
    ).fetchall()

    counts: dict[str, int] = {}
    for (detail_json,) in rows:
        if not detail_json:
            continue
        try:
            ev = json.loads(detail_json).get("telemetry_event", "")
            if ev:
                counts[ev] = counts.get(ev, 0) + 1
        except (json.JSONDecodeError, TypeError):
            pass
    return counts


def list_recent_telemetry_events(
    connection: sqlite3.Connection,
    *,
    since: str | None = None,
    user_id: int | None = None,
    limit: int = 100,
) -> list[dict[str, Any]]:
    """Return recent sanitized UI/product telemetry events."""
    ensure_diagnostics_table(connection)

    where_parts = ["event_type = 'telemetry'"]
    params: list[Any] = []
    if since:
        where_parts.append("created_at >= ?")
        params.append(since)
    if user_id is not None:
        where_parts.append("user_id = ?")
        params.append(user_id)

    rows = connection.execute(
        f"""
        SELECT id, user_id, route, status, duration_ms, detail_json, created_at
        FROM diagnostics_log
        WHERE {' AND '.join(where_parts)}
        ORDER BY id DESC
        LIMIT ?;
        """,
        [*params, max(1, min(int(limit), 500))],
    ).fetchall()

    import json

    events: list[dict[str, Any]] = []
    for row in rows:
        detail: dict[str, Any] = {}
        if row[5]:
            try:
                detail = json.loads(row[5])
            except (json.JSONDecodeError, TypeError):
                detail = {}
        properties = detail.get("properties") if isinstance(detail, dict) else {}
        if not isinstance(properties, dict):
            properties = {}
        events.append(
            {
                "id": row[0],
                "user_id": row[1],
                "event": detail.get("telemetry_event") or "unknown",
                "path": properties.get("path"),
                "target": properties.get("target"),
                "value": properties.get("value"),
                "status": row[3],
                "duration_ms": row[4],
                "created_at": row[6],
            }
        )
    return events


def query_behavior_summary(
    connection: sqlite3.Connection,
    *,
    since: str | None = None,
    user_id: int | None = None,
) -> dict[str, Any]:
    """Return UI behavior metrics useful for product/business analysis."""
    ensure_diagnostics_table(connection)
    event_counts = list_event_counts(connection, since=since, user_id=user_id)

    where_parts = ["event_type = 'telemetry'"]
    params: list[Any] = []
    if since:
        where_parts.append("created_at >= ?")
        params.append(since)
    if user_id is not None:
        where_parts.append("user_id = ?")
        params.append(user_id)
    where = " AND ".join(where_parts)

    totals = connection.execute(
        f"""
        SELECT COUNT(*), COUNT(DISTINCT user_id)
        FROM diagnostics_log
        WHERE {where};
        """,
        params,
    ).fetchone()

    import json

    rows = connection.execute(
        f"""
        SELECT detail_json
        FROM diagnostics_log
        WHERE {where};
        """,
        params,
    ).fetchall()
    page_counts: dict[str, int] = {}
    action_counts: dict[str, int] = {}
    for (detail_json,) in rows:
        if not detail_json:
            continue
        try:
            detail = json.loads(detail_json)
        except (json.JSONDecodeError, TypeError):
            continue
        event = str(detail.get("telemetry_event") or "")
        props = detail.get("properties") if isinstance(detail, dict) else {}
        if not isinstance(props, dict):
            props = {}
        path = str(props.get("path") or "")
        target = str(props.get("target") or "")
        if event == "ui.page_view" and path:
            page_counts[path] = page_counts.get(path, 0) + 1
        if event in {"ui.action", "ui.navigation"} and target:
            action_counts[target] = action_counts.get(target, 0) + 1

    top_pages = [
        {"path": path, "events": count}
        for path, count in sorted(page_counts.items(), key=lambda item: item[1], reverse=True)[:12]
    ]
    top_actions = [
        {"target": target, "events": count}
        for target, count in sorted(action_counts.items(), key=lambda item: item[1], reverse=True)[:12]
    ]
    return {
        "since": since or "all_time",
        "totals": {
            "events": int(totals[0]),
            "distinct_users": int(totals[1]),
            "page_views": event_counts.get("ui.page_view", 0),
            "actions": event_counts.get("ui.action", 0) + event_counts.get("ui.navigation", 0),
            "ui_errors": event_counts.get("ui.error", 0),
        },
        "event_counts": event_counts,
        "top_pages": top_pages,
        "top_actions": top_actions,
    }
