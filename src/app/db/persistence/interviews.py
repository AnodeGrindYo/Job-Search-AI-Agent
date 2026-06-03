"""Persistence helpers for interview sessions and simulation responses."""

from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass, field
from typing import Any

from ._common import fetch_optional_single


INTERVIEW_SESSION_COLUMNS = (
    "id",
    "user_id",
    "application_id",
    "company_id",
    "opening_id",
    "scheduled_at",
    "status",
    "interview_type",
    "interviewer_persona",
    "context_snapshot_json",
    "questions_json",
    "overall_score",
    "summary_feedback_json",
    "notes",
    "started_at",
    "completed_at",
    "created_at",
    "updated_at",
)

INTERVIEW_SESSION_SELECT = ", ".join(INTERVIEW_SESSION_COLUMNS)

SIMULATION_RESPONSE_COLUMNS = (
    "id",
    "interview_session_id",
    "question_order",
    "question_text",
    "answer_text",
    "feedback_json",
    "score",
    "created_at",
)

SIMULATION_RESPONSE_SELECT = ", ".join(SIMULATION_RESPONSE_COLUMNS)


def _loads_json_dict(value: str | None) -> dict[str, Any]:
    if not value:
        return {}
    try:
        parsed = json.loads(value)
    except (TypeError, json.JSONDecodeError):
        return {}
    return parsed if isinstance(parsed, dict) else {}


def _loads_json_list(value: str | None) -> list[Any]:
    if not value:
        return []
    try:
        parsed = json.loads(value)
    except (TypeError, json.JSONDecodeError):
        return []
    return parsed if isinstance(parsed, list) else []


def _dumps_json(value: Any) -> str | None:
    if value in (None, [], {}):
        return None
    return json.dumps(value, ensure_ascii=False, sort_keys=True)


@dataclass(frozen=True, slots=True)
class InterviewSessionRecord:
    id: int
    user_id: int
    application_id: int | None
    company_id: int
    opening_id: int | None
    scheduled_at: str | None
    status: str
    interview_type: str
    interviewer_persona: str | None
    context_snapshot: dict[str, Any] = field(default_factory=dict)
    questions: list[dict[str, Any]] = field(default_factory=list)
    overall_score: float | None = None
    summary_feedback: dict[str, Any] = field(default_factory=dict)
    notes: str | None = None
    started_at: str | None = None
    completed_at: str | None = None
    created_at: str | None = None
    updated_at: str | None = None

    @classmethod
    def from_row(cls, row: tuple[Any, ...]) -> "InterviewSessionRecord":
        return cls(
            id=int(row[0]),
            user_id=int(row[1]),
            application_id=int(row[2]) if row[2] is not None else None,
            company_id=int(row[3]),
            opening_id=int(row[4]) if row[4] is not None else None,
            scheduled_at=row[5],
            status=str(row[6]),
            interview_type=str(row[7]),
            interviewer_persona=row[8],
            context_snapshot=_loads_json_dict(row[9]),
            questions=[
                item for item in _loads_json_list(row[10]) if isinstance(item, dict)
            ],
            overall_score=float(row[11]) if row[11] is not None else None,
            summary_feedback=_loads_json_dict(row[12]),
            notes=row[13],
            started_at=row[14],
            completed_at=row[15],
            created_at=row[16],
            updated_at=row[17],
        )


@dataclass(frozen=True, slots=True)
class SimulationResponseRecord:
    id: int
    interview_session_id: int
    question_order: int
    question_text: str
    answer_text: str
    feedback: dict[str, Any] = field(default_factory=dict)
    score: float = 0.0
    created_at: str | None = None

    @classmethod
    def from_row(cls, row: tuple[Any, ...]) -> "SimulationResponseRecord":
        return cls(
            id=int(row[0]),
            interview_session_id=int(row[1]),
            question_order=int(row[2]),
            question_text=str(row[3]),
            answer_text=str(row[4]),
            feedback=_loads_json_dict(row[5]),
            score=float(row[6]),
            created_at=row[7],
        )


def create_interview_session(
    connection: sqlite3.Connection,
    *,
    user_id: int = 1,
    company_id: int,
    application_id: int | None = None,
    opening_id: int | None = None,
    scheduled_at: str | None = None,
    interview_type: str = "screening",
    status: str = "scheduled",
    notes: str | None = None,
) -> InterviewSessionRecord:
    cursor = connection.execute(
        """
        INSERT INTO interview_sessions (
            user_id,
            application_id,
            company_id,
            opening_id,
            scheduled_at,
            status,
            interview_type,
            notes,
            updated_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP);
        """,
        (
            user_id,
            application_id,
            company_id,
            opening_id,
            scheduled_at,
            status,
            interview_type,
            notes,
        ),
    )
    session = get_interview_session_by_id(connection, cursor.lastrowid, user_id=user_id)
    if session is None:  # pragma: no cover - defensive guard
        raise RuntimeError("failed to load interview session after insert")
    return session


def get_interview_session_by_id(
    connection: sqlite3.Connection,
    interview_session_id: int,
    *,
    user_id: int | None = None,
) -> InterviewSessionRecord | None:
    filters = ["id = ?"]
    params: list[object] = [interview_session_id]
    lookup_description = f"id={interview_session_id}"
    if user_id is not None:
        filters.append("user_id = ?")
        params.append(user_id)
        lookup_description = f"id={interview_session_id}, user_id={user_id}"
    return fetch_optional_single(
        connection,
        f"SELECT {INTERVIEW_SESSION_SELECT} FROM interview_sessions WHERE {' AND '.join(filters)};",
        tuple(params),
        InterviewSessionRecord.from_row,
        entity_name="interview session",
        lookup_description=lookup_description,
    )


