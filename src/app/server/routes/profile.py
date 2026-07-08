"""Profile and qualification API routes.

GET  /api/v1/profile                  -> current user profile (defaults if absent)
PUT  /api/v1/profile                  -> upsert user profile
GET  /api/v1/qualification/queue      -> openings pending qualification
GET  /api/v1/qualification/matched    -> qualified openings
GET  /api/v1/qualification/rejected   -> rejected openings
GET  /api/v1/qualification/summary    -> legacy lightweight counters
GET  /api/v1/qualification/stats      -> richer qualification counters and rates
POST /api/v1/qualification/run        -> trigger qualification step (dry_run aware)
GET  /api/v1/profile/skill-gaps       -> non-interactive skill-gap analysis
POST /api/v1/profile/import-cv        -> import CV markdown text into local profile
POST /api/v1/profile/research-diplomas -> web research on declared diplomas
"""

from __future__ import annotations

from dataclasses import asdict
from pathlib import Path
import sqlite3
import tempfile
from typing import Any

from fastapi import APIRouter, Depends, File, Form, Query, UploadFile
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict

from app.auth.session import AuthUser, get_current_user
from app.cv_profile import get_cv_profile
from app.db.persistence.job_openings import JOB_OPENING_COLUMNS, JobOpeningRecord
from app.profile.cv_importer import (
    apply_extracted_profile_fields,
    build_import_preview,
    classify_cv_conversion_failure,
    convert_cv_to_markdown,
    describe_extraction_error,
    extract_profile_fields,
    extract_profile_fields_basic,
)
from app.profile.diploma_researcher import research_all_diplomas
from app.profile.skills_dialogue import analyse_profile_gaps
from app.qualification.profile import UserProfileRecord, get_profile, upsert_profile
from app.qualification.qualifier import qualify_openings
from app.security.secrets import get_user_secret_metadata
from app.server.dependencies import get_db, get_runtime_config


router = APIRouter(tags=["profile"], dependencies=[Depends(get_current_user)])
DEFAULT_LIMIT = 50
MAX_LIMIT = 500
QUALIFICATION_SELECT = ", ".join(f"jo.{column}" for column in JOB_OPENING_COLUMNS)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _profile_to_dict(
    p: UserProfileRecord,
    *,
    github_token_configured: bool = False,
    cv_profile: object | None = None,
) -> dict[str, Any]:
    payload = {
        "id": p.id,
        "first_name": p.first_name,
        "last_name": p.last_name,
        "email": p.email,
        "phone": p.phone,
        "address": p.address,
        "github_username": p.github_username,
        "github_token_configured": github_token_configured,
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
        "linkedin_url": p.linkedin_url,
    }
    if cv_profile is not None:
        target_roles = list(getattr(cv_profile, "target_roles", []) or [])
        core_skills = list(getattr(cv_profile, "core_skills", []) or [])
        payload.update(
            {
                "target_roles": target_roles,
                "target_title": target_roles[0] if target_roles else "",
                "core_skills": core_skills,
                "skills_optional": p.skills_nice_to_have,
                "experience_keywords": core_skills,
                "cv_headline": getattr(cv_profile, "headline", None),
                "cv_summary": getattr(cv_profile, "summary", None),
            }
        )
    return payload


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
def get_user_profile(
    db=Depends(get_db),
    current_user: AuthUser = Depends(get_current_user),
):
    conn = db
    profile = get_profile(conn, user_id=current_user.id)
    cv_profile = get_cv_profile(conn, user_id=current_user.id)
    token_status = get_user_secret_metadata(
        conn,
        user_id=current_user.id,
        secret_name="github_token",
    )
    if profile is None:
        payload = _default_profile_dict()
        payload["github_token_configured"] = token_status.configured
        if cv_profile is not None:
            payload.update(
                _profile_to_dict(
                    UserProfileRecord(user_id=current_user.id),
                    github_token_configured=token_status.configured,
                    cv_profile=cv_profile,
                )
            )
        return JSONResponse(content=payload, status_code=200)
    return JSONResponse(
        content=_profile_to_dict(
            profile,
            github_token_configured=token_status.configured,
            cv_profile=cv_profile,
        ),
        status_code=200,
    )


