"""Webform channel preflight and bounded submission auditing.

The existing form filler builds deterministic fill plans only. This adapter
keeps that safety property by requiring an injected transport before any
external submission can happen.
"""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from typing import Protocol

from app.cv_profile import get_cv_profile
from app.db.persistence.cv_documents import CVDocumentRecord
from app.form_filler import FillPlanResult, build_fill_plan
from app.qualification.profile import get_profile


WEBFORM_CHANNEL = "webform"


@dataclass(frozen=True, slots=True)
class WebformPreflightIssue:
    code: str
    message: str


@dataclass(frozen=True, slots=True)
class WebformApplicationDraft:
    application_id: int
    company_id: int
    job_opening_id: int | None
    application_target_id: int | None
    apply_url: str
    sender: str
    subject: str
    fill_plan: FillPlanResult


@dataclass(frozen=True, slots=True)
class WebformPreflightResult:
    application_id: int
    channel: str
    ready: bool
    draft: WebformApplicationDraft | None
    issues: tuple[WebformPreflightIssue, ...]


@dataclass(frozen=True, slots=True)
class WebformTransportResult:
    provider_message_id: str | None = None


class WebformTransport(Protocol):
    def submit(self, draft: WebformApplicationDraft) -> WebformTransportResult:
        """Submit the prepared webform draft and return provider metadata."""


@dataclass(frozen=True, slots=True)
class WebformSendAttemptRecord:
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
    def from_row(cls, row: tuple[object, ...]) -> "WebformSendAttemptRecord":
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
class WebformSendResult:
    application_id: int
    channel: str
    status: str
    draft: WebformApplicationDraft | None
    attempt: WebformSendAttemptRecord | None
    issues: tuple[WebformPreflightIssue, ...]


def _clean(value: object) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    return text or None


def _looks_like_email(value: str | None) -> bool:
    if value is None:
        return False
    return "@" in value and "." in value.rsplit("@", 1)[-1]


def _sender_name(first_name: str | None, last_name: str | None) -> str | None:
    parts = [part for part in [_clean(first_name), _clean(last_name)] if part]
    return " ".join(parts) if parts else None


def _select_webform_target(
    connection: sqlite3.Connection,
    *,
    application_id: int,
) -> tuple[int | None, str | None]:
    row = connection.execute(
        """
        SELECT
            a.application_target_id,
            at.apply_url,
            c.spontaneous_application_url
        FROM applications a
        JOIN companies c ON c.id = a.company_id
        LEFT JOIN application_targets at ON at.id = a.application_target_id
        WHERE a.id = ?;
        """,
        (application_id,),
    ).fetchone()
    if row is None:
        return None, None

    target_id = int(row[0]) if row[0] is not None else None
    target_url = _clean(row[1])
    if target_url:
        return target_id, target_url

    fallback_url = _clean(row[2])
    if fallback_url:
        return None, fallback_url

    fallback = connection.execute(
        """
        SELECT at.id, at.apply_url
        FROM applications a
        JOIN application_targets at ON at.company_id = a.company_id
        WHERE a.id = ?
          AND at.apply_url IS NOT NULL
          AND at.apply_url != ''
          AND (at.job_opening_id = a.job_opening_id OR at.job_opening_id IS NULL)
        ORDER BY
          CASE WHEN at.job_opening_id = a.job_opening_id THEN 0 ELSE 1 END,
          at.confidence_score DESC,
          at.id ASC
        LIMIT 1;
        """,
        (application_id,),
    ).fetchone()
    if fallback is None:
        return None, None
    return int(fallback[0]), _clean(fallback[1])


def _load_template_for_url(connection: sqlite3.Connection, apply_url: str):
    from app.db.persistence.form_templates import FormTemplateRecord

    row = connection.execute(
        """
        SELECT
            id,
            platform,
            source_url,
            form_signature,
            form_name,
            learned,
            confidence_score,
            fields_json,
            mapping_json,
            failure_notes,
            created_at,
            updated_at
        FROM form_templates
        WHERE source_url = ?
        ORDER BY learned DESC, confidence_score DESC, id DESC
        LIMIT 1;
        """,
        (apply_url,),
    ).fetchone()
    return FormTemplateRecord.from_row(row) if row is not None else None


