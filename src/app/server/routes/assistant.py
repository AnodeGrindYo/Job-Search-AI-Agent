from __future__ import annotations

import sqlite3

from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict

from app.assistant.concierge import (
    build_bootstrap_reply,
    build_snapshot,
    reply_to_dict,
    route_user_message,
)
from app.auth.session import AuthUser, get_current_user
from app.server.dependencies import get_db


router = APIRouter(prefix="/assistant", tags=["assistant"], dependencies=[Depends(get_current_user)])


class AssistantUserMessagePayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    message: str


@router.get("/bootstrap")
def get_assistant_bootstrap(
    connection: sqlite3.Connection = Depends(get_db),
    current_user: AuthUser = Depends(get_current_user),
) -> dict[str, object]:
    snapshot = build_snapshot(connection, user=current_user)
    return reply_to_dict(build_bootstrap_reply(snapshot))


@router.post("/respond")
def post_assistant_respond(
    payload: AssistantUserMessagePayload,
    connection: sqlite3.Connection = Depends(get_db),
    current_user: AuthUser = Depends(get_current_user),
) -> dict[str, object]:
    snapshot = build_snapshot(connection, user=current_user)
    return reply_to_dict(route_user_message(payload.message, snapshot))
