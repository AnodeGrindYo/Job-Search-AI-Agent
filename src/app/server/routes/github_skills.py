"""GitHub skills API routes."""

from __future__ import annotations

import json
import sqlite3
import threading
import uuid
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends, Query, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from app.auth.session import AuthUser, get_current_user
from app.db import connect_database
from app.github_skills.config import DEFAULT_MAX_REPOS, MAX_REPOS_LIMIT
from app.github_skills.miner import PortfolioMiner
from app.github_skills.persistence import (
    get_github_extraction_status,
    get_github_repos,
    get_github_skills,
)
from app.qualification.profile import get_profile, upsert_profile
from app.security.secrets import (
    get_user_secret,
    get_user_secret_metadata,
    load_or_create_local_secret_key,
    store_user_secret,
)
from app.server.api_contract import (
    PaginatedResponse,
    STANDARD_ERROR_RESPONSES,
    api_error_response,
    paginated_response,
)
from app.server.dependencies import get_db, get_sqlite_path


router = APIRouter(
    prefix="/github",
    tags=["github"],
    dependencies=[Depends(get_current_user)],
)
DEFAULT_LIMIT = DEFAULT_MAX_REPOS
MAX_LIMIT = MAX_REPOS_LIMIT
GITHUB_TOKEN_SECRET_NAME = "github_token"


class GithubTokenPayload(BaseModel):
    github_username: str
    github_token: str


class GithubExtractPayload(BaseModel):
    username: str | None = None
    token: str | None = None
    max_repos: int = DEFAULT_MAX_REPOS


def _now_iso() -> str:
    return datetime.now(UTC).isoformat()


def _decode_json(value: Any, fallback: Any) -> Any:
    if value in (None, ""):
        return fallback
    try:
        return json.loads(value)
    except (TypeError, json.JSONDecodeError):
        return fallback


def _serialize_skill(row: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": row["id"],
        "skill": row["skill"],
        "score": row["score"],
        "repo_count": row["repo_count"],
        "evidence": _decode_json(row["evidence_json"], []),
        "category": row["category"],
        "extracted_at": row["extracted_at"],
        "updated_at": row["updated_at"],
    }


def _serialize_repo(row: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": row["id"],
        "repo_name": row["repo_name"],
        "full_name": row["full_name"],
        "description": row["description"],
        "stars": row["stars"],
        "forks": row["forks"],
        "languages": _decode_json(row["languages_json"], {}),
        "topics": _decode_json(row["topics_json"], []),
        "skills": _decode_json(row["skills_json"], []),
        "summary": row["summary"],
        "last_pushed_at": row["last_pushed_at"],
        "is_fork": row["is_fork"],
        "analyzed_at": row["analyzed_at"],
    }


def _error_response(status_code: int, *, error: str, code: str) -> JSONResponse:
    return api_error_response(status_code, code=code, message=error)


def _job_store(request: Request) -> tuple[dict[str, dict[str, Any]], threading.Lock]:
    if not hasattr(request.app.state, "github_skills_jobs"):
        request.app.state.github_skills_jobs = {}
        request.app.state.github_skills_jobs_lock = threading.Lock()
    return request.app.state.github_skills_jobs, request.app.state.github_skills_jobs_lock


def _run_extraction_job(
    *,
    sqlite_path: Path,
    jobs: dict[str, dict[str, Any]],
    lock: threading.Lock,
    job_id: str,
    user_id: int,
    username: str,
    token: str,
    max_repos: int,
) -> None:
    with lock:
        jobs[job_id]["status"] = "running"
        jobs[job_id]["started_at"] = _now_iso()

    connection: sqlite3.Connection | None = None
    try:
        connection = connect_database(sqlite_path)
        result = PortfolioMiner(
            username=username,
            token=token,
            max_repos=max_repos,
        ).run_sync(connection=connection, user_id=user_id)
        with lock:
            jobs[job_id]["status"] = "succeeded"
            jobs[job_id]["finished_at"] = _now_iso()
            jobs[job_id]["repo_count"] = result.get("repo_count")
            jobs[job_id]["skill_count"] = result.get("skill_count")
    except Exception as exc:  # pragma: no cover - defensive job bookkeeping.
        with lock:
            jobs[job_id]["status"] = "failed"
            jobs[job_id]["finished_at"] = _now_iso()
            jobs[job_id]["error"] = str(exc)
    finally:
        if connection is not None:
            connection.close()