class ProfilePayload(BaseModel):
    first_name: str | None = None
    last_name: str | None = None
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
    linkedin_url: str | None = None


@router.put("/profile")
def put_user_profile(
    payload: ProfilePayload,
    db=Depends(get_db),
    current_user: AuthUser = Depends(get_current_user),
):
    conn = db
    profile = upsert_profile(
        conn,
        user_id=current_user.id,
        first_name=payload.first_name,
        last_name=payload.last_name,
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
        linkedin_url=payload.linkedin_url,
    )
    token_status = get_user_secret_metadata(
        conn,
        user_id=current_user.id,
        secret_name="github_token",
    )
    return JSONResponse(
        content=_profile_to_dict(
            profile,
            github_token_configured=token_status.configured,
        ),
        status_code=200,
    )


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
def get_qualification_stats(
    db=Depends(get_db),
    current_user: AuthUser = Depends(get_current_user),
):
    profile = get_profile(db, user_id=current_user.id)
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
def run_qualification(
    payload: QualificationRunPayload,
    db=Depends(get_db),
    current_user: AuthUser = Depends(get_current_user),
):
    conn = db
    result = qualify_openings(conn, dry_run=payload.dry_run, user_id=current_user.id)
    return JSONResponse(content=result, status_code=200)


# ---------------------------------------------------------------------------
# Profile enrichment endpoints — EVO-0099
# ---------------------------------------------------------------------------


@router.get("/profile/skill-gaps")
def get_skill_gaps(
    db=Depends(get_db),
    current_user: AuthUser = Depends(get_current_user),
):
    """Return the list of skill-gap domain keys from the local profile.

    Non-interactive — analyses the existing profile data without LLM calls
    or external network access.
    """
    gaps = analyse_profile_gaps(
        db,
        user_id=current_user.id,
        require_profile_signal=True,
    )
    return JSONResponse(
        content={"skill_gaps": gaps, "count": len(gaps)},
        status_code=200,
    )


class CVImportPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    cv_text: str
    overwrite: bool = False
    skip_llm: bool = True
    model: str | None = None
    confirm: bool = False
    degraded: bool = False


def _build_cv_llm_fn(model_name: str):
    def llm_fn(prompt: str) -> str:
        from app.llm.ollama_client import generate
        return generate(prompt, model=model_name, temperature=0.3)

    return llm_fn


def _persist_cv_text(
    *,
    cv_text: str,
    model_name: str,
    overwrite: bool,
    db,
    user_id: int,
) -> dict[str, object]:
    fields = extract_profile_fields(cv_text, _build_cv_llm_fn(model_name))
    result = apply_extracted_profile_fields(
        db,
        fields,
        overwrite=overwrite,
        user_id=user_id,
    )
    return {
        "fields_updated": result.fields_updated,
        "skills_found": result.skills_found,
        "warnings": result.warnings,
        "preview": build_import_preview(fields),
    }


def _persist_cv_text_degraded(
    *,
    cv_text: str,
    overwrite: bool,
    db,
    user_id: int,
) -> dict[str, object]:
    """Model-free extraction + persist, for the degraded path."""
    fields = extract_profile_fields_basic(cv_text)
    result = apply_extracted_profile_fields(
        db,
        fields,
        overwrite=overwrite,
        user_id=user_id,
    )
    return {
        "degraded": True,
        "message": (
            "Profil minimal créé sans IA à partir de ce que FastJob a pu lire "
            "(nom, email, téléphone, compétences détectables). Vous pourrez le "
            "compléter ou relancer l'analyse IA plus tard."
        ),
        "fields_updated": result.fields_updated,
        "skills_found": result.skills_found,
        "warnings": result.warnings,
        "preview": build_import_preview(fields),
    }


