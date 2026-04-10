"""Profile and qualification API routes.

GET  /api/v1/profile                  -> current user profile (defaults if absent)
PUT  /api/v1/profile                  -> upsert user profile
GET  /api/v1/qualification/queue      -> openings pending qualification
GET  /api/v1/qualification/matched    -> qualified openings
GET  /api/v1/qualification/rejected   -> rejected openings
GET  /api/v1/qualification/summary    -> legacy lightweight counters
GET  /api/v1/qualification/stats      -> richer qualification counters and rates
POST /api/v1/qualification/run        -> trigger qualification step (dry_run aware)
"""

from __future__ import annotations

from dataclasses import asdict
import sqlite3
from typing import Any

from fastapi import APIRouter, Depends, Query
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from app.db.persistence.job_openings import JOB_OPENING_COLUMNS, JobOpeningRecord
from app.qualification.profile import UserProfileRecord, get_profile, upsert_profile
from app.qualification.qualifier import qualify_openings
from app.server.dependencies import get_db


router = APIRouter(tags=["profile"])
DEFAULT_LIMIT = 50
MAX_LIMIT = 500
QUALIFICATION_SELECT = ", ".join(f"jo.{column}" for column in JOB_OPENING_COLUMNS)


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


def _safe_ratio(numerator: int, denominator: int) -> float:
    if denominator <= 0:
        return 0.0
    return round(numerator / denominator, 4)


def _serialize_qualification_row(row: tuple[object, ...]) -> dict[str, object]:
    base_size = len(JobOpeningRecord.__dataclass_fields__)
    opening = JobOpeningRecord.from_row(row[:base_size])
    record = asdict(opening)
    record["company_name"] = row[base_size]
    record["company_canonical_name"] = row[base_size + 1]
    record["source_name"] = row[base_size + 2]
    record["opening_url"] = opening.canonical_url or opening.posting_url
    return record


def _list_qualification_openings(
    connection: sqlite3.Connection,
    *,
    status: str,
    limit: int,
    offset: int,
) -> dict[str, object]:
    count_row = connection.execute(
        "SELECT COUNT(*) FROM job_openings WHERE status = ?;",
        (status,),
    ).fetchone()
    total = int(count_row[0]) if count_row is not None else 0

    rows = connection.execute(
        f"""
        SELECT
            {QUALIFICATION_SELECT},
            c.name AS company_name,
            c.canonical_name AS company_canonical_name,
            sr.source_name AS source_name
        FROM job_openings jo
        LEFT JOIN companies c ON c.id = jo.company_id
        LEFT JOIN sources_registry sr ON sr.id = jo.source_id
        WHERE jo.status = ?
        ORDER BY jo.updated_at DESC, jo.id DESC
        LIMIT ? OFFSET ?;
        """,
        (status, limit, offset),
    ).fetchall()

    return {
        "data": [_serialize_qualification_row(row) for row in rows],
        "total": total,
        "limit": limit,
        "offset": offset,
    }


def _qualification_counts(connection: sqlite3.Connection) -> dict[str, int]:
    rows = connection.execute(
        """
        SELECT status, COUNT(*)
        FROM job_openings
        WHERE status IN ('discovered', 'qualified', 'rejected')
        GROUP BY status;
        """
    ).fetchall()
    counts: dict[str, int] = {"discovered": 0, "qualified": 0, "rejected": 0}
    for status, count in rows:
        counts[status] = int(count)
    return counts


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

@router.get("/qualification/queue")
def get_qualification_queue(
    limit: int = Query(default=DEFAULT_LIMIT, ge=1, le=MAX_LIMIT),
    offset: int = Query(default=0, ge=0),
    db=Depends(get_db),
):
    return _list_qualification_openings(db, status="discovered", limit=limit, offset=offset)


@router.get("/qualification/matched")
def get_qualification_matched(
    limit: int = Query(default=DEFAULT_LIMIT, ge=1, le=MAX_LIMIT),
    offset: int = Query(default=0, ge=0),
    db=Depends(get_db),
):
    return _list_qualification_openings(db, status="qualified", limit=limit, offset=offset)


@router.get("/qualification/rejected")
def get_qualification_rejected(
    limit: int = Query(default=DEFAULT_LIMIT, ge=1, le=MAX_LIMIT),
    offset: int = Query(default=0, ge=0),
    db=Depends(get_db),
):
    return _list_qualification_openings(db, status="rejected", limit=limit, offset=offset)


@router.get("/qualification/summary")
def get_qualification_summary(db=Depends(get_db)):
    counts = _qualification_counts(db)
    total = sum(counts.values())
    return JSONResponse(content={"total": total, **counts}, status_code=200)


@router.get("/qualification/stats")
def get_qualification_stats(db=Depends(get_db)):
    profile = get_profile(db)
    counts = _qualification_counts(db)
    total = sum(counts.values())
    processed_total = counts["qualified"] + counts["rejected"]
    payload = {
        "profile_configured": profile is not None,
        "counts": {
            "queue": counts["discovered"],
            "matched": counts["qualified"],
            "rejected": counts["rejected"],
            "processed_total": processed_total,
            "total_seen": total,
        },
        "rates": {
            "qualification_rate": _safe_ratio(counts["qualified"], total),
            "rejection_rate": _safe_ratio(counts["rejected"], total),
            "processed_rate": _safe_ratio(processed_total, total),
            "match_rate_among_processed": _safe_ratio(counts["qualified"], processed_total),
        },
    }
    return JSONResponse(content=payload, status_code=200)


class QualificationRunPayload(BaseModel):
    dry_run: bool = False


@router.post("/qualification/run")
def run_qualification(payload: QualificationRunPayload, db=Depends(get_db)):
    conn = db
    result = qualify_openings(conn, dry_run=payload.dry_run)
    return JSONResponse(content=result, status_code=200)
