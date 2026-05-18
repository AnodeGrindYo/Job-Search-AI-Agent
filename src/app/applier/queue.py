"""Bounded application send queue for the autopilot."""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass

from app.applier.dispatcher import select_application_channel
from app.applier.skill_priority import (
    collect_user_skill_signals,
    get_opening_skill_priority,
)
from app.applier.adapters.api import (
    API_CHANNEL,
    ApiSendResult,
    DirectApiTransport,
    build_api_send_preflight,
    send_api_application,
)
from app.applier.adapters.email import (
    EMAIL_CHANNEL,
    EmailSendResult,
    EmailTransport,
    build_email_send_preflight,
    send_email_application,
)
from app.applier.adapters.webform import (
    WEBFORM_CHANNEL,
    WebformSendResult,
    WebformTransport,
    build_webform_send_preflight,
    send_webform_application,
)


@dataclass(frozen=True, slots=True)
class QueuedApplication:
    application_id: int
    company_id: int
    job_opening_id: int | None
    channel: str
    recipient: str
    skill_priority_score: float = 0.0
    skill_priority_reasons: tuple[str, ...] = ()

    @property
    def recipient_email(self) -> str:
        return self.recipient


def list_email_application_queue(
    connection: sqlite3.Connection,
    *,
    limit: int | None = None,
) -> tuple[QueuedApplication, ...]:
    """Return draft applications eligible for an email send attempt.

    Eligibility stays conservative: application must be draft, have a persisted
    cover letter body, have a plausible recipient email from an explicit target,
    contact_used, or the company fallback, and must not already have a successful
    email send attempt.
    """

    if limit is not None and limit <= 0:
        return ()

    rows = connection.execute(
        """
        SELECT
            a.id,
            a.company_id,
            a.job_opening_id
        FROM applications a
        WHERE a.status = 'draft'
          AND a.cover_letter_body IS NOT NULL
          AND a.cover_letter_body != ''
          AND NOT EXISTS (
              SELECT 1
              FROM application_send_attempts asa
              WHERE asa.application_id = a.id
                AND asa.channel = 'email'
                AND asa.status = 'sent'
          )
        ORDER BY a.id ASC;
        """,
    ).fetchall()
    queued: list[QueuedApplication] = []
    for row in rows:
        decision = select_application_channel(connection, int(row[0]))
        if not decision.ready or decision.channel != EMAIL_CHANNEL:
            continue
        preflight = build_email_send_preflight(connection, int(row[0]))
        if not preflight.ready or preflight.draft is None:
            continue
        queued.append(
            QueuedApplication(
                application_id=int(row[0]),
                company_id=int(row[1]),
                job_opening_id=row[2],
                channel=decision.channel,
                recipient=preflight.draft.recipient_email,
            )
        )
        if limit is not None and len(queued) >= limit:
            break
    return tuple(queued)


def list_auto_apply_queue(
    connection: sqlite3.Connection,
    *,
    limit: int | None = None,
) -> tuple[QueuedApplication, ...]:
    """Return draft applications eligible for any implemented send channel."""

    if limit is not None and limit <= 0:
        return ()

    rows = connection.execute(
        """
        SELECT
            a.id,
            a.company_id,
            a.job_opening_id
        FROM applications a
        WHERE a.status = 'draft'
          AND a.cover_letter_body IS NOT NULL
          AND a.cover_letter_body != ''
          AND NOT EXISTS (
              SELECT 1
              FROM application_send_attempts asa
              WHERE asa.application_id = a.id
                AND asa.channel IN ('email', 'webform', 'api')
                AND asa.status = 'sent'
          )
        ORDER BY a.id ASC;
        """,
    ).fetchall()
    skill_signals = collect_user_skill_signals(connection)
    queued: list[QueuedApplication] = []
    for row in rows:
        application_id = int(row[0])
        decision = select_application_channel(connection, application_id)
        if not decision.ready or decision.channel is None:
            continue

        recipient: str | None = None
        if decision.channel == EMAIL_CHANNEL:
            preflight = build_email_send_preflight(connection, application_id)
            if not preflight.ready or preflight.draft is None:
                continue
            recipient = preflight.draft.recipient_email
        elif decision.channel == WEBFORM_CHANNEL:
            preflight = build_webform_send_preflight(connection, application_id)
            if not preflight.ready or preflight.draft is None:
                continue
            recipient = preflight.draft.apply_url
        elif decision.channel == API_CHANNEL:
            preflight = build_api_send_preflight(connection, application_id)
            if not preflight.ready or preflight.draft is None:
                continue
            recipient = preflight.draft.endpoint_url
        else:
            continue

        skill_priority = get_opening_skill_priority(
            connection,
            row[2],
            skill_signals=skill_signals,
        )
        queued.append(
            QueuedApplication(
                application_id=application_id,
                company_id=int(row[1]),
                job_opening_id=row[2],
                channel=decision.channel,
                recipient=recipient,
                skill_priority_score=skill_priority.score,
                skill_priority_reasons=skill_priority.reasons,
            )
        )
    queued.sort(
        key=lambda item: (
            item.skill_priority_score,
            -item.application_id,
        ),
        reverse=True,
    )
    if limit is not None:
        queued = queued[:limit]
    return tuple(queued)