@router.put("/token")
def put_github_token(
    payload: GithubTokenPayload,
    db=Depends(get_db),
    sqlite_path: Path = Depends(get_sqlite_path),
    current_user: AuthUser = Depends(get_current_user),
):
    username = payload.github_username.strip()
    token = payload.github_token.strip()
    if not username or not token:
        return _error_response(
            400,
            error="GitHub username and token are required.",
            code="INVALID_GITHUB_CREDENTIALS",
        )

    upsert_profile(
        db,
        user_id=current_user.id,
        github_username=username,
    )
    key = load_or_create_local_secret_key(Path(sqlite_path).parent.parent)
    metadata = store_user_secret(
        db,
        user_id=current_user.id,
        secret_name=GITHUB_TOKEN_SECRET_NAME,
        secret_value=token,
        key=key,
    )
    return JSONResponse(
        content={
            "github_username": username,
            "token_configured": metadata.configured,
            "token": {
                "configured": metadata.configured,
                "masked_value": metadata.masked_value,
                "updated_at": metadata.updated_at,
            },
        },
        status_code=200,
    )


@router.post("/extract")
def post_github_extract(
    payload: GithubExtractPayload,
    request: Request,
    db=Depends(get_db),
    sqlite_path: Path = Depends(get_sqlite_path),
    current_user: AuthUser = Depends(get_current_user),
):
    if payload.max_repos < 1 or payload.max_repos > MAX_LIMIT:
        return _error_response(
            400,
            error=f"max_repos must be between 1 and {MAX_LIMIT}.",
            code="INVALID_MAX_REPOS",
        )

    profile = get_profile(db, user_id=current_user.id)
    username = (payload.username or (profile.github_username if profile else "") or "").strip()
    token = (payload.token or "").strip()
    if not token:
        key = load_or_create_local_secret_key(Path(sqlite_path).parent.parent)
        token = (
            get_user_secret(
                db,
                user_id=current_user.id,
                secret_name=GITHUB_TOKEN_SECRET_NAME,
                key=key,
            )
            or ""
        ).strip()
    if not username:
        return _error_response(
            400,
            error="GitHub username is required.",
            code="GITHUB_USERNAME_REQUIRED",
        )

    job_id = uuid.uuid4().hex
    jobs, lock = _job_store(request)
    with lock:
        jobs[job_id] = {
            "job_id": job_id,
            "status": "queued",
            "username": username,
            "user_id": current_user.id,
            "max_repos": payload.max_repos,
            "created_at": _now_iso(),
            "started_at": None,
            "finished_at": None,
            "repo_count": None,
            "skill_count": None,
        }

    thread = threading.Thread(
        target=_run_extraction_job,
        kwargs={
            "sqlite_path": sqlite_path,
            "jobs": jobs,
            "lock": lock,
            "job_id": job_id,
            "user_id": current_user.id,
            "username": username,
            "token": token,
            "max_repos": payload.max_repos,
        },
        name=f"github-skills-{job_id[:8]}",
        daemon=True,
    )
    thread.start()

    return JSONResponse(
        content={
            "job_id": job_id,
            "status": "queued",
            "username": username,
            "max_repos": payload.max_repos,
        },
        status_code=202,
    )


@router.get(
    "/skills",
    response_model=PaginatedResponse,
    responses=STANDARD_ERROR_RESPONSES,
)
def list_github_skills(
    category: str | None = Query(default=None),
    limit: int = Query(default=DEFAULT_LIMIT, ge=1, le=MAX_LIMIT),
    offset: int = Query(default=0, ge=0),
    db=Depends(get_db),
    current_user: AuthUser = Depends(get_current_user),
):
    rows = [
        _serialize_skill(row)
        for row in get_github_skills(db, user_id=current_user.id)
    ]
    if category is not None:
        rows = [row for row in rows if row["category"] == category]
    total = len(rows)
    return paginated_response(
        rows[offset: offset + limit],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get(
    "/repos",
    response_model=PaginatedResponse,
    responses=STANDARD_ERROR_RESPONSES,
)
def list_github_repos(
    limit: int = Query(default=DEFAULT_LIMIT, ge=1, le=MAX_LIMIT),
    offset: int = Query(default=0, ge=0),
    db=Depends(get_db),
    current_user: AuthUser = Depends(get_current_user),
):
    rows = [
        _serialize_repo(row)
        for row in get_github_repos(db, user_id=current_user.id)
    ]
    total = len(rows)
    return paginated_response(
        rows[offset: offset + limit],
        total=total,
        limit=limit,
        offset=offset,
    )


@router.get("/status")
def get_github_status(
    request: Request,
    db=Depends(get_db),
    current_user: AuthUser = Depends(get_current_user),
):
    payload = get_github_extraction_status(db, user_id=current_user.id)
    secret_meta = get_user_secret_metadata(
        db,
        user_id=current_user.id,
        secret_name=GITHUB_TOKEN_SECRET_NAME,
    )
    payload["token"] = {
        "configured": secret_meta.configured,
        "masked_value": secret_meta.masked_value,
        "updated_at": secret_meta.updated_at,
    }
    jobs, lock = _job_store(request)
    with lock:
        user_jobs = [
            job for job in jobs.values() if job.get("user_id") == current_user.id
        ]
        payload["latest_job"] = user_jobs[-1] if user_jobs else None
    return payload
