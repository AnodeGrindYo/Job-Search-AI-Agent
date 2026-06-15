"""CV profile API routes."""

from __future__ import annotations

from dataclasses import asdict
from typing import Any

from fastapi import APIRouter, Depends, Path, Query
from fastapi.responses import JSONResponse, Response
from pydantic import BaseModel, Field

from app.cv_generation import (
    CVGenerationInvalidOption,
    CVGenerationOpeningMissing,
    CVGenerationProfileMissing,
    generate_cv_for_opening,
)
from app.cv_pdf import (
    build_reference_cv_document,
    cv_pdf_filename,
    render_cv_pdf_bytes,
)
from app.cv_profile import CVProfileRecord, get_cv_profile, upsert_cv_profile
from app.db.persistence.cv_documents import (
    CVDocumentRecord,
    get_cv_document_by_id,
    list_cv_documents,
)
from app.server.dependencies import get_db


router = APIRouter(tags=["cv"])
DEFAULT_LIMIT = 50
MAX_LIMIT = 500


def _default_cv_profile_dict() -> dict[str, Any]:
    return asdict(CVProfileRecord())


def _error_response(status_code: int, *, error: str, code: str) -> JSONResponse:
    return JSONResponse(status_code=status_code, content={"error": error, "code": code})


def _serialize_cv_document(document: CVDocumentRecord) -> dict[str, Any]:
    return {
        "id": document.id,
        "cv_id": document.id,
        "opening_id": document.opening_id,
        "template": document.template,
        "language": document.language,
        "ats_score": document.ats_score,
        "ats_keywords": document.ats_keywords,
        "ats_missing_keywords": document.ats_missing_keywords,
        "content": document.content,
        "highlights": document.content.get("highlights", []),
        "status": document.status,
        "generated_at": document.created_at,
        "created_at": document.created_at,
        "updated_at": document.updated_at,
    }


@router.get("/cv/profile")
def get_current_cv_profile(db=Depends(get_db)):
    profile = get_cv_profile(db)
    if profile is None:
        return JSONResponse(content=_default_cv_profile_dict(), status_code=200)
    return JSONResponse(content=asdict(profile), status_code=200)


class CVProfilePayload(BaseModel):
    headline: str | None = None
    summary: str | None = None
    target_roles: list[str] | None = None
    core_skills: list[str] | None = None
    experiences: list[dict[str, Any]] | None = None
    education_entries: list[dict[str, Any]] | None = None
    languages: list[dict[str, Any]] | None = None
    certifications: list[dict[str, Any]] | None = None
    projects: list[dict[str, Any]] | None = None
    guided_answers: dict[str, Any] | None = None


class CVGeneratePayload(BaseModel):
    opening_id: int = Field(..., ge=1)
    template: str = "modern"
    language: str = "fr"


@router.put("/cv/profile")
def put_current_cv_profile(payload: CVProfilePayload, db=Depends(get_db)):
    profile = upsert_cv_profile(
        db,
        headline=payload.headline,
        summary=payload.summary,
        target_roles=payload.target_roles,
        core_skills=payload.core_skills,
        experiences=payload.experiences,
        education_entries=payload.education_entries,
        languages=payload.languages,
        certifications=payload.certifications,
        projects=payload.projects,
        guided_answers=payload.guided_answers,
    )
    return JSONResponse(content=asdict(profile), status_code=200)


@router.post("/cv/generate", response_model=None)
def post_generate_cv(payload: CVGeneratePayload, db=Depends(get_db)):
    try:
        document = generate_cv_for_opening(
            db,
            opening_id=payload.opening_id,
            template=payload.template,
            language=payload.language,
        )
    except CVGenerationOpeningMissing:
        return _error_response(
            404,
            error=f"Opening not found: {payload.opening_id}",
            code="OPENING_NOT_FOUND",
        )
    except CVGenerationProfileMissing:
        return _error_response(
            409,
            error="CV profile must be created before generating CV documents",
            code="CV_PROFILE_MISSING",
        )
    except CVGenerationInvalidOption as exc:
        return _error_response(400, error=str(exc), code="CV_GENERATION_INVALID_OPTION")

    return {"data": _serialize_cv_document(document)}


@router.get("/cv/documents")
def get_cv_documents(
    opening_id: int | None = Query(default=None, ge=1),
    template: str | None = Query(default=None),
    language: str | None = Query(default=None),
    limit: int = Query(default=DEFAULT_LIMIT, ge=1, le=MAX_LIMIT),
    offset: int = Query(default=0, ge=0),
    db=Depends(get_db),
) -> dict[str, Any]:
    profile = get_cv_profile(db)
    if profile is None:
        return {
            "data": [],
            "total": 0,
            "limit": limit,
            "offset": offset,
        }
    documents, total = list_cv_documents(
        db,
        opening_id=opening_id,
        template=template,
        language=language,
        profile_snapshot=asdict(profile),
        limit=limit,
        offset=offset,
    )
    return {
        "data": [_serialize_cv_document(document) for document in documents],
        "total": total,
        "limit": limit,
        "offset": offset,
    }


@router.get("/cv/reference/pdf")
def get_reference_cv_pdf(
    template: str = Query(default="modern"),
    language: str = Query(default="fr"),
    db=Depends(get_db),
) -> Response:
    profile = get_cv_profile(db)
    if profile is None:
        return _error_response(
            409,
            error="CV profile must be created before generating a reference CV",
            code="CV_PROFILE_MISSING",
        )
    document = build_reference_cv_document(
        asdict(profile), template=template, language=language
    )
    pdf_bytes = render_cv_pdf_bytes(document)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": 'inline; filename="cv-reference.pdf"'},
    )


@router.get("/cv/documents/{cv_document_id}/pdf")
def get_cv_document_pdf(
    cv_document_id: int = Path(..., ge=1),
    db=Depends(get_db),
) -> Response:
    document = get_cv_document_by_id(db, cv_document_id)
    if document is None:
        return _error_response(
            404,
            error=f"CV document not found: {cv_document_id}",
            code="CV_DOCUMENT_NOT_FOUND",
        )

    pdf_bytes = render_cv_pdf_bytes(document)
    filename = cv_pdf_filename(document)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'inline; filename="{filename}"'},
    )
