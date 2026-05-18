"""Direct API application channel with injectable transport.

This adapter prepares a bounded request contract from local database metadata.
It never performs network I/O unless the caller supplies a transport.
"""

from __future__ import annotations

import json
import os
import sqlite3
from dataclasses import dataclass
from typing import Protocol

from app.qualification.profile import get_profile


API_CHANNEL = "api"
SUPPORTED_METHODS = frozenset({"POST", "PUT", "PATCH"})


@dataclass(frozen=True, slots=True)
class ApiPreflightIssue:
    code: str
    message: str


@dataclass(frozen=True, slots=True)
class DirectApiApplicationDraft:
    application_id: int
    company_id: int
    job_opening_id: int | None
    application_target_id: int
    endpoint_url: str
    method: str
    sender_email: str
    sender_name: str | None
    subject: str
    payload: dict[str, object]
    contract: dict[str, object]
    credential_env_var: str | None


@dataclass(frozen=True, slots=True)
class ApiPreflightResult:
    application_id: int
    channel: str
    ready: bool
    draft: DirectApiApplicationDraft | None
    issues: tuple[ApiPreflightIssue, ...]


@dataclass(frozen=True, slots=True)
class DirectApiTransportResult:
    provider_message_id: str | None = None


class DirectApiTransport(Protocol):
    def submit(self, draft: DirectApiApplicationDraft) -> DirectApiTransportResult:
        """Submit the prepared API draft and return provider metadata."""


@dataclass(frozen=True, slots=True)
class ApiSendAttemptRecord:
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
    def from_row(cls, row: tuple[object, ...]) -> "ApiSendAttemptRecord":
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
class ApiSendResult:
    application_id: int
    channel: str
    status: str
    draft: DirectApiApplicationDraft | None
    attempt: ApiSendAttemptRecord | None
    issues: tuple[ApiPreflightIssue, ...]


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


def _load_contract(raw_contract: str | None) -> tuple[dict[str, object] | None, ApiPreflightIssue | None]:
    text = _clean(raw_contract)
    if text is None:
        return None, ApiPreflightIssue(
            code="missing_api_contract",
            message="API application target has no api_contract_json metadata.",
        )
    try:
        parsed = json.loads(text)
    except json.JSONDecodeError as exc:
        return None, ApiPreflightIssue(
            code="invalid_api_contract_json",
            message=f"API contract JSON is invalid: {exc.msg}.",
        )
    if not isinstance(parsed, dict):
        return None, ApiPreflightIssue(
            code="invalid_api_contract_json",
            message="API contract JSON must be an object.",
        )
    return parsed, None


