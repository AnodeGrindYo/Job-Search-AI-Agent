"""User workspace lifecycle routes."""

from __future__ import annotations

import sqlite3

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from app.auth.session import AuthUser, get_current_user
from app.server.dependencies import get_db

router = APIRouter(prefix="/workspace", tags=["workspace"])


# Workspace content tables, listed child-first so deletes respect foreign keys
# regardless of whether FK enforcement is on. Identity/auth/config tables
# (users, user_sessions, sources_registry, source_crawl_planning_overrides,
# llm_usage) are intentionally excluded: the user stays logged in, the source
# catalogue and the usage ledger survive a workspace reset.
_CONTENT_TABLES: tuple[str, ...] = (
    "application_send_attempts",
    "application_followup_attempts",
    "application_clarification_tasks",
    "simulation_responses",
    "interview_sessions",
    "applications",
    "application_targets",
    "company_intelligence",
    "cv_documents",
    "job_openings",
    "source_candidates",
    "workflow_run_steps",
    "workflow_runs",
    "learning_feedback",
    "form_templates",
    "github_skills",
    "github_repos",
    "user_skills",
    "profile_dialogue_log",
    "diploma_research_log",
    "execution_logs",
    "cv_profile",
    "user_profile",
    "companies",
)


def reset_workspace_content(
    connection: sqlite3.Connection,
    *,
    user_id: int,
) -> tuple[list[str], int]:
    """Clear the local workspace to a clean slate.

    Empties every content table (profile, CV, offers, applications, skills,
    GitHub/formation findings, runs) and restarts onboarding, so a tester gets a
    fresh workspace. The user account and session are kept (you stay logged in).
    Returns (tables_cleared, total_rows_affected).
    """
    cleared: list[str] = []
    total = 0
    for table in _CONTENT_TABLES:
        try:
            result = connection.execute(f"DELETE FROM {table};")
        except sqlite3.OperationalError:
            # Table may not exist on older databases — skip it.
            continue
        if result.rowcount:
            total += result.rowcount
            cleared.append(f"{table} ({result.rowcount})")

    # Restart onboarding so the workspace looks brand new.
    try:
        connection.execute(
            "DELETE FROM user_onboarding WHERE user_id = ?;",
            (user_id,),
        )
        cleared.append("user_onboarding (reset)")
    except sqlite3.OperationalError:
        pass

    return cleared, total


class WorkspaceResetPayload(BaseModel):
    confirm: bool = False


@router.post("/reset")
def reset_workspace(
    payload: WorkspaceResetPayload,
    connection: sqlite3.Connection = Depends(get_db),
    user: AuthUser = Depends(get_current_user),
) -> dict:
    """Reset the current local workspace to a clean slate (you stay logged in)."""
    if not payload.confirm:
        raise HTTPException(
            status_code=422,
            detail="confirm=true is required to reset the workspace.",
        )

    cleared, rows = reset_workspace_content(connection, user_id=user.id)
    connection.commit()
    return {
        "reset": True,
        "user_id": user.id,
        "rows_affected": rows,
        "tables_cleared": cleared,
    }