def _latest_cv_document_for_opening(
    connection: sqlite3.Connection,
    opening_id: int | None,
) -> CVDocumentRecord | None:
    if opening_id is None:
        return None
    row = connection.execute(
        """
        SELECT
            id,
            opening_id,
            template,
            language,
            profile_snapshot_json,
            opening_snapshot_json,
            content_json,
            ats_score,
            ats_keywords_json,
            ats_missing_keywords_json,
            generation_notes_json,
            status,
            created_at,
            updated_at
        FROM cv_documents
        WHERE opening_id = ?
          AND status = 'generated'
        ORDER BY id DESC
        LIMIT 1;
        """,
        (opening_id,),
    ).fetchone()
    return CVDocumentRecord.from_row(row) if row is not None else None


def build_webform_send_preflight(
    connection: sqlite3.Connection,
    application_id: int,
) -> WebformPreflightResult:
    row = connection.execute(
        """
        SELECT
            a.id,
            a.company_id,
            a.job_opening_id,
            a.status,
            a.cover_letter_body,
            c.name,
            jo.raw_title,
            jo.normalized_title
        FROM applications a
        JOIN companies c ON c.id = a.company_id
        LEFT JOIN job_openings jo ON jo.id = a.job_opening_id
        WHERE a.id = ?;
        """,
        (application_id,),
    ).fetchone()
    if row is None:
        return WebformPreflightResult(
            application_id=application_id,
            channel=WEBFORM_CHANNEL,
            ready=False,
            draft=None,
            issues=(
                WebformPreflightIssue(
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
        company_name,
        raw_title,
        normalized_title,
    ) = row

    target_id, apply_url = _select_webform_target(
        connection,
        application_id=application_id,
    )
    profile = get_profile(connection)
    sender_email = _clean(profile.email if profile is not None else None)
    sender_name = _sender_name(
        profile.first_name if profile is not None else None,
        profile.last_name if profile is not None else None,
    )

    issues: list[WebformPreflightIssue] = []
    if status != "draft":
        issues.append(
            WebformPreflightIssue(
                code="application_not_draft",
                message="Only draft applications can be prepared for webform submission.",
            )
        )
    if not _clean(cover_letter_body):
        issues.append(
            WebformPreflightIssue(
                code="missing_cover_letter_body",
                message="Application has no persisted cover letter body.",
            )
        )
    if not _looks_like_email(sender_email):
        issues.append(
            WebformPreflightIssue(
                code="missing_sender_email",
                message="User profile has no valid sender email for form identity fields.",
            )
        )
    if not apply_url:
        issues.append(
            WebformPreflightIssue(
                code="missing_apply_url",
                message="No webform apply URL is available for this application.",
            )
        )
    if issues:
        return WebformPreflightResult(
            application_id=application_id,
            channel=WEBFORM_CHANNEL,
            ready=False,
            draft=None,
            issues=tuple(issues),
        )

    template = _load_template_for_url(connection, apply_url)
    if template is None:
        return WebformPreflightResult(
            application_id=application_id,
            channel=WEBFORM_CHANNEL,
            ready=False,
            draft=None,
            issues=(
                WebformPreflightIssue(
                    code="missing_form_template",
                    message="No learned or analyzed form template is available for the webform URL.",
                ),
            ),
        )

    plan = build_fill_plan(
        platform=template.platform,
        source_url=template.source_url,
        form_signature=template.form_signature,
        form_name=template.form_name,
        template_id=template.id,
        template_learned=template.learned,
        fields=template.fields,
        mapping=template.mapping,
        cv_profile=get_cv_profile(connection),
        user_profile=profile,
        cv_document=_latest_cv_document_for_opening(connection, job_opening_id),
        cover_letter_body=_clean(cover_letter_body),
        warnings=[],
    )

    blocking_statuses = {
        "manual_required",
        "missing_profile_data",
        "missing_cv_document",
        "unsupported",
    }
    blocking_fields = [
        field for field in plan.fields if field.status in blocking_statuses and field.required
    ]
    if blocking_fields:
        return WebformPreflightResult(
            application_id=application_id,
            channel=WEBFORM_CHANNEL,
            ready=False,
            draft=None,
            issues=tuple(
                WebformPreflightIssue(
                    code=f"field_{field.status}",
                    message=f"Required webform field {field.field_name!r} is {field.status}.",
                )
                for field in blocking_fields
            ),
        )

    title = _clean(normalized_title) or _clean(raw_title)
    subject_target = title or _clean(company_name) or "candidature"
    sender = sender_name or sender_email or "local-user"
    draft = WebformApplicationDraft(
        application_id=application_id,
        company_id=int(company_id),
        job_opening_id=job_opening_id,
        application_target_id=target_id,
        apply_url=apply_url,
        sender=sender,
        subject=f"Candidature webform - {subject_target}",
        fill_plan=plan,
    )
    return WebformPreflightResult(
        application_id=application_id,
        channel=WEBFORM_CHANNEL,
        ready=True,
        draft=draft,
        issues=(),
    )


def _get_successful_send_attempt(
    connection: sqlite3.Connection,
    *,
    application_id: int,
) -> WebformSendAttemptRecord | None:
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
        WHERE application_id = ?
          AND channel = ?
          AND status = 'sent'
        ORDER BY id ASC
        LIMIT 1;
        """,
        (application_id, WEBFORM_CHANNEL),
    ).fetchone()
    return WebformSendAttemptRecord.from_row(row) if row is not None else None


def _create_send_attempt(
    connection: sqlite3.Connection,
    *,
    draft: WebformApplicationDraft,
    status: str,
    provider_message_id: str | None = None,
    error_code: str | None = None,
    error_message: str | None = None,
) -> WebformSendAttemptRecord:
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
            WEBFORM_CHANNEL,
            draft.apply_url,
            draft.sender,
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
        raise RuntimeError("failed to load webform send attempt after insert")
    return WebformSendAttemptRecord.from_row(row)


def _mark_application_sent(
    connection: sqlite3.Connection,
    *,
    draft: WebformApplicationDraft,
) -> None:
    connection.execute(
        """
        UPDATE applications
        SET status = 'sent',
            applied_at = COALESCE(applied_at, CURRENT_TIMESTAMP),
            contact_used = ?,
            next_followup_at = datetime(COALESCE(applied_at, CURRENT_TIMESTAMP), '+7 days'),
            notes = CASE
                WHEN notes IS NULL OR notes = '' THEN 'sent via webform adapter'
                WHEN instr(notes, 'sent via webform adapter') > 0 THEN notes
                ELSE notes || char(10) || 'sent via webform adapter'
            END
        WHERE id = ?;
        """,
        (draft.apply_url, draft.application_id),
    )


def send_webform_application(
    connection: sqlite3.Connection,
    application_id: int,
    *,
    transport: WebformTransport,
) -> WebformSendResult:
    existing = _get_successful_send_attempt(
        connection,
        application_id=application_id,
    )
    if existing is not None:
        return WebformSendResult(
            application_id=application_id,
            channel=WEBFORM_CHANNEL,
            status="skipped",
            draft=None,
            attempt=existing,
            issues=(
                WebformPreflightIssue(
                    code="already_sent",
                    message="Application already has a successful webform send attempt.",
                ),
            ),
        )

    preflight = build_webform_send_preflight(connection, application_id)
    if not preflight.ready or preflight.draft is None:
        return WebformSendResult(
            application_id=application_id,
            channel=WEBFORM_CHANNEL,
            status="blocked",
            draft=None,
            attempt=None,
            issues=preflight.issues,
        )

    draft = preflight.draft
    try:
        transport_result = transport.submit(draft)
    except Exception as exc:
        attempt = _create_send_attempt(
            connection,
            draft=draft,
            status="failed",
            error_code=exc.__class__.__name__,
            error_message=str(exc),
        )
        connection.commit()
        return WebformSendResult(
            application_id=application_id,
            channel=WEBFORM_CHANNEL,
            status="failed",
            draft=draft,
            attempt=attempt,
            issues=(
                WebformPreflightIssue(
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
    _mark_application_sent(connection, draft=draft)
    connection.commit()
    return WebformSendResult(
        application_id=application_id,
        channel=WEBFORM_CHANNEL,
        status="sent",
        draft=draft,
        attempt=attempt,
        issues=(),
    )