def run_auto_apply_queue(
    connection: sqlite3.Connection,
    *,
    limit: int | None,
    dry_run: bool,
    email_transport: EmailTransport | None,
    webform_transport: WebformTransport | None,
    api_transport: DirectApiTransport | None,
) -> dict[str, object]:
    """Process the bounded multi-channel queue for one worker cycle."""

    queued = list_auto_apply_queue(connection, limit=limit)
    summary: dict[str, object] = {
        "status": "dry_run" if dry_run else "ok",
        "selected": len(queued),
        "channels": {
            EMAIL_CHANNEL: sum(1 for item in queued if item.channel == EMAIL_CHANNEL),
            WEBFORM_CHANNEL: sum(1 for item in queued if item.channel == WEBFORM_CHANNEL),
            API_CHANNEL: sum(1 for item in queued if item.channel == API_CHANNEL),
        },
        "sent": 0,
        "failed": 0,
        "blocked": 0,
        "skipped": 0,
        "application_ids": [item.application_id for item in queued],
    }

    if dry_run or not queued:
        return summary

    if email_transport is None and any(item.channel == EMAIL_CHANNEL for item in queued):
        summary["status"] = "skipped"
        summary["reason"] = "email transport not configured"
        return summary
    if webform_transport is None and any(item.channel == WEBFORM_CHANNEL for item in queued):
        summary["status"] = "skipped"
        summary["reason"] = "webform transport not configured"
        return summary
    if api_transport is None and any(item.channel == API_CHANNEL for item in queued):
        summary["status"] = "skipped"
        summary["reason"] = "api transport not configured"
        return summary

    send_results: list[EmailSendResult | WebformSendResult | ApiSendResult] = []
    for item in queued:
        if item.channel == EMAIL_CHANNEL:
            if email_transport is None:  # pragma: no cover - guarded above
                continue
            result = send_email_application(
                connection,
                item.application_id,
                transport=email_transport,
            )
        elif item.channel == WEBFORM_CHANNEL:
            if webform_transport is None:  # pragma: no cover - guarded above
                continue
            result = send_webform_application(
                connection,
                item.application_id,
                transport=webform_transport,
            )
        elif item.channel == API_CHANNEL:
            if api_transport is None:  # pragma: no cover - guarded above
                continue
            result = send_api_application(
                connection,
                item.application_id,
                transport=api_transport,
            )
        else:  # pragma: no cover - dispatcher guards implemented channels
            continue
        send_results.append(result)
        if result.status == "sent":
            summary["sent"] = int(summary["sent"]) + 1
        elif result.status == "failed":
            summary["failed"] = int(summary["failed"]) + 1
        elif result.status == "blocked":
            summary["blocked"] = int(summary["blocked"]) + 1
        elif result.status == "skipped":
            summary["skipped"] = int(summary["skipped"]) + 1

    summary["results"] = [
        {
            "application_id": result.application_id,
            "channel": result.channel,
            "status": result.status,
            "issues": [issue.code for issue in result.issues],
        }
        for result in send_results
    ]
    return summary


def run_email_auto_apply_queue(
    connection: sqlite3.Connection,
    *,
    limit: int | None,
    dry_run: bool,
    transport: EmailTransport | None,
) -> dict[str, object]:
    """Process the bounded email-only queue for compatibility callers."""

    queued = list_email_application_queue(connection, limit=limit)
    summary: dict[str, object] = {
        "status": "dry_run" if dry_run else "ok",
        "selected": len(queued),
        "sent": 0,
        "failed": 0,
        "blocked": 0,
        "skipped": 0,
        "application_ids": [item.application_id for item in queued],
    }

    if dry_run or not queued:
        return summary

    if transport is None:
        summary["status"] = "skipped"
        summary["reason"] = "email transport not configured"
        return summary

    send_results: list[EmailSendResult] = []
    for item in queued:
        result = send_email_application(
            connection,
            item.application_id,
            transport=transport,
        )
        send_results.append(result)
        if result.status == "sent":
            summary["sent"] = int(summary["sent"]) + 1
        elif result.status == "failed":
            summary["failed"] = int(summary["failed"]) + 1
        elif result.status == "blocked":
            summary["blocked"] = int(summary["blocked"]) + 1
        elif result.status == "skipped":
            summary["skipped"] = int(summary["skipped"]) + 1

    summary["results"] = [
        {
            "application_id": result.application_id,
            "status": result.status,
            "issues": [issue.code for issue in result.issues],
        }
        for result in send_results
    ]
    return summary
