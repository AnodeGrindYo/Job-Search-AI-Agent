from __future__ import annotations

import os
import sqlite3
from datetime import datetime, timezone
from dataclasses import asdict
from typing import Any

from fastapi import APIRouter, Depends, Header, Query
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict

from app.auth.session import get_current_user
from app.auth.session import AuthUser
from app.db.persistence import (
    ApplicationRecord,
    get_api_idempotency_record,
    get_application_by_id,
    get_application_target_by_id,
    get_company_by_id,
    get_job_opening_by_id,
    store_api_idempotency_record,
    update_application,
)
from app.db.persistence.applications import APPLICATION_COLUMNS
from app.server.api_contract import (
    APIErrorEnvelope,
    PaginatedResponse,
    STANDARD_ERROR_RESPONSES,
    api_error_response,
    build_idempotency_request,
    idempotency_conflict_response,
    paginated_response,
    replay_idempotency_response,
)
from app.server.dependencies import get_db, get_runtime_config
from app.server.services.live_action_safety import (
    count_email_sends_for_quota,
    require_email_send_quota,
    require_send_consent,
)


router = APIRouter(tags=["applications"], dependencies=[Depends(get_current_user)])

DEFAULT_LIMIT = 50
MAX_LIMIT = 500
APPLICATIONS_CREATE_ROUTE_KEY = "POST /api/v1/applications"
APPLICATIONS_SEND_ROUTE_KEY = "POST /api/v1/applications/{application_id}/send"

SORT_SQL = {
    "applied_at": "a.applied_at",
    "status": "a.status",
    "company_name": "c.name",
    "opening_title": "jo.raw_title",
    "id": "a.id",
}

QUALIFIED_APPLICATION_SELECT = ", ".join(f"a.{column}" for column in APPLICATION_COLUMNS)
ALLOWED_APPLICATION_STATUSES = {
    "accepted",
    "applied",
    "draft",
    "interview",
    "offer",
    "queued",
    "rejected",
    "sent",
    "submitted",
    "withdrawn",
}


class ApplicationCreatePayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    opening_id: int | None = None
    company_id: int | None = None
    application_target_id: int | None = None
    application_date: str | None = None
    channel: str | None = None
    status: str = "draft"
    notes: str | None = None
    cv_version: str | None = None
    message_version: str | None = None
    next_followup_at: str | None = None
    result: str | None = None
    evidence_path: str | None = None


class ApplicationPatchPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: str | None = None
    application_date: str | None = None
    channel: str | None = None
    notes: str | None = None


class ApplicationLetterPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    message_version: str | None = None
    cover_letter_body: str | None = None
    notes: str | None = None


def _error_response(status_code: int, *, error: str, code: str) -> JSONResponse:
    return api_error_response(status_code, code=code, message=error)


def _application_not_found(application_id: int) -> JSONResponse:
    return _error_response(
        404,
        error=f"Application not found: {application_id}",
        code="APPLICATION_NOT_FOUND",
    )


def _company_not_found(company_id: int) -> JSONResponse:
    return _error_response(
        404,
        error=f"Company not found: {company_id}",
        code="COMPANY_NOT_FOUND",
    )


def _opening_not_found(opening_id: int) -> JSONResponse:
    return _error_response(
        404,
        error=f"Opening not found: {opening_id}",
        code="OPENING_NOT_FOUND",
    )


def _application_target_not_found(application_target_id: int) -> JSONResponse:
    return _error_response(
        404,
        error=f"Application target not found: {application_target_id}",
        code="APPLICATION_TARGET_NOT_FOUND",
    )


def _build_application_filters(
    *,
    user_id: int,
    status: str | None,
    company_id: int | None,
    opening_id: int | None,
) -> tuple[list[str], list[object]]:
    filters: list[str] = ["a.user_id = ?"]
    params: list[object] = [user_id]

    if status:
        filters.append("a.status = ?")
        params.append(status)

    if company_id is not None:
        filters.append("a.company_id = ?")
        params.append(company_id)

    if opening_id is not None:
        filters.append("a.job_opening_id = ?")
        params.append(opening_id)

    return filters, params


