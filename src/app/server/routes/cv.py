"""CV profile API routes."""

from __future__ import annotations

from dataclasses import asdict
from typing import Any

from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from app.cv_profile import CVProfileRecord, get_cv_profile, upsert_cv_profile
from app.server.dependencies import get_db


router = APIRouter(tags=["cv"])


def _default_cv_profile_dict() -> dict[str, Any]:
    return asdict(CVProfileRecord())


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
