from __future__ import annotations

import sqlite3
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict

from app.db.persistence import (
    FollowupAttemptRecord,
    create_followup_attempt,
    get_application_by_id,
)
from app.followup.scheduler import MAX_FOLLOWUPS, FOLLOWUP_INTERVALS_DAYS
from app.auth.session import AuthUser, get_current_user
from app.server.dependencies import get_db


router = APIRouter(tags=["followup"], dependencies=[Depends(get_current_user)])

ELIGIBLE_STATUSES = {"sent", "awaiting_response"}


class FollowupPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    channel: str = "email"
    message_body: str | None = None


def _error_response(status_code: int, *, error: str, code: str) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content={"error": error, "code": code},
    )


@router.post("/applications/{application_id}/followup")
def trigger_followup(
    application_id: int,
    payload: FollowupPayload,
    current_user: AuthUser = Depends(get_current_user),
    db: sqlite3.Connection = Depends(get_db),
) -> JSONResponse:
    """Trigger a follow-up attempt for an application.

    - 404 if application not found or status not eligible
    - 409 if MAX_FOLLOWUPS already reached
    - 200 on success (status 'pending_generation' if message_body absent)
    """
    application = get_application_by_id(
        db,
        application_id,
        user_id=current_user.id,
    )
    if application is None or application.status not in ELIGIBLE_STATUSES:
        return _error_response(
            404,
            error=f"Application not found or not eligible for follow-up: {application_id}",
            code="APPLICATION_NOT_ELIGIBLE",
        )

    if application.followup_count >= MAX_FOLLOWUPS:
        return _error_response(
            409,
            error=(
                f"Maximum follow-ups ({MAX_FOLLOWUPS}) already reached "
                f"for application {application_id}"
            ),
            code="MAX_FOLLOWUPS_REACHED",
        )

    followup_number = application.followup_count + 1
    attempt_status = "pending" if payload.message_body else "pending"
    response_status = "pending_generation" if not payload.message_body else "pending"

    attempt: FollowupAttemptRecord = create_followup_attempt(
        db,
        application_id=application_id,
        followup_number=followup_number,
        channel=payload.channel,
        message_body=payload.message_body,
        status=attempt_status,
    )

    now = datetime.now(tz=timezone.utc)
    last_followup_at = now.strftime("%Y-%m-%dT%H:%M:%SZ")

    interval_idx = min(followup_number, len(FOLLOWUP_INTERVALS_DAYS)) - 1
    next_interval_days = FOLLOWUP_INTERVALS_DAYS[interval_idx] if followup_number < MAX_FOLLOWUPS else None
    next_followup_at: str | None = None
    if next_interval_days is not None:
        next_followup_at = (now + timedelta(days=next_interval_days)).strftime("%Y-%m-%dT%H:%M:%SZ")

    db.execute(
        """
        UPDATE applications
        SET followup_count = ?,
            last_followup_at = ?,
            next_followup_at = ?
        WHERE id = ?
          AND user_id = ?;
        """,
        (
            followup_number,
            last_followup_at,
            next_followup_at,
            application_id,
            current_user.id,
        ),
    )

    return JSONResponse(
        status_code=200,
        content={
            "application_id": application_id,
            "followup_number": attempt.followup_number,
            "followup_count": followup_number,
            "last_followup_at": last_followup_at,
            "next_followup_at": next_followup_at,
            "status": response_status,
            "attempt_id": attempt.id,
        },
    )