def _serialize_application_row(row: tuple[object, ...]) -> dict[str, object]:
    n = len(APPLICATION_COLUMNS)
    application = ApplicationRecord.from_row(row[:n])
    record = asdict(application)
    record["company_name"] = row[n]
    record["company_canonical_name"] = row[n + 1]
    record["opening_title"] = row[n + 2]
    record["opening_url"] = row[n + 3] or row[n + 4]
    return record


def _list_applications(
    connection: sqlite3.Connection,
    *,
    user_id: int,
    status: str | None,
    company_id: int | None,
    opening_id: int | None,
    sort: str,
    order: str,
    limit: int,
    offset: int,
) -> tuple[list[dict[str, object]], int]:
    filters, params = _build_application_filters(
        user_id=user_id,
        status=status,
        company_id=company_id,
        opening_id=opening_id,
    )
    where_clause = f" WHERE {' AND '.join(filters)}" if filters else ""
    sort_sql = SORT_SQL[sort]

    count_row = connection.execute(
        f"""
        SELECT COUNT(*)
        FROM applications a
        LEFT JOIN companies c ON c.id = a.company_id
        LEFT JOIN job_openings jo ON jo.id = a.job_opening_id
        {where_clause};
        """,
        params,
    ).fetchone()
    total = int(count_row[0]) if count_row is not None else 0

    rows = connection.execute(
        f"""
        SELECT
            {QUALIFIED_APPLICATION_SELECT},
            c.name AS company_name,
            c.canonical_name AS company_canonical_name,
            jo.raw_title AS opening_title,
            jo.canonical_url AS opening_canonical_url,
            jo.posting_url AS opening_posting_url
        FROM applications a
        LEFT JOIN companies c ON c.id = a.company_id
        LEFT JOIN job_openings jo ON jo.id = a.job_opening_id
        {where_clause}
        ORDER BY {sort_sql} {order.upper()}, a.id ASC
        LIMIT ? OFFSET ?;
        """,
        [*params, limit, offset],
    ).fetchall()

    return [_serialize_application_row(row) for row in rows], total


def _get_application_detail(
    connection: sqlite3.Connection,
    *,
    application_id: int,
    user_id: int,
) -> dict[str, object] | None:
    row = connection.execute(
        f"""
        SELECT
            {QUALIFIED_APPLICATION_SELECT},
            c.name AS company_name,
            c.canonical_name AS company_canonical_name,
            jo.raw_title AS opening_title,
            jo.canonical_url AS opening_canonical_url,
            jo.posting_url AS opening_posting_url
        FROM applications a
        LEFT JOIN companies c ON c.id = a.company_id
        LEFT JOIN job_openings jo ON jo.id = a.job_opening_id
        WHERE a.id = ?
          AND a.user_id = ?;
        """,
        (application_id, user_id),
    ).fetchone()
    if row is None:
        return None
    return _serialize_application_row(row)


def _get_saved_application_detail(
    connection: sqlite3.Connection,
    application: ApplicationRecord,
) -> dict[str, object]:
    detail = _get_application_detail(
        connection,
        application_id=application.id,
        user_id=application.user_id,
    )
    if detail is None:  # pragma: no cover - defensive guard
        raise RuntimeError(f"failed to load application detail for id={application.id}")
    return detail


def _validate_application_status(status: str) -> None:
    if status not in ALLOWED_APPLICATION_STATUSES:
        raise ValueError(f"Unsupported application status: {status}")


def _default_application_date() -> str:
    return datetime.now(timezone.utc).isoformat(sep=" ", timespec="seconds")


