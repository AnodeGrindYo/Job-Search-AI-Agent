"""Persistence helpers for application outcome feedback learning."""

from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass, field
from typing import Any

from ._common import fetch_optional_single
from .applications import ApplicationRecord, get_application_by_id


VALID_FEEDBACK_OUTCOMES = frozenset(
    {"reply", "silence", "refusal", "interview", "offer", "withdrawn", "unknown"}
)
VALID_FEEDBACK_SOURCES = frozenset({"manual", "derived", "imported"})

LEARNING_FEEDBACK_COLUMNS = (
    "id",
    "user_id",
    "application_id",
    "company_id",
    "job_opening_id",
    "cv_document_id",
    "outcome",
    "outcome_at",
    "source",
    "channel",
    "template",
    "cv_version",
    "message_version",
    "contact_used",
    "score",
    "notes",
    "evidence_json",
    "created_at",
    "updated_at",
)

LEARNING_FEEDBACK_SELECT = ", ".join(LEARNING_FEEDBACK_COLUMNS)


class LearningFeedbackValidationError(ValueError):
    """Raised when feedback data cannot be stored safely."""


class LearningFeedbackApplicationNotFound(LearningFeedbackValidationError):
    """Raised when feedback targets a missing application."""


class LearningFeedbackCVDocumentNotFound(LearningFeedbackValidationError):
    """Raised when feedback references a missing CV document."""


class LearningFeedbackAttributionError(LearningFeedbackValidationError):
    """Raised when feedback attribution conflicts with stored local evidence."""


def _loads_json_dict(value: str | None) -> dict[str, Any]:
    if not value:
        return {}
    try:
        parsed = json.loads(value)
    except (TypeError, json.JSONDecodeError):
        return {}
    return parsed if isinstance(parsed, dict) else {}


def _dumps_json(value: Any) -> str | None:
    if value in (None, {}, []):
        return None
    return json.dumps(value, ensure_ascii=False, sort_keys=True)


@dataclass(frozen=True, slots=True)
class LearningFeedbackRecord:
    id: int
    user_id: int
    application_id: int
    company_id: int
    job_opening_id: int | None
    cv_document_id: int | None
    outcome: str
    outcome_at: str
    source: str
    channel: str | None
    template: str | None
    cv_version: str | None
    message_version: str | None
    contact_used: str | None
    score: float | None
    notes: str | None
    evidence: dict[str, Any] = field(default_factory=dict)
    created_at: str | None = None
    updated_at: str | None = None

    @classmethod
    def from_row(cls, row: tuple[Any, ...]) -> "LearningFeedbackRecord":
        return cls(
            id=int(row[0]),
            user_id=int(row[1]) if row[1] is not None else 1,
            application_id=int(row[2]),
            company_id=int(row[3]),
            job_opening_id=int(row[4]) if row[4] is not None else None,
            cv_document_id=int(row[5]) if row[5] is not None else None,
            outcome=str(row[6]),
            outcome_at=str(row[7]),
            source=str(row[8]),
            channel=row[9],
            template=row[10],
            cv_version=row[11],
            message_version=row[12],
            contact_used=row[13],
            score=float(row[14]) if row[14] is not None else None,
            notes=row[15],
            evidence=_loads_json_dict(row[16]),
            created_at=row[17],
            updated_at=row[18],
        )


def _validate_outcome(outcome: str) -> None:
    if outcome not in VALID_FEEDBACK_OUTCOMES:
        allowed = ", ".join(sorted(VALID_FEEDBACK_OUTCOMES))
        raise LearningFeedbackValidationError(
            f"unsupported feedback outcome {outcome!r}; expected one of: {allowed}"
        )


def _validate_source(source: str) -> None:
    if source not in VALID_FEEDBACK_SOURCES:
        allowed = ", ".join(sorted(VALID_FEEDBACK_SOURCES))
        raise LearningFeedbackValidationError(
            f"unsupported feedback source {source!r}; expected one of: {allowed}"
        )


def _validate_score(score: float | None) -> None:
    if score is not None and not 0.0 <= score <= 100.0:
        raise LearningFeedbackValidationError("feedback score must be between 0 and 100")


def _load_cv_document_attribution(
    connection: sqlite3.Connection,
    *,
    cv_document_id: int,
    expected_opening_id: int | None,
    user_id: int | None = None,
) -> tuple[int, str]:
    owner_clause = " AND user_id = ?" if user_id is not None else ""
    params: tuple[object, ...] = (
        (cv_document_id, user_id) if user_id is not None else (cv_document_id,)
    )
    row = connection.execute(
        f"""
        SELECT opening_id, template
        FROM cv_documents
        WHERE id = ?{owner_clause};
        """,
        params,
    ).fetchone()
    if row is None:
        raise LearningFeedbackCVDocumentNotFound(
            f"CV document not found: {cv_document_id}"
        )

    cv_opening_id = int(row[0])
    if expected_opening_id is not None and cv_opening_id != expected_opening_id:
        raise LearningFeedbackAttributionError(
            "CV document opening does not match the feedback application opening"
        )

    return cv_opening_id, str(row[1])


