"""Email channel preflight and bounded sending for automated applications.

This module defines the first bounded EVO-0026 contract: decide whether an
existing draft application has enough local data to be sent by email, then
send it through an injected transport when explicitly requested.
"""

from __future__ import annotations

import smtplib
import sqlite3
from dataclasses import dataclass
from email.message import EmailMessage
from typing import Protocol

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


@dataclass(frozen=True, slots=True)
class EmailTransportResult:
    provider_message_id: str | None = None


class EmailTransport(Protocol):
    def send(self, draft: EmailApplicationDraft) -> EmailTransportResult:
        """Send the draft email and return provider metadata."""


@dataclass(frozen=True, slots=True)
class EmailSendAttemptRecord:
    id: int
    application_id: int
    channel: str
    recipient: str
    sender: str
    subject: str
    status: str
    provider_message_id: str | None
    error_code: str | None
    error_message: str | None
    attempted_at: str

    @classmethod
    def from_row(cls, row: tuple[object, ...]) -> "EmailSendAttemptRecord":
        return cls(
            id=int(row[0]),
            application_id=int(row[1]),
            channel=str(row[2]),
            recipient=str(row[3]),
            sender=str(row[4]),
            subject=str(row[5]),
            status=str(row[6]),
            provider_message_id=_clean(row[7]),
            error_code=_clean(row[8]),
            error_message=_clean(row[9]),
            attempted_at=str(row[10]),
        )


@dataclass(frozen=True, slots=True)
class EmailSendResult:
    application_id: int
    channel: str
    status: str
    draft: EmailApplicationDraft | None
    attempt: EmailSendAttemptRecord | None
    issues: tuple[EmailPreflightIssue, ...]


@dataclass(frozen=True, slots=True)
class SmtpEmailTransport:
    host: str
    port: int
    username: str | None = None
    password: str | None = None
    use_tls: bool = True
    timeout: float = 30.0

    def send(self, draft: EmailApplicationDraft) -> EmailTransportResult:
        message = EmailMessage()
        message["From"] = _format_address(draft.sender_name, draft.sender_email)
        message["To"] = _format_address(draft.recipient_name, draft.recipient_email)
        message["Subject"] = draft.subject
        message.set_content(draft.cover_letter_body)

        with smtplib.SMTP(self.host, self.port, timeout=self.timeout) as smtp:
            if self.use_tls:
                smtp.starttls()
            if self.username:
                smtp.login(self.username, self.password or "")
            response = smtp.send_message(message)

        if response:
            raise RuntimeError(f"SMTP refused recipients: {sorted(response)}")
        return EmailTransportResult()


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


