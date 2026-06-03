from __future__ import annotations

import sqlite3
from dataclasses import dataclass

from ._common import fetch_optional_single


APPLICATION_COLUMNS = (
    "id",
    "user_id",
    "company_id",
    "job_opening_id",
    "application_target_id",
    "applied_at",
    "application_type",
    "cv_version",
    "message_version",
    "contact_used",
    "status",
    "next_followup_at",
    "followup_count",
    "last_followup_at",
    "response_detected_at",
    "response_channel",
    "result",
    "evidence_path",
    "notes",
    "cover_letter_body",
)

APPLICATION_SELECT = ", ".join(APPLICATION_COLUMNS)


@dataclass(frozen=True, slots=True)
class ApplicationRecord:
    id: int
    user_id: int
    company_id: int
    job_opening_id: int | None
    application_target_id: int | None
    applied_at: str | None
    application_type: str
    cv_version: str | None
    message_version: str | None
    contact_used: str | None
    status: str
    next_followup_at: str | None
    followup_count: int
    last_followup_at: str | None
    response_detected_at: str | None
    response_channel: str | None
    result: str | None
    evidence_path: str | None
    notes: str | None
    cover_letter_body: str | None

    @classmethod
    def from_row(cls, row: tuple[object, ...]) -> "ApplicationRecord":
        return cls(
            id=row[0],
            user_id=int(row[1]) if row[1] is not None else 1,
            company_id=row[2],
            job_opening_id=row[3],
            application_target_id=row[4],
            applied_at=row[5],
            application_type=row[6],
            cv_version=row[7],
            message_version=row[8],
            contact_used=row[9],
            status=row[10],
            next_followup_at=row[11],
            followup_count=int(row[12]) if row[12] is not None else 0,
            last_followup_at=row[13],
            response_detected_at=row[14],
            response_channel=row[15],
            result=row[16],
            evidence_path=row[17],
            notes=row[18],
            cover_letter_body=row[19],
        )


def get_application_by_id(
    connection: sqlite3.Connection,
    application_id: int,
    *,
    user_id: int | None = None,
) -> ApplicationRecord | None:
    owner_clause = " AND user_id = ?" if user_id is not None else ""
    params: tuple[object, ...] = (
        (application_id, user_id) if user_id is not None else (application_id,)
    )
    return fetch_optional_single(
        connection,
        f"SELECT {APPLICATION_SELECT} FROM applications WHERE id = ?{owner_clause};",
        params,
        ApplicationRecord.from_row,
        entity_name="application",
        lookup_description=(
            f"id={application_id}, user_id={user_id}"
            if user_id is not None
            else f"id={application_id}"
        ),
    )


def list_applications_for_company(
    connection: sqlite3.Connection,
    company_id: int,
    *,
    user_id: int | None = None,
) -> tuple[ApplicationRecord, ...]:
    owner_clause = " AND user_id = ?" if user_id is not None else ""
    params: tuple[object, ...] = (
        (company_id, user_id) if user_id is not None else (company_id,)
    )
    rows = connection.execute(
        f"""
        SELECT {APPLICATION_SELECT}
        FROM applications
        WHERE company_id = ?{owner_clause}
        ORDER BY id;
        """,
        params,
    ).fetchall()
    return tuple(ApplicationRecord.from_row(row) for row in rows)


def list_applications_for_target(
    connection: sqlite3.Connection,
    application_target_id: int,
    *,
    user_id: int | None = None,
) -> tuple[ApplicationRecord, ...]:
    owner_clause = " AND user_id = ?" if user_id is not None else ""
    params: tuple[object, ...] = (
        (application_target_id, user_id)
        if user_id is not None
        else (application_target_id,)
    )
    rows = connection.execute(
        f"""
        SELECT {APPLICATION_SELECT}
        FROM applications
        WHERE application_target_id = ?{owner_clause}
        ORDER BY id;
        """,
        params,
    ).fetchall()
    return tuple(ApplicationRecord.from_row(row) for row in rows)


def create_application(
    connection: sqlite3.Connection,
    *,
    user_id: int = 1,
    company_id: int,
    application_type: str,
    job_opening_id: int | None = None,
    application_target_id: int | None = None,
    applied_at: str | None = None,
    cv_version: str | None = None,
    message_version: str | None = None,
    contact_used: str | None = None,
    status: str = "draft",
    next_followup_at: str | None = None,
    followup_count: int = 0,
    last_followup_at: str | None = None,
    response_detected_at: str | None = None,
    response_channel: str | None = None,
    result: str | None = None,
    evidence_path: str | None = None,
    notes: str | None = None,
    cover_letter_body: str | None = None,
) -> ApplicationRecord:
    cursor = connection.execute(
        """
        INSERT INTO applications (
            user_id,
            company_id,
            job_opening_id,
            application_target_id,
            applied_at,
            application_type,
            cv_version,
            message_version,
            contact_used,
            status,
            next_followup_at,
            followup_count,
            last_followup_at,
            response_detected_at,
            response_channel,
            result,
            evidence_path,
            notes,
            cover_letter_body
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
        """,
        (
            user_id,
            company_id,
            job_opening_id,
            application_target_id,
            applied_at,
            application_type,
            cv_version,
            message_version,
            contact_used,
            status,
            next_followup_at,
            followup_count,
            last_followup_at,
            response_detected_at,
            response_channel,
            result,
            evidence_path,
            notes,
            cover_letter_body,
        ),
    )
    application = get_application_by_id(connection, cursor.lastrowid, user_id=user_id)
    if application is None:  # pragma: no cover - defensive guard
        raise RuntimeError("failed to load application after insert")
    return application


def update_application(
    connection: sqlite3.Connection,
    *,
    application_id: int,
    user_id: int | None = None,
    company_id: int,
    application_type: str,
    job_opening_id: int | None = None,
    application_target_id: int | None = None,
    applied_at: str | None = None,
    cv_version: str | None = None,
    message_version: str | None = None,
    contact_used: str | None = None,
    status: str = "draft",
    next_followup_at: str | None = None,
    followup_count: int = 0,
    last_followup_at: str | None = None,
    response_detected_at: str | None = None,
    response_channel: str | None = None,
    result: str | None = None,
    evidence_path: str | None = None,
    notes: str | None = None,
    cover_letter_body: str | None = None,
) -> ApplicationRecord:
    connection.execute(
        """
        UPDATE applications
        SET
            company_id = ?,
            job_opening_id = ?,
            application_target_id = ?,
            applied_at = ?,
            application_type = ?,
            cv_version = ?,
            message_version = ?,
            contact_used = ?,
            status = ?,
            next_followup_at = ?,
            followup_count = ?,
            last_followup_at = ?,
            response_detected_at = ?,
            response_channel = ?,
            result = ?,
            evidence_path = ?,
            notes = ?,
            cover_letter_body = ?
        WHERE id = ?
          AND (? IS NULL OR user_id = ?);
        """,
        (
            company_id,
            job_opening_id,
            application_target_id,
            applied_at,
            application_type,
            cv_version,
            message_version,
            contact_used,
            status,
            next_followup_at,
            followup_count,
            last_followup_at,
            response_detected_at,
            response_channel,
            result,
            evidence_path,
            notes,
            cover_letter_body,
            application_id,
            user_id,
            user_id,
        ),
    )
    application = get_application_by_id(connection, application_id, user_id=user_id)
    if application is None:  # pragma: no cover - defensive guard
        raise RuntimeError("failed to load application after update")
    return application
