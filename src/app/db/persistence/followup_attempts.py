from __future__ import annotations

import sqlite3
from dataclasses import dataclass

from ._common import fetch_optional_single


FOLLOWUP_ATTEMPT_COLUMNS = (
    "id",
    "application_id",
    "followup_number",
    "channel",
    "message_body",
    "status",
    "provider_message_id",
    "attempted_at",
)

FOLLOWUP_ATTEMPT_SELECT = ", ".join(FOLLOWUP_ATTEMPT_COLUMNS)


@dataclass(frozen=True, slots=True)
class FollowupAttemptRecord:
    id: int
    application_id: int
    followup_number: int
    channel: str
    message_body: str | None
    status: str
    provider_message_id: str | None
    attempted_at: str

    @classmethod
    def from_row(cls, row: tuple[object, ...]) -> "FollowupAttemptRecord":
        return cls(
            id=row[0],
            application_id=row[1],
            followup_number=row[2],
            channel=row[3],
            message_body=row[4],
            status=row[5],
            provider_message_id=row[6],
            attempted_at=row[7],
        )


def create_followup_attempt(
    connection: sqlite3.Connection,
    *,
    application_id: int,
    followup_number: int,
    channel: str = "email",
    message_body: str | None = None,
    status: str = "pending",
    provider_message_id: str | None = None,
) -> FollowupAttemptRecord:
    cursor = connection.execute(
        """
        INSERT INTO application_followup_attempts (
            application_id,
            followup_number,
            channel,
            message_body,
            status,
            provider_message_id
        )
        VALUES (?, ?, ?, ?, ?, ?);
        """,
        (
            application_id,
            followup_number,
            channel,
            message_body,
            status,
            provider_message_id,
        ),
    )
    record = fetch_optional_single(
        connection,
        f"SELECT {FOLLOWUP_ATTEMPT_SELECT} FROM application_followup_attempts WHERE id = ?;",
        (cursor.lastrowid,),
        FollowupAttemptRecord.from_row,
        entity_name="followup_attempt",
        lookup_description=f"id={cursor.lastrowid}",
    )
    if record is None:  # pragma: no cover - defensive guard
        raise RuntimeError("failed to load followup attempt after insert")
    return record


def list_followup_attempts_for_application(
    connection: sqlite3.Connection,
    application_id: int,
) -> tuple[FollowupAttemptRecord, ...]:
    rows = connection.execute(
        f"""
        SELECT {FOLLOWUP_ATTEMPT_SELECT}
        FROM application_followup_attempts
        WHERE application_id = ?
        ORDER BY followup_number ASC;
        """,
        (application_id,),
    ).fetchall()
    return tuple(FollowupAttemptRecord.from_row(row) for row in rows)
