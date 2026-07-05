"""Adaptive application form API routes."""

from __future__ import annotations

import sqlite3
import urllib.error
import urllib.request
from dataclasses import asdict
from typing import Any

from fastapi import APIRouter, Depends, Query
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field

from app.db.persistence import (
    FormTemplateRecord,
    FormTemplateValidationError,
    create_form_template,
    get_cv_document_by_id,
    get_form_template_by_id,
    get_form_template_by_signature,
    list_form_templates,
)
from app.cv_profile import get_cv_profile
from app.form_filler import FormAnalysisError, analyze_form_structure, build_fill_plan
from app.qualification.profile import get_profile
from app.auth.session import AuthUser, get_current_user
from app.server.api_contract import (
    PaginatedResponse,
    STANDARD_ERROR_RESPONSES,
    api_error_response,
    paginated_response,
)
from app.server.dependencies import get_db


router = APIRouter(tags=["forms"], dependencies=[Depends(get_current_user)])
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


class FormAnalyzeUrlPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    source_url: str = Field(..., min_length=1, max_length=2000)
    platform: str = Field(default="unknown", min_length=1, max_length=200)
    form_name: str | None = Field(default=None, max_length=500)
    persist: bool = True
    confirm_network_access: bool = False


class FormFillPlanPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    template_id: int | None = Field(default=None, ge=1)
    form_signature: str | None = Field(default=None, min_length=1, max_length=500)
    html: str | None = Field(default=None, max_length=MAX_HTML_EVIDENCE_CHARS)
    source_url: str | None = Field(default=None, min_length=1, max_length=2000)
    platform: str = Field(default="unknown", min_length=1, max_length=200)
    form_name: str | None = Field(default=None, max_length=500)
    cv_document_id: int | None = Field(default=None, ge=1)


def _error_response(status_code: int, *, error: str, code: str) -> JSONResponse:
    return api_error_response(status_code, code=code, message=error)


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


def _fetch_form_html(source_url: str) -> str:
    request = urllib.request.Request(
        source_url,
        headers={
            "User-Agent": "FastJobCrawler/0.1 FormAnalysis",
            "Accept": "text/html,application/xhtml+xml",
        },
    )
    try:
        with urllib.request.urlopen(request, timeout=10) as response:
            content_type = response.headers.get("content-type", "")
            if "html" not in content_type.lower():
                raise FormAnalysisError("URL did not return an HTML page")
            raw = response.read(MAX_HTML_EVIDENCE_CHARS + 1)
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise FormAnalysisError(f"could not fetch application page: {exc}") from exc
    if len(raw) > MAX_HTML_EVIDENCE_CHARS:
        raise FormAnalysisError("application page HTML is too large")
    text = raw.decode("utf-8", errors="replace")
    if not text.strip():
        raise FormAnalysisError("application page returned empty HTML")
    return text


def _persist_or_load_template(
    connection: sqlite3.Connection,
    analysis: Any,
    *,
    persist: bool,
) -> tuple[FormTemplateRecord | None, bool, bool, JSONResponse | None]:
    template: FormTemplateRecord | None = None
    persisted = False
    existing_template = False
    if not persist:
        return template, persisted, existing_template, None

    existing = get_form_template_by_signature(
        connection,
        analysis.form_signature,
    )
    if existing is not None:
        template = existing
        existing_template = True
        return template, persisted, existing_template, None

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
        return (
            None,
            False,
            False,
            _error_response(400, error=str(exc), code="FORM_TEMPLATE_INVALID"),
        )
    connection.commit()
    return template, True, existing_template, None


def _analysis_response(
    connection: sqlite3.Connection,
    analysis: Any,
    *,
    persist: bool,
    source: str,
    network_access: bool,
) -> dict[str, Any] | JSONResponse:
    template, persisted, existing_template, error = _persist_or_load_template(
        connection,
        analysis,
        persist=persist,
    )
    if error is not None:
        return error
    return {
        "data": {
            **analysis.to_template_payload(),
            "template_id": template.id if template is not None else None,
            "template": (
                _serialize_template(template) if template is not None else None
            ),
            "persisted": persisted,
            "existing_template": existing_template,
            "source": source,
            "network_access": network_access,
            "browser_execution": False,
        }
    }


