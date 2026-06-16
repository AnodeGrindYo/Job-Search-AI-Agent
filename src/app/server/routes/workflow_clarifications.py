from __future__ import annotations

import sqlite3

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field

from app.auth.session import AuthUser, get_current_user
from app.db.persistence.clarification_tasks import (
    answer_clarification_task,
    list_clarification_tasks,
)
from app.server.dependencies import get_db


router = APIRouter(
    prefix="/workflow/clarification-tasks",
    tags=["workflow"],
    dependencies=[Depends(get_current_user)],
)


class ClarificationTaskAnswerPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    answer_value: str = Field(min_length=1)
    answer_source: str = "user"
    apply_to_profile: bool = True


@router.get("")
def get_clarification_tasks(
    status: str = "open",
    connection: sqlite3.Connection = Depends(get_db),
    current_user: AuthUser = Depends(get_current_user),
) -> dict[str, object]:
    tasks = list_clarification_tasks(
        connection,
        status=status,
        user_id=current_user.id,
    )
    return {
        "status": status,
        "count": len(tasks),
        "tasks": [task.to_dict() for task in tasks],
    }


@router.post("/{clarification_key}/answer")
def post_answer_clarification_task(
    clarification_key: str,
    payload: ClarificationTaskAnswerPayload,
    connection: sqlite3.Connection = Depends(get_db),
    current_user: AuthUser = Depends(get_current_user),
) -> dict[str, object]:
    try:
        result = answer_clarification_task(
            connection,
            clarification_key=clarification_key,
            answer_value=payload.answer_value,
            answer_source=payload.answer_source,
            apply_to_profile=payload.apply_to_profile,
            user_id=current_user.id,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return result.to_dict()
