"""Admin LLM observability routes.

All endpoints require admin authentication and expose only sanitized metrics.
"""

from __future__ import annotations

import sqlite3
from typing import Any

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel, ConfigDict, Field

from app.auth.session import AuthUser, require_admin
from app.llm_observability.evaluation import (
    evaluate_answer_locally,
    external_evaluator_status,
    get_prompt_evaluations,
)
from app.llm_observability.integrations import list_integration_statuses
from app.llm_observability.persistence import (
    list_recent_llm_events,
    summarize_llm_observability,
)
from app.llm_observability.prompt_registry import (
    get_prompt_versions,
    register_prompt_version,
)
from app.llm_observability.stack_manager import get_stack_status, start_stack
from app.llm_observability.token_usage import get_usage_summary
from app.server.dependencies import get_db

router = APIRouter(prefix="/admin/llm-observability", tags=["admin", "llm-observability"])


class PromptVersionPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1, max_length=120)
    version: str = Field(min_length=1, max_length=80)
    description: str | None = Field(default=None, max_length=500)
    active: bool = True
    prompt_text: str | None = Field(default=None, max_length=100_000)
    metadata: dict[str, Any] | None = None


class PromptEvaluationPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    prompt_name: str = Field(min_length=1, max_length=120)
    prompt_version: str | None = Field(default=None, max_length=80)
    answer: str = Field(min_length=1, max_length=100_000)
    expected_terms: list[str] | None = None
    notes: str | None = Field(default=None, max_length=500)


@router.get("/summary")
def admin_llm_observability_summary(
    connection: sqlite3.Connection = Depends(get_db),
    admin: AuthUser = Depends(require_admin),
) -> dict[str, Any]:
    """Return local LLM observability summary and integration status."""
    return {
        "data": {
            "observability": summarize_llm_observability(connection),
            "usage": get_usage_summary(connection, scope="all"),
            "integrations": [item.to_dict() for item in list_integration_statuses()],
            "evaluators": external_evaluator_status(),
            "privacy_note": (
                "Admin data is local-first and sanitized. Raw CVs, letters, "
                "prompts, responses, tokens and secrets are not exposed."
            ),
        }
    }


@router.get("/events")
def admin_llm_observability_events(
    limit: int = Query(default=100, ge=1, le=500),
    user_id: int | None = Query(default=None),
    status: str | None = Query(default=None),
    connection: sqlite3.Connection = Depends(get_db),
    admin: AuthUser = Depends(require_admin),
) -> dict[str, Any]:
    """Return recent sanitized LLM events."""
    return {
        "data": list_recent_llm_events(
            connection,
            limit=limit,
            user_id=user_id,
            status=status,
        )
    }


@router.get("/prompts")
def admin_list_prompt_versions(
    connection: sqlite3.Connection = Depends(get_db),
    admin: AuthUser = Depends(require_admin),
) -> dict[str, Any]:
    """Return registered prompt versions."""
    return {"data": get_prompt_versions(connection)}


@router.post("/prompts")
def admin_register_prompt_version(
    payload: PromptVersionPayload,
    connection: sqlite3.Connection = Depends(get_db),
    admin: AuthUser = Depends(require_admin),
) -> dict[str, Any]:
    """Register or update prompt version metadata without storing raw secrets."""
    row_id = register_prompt_version(
        connection,
        name=payload.name,
        version=payload.version,
        prompt_text=payload.prompt_text,
        description=payload.description,
        active=payload.active,
        metadata=payload.metadata,
    )
    return {"data": {"id": row_id, "name": payload.name, "version": payload.version}}


@router.get("/evaluations")
def admin_list_prompt_evaluations(
    limit: int = Query(default=100, ge=1, le=500),
    connection: sqlite3.Connection = Depends(get_db),
    admin: AuthUser = Depends(require_admin),
) -> dict[str, Any]:
    """Return recent prompt evaluation records."""
    return {"data": get_prompt_evaluations(connection, limit=limit)}


@router.post("/evaluations")
def admin_create_prompt_evaluation(
    payload: PromptEvaluationPayload,
    connection: sqlite3.Connection = Depends(get_db),
    admin: AuthUser = Depends(require_admin),
) -> dict[str, Any]:
    """Create a local heuristic prompt evaluation."""
    row_id = evaluate_answer_locally(
        connection,
        prompt_name=payload.prompt_name,
        prompt_version=payload.prompt_version,
        answer=payload.answer,
        expected_terms=payload.expected_terms,
        notes=payload.notes,
    )
    return {"data": {"id": row_id}}


@router.get("/integrations")
def admin_llm_observability_integrations(
    admin: AuthUser = Depends(require_admin),
) -> dict[str, Any]:
    """Return optional self-hosted service configuration status."""
    return {"data": [item.to_dict() for item in list_integration_statuses()]}


@router.get("/stack")
def admin_llm_observability_stack(
    admin: AuthUser = Depends(require_admin),
) -> dict[str, Any]:
    """Return local Docker Compose observability stack status."""
    return {"data": get_stack_status()}


@router.post("/stack/start")
def admin_start_llm_observability_stack(
    admin: AuthUser = Depends(require_admin),
) -> dict[str, Any]:
    """Start the local Docker Compose observability stack when Docker is available."""
    return {"data": start_stack()}