def _normalize_create_payload(payload: ApplicationCreatePayload) -> dict[str, object]:
    data = payload.model_dump(exclude_unset=True)
    opening_id = data.get("opening_id")
    company_id = data.get("company_id")

    if (opening_id is None and company_id is None) or (
        opening_id is not None and company_id is not None
    ):
        raise ValueError("Exactly one of opening_id or company_id is required")

    status = str(data.get("status", "draft")).strip()
    _validate_application_status(status)
    data["status"] = status
    data.setdefault("application_date", _default_application_date())
    return data


def _normalize_patch_payload(payload: ApplicationPatchPayload) -> dict[str, object]:
    updates = payload.model_dump(exclude_unset=True)
    if not updates:
        raise ValueError("Empty update payload")

    if "status" in updates:
        status = updates["status"]
        if status is None:
            raise ValueError("status cannot be null")
        status = str(status).strip()
        _validate_application_status(status)
        updates["status"] = status

    return updates


def _normalize_letter_payload(payload: ApplicationLetterPayload) -> dict[str, object]:
    updates = payload.model_dump(exclude_unset=True)
    if not updates:
        raise ValueError("Empty letter payload")

    if "message_version" in updates:
        value = updates["message_version"]
        if value is None or not str(value).strip():
            raise ValueError("message_version cannot be empty")
        updates["message_version"] = str(value).strip()

    if "cover_letter_body" in updates:
        value = updates["cover_letter_body"]
        if value is not None and not str(value).strip():
            raise ValueError("cover_letter_body cannot be empty string")
        updates["cover_letter_body"] = str(value).strip() if value is not None else None

    return updates


def _resolve_application_target(
    connection: sqlite3.Connection,
    *,
    application_target_id: int | None,
    company_id: int,
    opening_id: int | None,
) -> JSONResponse | None:
    if application_target_id is None:
        return None

    target = get_application_target_by_id(connection, application_target_id)
    if target is None:
        return _application_target_not_found(application_target_id)

    if target.company_id != company_id:
        return _error_response(
            400,
            error=(
                f"Application target {application_target_id} does not belong to company {company_id}"
            ),
            code="APPLICATION_TARGET_COMPANY_MISMATCH",
        )

    if opening_id is None and target.job_opening_id is not None:
        return _error_response(
            400,
            error=(
                f"Application target {application_target_id} is bound to opening {target.job_opening_id}"
            ),
            code="APPLICATION_TARGET_OPENING_MISMATCH",
        )

    if opening_id is not None and target.job_opening_id not in {None, opening_id}:
        return _error_response(
            400,
            error=(
                f"Application target {application_target_id} does not match opening {opening_id}"
            ),
            code="APPLICATION_TARGET_OPENING_MISMATCH",
        )

    return None


def _find_existing_application_id(
    connection: sqlite3.Connection,
    *,
    user_id: int,
    company_id: int,
    opening_id: int | None,
    application_type: str,
) -> int | None:
    if opening_id is not None:
        row = connection.execute(
            """
            SELECT id
            FROM applications
            WHERE user_id = ? AND company_id = ? AND job_opening_id = ?
            ORDER BY id ASC
            LIMIT 1;
            """,
            (user_id, company_id, opening_id),
        ).fetchone()
    else:
        row = connection.execute(
            """
            SELECT id
            FROM applications
            WHERE user_id = ?
              AND company_id = ?
              AND job_opening_id IS NULL
              AND application_type = ?
            ORDER BY id ASC
            LIMIT 1;
            """,
            (user_id, company_id, application_type),
        ).fetchone()
    return int(row[0]) if row is not None else None


