"""Bounded application send queue for the autopilot.

The queue stays bounded: select eligible draft applications for the dispatcher
selected channel, cap them per cycle, and delegate the actual send to the
injected transport for the implemented channel.
"""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass

from app.applier.dispatcher import select_application_channel
from app.applier.adapters.email import (
    EMAIL_CHANNEL,
    EmailSendResult,
    EmailTransport,
    build_email_send_preflight,
    send_email_application,
)


@dataclass(frozen=True, slots=True)
class QueuedApplication:
    application_id: int
    company_id: int
    job_opening_id: int | None
    channel: str
    recipient_email: str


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
                recipient_email=preflight.draft.recipient_email,
            )
        )
        if limit is not None and len(queued) >= limit:
            break
    return tuple(queued)


def run_email_auto_apply_queue(
    connection: sqlite3.Connection,
    *,
    limit: int | None,
    dry_run: bool,
    transport: EmailTransport | None,
) -> dict[str, object]:
    """Process the bounded email queue for one worker cycle."""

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