def _select_api_target(
    connection: sqlite3.Connection,
    *,
    application_id: int,
) -> tuple[int | None, str | None, str | None]:
    row = connection.execute(
        """
        SELECT
            a.application_target_id,
            at.apply_type,
            at.apply_url,
            at.api_contract_json
        FROM applications a
        LEFT JOIN application_targets at ON at.id = a.application_target_id
        WHERE a.id = ?;
        """,
        (application_id,),
    ).fetchone()
    if row is None:
        return None, None, None

    if row[0] is not None and row[1] == API_CHANNEL:
        return int(row[0]), _clean(row[2]), _clean(row[3])

    fallback = connection.execute(
        """
        SELECT at.id, at.apply_url, at.api_contract_json
        FROM applications a
        JOIN application_targets at ON at.company_id = a.company_id
        WHERE a.id = ?
          AND at.apply_type = 'api'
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
        return None, None, None
    return int(fallback[0]), _clean(fallback[1]), _clean(fallback[2])


def build_api_send_preflight(
    connection: sqlite3.Connection,
    application_id: int,
) -> ApiPreflightResult:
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
        return ApiPreflightResult(
            application_id=application_id,
            channel=API_CHANNEL,
            ready=False,
            draft=None,
            issues=(
                ApiPreflightIssue(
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

    profile = get_profile(connection)
    sender_email = _clean(profile.email if profile is not None else None)
    sender_name = _sender_name(
        profile.first_name if profile is not None else None,
        profile.last_name if profile is not None else None,
    )
    target_id, endpoint_url, raw_contract = _select_api_target(
        connection,
        application_id=application_id,
    )
    contract, contract_issue = _load_contract(raw_contract)

    issues: list[ApiPreflightIssue] = []
    if status != "draft":
        issues.append(
            ApiPreflightIssue(
                code="application_not_draft",
                message="Only draft applications can be prepared for API submission.",
            )
        )
    if not _clean(cover_letter_body):
        issues.append(
            ApiPreflightIssue(
                code="missing_cover_letter_body",
                message="Application has no persisted cover letter body.",
            )
        )
    if not _looks_like_email(sender_email):
        issues.append(
            ApiPreflightIssue(
                code="missing_sender_email",
                message="User profile has no valid sender email for API identity fields.",
            )
        )
    if target_id is None or not endpoint_url:
        issues.append(
            ApiPreflightIssue(
                code="missing_api_endpoint",
                message="No direct API application endpoint is available.",
            )
        )
    if contract_issue is not None:
        issues.append(contract_issue)

    method = "POST"
    credential_env_var: str | None = None
    if contract is not None:
        method = str(contract.get("method") or "POST").upper()
        if method not in SUPPORTED_METHODS:
            issues.append(
                ApiPreflightIssue(
                    code="unsupported_api_method",
                    message=f"API method {method!r} is not supported.",
                )
            )
        credential_env_var = _clean(contract.get("credential_env_var"))
        if credential_env_var and not _clean(os.environ.get(credential_env_var)):
            issues.append(
                ApiPreflightIssue(
                    code="missing_api_credentials",
                    message=f"Credential environment variable {credential_env_var!r} is not set.",
                )
            )

    if issues:
        return ApiPreflightResult(
            application_id=application_id,
            channel=API_CHANNEL,
            ready=False,
            draft=None,
            issues=tuple(issues),
        )

    title = _clean(normalized_title) or _clean(raw_title)
    subject_target = title or _clean(company_name) or "candidature"
    payload: dict[str, object] = {
        "application_id": application_id,
        "company_id": int(company_id),
        "job_opening_id": job_opening_id,
        "candidate": {
            "email": sender_email,
            "name": sender_name,
        },
        "cover_letter_body": _clean(cover_letter_body) or "",
    }
    draft = DirectApiApplicationDraft(
        application_id=application_id,
        company_id=int(company_id),
        job_opening_id=job_opening_id,
        application_target_id=int(target_id),
        endpoint_url=str(endpoint_url),
        method=method,
        sender_email=str(sender_email),
        sender_name=sender_name,
        subject=f"Candidature API - {subject_target}",
        payload=payload,
        contract=contract or {},
        credential_env_var=credential_env_var,
    )
    return ApiPreflightResult(
        application_id=application_id,
        channel=API_CHANNEL,
        ready=True,
        draft=draft,
        issues=(),
    )


def _get_successful_send_attempt(
    connection: sqlite3.Connection,
    *,
    application_id: int,
) -> ApiSendAttemptRecord | None:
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
        (application_id, API_CHANNEL),
    ).fetchone()
    return ApiSendAttemptRecord.from_row(row) if row is not None else None


def _create_send_attempt(
    connection: sqlite3.Connection,
    *,
    draft: DirectApiApplicationDraft,
    status: str,
    provider_message_id: str | None = None,
    error_code: str | None = None,
    error_message: str | None = None,
) -> ApiSendAttemptRecord:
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
            API_CHANNEL,
            draft.endpoint_url,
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
        raise RuntimeError("failed to load API send attempt after insert")
    return ApiSendAttemptRecord.from_row(row)


def _mark_application_sent(
    connection: sqlite3.Connection,
    *,
    draft: DirectApiApplicationDraft,
) -> None:
    connection.execute(
        """
        UPDATE applications
        SET status = 'sent',
            applied_at = COALESCE(applied_at, CURRENT_TIMESTAMP),
            contact_used = ?,
            next_followup_at = datetime(COALESCE(applied_at, CURRENT_TIMESTAMP), '+7 days'),
            notes = CASE
                WHEN notes IS NULL OR notes = '' THEN 'sent via API adapter'
                WHEN instr(notes, 'sent via API adapter') > 0 THEN notes
                ELSE notes || char(10) || 'sent via API adapter'
            END
        WHERE id = ?;
        """,
        (draft.endpoint_url, draft.application_id),
    )


def send_api_application(
    connection: sqlite3.Connection,
    application_id: int,
    *,
    transport: DirectApiTransport,
) -> ApiSendResult:
    existing = _get_successful_send_attempt(
        connection,
        application_id=application_id,
    )
    if existing is not None:
        return ApiSendResult(
            application_id=application_id,
            channel=API_CHANNEL,
            status="skipped",
            draft=None,
            attempt=existing,
            issues=(
                ApiPreflightIssue(
                    code="already_sent",
                    message="Application already has a successful API send attempt.",
                ),
            ),
        )

    preflight = build_api_send_preflight(connection, application_id)
    if not preflight.ready or preflight.draft is None:
        return ApiSendResult(
            application_id=application_id,
            channel=API_CHANNEL,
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
        return ApiSendResult(
            application_id=application_id,
            channel=API_CHANNEL,
            status="failed",
            draft=draft,
            attempt=attempt,
            issues=(
                ApiPreflightIssue(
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
    return ApiSendResult(
        application_id=application_id,
        channel=API_CHANNEL,
        status="sent",
        draft=draft,
        attempt=attempt,
        issues=(),
    )