def _save_application(
    connection: sqlite3.Connection,
    *,
    user_id: int,
    application_id: int | None,
    company_id: int,
    opening_id: int | None,
    application_target_id: int | None,
    application_type: str,
    application_date: str | None,
    channel: str | None,
    status: str,
    notes: str | None,
    cv_version: str | None,
    message_version: str | None,
    next_followup_at: str | None,
    result: str | None,
    evidence_path: str | None,
    cover_letter_body: str | None = None,
) -> ApplicationRecord:
    if application_id is None:
        from app.db.persistence import create_application

        application = create_application(
            connection,
            user_id=user_id,
            company_id=company_id,
            job_opening_id=opening_id,
            application_target_id=application_target_id,
            applied_at=application_date,
            application_type=application_type,
            cv_version=cv_version,
            message_version=message_version,
            contact_used=channel,
            status=status,
            next_followup_at=next_followup_at,
            result=result,
            evidence_path=evidence_path,
            notes=notes,
            cover_letter_body=cover_letter_body,
        )
    else:
        application = update_application(
            connection,
            application_id=application_id,
            user_id=user_id,
            company_id=company_id,
            job_opening_id=opening_id,
            application_target_id=application_target_id,
            applied_at=application_date,
            application_type=application_type,
            cv_version=cv_version,
            message_version=message_version,
            contact_used=channel,
            status=status,
            next_followup_at=next_followup_at,
            result=result,
            evidence_path=evidence_path,
            notes=notes,
            cover_letter_body=cover_letter_body,
        )
    connection.commit()
    return application


def _build_smtp_transport_from_environment():
    """Return a SmtpEmailTransport when SMTP env vars are set, else None."""
    host = os.environ.get("FASTJOBCRAWLER_SMTP_HOST")
    if not host:
        return None
    from app.applier.adapters.email import SmtpEmailTransport

    port = int(os.environ.get("FASTJOBCRAWLER_SMTP_PORT", "587"))
    return SmtpEmailTransport(
        host=host,
        port=port,
        username=os.environ.get("FASTJOBCRAWLER_SMTP_USERNAME"),
        password=os.environ.get("FASTJOBCRAWLER_SMTP_PASSWORD"),
        use_tls=os.environ.get("FASTJOBCRAWLER_SMTP_USE_TLS", "1") not in {"0", "false", "False"},
    )


@router.get(
    "/applications",
    response_model=PaginatedResponse,
    responses=STANDARD_ERROR_RESPONSES,
)
def list_applications(
    status: str | None = Query(default=None),
    company_id: int | None = Query(default=None),
    opening_id: int | None = Query(default=None),
    sort: str = Query(default="applied_at"),
    order: str = Query(default="desc"),
    limit: int = Query(default=DEFAULT_LIMIT, ge=1, le=MAX_LIMIT),
    offset: int = Query(default=0, ge=0),
    current_user: AuthUser = Depends(get_current_user),
    connection: sqlite3.Connection = Depends(get_db),
) -> dict[str, object]:
    if sort not in SORT_SQL:
        return _error_response(
            400,
            error=f"Unsupported sort field: {sort}",
            code="INVALID_SORT",
        )
    if order not in {"asc", "desc"}:
        return _error_response(
            400,
            error=f"Unsupported order value: {order}",
            code="INVALID_ORDER",
        )

    data, total = _list_applications(
        connection,
        user_id=current_user.id,
        status=status,
        company_id=company_id,
        opening_id=opening_id,
        sort=sort,
        order=order,
        limit=limit,
        offset=offset,
    )
    return paginated_response(data, total=total, limit=limit, offset=offset)


@router.get(
    "/applications/{application_id}",
    responses={404: {"model": APIErrorEnvelope}},
)
def get_application(
    application_id: int,
    current_user: AuthUser = Depends(get_current_user),
    connection: sqlite3.Connection = Depends(get_db),
) -> dict[str, object]:
    detail = _get_application_detail(
        connection,
        application_id=application_id,
        user_id=current_user.id,
    )
    if detail is None:
        return _application_not_found(application_id)
    return {"data": detail}