def _persist_cv_text_with_degraded_fallback(
    *,
    cv_text: str,
    model_name: str,
    overwrite: bool,
    db,
    user_id: int,
) -> dict[str, object]:
    try:
        return _persist_cv_text(
            cv_text=cv_text,
            model_name=model_name,
            overwrite=overwrite,
            db=db,
            user_id=user_id,
        )
    except Exception as exc:  # noqa: BLE001 - keep uploaded CV import usable
        code, message = describe_extraction_error(exc)
        result = _persist_cv_text_degraded(
            cv_text=cv_text,
            overwrite=overwrite,
            db=db,
            user_id=user_id,
        )
        warnings = list(result.get("warnings", []))
        warnings.append(message)
        result.update(
            {
                "degraded": True,
                "degraded_reason_code": code,
                "degraded_reason": message,
                "warnings": warnings,
            }
        )
        return result


def _model_unavailable_response(*, cv_text: str, exc: Exception) -> JSONResponse:
    """Typed, user-actionable error (never a raw 500) when the local model call
    fails. Echoes the CV text back and offers a degraded preview so nothing the
    user provided is lost."""
    code, message = describe_extraction_error(exc)
    return JSONResponse(
        status_code=503,
        content={
            "error": message,
            "code": code,
            "cv_text": cv_text,
            "degraded_available": True,
            "degraded_preview": build_import_preview(
                extract_profile_fields_basic(cv_text)
            ),
        },
    )


@router.post("/profile/import-cv")
def import_cv(
    payload: CVImportPayload,
    db=Depends(get_db),
    config=Depends(get_runtime_config),
    current_user: AuthUser = Depends(get_current_user),
):
    """Extract profile fields from CV markdown text and persist them.

    Requires ``confirm=true`` when ``skip_llm=false`` because the
    operation issues an LLM call that consumes tokens.  When
    ``skip_llm=true`` (default) no LLM call is made and the payload is
    returned as a dry preview only.
    """
    # Degraded path: no LLM, no token cost, so no consent gate required.
    if payload.degraded:
        return JSONResponse(
            content=_persist_cv_text_degraded(
                cv_text=payload.cv_text,
                overwrite=payload.overwrite,
                db=db,
                user_id=current_user.id,
            ),
            status_code=200,
        )

    if not payload.skip_llm and not payload.confirm:
        return JSONResponse(
            status_code=400,
            content={
                "error": (
                    "LLM extraction requires explicit consent: set confirm=true "
                    "to proceed with skip_llm=false."
                ),
                "code": "LLM_CONSENT_REQUIRED",
            },
        )

    if payload.skip_llm:
        return JSONResponse(
            content={
                "dry_run": True,
                "message": "skip_llm=true: LLM extraction skipped, no profile changes made.",
                "fields_updated": [],
                "skills_found": 0,
                "warnings": [],
            },
            status_code=200,
        )

    model_name = payload.model or config.llm.primary_model
    try:
        content = _persist_cv_text(
            cv_text=payload.cv_text,
            model_name=model_name,
            overwrite=payload.overwrite,
            db=db,
            user_id=current_user.id,
        )
    except Exception as exc:  # noqa: BLE001 — classify into a typed user error
        return _model_unavailable_response(cv_text=payload.cv_text, exc=exc)
    return JSONResponse(content=content, status_code=200)



