"""Adaptive application form API routes."""

from __future__ import annotations

import sqlite3
from dataclasses import asdict
from typing import Any

from fastapi import APIRouter, Depends, Query
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field

from app.db.persistence import (
    FormTemplateRecord,
    FormTemplateValidationError,
    create_form_template,
    get_form_template_by_signature,
    list_form_templates,
)
from app.form_filler import FormAnalysisError, analyze_form_structure
from app.server.dependencies import get_db


router = APIRouter(tags=["forms"])
DEFAULT_LIMIT = 50
MAX_LIMIT = 500
MAX_HTML_EVIDENCE_CHARS = 200_000


class FormAnalyzePayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    html: str = Field(..., max_length=MAX_HTML_EVIDENCE_CHARS)
    source_url: str = Field(..., min_length=1, max_length=2000)
    platform: str = Field(default="unknown", min_length=1, max_length=200)
    form_name: str | None = Field(default=None, max_length=500)
    persist: bool = True


def _error_response(status_code: int, *, error: str, code: str) -> JSONResponse:
    return JSONResponse(status_code=status_code, content={"error": error, "code": code})


def _serialize_template(template: FormTemplateRecord) -> dict[str, Any]:
    return {
        "id": template.id,
        "platform": template.platform,
        "source_url": template.source_url,
        "form_signature": template.form_signature,
        "form_name": template.form_name,
        "learned": template.learned,
        "confidence_score": template.confidence_score,
        "fields": template.fields,
        "mapping": template.mapping,
        "failure_notes": template.failure_notes,
        "created_at": template.created_at,
        "updated_at": template.updated_at,
    }


@router.get("/forms/known", response_model=None)
def get_known_forms(
    platform: str | None = Query(default=None, min_length=1),
    limit: int = Query(default=DEFAULT_LIMIT, ge=1, le=MAX_LIMIT),
    offset: int = Query(default=0, ge=0),
    connection: sqlite3.Connection = Depends(get_db),
) -> dict[str, Any]:
    records, total = list_form_templates(
        connection,
        platform=platform,
        learned=True,
        limit=limit,
        offset=offset,
    )
    return {
        "data": [_serialize_template(record) for record in records],
        "total": total,
        "limit": limit,
        "offset": offset,
    }


@router.post("/forms/analyze", response_model=None)
def post_analyze_form(
    payload: FormAnalyzePayload,
    connection: sqlite3.Connection = Depends(get_db),
) -> dict[str, Any] | JSONResponse:
    try:
        analysis = analyze_form_structure(
            payload.html,
            source_url=payload.source_url,
            platform=payload.platform,
            form_name=payload.form_name,
        )
    except FormAnalysisError as exc:
        return _error_response(
            400,
            error=str(exc),
            code="FORM_ANALYSIS_INVALID_EVIDENCE",
        )

    analysis_payload = analysis.to_template_payload()
    template: FormTemplateRecord | None = None
    persisted = False
    existing_template = False

    if payload.persist:
        existing = get_form_template_by_signature(
            connection,
            analysis.form_signature,
        )
        if existing is not None:
            template = existing
            existing_template = True
        else:
            try:
                template = create_form_template(
                    connection,
                    platform=analysis.platform,
                    source_url=analysis.source_url,
                    form_signature=analysis.form_signature,
                    form_name=analysis.form_name,
                    learned=False,
                    confidence_score=analysis.confidence_score,
                    fields=analysis.fields_payload(),
                    mapping=analysis.mapping_payload(),
                )
            except FormTemplateValidationError as exc:
                return _error_response(
                    400,
                    error=str(exc),
                    code="FORM_TEMPLATE_INVALID",
                )
            connection.commit()
            persisted = True

    return {
        "data": {
            **analysis_payload,
            "template_id": template.id if template is not None else None,
            "template": (
                _serialize_template(template) if template is not None else None
            ),
            "persisted": persisted,
            "existing_template": existing_template,
            "source": "supplied_html",
            "network_access": False,
            "browser_execution": False,
        }
    }
