from __future__ import annotations

import sqlite3
from dataclasses import dataclass

from ._common import fetch_optional_single


APPLICATION_COLUMNS = (
    "id",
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
            company_id=row[1],
            job_opening_id=row[2],
            application_target_id=row[3],
            applied_at=row[4],
            application_type=row[5],
            cv_version=row[6],
            message_version=row[7],
            contact_used=row[8],
            status=row[9],
            next_followup_at=row[10],
            followup_count=int(row[11]) if row[11] is not None else 0,
            last_followup_at=row[12],
            response_detected_at=row[13],
            response_channel=row[14],
            result=row[15],
            evidence_path=row[16],
            notes=row[17],
            cover_letter_body=row[18],
        )


def get_application_by_id(
    connection: sqlite3.Connection,
    application_id: int,
) -> ApplicationRecord | None:
    return fetch_optional_single(
        connection,
        f"SELECT {APPLICATION_SELECT} FROM applications WHERE id = ?;",
        (application_id,),
        ApplicationRecord.from_row,
        entity_name="application",
        lookup_description=f"id={application_id}",
    )


def list_applications_for_company(
    connection: sqlite3.Connection,
    company_id: int,
) -> tuple[ApplicationRecord, ...]:
    rows = connection.execute(
        f"""
        SELECT {APPLICATION_SELECT}
        FROM applications
        WHERE company_id = ?
        ORDER BY id;
        """,
        (company_id,),
    ).fetchall()
    return tuple(ApplicationRecord.from_row(row) for row in rows)


def list_applications_for_target(
    connection: sqlite3.Connection,
    application_target_id: int,
) -> tuple[ApplicationRecord, ...]:
    rows = connection.execute(
        f"""
        SELECT {APPLICATION_SELECT}
        FROM applications
        WHERE application_target_id = ?
        ORDER BY id;
        """,
        (application_target_id,),
    ).fetchall()
    return tuple(ApplicationRecord.from_row(row) for row in rows)


def create_application(
    connection: sqlite3.Connection,
    *,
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
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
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
        ),
    )
    application = get_application_by_id(connection, cursor.lastrowid)
    if application is None:  # pragma: no cover - defensive guard
        raise RuntimeError("failed to load application after insert")
    return application


def update_application(
    connection: sqlite3.Connection,
    *,
    application_id: int,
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
        WHERE id = ?;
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
        ),
    )
    application = get_application_by_id(connection, application_id)
    if application is None:  # pragma: no cover - defensive guard
        raise RuntimeError("failed to load application after update")
    return application