@router.post("/profile/import-cv-file")
def import_cv_file(
    file: UploadFile = File(...),
    overwrite: bool = Form(default=False),
    skip_llm: bool = Form(default=True),
    model: str | None = Form(default=None),
    confirm: bool = Form(default=False),
    degraded: bool = Form(default=False),
    db=Depends(get_db),
    config=Depends(get_runtime_config),
    current_user: AuthUser = Depends(get_current_user),
):
    """Convert an uploaded CV file, then optionally extract profile fields.

    Supports formats handled by MarkItDown, including PDF and DOCX when the
    local environment has the corresponding converters installed.
    """
    if not skip_llm and not degraded and not confirm:
        return JSONResponse(
            status_code=400,
            content={
                "error": (
                    "LLM extraction requires explicit consent: set confirm=true "
                    "to proceed with skip_llm=false."
                ),
                "code": "LLM_CONSENT_REQUIRED",
            },
        )

    filename = file.filename or "cv"
    suffix = Path(filename).suffix or ".bin"
    temp_path: Path | None = None
    file_bytes = file.file.read()
    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as temp_file:
            temp_path = Path(temp_file.name)
            temp_file.write(file_bytes)
        cv_text = convert_cv_to_markdown(temp_path)
    except Exception as exc:
        code, message = classify_cv_conversion_failure(filename, empty=False, error=exc)
        return JSONResponse(
            status_code=422,
            content={
                "error": message,
                "code": code,
                "filename": filename,
                "content_type": file.content_type,
                "suffix": suffix,
                "bytes_received": len(file_bytes),
            },
        )
    finally:
        if temp_path is not None:
            temp_path.unlink(missing_ok=True)

    if not cv_text.strip():
        code, message = classify_cv_conversion_failure(filename, empty=True)
        return JSONResponse(
            status_code=422,
            content={
                "error": message,
                "code": code,
                "filename": filename,
                "content_type": file.content_type,
                "suffix": suffix,
                "bytes_received": len(file_bytes),
            },
        )

    # Degraded path: no LLM, no token cost, so no consent gate required.
    if degraded:
        result = _persist_cv_text_degraded(
            cv_text=cv_text,
            overwrite=overwrite,
            db=db,
            user_id=current_user.id,
        )
        result.update({"filename": filename, "characters": len(cv_text)})
        return JSONResponse(content=result, status_code=200)

    if skip_llm:
        return JSONResponse(
            content={
                "dry_run": True,
                "filename": filename,
                "characters": len(cv_text),
                "cv_text": cv_text,
                "message": "skip_llm=true: CV file converted, no profile changes made.",
                "fields_updated": [],
                "skills_found": 0,
                "warnings": [],
            },
            status_code=200,
        )

    model_name = model or config.llm.primary_model
    result = _persist_cv_text_with_degraded_fallback(
        cv_text=cv_text,
        model_name=model_name,
        overwrite=overwrite,
        db=db,
        user_id=current_user.id,
    )
    result.update(
        {
            "dry_run": False,
            "filename": filename,
            "characters": len(cv_text),
        }
    )
    return JSONResponse(
        content=result,
        status_code=200,
    )


class DiplomaResearchPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    dry_run: bool = True
    model: str | None = None
    confirm: bool = False


@router.post("/profile/research-diplomas")
def research_diplomas(
    payload: DiplomaResearchPayload,
    db=Depends(get_db),
    config=Depends(get_runtime_config),
    current_user: AuthUser = Depends(get_current_user),
):
    """Research declared diplomas via web search and LLM skill extraction.

    Requires ``confirm=true`` when ``dry_run=false`` because the operation
    issues real HTTP requests and LLM calls.  When ``dry_run=true``
    (default) returns profile education entries without performing any
    network or LLM operations.
    """
    if not payload.dry_run and not payload.confirm:
        return JSONResponse(
            status_code=400,
            content={
                "error": (
                    "Diploma research requires explicit consent: set confirm=true "
                    "to proceed with dry_run=false."
                ),
                "code": "RESEARCH_CONSENT_REQUIRED",
            },
        )

    if payload.dry_run:
        return JSONResponse(
            content={
                "dry_run": True,
                "diplomas_processed": 0,
                "skills_added": 0,
                "sources": [],
                "warnings": ["dry_run=true: no research was performed."],
            },
            status_code=200,
        )

    model_name = payload.model or config.llm.primary_model

    def llm_fn(prompt: str) -> str:
        from app.llm.ollama_client import generate
        return generate(prompt, model=model_name, temperature=0.3)

    report = research_all_diplomas(db, llm_fn, user_id=current_user.id)
    return JSONResponse(
        content={
            "diplomas_processed": report.diplomas_processed,
            "skills_added": report.skills_added,
            "sources": [
                {
                    "url": s.url,
                    "title": s.title,
                    "skills_found": s.skills_found,
                }
                for s in report.sources
            ],
            "warnings": report.warnings,
        },
        status_code=200,
    )
