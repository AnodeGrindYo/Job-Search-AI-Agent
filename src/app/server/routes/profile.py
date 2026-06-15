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
from datetime import UTC, datetime
from pathlib import Path
import sqlite3
import tempfile
import threading
from typing import Any
import uuid

from fastapi import APIRouter, Depends, File, Form, Query, Request, UploadFile
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict

from app.db import connect_database
from app.db.persistence.job_openings import JOB_OPENING_COLUMNS, JobOpeningRecord
from app.profile.cv_importer import (
    apply_extracted_profile_fields,
    build_import_preview,
    convert_cv_to_markdown,
    describe_extraction_error,
    extract_profile_fields,
    extract_profile_fields_basic,
)
from app.profile.diploma_researcher import research_all_diplomas
from app.profile.skills_dialogue import analyse_profile_gaps
from app.qualification.profile import UserProfileRecord, get_profile, upsert_profile
from app.qualification.qualifier import qualify_openings
from app.server.dependencies import get_db, get_runtime_config, get_sqlite_path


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
        "first_name": p.first_name,
        "last_name": p.last_name,
        "email": p.email,
        "phone": p.phone,
        "address": p.address,
        "github_username": p.github_username,
        "github_token": p.github_token,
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
def put_user_profile(payload: ProfilePayload, db=Depends(get_db)):
    conn = db
    profile = upsert_profile(
        conn,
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


# ---------------------------------------------------------------------------
# Profile enrichment endpoints — EVO-0099
# ---------------------------------------------------------------------------


@router.get("/profile/skill-gaps")
def get_skill_gaps(db=Depends(get_db)):
    """Return the list of skill-gap domain keys from the local profile.

    Non-interactive — analyses the existing profile data without LLM calls
    or external network access.
    """
    gaps = analyse_profile_gaps(db)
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
        from app.profile.cv_importer import (
            CV_EXTRACTION_JSON_SCHEMA,
            CV_EXTRACTION_SYSTEM_PROMPT,
        )

        return generate(
            prompt,
            model=model_name,
            system=CV_EXTRACTION_SYSTEM_PROMPT,
            temperature=0.1,
            response_format=CV_EXTRACTION_JSON_SCHEMA,
            options={"num_predict": 1800},
        )

    return llm_fn


def _persist_cv_text(
    *,
    cv_text: str,
    model_name: str,
    overwrite: bool,
    db,
) -> dict[str, object]:
    warnings: list[str] = []
    try:
        fields = extract_profile_fields(cv_text, _build_cv_llm_fn(model_name))
    except TimeoutError:
        fields = extract_profile_fields_basic(cv_text)
        warnings.append("cv_llm_timeout_fallback_to_basic")
    result = apply_extracted_profile_fields(db, fields, overwrite=overwrite)
    return {
        "fields_updated": result.fields_updated,
        "skills_found": result.skills_found,
        "warnings": warnings + result.warnings,
    }


def _persist_cv_text_degraded(
    *,
    cv_text: str,
    overwrite: bool,
    db,
) -> dict[str, object]:
    """Model-free extraction + persist, for the degraded path."""
    fields = extract_profile_fields_basic(cv_text)
    result = apply_extracted_profile_fields(db, fields, overwrite=overwrite)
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
    }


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
    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as temp_file:
            temp_path = Path(temp_file.name)
            temp_file.write(file.file.read())
        cv_text = convert_cv_to_markdown(temp_path)
    except Exception as exc:
        return JSONResponse(
            status_code=422,
            content={
                "error": f"CV file conversion failed: {exc}",
                "code": "CV_FILE_CONVERSION_FAILED",
            },
        )
    finally:
        if temp_path is not None:
            temp_path.unlink(missing_ok=True)

    if not cv_text.strip():
        return JSONResponse(
            status_code=422,
            content={
                "error": "CV file conversion produced no text.",
                "code": "CV_FILE_CONVERSION_EMPTY",
            },
        )

    # Degraded path: no LLM, no token cost, so no consent gate required.
    if degraded:
        result = _persist_cv_text_degraded(
            cv_text=cv_text,
            overwrite=overwrite,
            db=db,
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
    try:
        result = _persist_cv_text(
            cv_text=cv_text,
            model_name=model_name,
            overwrite=overwrite,
            db=db,
        )
    except Exception as exc:  # noqa: BLE001 — classify into a typed user error
        return _model_unavailable_response(cv_text=cv_text, exc=exc)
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

    report = research_all_diplomas(db, llm_fn)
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


# ---------------------------------------------------------------------------
# Diploma research as a background job (so the agent can run it automatically
# without blocking the request — mirrors the github_skills extraction job).
# ---------------------------------------------------------------------------


def _diploma_now_iso() -> str:
    return datetime.now(UTC).isoformat()


def _diploma_jobs(
    request: Request,
) -> tuple[dict[str, dict[str, Any]], threading.Lock]:
    if not hasattr(request.app.state, "diploma_research_jobs"):
        request.app.state.diploma_research_jobs = {}
        request.app.state.diploma_research_jobs_lock = threading.Lock()
    return (
        request.app.state.diploma_research_jobs,
        request.app.state.diploma_research_jobs_lock,
    )


def _run_diploma_research_job(
    *,
    sqlite_path: Path,
    jobs: dict[str, dict[str, Any]],
    lock: threading.Lock,
    job_id: str,
    model_name: str,
) -> None:
    with lock:
        jobs[job_id]["status"] = "running"
        jobs[job_id]["started_at"] = _diploma_now_iso()

    connection: sqlite3.Connection | None = None
    try:
        connection = connect_database(sqlite_path)

        def llm_fn(prompt: str) -> str:
            from app.llm.ollama_client import generate

            return generate(prompt, model=model_name, temperature=0.3)

        report = research_all_diplomas(connection, llm_fn)
        connection.commit()
        with lock:
            jobs[job_id]["status"] = "succeeded"
            jobs[job_id]["finished_at"] = _diploma_now_iso()
            jobs[job_id]["diplomas_processed"] = report.diplomas_processed
            jobs[job_id]["skills_added"] = report.skills_added
            jobs[job_id]["warnings"] = report.warnings
    except Exception as exc:  # pragma: no cover - defensive job bookkeeping.
        with lock:
            jobs[job_id]["status"] = "failed"
            jobs[job_id]["finished_at"] = _diploma_now_iso()
            jobs[job_id]["error"] = str(exc)
    finally:
        if connection is not None:
            connection.close()


@router.post("/profile/research-diplomas/start")
def start_diploma_research(
    request: Request,
    payload: DiplomaResearchPayload,
    config=Depends(get_runtime_config),
    sqlite_path: Path = Depends(get_sqlite_path),
):
    """Start diploma research as a non-blocking background job.

    The agent runs this for the user (no manual trigger needed). It only reads
    public web pages and the local model to enrich the user's own profile, so
    it is safe to run automatically; ``confirm=true`` is still required as a
    consent marker.
    """
    if not payload.confirm:
        return JSONResponse(
            status_code=400,
            content={
                "error": "Diploma research requires explicit consent: set confirm=true.",
                "code": "RESEARCH_CONSENT_REQUIRED",
            },
        )

    model_name = payload.model or config.llm.primary_model
    job_id = uuid.uuid4().hex
    jobs, lock = _diploma_jobs(request)
    with lock:
        jobs[job_id] = {
            "job_id": job_id,
            "status": "queued",
            "created_at": _diploma_now_iso(),
            "started_at": None,
            "finished_at": None,
            "diplomas_processed": None,
            "skills_added": None,
        }

    thread = threading.Thread(
        target=_run_diploma_research_job,
        kwargs={
            "sqlite_path": sqlite_path,
            "jobs": jobs,
            "lock": lock,
            "job_id": job_id,
            "model_name": model_name,
        },
        name=f"diploma-research-{job_id[:8]}",
        daemon=True,
    )
    thread.start()

    return JSONResponse(
        content={"job_id": job_id, "status": "queued"},
        status_code=202,
    )


@router.get("/profile/research-diplomas/status")
def diploma_research_status(
    request: Request,
    job_id: str | None = Query(default=None),
):
    jobs, lock = _diploma_jobs(request)
    with lock:
        if job_id is not None:
            found = jobs.get(job_id)
            latest = dict(found) if found else None
        else:
            latest = None
            for job in jobs.values():
                created = str(job.get("created_at") or "")
                if latest is None or created > str(latest.get("created_at") or ""):
                    latest = job
            latest = dict(latest) if latest else None
    return JSONResponse(content={"latest_job": latest}, status_code=200)
