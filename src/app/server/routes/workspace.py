"""User workspace lifecycle routes."""

from __future__ import annotations

import sqlite3

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from app.auth.session import AuthUser, get_current_user
from app.security.gdpr import delete_user_data
from app.server.dependencies import get_db

router = APIRouter(prefix="/workspace", tags=["workspace"])


class WorkspaceResetPayload(BaseModel):
    confirm: bool = False


@router.post("/reset")
def reset_workspace(
    payload: WorkspaceResetPayload,
    connection: sqlite3.Connection = Depends(get_db),
    user: AuthUser = Depends(get_current_user),
) -> dict:
    """Reset the current user's local workspace without hard-deleting the account."""
    if not payload.confirm:
        raise HTTPException(
            status_code=422,
            detail="confirm=true is required to reset the workspace.",
        )

    result = delete_user_data(
        connection,
        user_id=user.id,
        confirm=True,
        soft_delete=True,
    )
    connection.commit()
    return {
        "reset": True,
        "user_id": result.user_id,
        "deleted_at": result.deleted_at,
        "rows_affected": result.rows_affected,
        "tables_cleared": result.tables_cleared,
        "anonymized": result.anonymized,
    }
