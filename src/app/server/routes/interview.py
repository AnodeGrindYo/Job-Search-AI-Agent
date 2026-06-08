"""Interview coaching API routes."""

from __future__ import annotations

from dataclasses import asdict
from typing import Any

from fastapi import APIRouter, Depends, Path, Query
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field

from app.db.persistence import (
    InterviewSessionRecord,
    SimulationResponseRecord,
    list_simulation_responses,
    list_upcoming_interview_sessions,
)
from app.interview_simulation import (
    InterviewContextMissing,
    InterviewSessionMissing,
    InterviewSimulationCompleted,
    InterviewSimulationNotStarted,
    build_simulation_feedback,
    schedule_interview_session,
    start_interview_simulation,
    submit_simulation_response,
)
from app.interview_coach import (
    InterviewTechniqueMissing,
    build_company_brief,
    build_salary_preparation,
    get_technique,
    list_techniques,
)
from app.auth.session import AuthUser, get_current_user
from app.server.api_contract import (
    PaginatedResponse,
    STANDARD_ERROR_RESPONSES,
    api_error_response,
    paginated_response,
)
from app.server.dependencies import get_db


router = APIRouter(tags=["interview"], dependencies=[Depends(get_current_user)])
DEFAULT_LIMIT = 50
MAX_LIMIT = 500


class InterviewSchedulePayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    application_id: int | None = Field(default=None, ge=1)
    opening_id: int | None = Field(default=None, ge=1)
    company_id: int | None = Field(default=None, ge=1)
    scheduled_at: str | None = None
    interview_type: str = "screening"
    notes: str | None = None


class SimulationResponsePayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    answer_text: str = Field(..., min_length=1)


def _error_response(status_code: int, *, error: str, code: str) -> JSONResponse:
    return api_error_response(status_code, code=code, message=error)


def _serialize_session(session: InterviewSessionRecord) -> dict[str, Any]:
    data = asdict(session)
    data["simulation_id"] = session.id
    data["question_count"] = len(session.questions)
    return data


def _serialize_response(response: SimulationResponseRecord) -> dict[str, Any]:
    return asdict(response)


@router.get(
    "/interview/upcoming",
    response_model=PaginatedResponse,
    responses=STANDARD_ERROR_RESPONSES,
)
def get_upcoming_interviews(
    limit: int = Query(default=DEFAULT_LIMIT, ge=1, le=MAX_LIMIT),
    offset: int = Query(default=0, ge=0),
    current_user: AuthUser = Depends(get_current_user),
    db=Depends(get_db),
) -> dict[str, Any]:
    sessions, total = list_upcoming_interview_sessions(
        db,
        user_id=current_user.id,
        limit=limit,
        offset=offset,
    )
    data = [_serialize_session(session) for session in sessions]
    return paginated_response(data, total=total, limit=limit, offset=offset)


@router.post("/interview/schedule", response_model=None)
def post_schedule_interview(
    payload: InterviewSchedulePayload,
    current_user: AuthUser = Depends(get_current_user),
    db=Depends(get_db),
) -> dict[str, Any] | JSONResponse:
    try:
        session = schedule_interview_session(
            db,
            user_id=current_user.id,
            application_id=payload.application_id,
            opening_id=payload.opening_id,
            company_id=payload.company_id,
            scheduled_at=payload.scheduled_at,
            interview_type=payload.interview_type,
            notes=payload.notes,
        )
    except InterviewContextMissing as exc:
        return _error_response(400, error=str(exc), code="INTERVIEW_CONTEXT_INVALID")
    return {"data": _serialize_session(session)}


@router.get("/interview/techniques")
def get_interview_techniques(
    category: str | None = Query(default=None, min_length=1),
) -> dict[str, Any]:
    techniques = list_techniques(category=category)
    return {"data": techniques, "total": len(techniques)}


@router.get("/interview/techniques/{technique_id}", response_model=None)
def get_interview_technique(
    technique_id: str = Path(..., min_length=1),
) -> dict[str, Any] | JSONResponse:
    try:
        technique = get_technique(technique_id)
    except InterviewTechniqueMissing as exc:
        return _error_response(404, error=str(exc), code="INTERVIEW_TECHNIQUE_NOT_FOUND")
    return {"data": technique}