def _format_address(name: str | None, email: str) -> str:
    clean_name = _clean(name)
    if clean_name is None:
        return email
    return f"{clean_name} <{email}>"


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
    *,
    user_id: int = 1,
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
        WHERE a.id = ?
          AND a.user_id = ?;
        """,
        (application_id, user_id),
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

    profile = get_profile(connection, user_id=user_id)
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


def _get_successful_send_attempt(
    connection: sqlite3.Connection,
    *,
    application_id: int,
    channel: str,
    user_id: int = 1,
) -> EmailSendAttemptRecord | None:
    row = connection.execute(
        """
        SELECT
            asa.id,
            asa.application_id,
            asa.channel,
            asa.recipient,
            asa.sender,
            asa.subject,
            asa.status,
            asa.provider_message_id,
            asa.error_code,
            asa.error_message,
            asa.attempted_at
        FROM application_send_attempts asa
        JOIN applications a ON a.id = asa.application_id
        WHERE asa.application_id = ?
          AND asa.channel = ?
          AND asa.status = 'sent'
          AND a.user_id = ?
        ORDER BY asa.id ASC
        LIMIT 1;
        """,
        (application_id, channel, user_id),
    ).fetchone()
    if row is None:
        return None
    return EmailSendAttemptRecord.from_row(row)


def _create_send_attempt(
    connection: sqlite3.Connection,
    *,
    draft: EmailApplicationDraft,
    status: str,
    provider_message_id: str | None = None,
    error_code: str | None = None,
    error_message: str | None = None,
) -> EmailSendAttemptRecord:
    cursor = connection.execute(
        """
        INSERT INTO application_send_attempts (
            application_id,
            channel,
            recipient,
            sender,
            subject,
            status,
            provider_message_id,
            error_code,
            error_message
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?);
        """,
        (
            draft.application_id,
            EMAIL_CHANNEL,
            draft.recipient_email,
            draft.sender_email,
            draft.subject,
            status,
            provider_message_id,
            error_code,
            error_message,
        ),
    )
    row = connection.execute(
        """
        SELECT
            id,
            application_id,
            channel,
            recipient,
            sender,
            subject,
            status,
            provider_message_id,
            error_code,
            error_message,
            attempted_at
        FROM application_send_attempts
        WHERE id = ?;
        """,
        (cursor.lastrowid,),
    ).fetchone()
    if row is None:  # pragma: no cover - defensive guard
        raise RuntimeError("failed to load email send attempt after insert")
    return EmailSendAttemptRecord.from_row(row)


def _mark_application_sent(
    connection: sqlite3.Connection,
    *,
    draft: EmailApplicationDraft,
    user_id: int = 1,
) -> None:
    connection.execute(
        """
        UPDATE applications
        SET status = 'sent',
            applied_at = COALESCE(applied_at, CURRENT_TIMESTAMP),
            contact_used = ?,
            next_followup_at = datetime(COALESCE(applied_at, CURRENT_TIMESTAMP), '+7 days'),
            notes = CASE
                WHEN notes IS NULL OR notes = '' THEN 'sent via email adapter'
                WHEN instr(notes, 'sent via email adapter') > 0 THEN notes
                ELSE notes || char(10) || 'sent via email adapter'
            END
        WHERE id = ?
          AND user_id = ?;
        """,
        (draft.recipient_email, draft.application_id, user_id),
    )


def send_email_application(
    connection: sqlite3.Connection,
    application_id: int,
    *,
    transport: EmailTransport,
    user_id: int = 1,
) -> EmailSendResult:
    """Send one draft application email through an injected transport.

    The function is intentionally synchronous and single-application scoped for
    EVO-0026-B. Queueing, rate limiting, and autopilot integration remain out
    of scope for this slice.
    """

    existing = _get_successful_send_attempt(
        connection,
        application_id=application_id,
        channel=EMAIL_CHANNEL,
        user_id=user_id,
    )
    if existing is not None:
        return EmailSendResult(
            application_id=application_id,
            channel=EMAIL_CHANNEL,
            status="skipped",
            draft=None,
            attempt=existing,
            issues=(
                EmailPreflightIssue(
                    code="already_sent",
                    message="Application already has a successful email send attempt.",
                ),
            ),
        )

    preflight = build_email_send_preflight(
        connection,
        application_id,
        user_id=user_id,
    )
    if not preflight.ready or preflight.draft is None:
        return EmailSendResult(
            application_id=application_id,
            channel=EMAIL_CHANNEL,
            status="blocked",
            draft=None,
            attempt=None,
            issues=preflight.issues,
        )

    draft = preflight.draft
    try:
        transport_result = transport.send(draft)
    except Exception as exc:
        attempt = _create_send_attempt(
            connection,
            draft=draft,
            status="failed",
            error_code=exc.__class__.__name__,
            error_message=str(exc),
        )
        connection.commit()
        return EmailSendResult(
            application_id=application_id,
            channel=EMAIL_CHANNEL,
            status="failed",
            draft=draft,
            attempt=attempt,
            issues=(
                EmailPreflightIssue(
                    code="transport_failed",
                    message=str(exc),
                ),
            ),
        )

    attempt = _create_send_attempt(
        connection,
        draft=draft,
        status="sent",
        provider_message_id=transport_result.provider_message_id,
    )
    _mark_application_sent(connection, draft=draft, user_id=user_id)
    connection.commit()
    return EmailSendResult(
        application_id=application_id,
        channel=EMAIL_CHANNEL,
        status="sent",
        draft=draft,
        attempt=attempt,
        issues=(),
    )