@router.post(
    "/applications",
    responses={
        400: {"model": APIErrorEnvelope},
        404: {"model": APIErrorEnvelope},
        409: {"model": APIErrorEnvelope},
    },
)
def create_application(
    payload: ApplicationCreatePayload,
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
    current_user: AuthUser = Depends(get_current_user),
    connection: sqlite3.Connection = Depends(get_db),
) -> dict[str, object]:
    try:
        idempotency_request = build_idempotency_request(
            key=idempotency_key,
            payload=payload.model_dump(mode="json"),
        )
    except ValueError as exc:
        return _error_response(
            400,
            error=str(exc),
            code="INVALID_IDEMPOTENCY_KEY",
        )
    if idempotency_request is not None:
        stored = get_api_idempotency_record(
            connection,
            user_id=current_user.id,
            method="POST",
            route_key=APPLICATIONS_CREATE_ROUTE_KEY,
            idempotency_key=idempotency_request.key,
        )
        if stored is not None:
            if stored.payload_hash != idempotency_request.payload_hash:
                return idempotency_conflict_response(
                    route_key=APPLICATIONS_CREATE_ROUTE_KEY,
                    request_hash=idempotency_request.payload_hash,
                    stored_hash=stored.payload_hash,
                )
            return replay_idempotency_response(
                status_code=stored.status_code,
                response_payload=stored.response_payload(),
            )

    try:
        data = _normalize_create_payload(payload)
    except ValueError as exc:
        return _error_response(
            400,
            error=str(exc),
            code="INVALID_APPLICATION_CREATE",
        )

    opening_id = data.get("opening_id")
    company_id = data.get("company_id")
    application_type = "opening_application" if opening_id is not None else "spontaneous_application"

    if opening_id is not None:
        opening = get_job_opening_by_id(connection, int(opening_id))
        if opening is None:
            return _opening_not_found(int(opening_id))
        company_id = opening.company_id
    else:
        company = get_company_by_id(connection, int(company_id))
        if company is None:
            return _company_not_found(int(company_id))

    assert company_id is not None
    application_target_error = _resolve_application_target(
        connection,
        application_target_id=data.get("application_target_id"),
        company_id=int(company_id),
        opening_id=int(opening_id) if opening_id is not None else None,
    )
    if application_target_error is not None:
        return application_target_error

    existing_application_id = _find_existing_application_id(
        connection,
        user_id=current_user.id,
        company_id=int(company_id),
        opening_id=int(opening_id) if opening_id is not None else None,
        application_type=application_type,
    )
    application = _save_application(
        connection,
        user_id=current_user.id,
        application_id=existing_application_id,
        company_id=int(company_id),
        opening_id=int(opening_id) if opening_id is not None else None,
        application_target_id=int(data["application_target_id"])
        if data.get("application_target_id") is not None
        else None,
        application_type=application_type,
        application_date=data.get("application_date"),
        channel=data.get("channel"),
        status=str(data["status"]),
        notes=data.get("notes"),
        cv_version=data.get("cv_version"),
        message_version=data.get("message_version"),
        next_followup_at=data.get("next_followup_at"),
        result=data.get("result"),
        evidence_path=data.get("evidence_path"),
    )
    response = {"data": _get_saved_application_detail(connection, application)}
    if idempotency_request is not None:
        response["idempotency"] = {
            "key": idempotency_request.key,
            "payload_hash": idempotency_request.payload_hash,
            "storage": "persistent",
        }
        store_api_idempotency_record(
            connection,
            user_id=current_user.id,
            method="POST",
            route_key=APPLICATIONS_CREATE_ROUTE_KEY,
            idempotency_key=idempotency_request.key,
            payload_hash=idempotency_request.payload_hash,
            status_code=200,
            response_payload=response,
        )
    return response