def list_upcoming_interview_sessions(
    connection: sqlite3.Connection,
    *,
    user_id: int | None = None,
    limit: int = 50,
    offset: int = 0,
) -> tuple[list[InterviewSessionRecord], int]:
    filters = [
        "status IN ('scheduled', 'in_progress')",
        "(scheduled_at IS NULL OR scheduled_at >= CURRENT_TIMESTAMP)",
    ]
    params: list[object] = []
    if user_id is not None:
        filters.append("user_id = ?")
        params.append(user_id)
    where_sql = " AND ".join(filters)
    total_row = connection.execute(
        f"""
        SELECT COUNT(*)
        FROM interview_sessions
        WHERE {where_sql};
        """,
        tuple(params),
    ).fetchone()
    total = int(total_row[0]) if total_row is not None else 0
    rows = connection.execute(
        f"""
        SELECT {INTERVIEW_SESSION_SELECT}
        FROM interview_sessions
        WHERE {where_sql}
        ORDER BY scheduled_at IS NULL ASC, scheduled_at ASC, id ASC
        LIMIT ? OFFSET ?;
        """,
        (*params, limit, offset),
    ).fetchall()
    return ([InterviewSessionRecord.from_row(row) for row in rows], total)


def update_interview_session_simulation(
    connection: sqlite3.Connection,
    *,
    interview_session_id: int,
    user_id: int | None = None,
    status: str,
    interviewer_persona: str,
    context_snapshot: dict[str, Any],
    questions: list[dict[str, Any]],
) -> InterviewSessionRecord:
    connection.execute(
        """
        UPDATE interview_sessions
        SET
            status = ?,
            interviewer_persona = ?,
            context_snapshot_json = ?,
            questions_json = ?,
            started_at = COALESCE(started_at, CURRENT_TIMESTAMP),
            updated_at = CURRENT_TIMESTAMP
        WHERE id = ?
          AND (? IS NULL OR user_id = ?);
        """,
        (
            status,
            interviewer_persona,
            _dumps_json(context_snapshot),
            _dumps_json(questions) or "[]",
            interview_session_id,
            user_id,
            user_id,
        ),
    )
    session = get_interview_session_by_id(connection, interview_session_id, user_id=user_id)
    if session is None:  # pragma: no cover - defensive guard
        raise RuntimeError("failed to load interview session after simulation update")
    return session


def finish_interview_session(
    connection: sqlite3.Connection,
    *,
    interview_session_id: int,
    user_id: int | None = None,
    overall_score: float,
    summary_feedback: dict[str, Any],
) -> InterviewSessionRecord:
    connection.execute(
        """
        UPDATE interview_sessions
        SET
            status = 'completed',
            overall_score = ?,
            summary_feedback_json = ?,
            completed_at = COALESCE(completed_at, CURRENT_TIMESTAMP),
            updated_at = CURRENT_TIMESTAMP
        WHERE id = ?
          AND (? IS NULL OR user_id = ?);
        """,
        (
            overall_score,
            _dumps_json(summary_feedback),
            interview_session_id,
            user_id,
            user_id,
        ),
    )
    session = get_interview_session_by_id(connection, interview_session_id, user_id=user_id)
    if session is None:  # pragma: no cover - defensive guard
        raise RuntimeError("failed to load interview session after completion")
    return session


def create_simulation_response(
    connection: sqlite3.Connection,
    *,
    interview_session_id: int,
    question_order: int,
    question_text: str,
    answer_text: str,
    feedback: dict[str, Any],
    score: float,
) -> SimulationResponseRecord:
    cursor = connection.execute(
        """
        INSERT INTO simulation_responses (
            interview_session_id,
            question_order,
            question_text,
            answer_text,
            feedback_json,
            score
        ) VALUES (?, ?, ?, ?, ?, ?);
        """,
        (
            interview_session_id,
            question_order,
            question_text,
            answer_text,
            _dumps_json(feedback),
            score,
        ),
    )
    response = get_simulation_response_by_id(connection, cursor.lastrowid)
    if response is None:  # pragma: no cover - defensive guard
        raise RuntimeError("failed to load simulation response after insert")
    return response


def get_simulation_response_by_id(
    connection: sqlite3.Connection,
    simulation_response_id: int,
) -> SimulationResponseRecord | None:
    return fetch_optional_single(
        connection,
        f"SELECT {SIMULATION_RESPONSE_SELECT} FROM simulation_responses WHERE id = ?;",
        (simulation_response_id,),
        SimulationResponseRecord.from_row,
        entity_name="simulation response",
        lookup_description=f"id={simulation_response_id}",
    )


def list_simulation_responses(
    connection: sqlite3.Connection,
    interview_session_id: int,
) -> list[SimulationResponseRecord]:
    rows = connection.execute(
        f"""
        SELECT {SIMULATION_RESPONSE_SELECT}
        FROM simulation_responses
        WHERE interview_session_id = ?
        ORDER BY question_order ASC;
        """,
        (interview_session_id,),
    ).fetchall()
    return [SimulationResponseRecord.from_row(row) for row in rows]
