"""Learning feedback API routes."""

from __future__ import annotations

import asyncio
import sqlite3
from dataclasses import asdict
from typing import Any

from fastapi import APIRouter, Depends, Query
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field

from app.db.persistence import (
    LearningFeedbackApplicationNotFound,
    LearningFeedbackAttributionError,
    LearningFeedbackCVDocumentNotFound,
    LearningFeedbackRecord,
    LearningFeedbackValidationError,
    create_learning_feedback,
    list_learning_feedback,
)
from app.auth.session import AuthUser, get_current_user
from app.reporting.learning_feedback import build_learning_feedback_summary
from app.server.api_contract import (
    PaginatedResponse,
    STANDARD_ERROR_RESPONSES,
    api_error_response,
    paginated_response,
)
from app.server.dependencies import get_db, get_event_bus
from app.server.services import EventBus
from app.server.websocket import EventType


router = APIRouter(tags=["learning"], dependencies=[Depends(get_current_user)])
DEFAULT_LIMIT = 50
MAX_LIMIT = 500
DEFAULT_MIN_FEEDBACK = 5
DEFAULT_MIN_GROUP_SIZE = 3
DEFAULT_DIMENSION_LIMIT = 5


class LearningFeedbackCreatePayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    application_id: int = Field(..., ge=1)
    outcome: str = Field(..., min_length=1)
    outcome_at: str | None = None
    source: str = "manual"
    cv_document_id: int | None = Field(default=None, ge=1)
    channel: str | None = None
    template: str | None = None
    cv_version: str | None = None
    message_version: str | None = None
    contact_used: str | None = None
    score: float | None = Field(default=None, ge=0, le=100)
    notes: str | None = None
    evidence: dict[str, Any] | None = None


def _error_response(status_code: int, *, error: str, code: str) -> JSONResponse:
    return api_error_response(status_code, code=code, message=error)


def _serialize_feedback(feedback: LearningFeedbackRecord) -> dict[str, Any]:
    return asdict(feedback)


@router.get("/learning/feedback/summary", response_model=None)
def get_learning_feedback_summary(
    application_id: int | None = Query(default=None, ge=1),
    company_id: int | None = Query(default=None, ge=1),
    opening_id: int | None = Query(default=None, ge=1),
    cv_document_id: int | None = Query(default=None, ge=1),
    source: str | None = Query(default=None, min_length=1),
    min_feedback: int = Query(default=DEFAULT_MIN_FEEDBACK, ge=1, le=1000),
    min_group_size: int = Query(default=DEFAULT_MIN_GROUP_SIZE, ge=1, le=1000),
    dimension_limit: int = Query(default=DEFAULT_DIMENSION_LIMIT, ge=1, le=50),
    current_user: AuthUser = Depends(get_current_user),
    connection: sqlite3.Connection = Depends(get_db),
) -> dict[str, Any] | JSONResponse:
    try:
        summary = build_learning_feedback_summary(
            connection,
            application_id=application_id,
            company_id=company_id,
            job_opening_id=opening_id,
            cv_document_id=cv_document_id,
            source=source,
            user_id=current_user.id,
            min_feedback=min_feedback,
            min_group_size=min_group_size,
            dimension_limit=dimension_limit,
        )
    except LearningFeedbackValidationError as exc:
        return _error_response(
            400,
            error=str(exc),
            code="INVALID_LEARNING_FEEDBACK_SUMMARY_FILTER",
        )
    return {"data": summary}


@router.get(
    "/learning/feedback",
    response_model=PaginatedResponse,
    responses=STANDARD_ERROR_RESPONSES,
)
def get_learning_feedback(
    application_id: int | None = Query(default=None, ge=1),
    company_id: int | None = Query(default=None, ge=1),
    opening_id: int | None = Query(default=None, ge=1),
    cv_document_id: int | None = Query(default=None, ge=1),
    outcome: str | None = Query(default=None, min_length=1),
    source: str | None = Query(default=None, min_length=1),
    limit: int = Query(default=DEFAULT_LIMIT, ge=1, le=MAX_LIMIT),
    offset: int = Query(default=0, ge=0),
    current_user: AuthUser = Depends(get_current_user),
    connection: sqlite3.Connection = Depends(get_db),
) -> dict[str, Any] | JSONResponse:
    try:
        records, total = list_learning_feedback(
            connection,
            user_id=current_user.id,
            application_id=application_id,
            company_id=company_id,
            job_opening_id=opening_id,
            cv_document_id=cv_document_id,
            outcome=outcome,
            source=source,
            limit=limit,
            offset=offset,
        )
    except LearningFeedbackValidationError as exc:
        return _error_response(
            400,
            error=str(exc),
            code="INVALID_LEARNING_FEEDBACK_FILTER",
        )
    data = [_serialize_feedback(record) for record in records]
    return paginated_response(data, total=total, limit=limit, offset=offset)


@router.post("/learning/feedback", response_model=None)
def post_learning_feedback(
    payload: LearningFeedbackCreatePayload,
    current_user: AuthUser = Depends(get_current_user),
    connection: sqlite3.Connection = Depends(get_db),
    event_bus: EventBus = Depends(get_event_bus),
) -> dict[str, Any] | JSONResponse:
    try:
        feedback = create_learning_feedback(
            connection,
            user_id=current_user.id,
            application_id=payload.application_id,
            outcome=payload.outcome,
            outcome_at=payload.outcome_at,
            source=payload.source,
            cv_document_id=payload.cv_document_id,
            channel=payload.channel,
            template=payload.template,
            cv_version=payload.cv_version,
            message_version=payload.message_version,
            contact_used=payload.contact_used,
            score=payload.score,
            notes=payload.notes,
            evidence=payload.evidence,
        )
    except LearningFeedbackApplicationNotFound as exc:
        return _error_response(404, error=str(exc), code="APPLICATION_NOT_FOUND")
    except LearningFeedbackCVDocumentNotFound as exc:
        return _error_response(404, error=str(exc), code="CV_DOCUMENT_NOT_FOUND")
    except LearningFeedbackAttributionError as exc:
        return _error_response(
            400,
            error=str(exc),
            code="LEARNING_FEEDBACK_ATTRIBUTION_INVALID",
        )
    except LearningFeedbackValidationError as exc:
        return _error_response(
            400,
            error=str(exc),
            code="INVALID_LEARNING_FEEDBACK",
        )

    connection.commit()
    data = _serialize_feedback(feedback)
    asyncio.run(event_bus.emit(EventType.LEARNING_FEEDBACK_RECORDED, data))
    return {"data": data}