@router.patch("/applications/{application_id}")
def patch_application(
    application_id: int,
    payload: ApplicationPatchPayload,
    current_user: AuthUser = Depends(get_current_user),
    connection: sqlite3.Connection = Depends(get_db),
) -> dict[str, object]:
    application = get_application_by_id(
        connection,
        application_id,
        user_id=current_user.id,
    )
    if application is None:
        return _application_not_found(application_id)

    try:
        updates = _normalize_patch_payload(payload)
    except ValueError as exc:
        return _error_response(
            400,
            error=str(exc),
            code="INVALID_APPLICATION_UPDATE",
        )

    updated = _save_application(
        connection,
        user_id=current_user.id,
        application_id=application_id,
        company_id=application.company_id,
        opening_id=application.job_opening_id,
        application_target_id=application.application_target_id,
        application_type=application.application_type,
        application_date=updates.get("application_date", application.applied_at),
        channel=updates.get("channel", application.contact_used),
        status=updates.get("status", application.status),
        notes=updates.get("notes", application.notes),
        cv_version=application.cv_version,
        message_version=application.message_version,
        next_followup_at=application.next_followup_at,
        result=application.result,
        evidence_path=application.evidence_path,
        cover_letter_body=application.cover_letter_body,
    )
    return {"data": _get_saved_application_detail(connection, updated)}


@router.put("/applications/{application_id}/letter")
def update_application_letter(
    application_id: int,
    payload: ApplicationLetterPayload,
    current_user: AuthUser = Depends(get_current_user),
    connection: sqlite3.Connection = Depends(get_db),
) -> dict[str, object]:
    application = get_application_by_id(
        connection,
        application_id,
        user_id=current_user.id,
    )
    if application is None:
        return _application_not_found(application_id)

    try:
        updates = _normalize_letter_payload(payload)
    except ValueError as exc:
        return _error_response(
            400,
            error=str(exc),
            code="INVALID_APPLICATION_LETTER_UPDATE",
        )

    updated = _save_application(
        connection,
        user_id=current_user.id,
        application_id=application_id,
        company_id=application.company_id,
        opening_id=application.job_opening_id,
        application_target_id=application.application_target_id,
        application_type=application.application_type,
        application_date=application.applied_at,
        channel=application.contact_used,
        status=application.status,
        notes=updates.get("notes", application.notes),
        cv_version=application.cv_version,
        message_version=updates.get("message_version", application.message_version),
        next_followup_at=application.next_followup_at,
        result=application.result,
        evidence_path=application.evidence_path,
        cover_letter_body=updates.get("cover_letter_body", application.cover_letter_body),
    )
    detail = _get_saved_application_detail(connection, updated)
    detail["letter_storage"] = {
        "kind": "message_version_metadata",
        "field": "message_version",
    }
    return {"data": detail}


