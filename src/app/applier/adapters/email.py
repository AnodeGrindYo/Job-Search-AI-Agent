"""Email channel preflight for automated applications.

This module defines the first bounded EVO-0026 contract: decide whether an
existing draft application has enough local data to be sent by email. It does
not open an SMTP connection and does not mutate the database.
"""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass

from app.qualification.profile import get_profile


EMAIL_CHANNEL = "email"


@dataclass(frozen=True, slots=True)
class EmailPreflightIssue:
    code: str
    message: str


@dataclass(frozen=True, slots=True)
class EmailApplicationDraft:
    application_id: int
    company_id: int
    job_opening_id: int | None
    recipient_email: str
    recipient_name: str | None
    sender_email: str
    sender_name: str | None
    subject: str
    cover_letter_body: str


@dataclass(frozen=True, slots=True)
class EmailPreflightResult:
    application_id: int
    channel: str
    ready: bool
    draft: EmailApplicationDraft | None
    issues: tuple[EmailPreflightIssue, ...]


def _clean(value: object) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def _looks_like_email(value: str | None) -> bool:
    if value is None:
        return False
    return "@" in value and "." in value.rsplit("@", 1)[-1]


def _build_sender_name(first_name: str | None, last_name: str | None) -> str | None:
    parts = [part for part in [_clean(first_name), _clean(last_name)] if part]
    if not parts:
        return None
    return " ".join(parts)


def _select_application_target_email(
    connection: sqlite3.Connection,
    *,
    company_id: int,
    job_opening_id: int | None,
) -> tuple[str | None, str | None]:
    rows = connection.execute(
        """
        SELECT contact_email, contact_name
        FROM application_targets
        WHERE company_id = ?
          AND contact_email IS NOT NULL
          AND contact_email != ''
          AND (
            job_opening_id = ?
            OR job_opening_id IS NULL
          )
        ORDER BY
          CASE WHEN job_opening_id = ? THEN 0 ELSE 1 END,
          confidence_score DESC,
          id ASC
        LIMIT 1;
        """,
        (company_id, job_opening_id, job_opening_id),
    ).fetchone()
    if rows is None:
        return None, None
    return _clean(rows[0]), _clean(rows[1])


def build_email_send_preflight(
    connection: sqlite3.Connection,
    application_id: int,
) -> EmailPreflightResult:
    """Build a send-ready email draft or explicit blocking issues.

    The email channel is intentionally read-only at this stage. A ready result
    means the future sender can use the returned draft; it does not mean an
    email has been sent.
    """

    row = connection.execute(
        """
        SELECT
            a.id,
            a.company_id,
            a.job_opening_id,
            a.status,
            a.cover_letter_body,
            a.contact_used,
            c.name,
            c.spontaneous_application_email,
            jo.raw_title,
            jo.normalized_title,
            at.contact_email,
            at.contact_name
        FROM applications a
        JOIN companies c ON c.id = a.company_id
        LEFT JOIN job_openings jo ON jo.id = a.job_opening_id
        LEFT JOIN application_targets at ON at.id = a.application_target_id
        WHERE a.id = ?;
        """,
        (application_id,),
    ).fetchone()

    if row is None:
        return EmailPreflightResult(
            application_id=application_id,
            channel=EMAIL_CHANNEL,
            ready=False,
            draft=None,
            issues=(
                EmailPreflightIssue(
                    code="application_not_found",
                    message=f"Application {application_id} does not exist.",
                ),
            ),
        )

    (
        _application_id,
        company_id,
        job_opening_id,
        status,
        cover_letter_body,
        contact_used,
        company_name,
        spontaneous_email,
        raw_title,
        normalized_title,
        target_email,
        target_name,
    ) = row

    profile = get_profile(connection)
    sender_email = _clean(profile.email if profile is not None else None)
    sender_name = _build_sender_name(
        profile.first_name if profile is not None else None,
        profile.last_name if profile is not None else None,
    )

    fallback_target_email, fallback_target_name = _select_application_target_email(
        connection,
        company_id=company_id,
        job_opening_id=job_opening_id,
    )
    recipient_email = (
        _clean(contact_used)
        if _looks_like_email(_clean(contact_used))
        else _clean(target_email)
        or fallback_target_email
        or _clean(spontaneous_email)
    )
    recipient_name = _clean(target_name) or fallback_target_name

    issues: list[EmailPreflightIssue] = []
    if status != "draft":
        issues.append(
            EmailPreflightIssue(
                code="application_not_draft",
                message="Only draft applications can be prepared for sending.",
            )
        )
    if not _clean(cover_letter_body):
        issues.append(
            EmailPreflightIssue(
                code="missing_cover_letter_body",
                message="Application has no persisted cover letter body.",
            )
        )
    if not _looks_like_email(sender_email):
        issues.append(
            EmailPreflightIssue(
                code="missing_sender_email",
                message="User profile has no valid sender email.",
            )
        )
    if not _looks_like_email(recipient_email):
        issues.append(
            EmailPreflightIssue(
                code="missing_recipient_email",
                message="No valid recipient email is available for this application.",
            )
        )

    if issues:
        return EmailPreflightResult(
            application_id=application_id,
            channel=EMAIL_CHANNEL,
            ready=False,
            draft=None,
            issues=tuple(issues),
        )

    title = _clean(normalized_title) or _clean(raw_title)
    subject_target = title or _clean(company_name) or "candidature"
    draft = EmailApplicationDraft(
        application_id=application_id,
        company_id=company_id,
        job_opening_id=job_opening_id,
        recipient_email=recipient_email,
        recipient_name=recipient_name,
        sender_email=sender_email,
        sender_name=sender_name,
        subject=f"Candidature - {subject_target}",
        cover_letter_body=_clean(cover_letter_body) or "",
    )
    return EmailPreflightResult(
        application_id=application_id,
        channel=EMAIL_CHANNEL,
        ready=True,
        draft=draft,
        issues=(),
    )