@router.get("/interview/{interview_session_id}", response_model=None)
def get_interview_session(
    interview_session_id: int = Path(..., ge=1),
    current_user: AuthUser = Depends(get_current_user),
    db=Depends(get_db),
) -> dict[str, Any] | JSONResponse:
    from app.db.persistence import get_interview_session_by_id

    session = get_interview_session_by_id(
        db,
        interview_session_id,
        user_id=current_user.id,
    )
    if session is None:
        return _error_response(
            404,
            error=f"Interview session not found: {interview_session_id}",
            code="INTERVIEW_SESSION_NOT_FOUND",
        )
    responses = list_simulation_responses(db, session.id)
    data = _serialize_session(session)
    data["responses"] = [_serialize_response(response) for response in responses]
    return {"data": data}


@router.get("/interview/{interview_session_id}/company-brief", response_model=None)
def get_company_brief(
    interview_session_id: int = Path(..., ge=1),
    current_user: AuthUser = Depends(get_current_user),
    db=Depends(get_db),
) -> dict[str, Any] | JSONResponse:
    try:
        brief = build_company_brief(db, interview_session_id, user_id=current_user.id)
    except InterviewSessionMissing as exc:
        return _error_response(404, error=str(exc), code="INTERVIEW_SESSION_NOT_FOUND")
    return {"data": brief}


@router.post("/interview/{interview_session_id}/salary-prep", response_model=None)
def post_salary_preparation(
    interview_session_id: int = Path(..., ge=1),
    current_user: AuthUser = Depends(get_current_user),
    db=Depends(get_db),
) -> dict[str, Any] | JSONResponse:
    try:
        preparation = build_salary_preparation(
            db,
            interview_session_id,
            user_id=current_user.id,
        )
    except InterviewSessionMissing as exc:
        return _error_response(404, error=str(exc), code="INTERVIEW_SESSION_NOT_FOUND")
    return {"data": preparation}


@router.post("/interview/{interview_session_id}/simulate", response_model=None)
def post_start_simulation(
    interview_session_id: int = Path(..., ge=1),
    current_user: AuthUser = Depends(get_current_user),
    db=Depends(get_db),
) -> dict[str, Any] | JSONResponse:
    try:
        session = start_interview_simulation(
            db,
            interview_session_id,
            user_id=current_user.id,
        )
    except InterviewSessionMissing as exc:
        return _error_response(404, error=str(exc), code="INTERVIEW_SESSION_NOT_FOUND")
    first_question = session.questions[0] if session.questions else None
    return {
        "data": {
            **_serialize_session(session),
            "first_question": first_question["text"] if first_question else None,
            "current_question": first_question,
            "tips": [
                "Use stored opening evidence, not generic claims.",
                "Answer with context, action, and measurable result.",
            ],
        }
    }


@router.post("/interview/{interview_session_id}/simulate/respond", response_model=None)
def post_simulation_response(
    payload: SimulationResponsePayload,
    interview_session_id: int = Path(..., ge=1),
    current_user: AuthUser = Depends(get_current_user),
    db=Depends(get_db),
) -> dict[str, Any] | JSONResponse:
    try:
        response, session, next_state = submit_simulation_response(
            db,
            interview_session_id,
            user_id=current_user.id,
            answer_text=payload.answer_text,
        )
    except InterviewSessionMissing as exc:
        return _error_response(404, error=str(exc), code="INTERVIEW_SESSION_NOT_FOUND")
    except InterviewSimulationNotStarted as exc:
        return _error_response(409, error=str(exc), code="INTERVIEW_SIMULATION_NOT_STARTED")
    except InterviewSimulationCompleted as exc:
        return _error_response(409, error=str(exc), code="INTERVIEW_SIMULATION_COMPLETED")

    return {
        "data": {
            "session": _serialize_session(session),
            "response": _serialize_response(response),
            **next_state,
        }
    }


@router.get("/interview/{interview_session_id}/simulate/feedback", response_model=None)
def get_simulation_feedback(
    interview_session_id: int = Path(..., ge=1),
    current_user: AuthUser = Depends(get_current_user),
    db=Depends(get_db),
) -> dict[str, Any] | JSONResponse:
    try:
        feedback = build_simulation_feedback(
            db,
            interview_session_id,
            user_id=current_user.id,
        )
    except InterviewSessionMissing as exc:
        return _error_response(404, error=str(exc), code="INTERVIEW_SESSION_NOT_FOUND")
    except InterviewSimulationNotStarted as exc:
        return _error_response(409, error=str(exc), code="INTERVIEW_SIMULATION_NOT_STARTED")
    return {"data": feedback}