@router.post(
    "/applications/{application_id}/send",
    responses={
        400: {"model": APIErrorEnvelope},
        404: {"model": APIErrorEnvelope},
        409: {"model": APIErrorEnvelope},
    },
)
def send_application_email(
    application_id: int,
    dry_run: bool = Query(default=True),
    idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"),
    current_user: AuthUser = Depends(get_current_user),
    connection: sqlite3.Connection = Depends(get_db),
    runtime_config: Any = Depends(get_runtime_config),
) -> dict[str, object]:
    """Manually trigger an email send for a single draft application.

    Query params:
    - dry_run=true: run preflight checks only, do not send. This is the default.
    - dry_run=false: attempt a live send after ownership, consent, quota and SMTP checks.
    """
    from app.applier.adapters.email import (
        build_email_send_preflight,
        send_email_application,
    )

    try:
        idempotency_request = build_idempotency_request(
            key=idempotency_key,
            payload={"application_id": application_id, "dry_run": dry_run},
        )
    except ValueError as exc:
        return _error_response(
            400,
            error=str(exc),
            code="INVALID_IDEMPOTENCY_KEY",
        )

    owned = get_application_by_id(connection, application_id, user_id=current_user.id)
    if owned is None:
        return _application_not_found(application_id)

    if idempotency_request is not None:
        stored = get_api_idempotency_record(
            connection,
            user_id=current_user.id,
            method="POST",
            route_key=APPLICATIONS_SEND_ROUTE_KEY,
            idempotency_key=idempotency_request.key,
        )
        if stored is not None:
            if stored.payload_hash != idempotency_request.payload_hash:
                return idempotency_conflict_response(
                    route_key=APPLICATIONS_SEND_ROUTE_KEY,
                    request_hash=idempotency_request.payload_hash,
                    stored_hash=stored.payload_hash,
                )
            return replay_idempotency_response(
                status_code=stored.status_code,
                response_payload=stored.response_payload(),
            )

    if dry_run:
        preflight = build_email_send_preflight(
            connection,
            application_id,
            user_id=current_user.id,
        )
        if any(i.code == "application_not_found" for i in preflight.issues):
            return _application_not_found(application_id)
        status = "dry_run_ready" if preflight.ready else "dry_run_blocked"
        response = {
            "data": {
                "application_id": application_id,
                "channel": "email",
                "status": status,
                "dry_run": True,
                "recipient": preflight.draft.recipient_email if preflight.draft else None,
                "subject": preflight.draft.subject if preflight.draft else None,
                "issues": [
                    {"code": i.code, "message": i.message} for i in preflight.issues
                ],
            }
        }
        if idempotency_request is not None:
            store_api_idempotency_record(
                connection,
                user_id=current_user.id,
                method="POST",
                route_key=APPLICATIONS_SEND_ROUTE_KEY,
                idempotency_key=idempotency_request.key,
                payload_hash=idempotency_request.payload_hash,
                status_code=200,
                response_payload=response,
            )
        return response

    # Snapshot before the consent-gate row is written so its own "allowed" row
    # is not counted toward this request's quota.
    _prior_send_count = count_email_sends_for_quota(connection, user_id=current_user.id)

    require_send_consent(
        runtime_config,
        user_id=current_user.id,
        dry_run=False,
        connection=connection,
        action_type="application_email_send",
        target_type="application",
        target_id=str(application_id),
        metadata={"route": "applications.send"},
    )

    require_email_send_quota(
        connection,
        runtime_config,
        user_id=current_user.id,
        dry_run=False,
        prior_send_count=_prior_send_count,
        target_id=str(application_id),
        metadata={"route": "applications.send"},
    )

    transport = _build_smtp_transport_from_environment()
    if transport is None:
        return _error_response(
            503,
            error=(
                "SMTP transport is not configured. "
                "Set FASTJOBCRAWLER_SMTP_HOST to enable email sending."
            ),
            code="SMTP_NOT_CONFIGURED",
        )

    result = send_email_application(
        connection,
        application_id,
        transport=transport,
        user_id=current_user.id,
    )

    if any(i.code == "application_not_found" for i in result.issues):
        return _application_not_found(application_id)

    response_data: dict[str, object] = {
        "application_id": result.application_id,
        "channel": result.channel,
        "status": result.status,
        "dry_run": False,
        "recipient": (
            result.draft.recipient_email
            if result.draft
            else (result.attempt.recipient if result.attempt else None)
        ),
        "subject": (
            result.draft.subject
            if result.draft
            else (result.attempt.subject if result.attempt else None)
        ),
        "issues": [{"code": i.code, "message": i.message} for i in result.issues],
    }

    if result.status == "sent":
        response = {"data": response_data}
        if idempotency_request is not None:
            store_api_idempotency_record(
                connection,
                user_id=current_user.id,
                method="POST",
                route_key=APPLICATIONS_SEND_ROUTE_KEY,
                idempotency_key=idempotency_request.key,
                payload_hash=idempotency_request.payload_hash,
                status_code=200,
                response_payload=response,
            )
        return response
    if result.status == "skipped":
        return JSONResponse(status_code=409, content={"data": response_data})
    if result.status == "blocked":
        return JSONResponse(status_code=422, content={"data": response_data})
    # result.status == "failed"
    return JSONResponse(status_code=502, content={"data": response_data})
