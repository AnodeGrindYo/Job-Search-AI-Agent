"""Profile and qualification API routes.

GET  /api/v1/profile                  -> current user profile (defaults if absent)
PUT  /api/v1/profile                  -> upsert user profile
GET  /api/v1/qualification/summary    -> qualification stats on job_openings
POST /api/v1/qualification/run        -> trigger qualification step (dry_run aware)
"""

from __future__ import annotations

from dataclasses import asdict
from typing import Any

from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from app.qualification.profile import UserProfileRecord, get_profile, upsert_profile
from app.qualification.qualifier import qualify_openings
from app.server.dependencies import get_db


router = APIRouter(tags=["profile"])


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _profile_to_dict(p: UserProfileRecord) -> dict[str, Any]:
    return {
        "id": p.id,
        "onsite_zones": p.onsite_zones,
        "remote_level": p.remote_level,
        "min_salary": p.min_salary,
        "max_salary": p.max_salary,
        "salary_currency": p.salary_currency,
        "skills_required": p.skills_required,
        "skills_nice_to_have": p.skills_nice_to_have,
        "blacklisted_companies": p.blacklisted_companies,
        "blacklisted_sectors": p.blacklisted_sectors,
        "blacklisted_keywords": p.blacklisted_keywords,
        "portfolio_url": p.portfolio_url,
    }


def _default_profile_dict() -> dict[str, Any]:
    return _profile_to_dict(UserProfileRecord())


# ---------------------------------------------------------------------------
# Profile endpoints
# ---------------------------------------------------------------------------

@router.get("/profile")
def get_user_profile(db=Depends(get_db)):
    conn = db
    profile = get_profile(conn)
    if profile is None:
        return JSONResponse(content=_default_profile_dict(), status_code=200)
    return JSONResponse(content=_profile_to_dict(profile), status_code=200)


class ProfilePayload(BaseModel):
    onsite_zones: list[str] | None = None
    remote_level: str | None = None
    min_salary: float | None = None
    max_salary: float | None = None
    salary_currency: str | None = None
    skills_required: list[str] | None = None
    skills_nice_to_have: list[str] | None = None
    blacklisted_companies: list[str] | None = None
    blacklisted_sectors: list[str] | None = None
    blacklisted_keywords: list[str] | None = None
    portfolio_url: str | None = None


@router.put("/profile")
def put_user_profile(payload: ProfilePayload, db=Depends(get_db)):
    conn = db
    profile = upsert_profile(
        conn,
        onsite_zones=payload.onsite_zones,
        remote_level=payload.remote_level,
        min_salary=payload.min_salary,
        max_salary=payload.max_salary,
        salary_currency=payload.salary_currency,
        skills_required=payload.skills_required,
        skills_nice_to_have=payload.skills_nice_to_have,
        blacklisted_companies=payload.blacklisted_companies,
        blacklisted_sectors=payload.blacklisted_sectors,
        blacklisted_keywords=payload.blacklisted_keywords,
        portfolio_url=payload.portfolio_url,
    )
    return JSONResponse(content=_profile_to_dict(profile), status_code=200)


# ---------------------------------------------------------------------------
# Qualification endpoints
# ---------------------------------------------------------------------------

@router.get("/qualification/summary")
def get_qualification_summary(db=Depends(get_db)):
    conn = db
    rows = conn.execute(
        """
        SELECT status, COUNT(*) FROM job_openings
        WHERE status IN ('discovered', 'qualified', 'rejected')
        GROUP BY status;
        """
    ).fetchall()
    counts: dict[str, int] = {"discovered": 0, "qualified": 0, "rejected": 0}
    for status, count in rows:
        counts[status] = count
    total = sum(counts.values())
    return JSONResponse(content={"total": total, **counts}, status_code=200)


class QualificationRunPayload(BaseModel):
    dry_run: bool = False


@router.post("/qualification/run")
def run_qualification(payload: QualificationRunPayload, db=Depends(get_db)):
    conn = db
    result = qualify_openings(conn, dry_run=payload.dry_run)
    return JSONResponse(content=result, status_code=200)