def create_learning_feedback(
    connection: sqlite3.Connection,
    *,
    user_id: int = 1,
    application_id: int,
    outcome: str,
    outcome_at: str | None = None,
    source: str = "manual",
    company_id: int | None = None,
    job_opening_id: int | None = None,
    cv_document_id: int | None = None,
    channel: str | None = None,
    template: str | None = None,
    cv_version: str | None = None,
    message_version: str | None = None,
    contact_used: str | None = None,
    score: float | None = None,
    notes: str | None = None,
    evidence: dict[str, Any] | None = None,
) -> LearningFeedbackRecord:
    _validate_outcome(outcome)
    _validate_source(source)
    _validate_score(score)

    application = get_application_by_id(connection, application_id, user_id=user_id)
    if application is None:
        raise LearningFeedbackApplicationNotFound(
            f"application not found: {application_id}"
        )
    if company_id is not None and company_id != application.company_id:
        raise LearningFeedbackAttributionError(
            "feedback company does not match the target application company"
        )
    if (
        job_opening_id is not None
        and application.job_opening_id is not None
        and job_opening_id != application.job_opening_id
    ):
        raise LearningFeedbackAttributionError(
            "feedback opening does not match the target application opening"
        )

    resolved_company_id = company_id if company_id is not None else application.company_id
    resolved_opening_id = (
        job_opening_id if job_opening_id is not None else application.job_opening_id
    )
    resolved_template = template

    if cv_document_id is not None:
        cv_opening_id, cv_template = _load_cv_document_attribution(
            connection,
            cv_document_id=cv_document_id,
            expected_opening_id=resolved_opening_id,
            user_id=user_id,
        )
        if resolved_opening_id is None:
            resolved_opening_id = cv_opening_id
        resolved_template = resolved_template or cv_template

    cursor = connection.execute(
        """
        INSERT INTO learning_feedback (
            user_id,
            application_id,
            company_id,
            job_opening_id,
            cv_document_id,
            outcome,
            outcome_at,
            source,
            channel,
            template,
            cv_version,
            message_version,
            contact_used,
            score,
            notes,
            evidence_json,
            updated_at
        ) VALUES (?, ?, ?, ?, ?, ?, COALESCE(?, CURRENT_TIMESTAMP), ?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP);
        """,
        (
            user_id,
            application.id,
            resolved_company_id,
            resolved_opening_id,
            cv_document_id,
            outcome,
            outcome_at,
            source,
            channel,
            resolved_template,
            cv_version if cv_version is not None else application.cv_version,
            message_version if message_version is not None else application.message_version,
            contact_used if contact_used is not None else application.contact_used,
            score,
            notes,
            _dumps_json(evidence or {}),
        ),
    )
    feedback = get_learning_feedback_by_id(connection, cursor.lastrowid, user_id=user_id)
    if feedback is None:  # pragma: no cover - defensive guard
        raise RuntimeError("failed to load learning feedback after insert")
    return feedback


def get_learning_feedback_by_id(
    connection: sqlite3.Connection,
    feedback_id: int,
    *,
    user_id: int | None = None,
) -> LearningFeedbackRecord | None:
    owner_clause = " AND user_id = ?" if user_id is not None else ""
    params: tuple[object, ...] = (
        (feedback_id, user_id) if user_id is not None else (feedback_id,)
    )
    return fetch_optional_single(
        connection,
        f"SELECT {LEARNING_FEEDBACK_SELECT} FROM learning_feedback WHERE id = ?{owner_clause};",
        params,
        LearningFeedbackRecord.from_row,
        entity_name="learning feedback",
        lookup_description=(
            f"id={feedback_id}, user_id={user_id}" if user_id is not None else f"id={feedback_id}"
        ),
    )


def list_learning_feedback(
    connection: sqlite3.Connection,
    *,
    user_id: int | None = None,
    application_id: int | None = None,
    company_id: int | None = None,
    job_opening_id: int | None = None,
    cv_document_id: int | None = None,
    outcome: str | None = None,
    source: str | None = None,
    limit: int = 50,
    offset: int = 0,
) -> tuple[list[LearningFeedbackRecord], int]:
    filters: list[str] = []
    params: list[object] = []

    if application_id is not None:
        filters.append("application_id = ?")
        params.append(application_id)
    if user_id is not None:
        filters.append("user_id = ?")
        params.append(user_id)
    if company_id is not None:
        filters.append("company_id = ?")
        params.append(company_id)
    if job_opening_id is not None:
        filters.append("job_opening_id = ?")
        params.append(job_opening_id)
    if cv_document_id is not None:
        filters.append("cv_document_id = ?")
        params.append(cv_document_id)
    if outcome is not None:
        _validate_outcome(outcome)
        filters.append("outcome = ?")
        params.append(outcome)
    if source is not None:
        _validate_source(source)
        filters.append("source = ?")
        params.append(source)

    where_clause = f" WHERE {' AND '.join(filters)}" if filters else ""
    total_row = connection.execute(
        f"SELECT COUNT(*) FROM learning_feedback{where_clause};",
        params,
    ).fetchone()
    total = int(total_row[0]) if total_row is not None else 0

    rows = connection.execute(
        f"""
        SELECT {LEARNING_FEEDBACK_SELECT}
        FROM learning_feedback
        {where_clause}
        ORDER BY outcome_at DESC, id DESC
        LIMIT ? OFFSET ?;
        """,
        [*params, limit, offset],
    ).fetchall()
    return ([LearningFeedbackRecord.from_row(row) for row in rows], total)