@router.get(
    "/forms/known",
    response_model=PaginatedResponse,
    responses=STANDARD_ERROR_RESPONSES,
)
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
    data = [_serialize_template(record) for record in records]
    return paginated_response(data, total=total, limit=limit, offset=offset)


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

    return _analysis_response(
        connection,
        analysis,
        persist=payload.persist,
        source="supplied_html",
        network_access=False,
    )


@router.post("/forms/analyze-url", response_model=None)
def post_analyze_form_url(
    payload: FormAnalyzeUrlPayload,
    connection: sqlite3.Connection = Depends(get_db),
) -> dict[str, Any] | JSONResponse:
    if not payload.confirm_network_access:
        return _error_response(
            403,
            error="network access must be explicitly confirmed",
            code="FORM_ANALYSIS_NETWORK_CONFIRMATION_REQUIRED",
        )
    try:
        html = _fetch_form_html(payload.source_url)
        analysis = analyze_form_structure(
            html,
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
    return _analysis_response(
        connection,
        analysis,
        persist=payload.persist,
        source="fetched_url",
        network_access=True,
    )


def _source_count(payload: FormFillPlanPayload) -> int:
    return sum(
        1
        for value in (payload.template_id, payload.form_signature, payload.html)
        if value is not None
    )


@router.post("/forms/fill-plan", response_model=None)
def post_form_fill_plan(
    payload: FormFillPlanPayload,
    current_user: AuthUser = Depends(get_current_user),
    connection: sqlite3.Connection = Depends(get_db),
) -> dict[str, Any] | JSONResponse:
    source_count = _source_count(payload)
    if source_count != 1:
        return _error_response(
            400,
            error="provide exactly one of template_id, form_signature, or html",
            code="FORM_FILL_PLAN_SOURCE_INVALID",
        )

    template: FormTemplateRecord | None = None
    analysis_warnings: list[str] = []

    if payload.template_id is not None:
        template = get_form_template_by_id(connection, payload.template_id)
        if template is None:
            return _error_response(
                404,
                error="form template not found",
                code="FORM_TEMPLATE_NOT_FOUND",
            )
        platform = template.platform
        source_url = template.source_url
        form_signature = template.form_signature
        form_name = template.form_name
        fields = template.fields
        mapping = template.mapping
        template_id = template.id
        template_learned = template.learned
    elif payload.form_signature is not None:
        template = get_form_template_by_signature(connection, payload.form_signature)
        if template is None:
            return _error_response(
                404,
                error="form template not found",
                code="FORM_TEMPLATE_NOT_FOUND",
            )
        platform = template.platform
        source_url = template.source_url
        form_signature = template.form_signature
        form_name = template.form_name
        fields = template.fields
        mapping = template.mapping
        template_id = template.id
        template_learned = template.learned
    else:
        if not payload.source_url:
            return _error_response(
                400,
                error="source_url is required when html evidence is supplied",
                code="FORM_FILL_PLAN_SOURCE_URL_REQUIRED",
            )
        try:
            analysis = analyze_form_structure(
                payload.html or "",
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
        platform = analysis.platform
        source_url = analysis.source_url
        form_signature = analysis.form_signature
        form_name = analysis.form_name
        fields = analysis.fields_payload()
        mapping = analysis.mapping_payload()
        template_id = None
        template_learned = None
        analysis_warnings = analysis.warnings

    cv_document = None
    if payload.cv_document_id is not None:
        cv_document = get_cv_document_by_id(
            connection,
            payload.cv_document_id,
            user_id=current_user.id,
        )
        if cv_document is None:
            return _error_response(
                404,
                error="CV document not found",
                code="CV_DOCUMENT_NOT_FOUND",
            )

    plan = build_fill_plan(
        platform=platform,
        source_url=source_url,
        form_signature=form_signature,
        form_name=form_name,
        template_id=template_id,
        template_learned=template_learned,
        fields=fields,
        mapping=mapping,
        cv_profile=get_cv_profile(connection, user_id=current_user.id),
        user_profile=get_profile(connection, user_id=current_user.id),
        cv_document=cv_document,
        warnings=analysis_warnings,
    )
    return {"data": plan.to_dict()}
