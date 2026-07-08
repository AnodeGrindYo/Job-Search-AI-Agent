from __future__ import annotations

import sqlite3
import re
import json
from dataclasses import asdict

from fastapi import APIRouter, Depends, Query
from fastapi.responses import JSONResponse

from app.cv_profile import get_cv_profile
from app.db.persistence import JobOpeningRecord
from app.db.persistence.job_openings import JOB_OPENING_COLUMNS
from app.auth.session import AuthUser, get_current_user
from app.qualification.profile import get_profile
from app.qualification.profile import UserProfileRecord
from app.server.api_contract import (
    APIErrorEnvelope,
    PaginatedResponse,
    STANDARD_ERROR_RESPONSES,
    api_error_response,
    paginated_response,
)
from app.server.dependencies import get_db


router = APIRouter(tags=["openings"], dependencies=[Depends(get_current_user)])

DEFAULT_LIMIT = 50
MAX_LIMIT = 500

SORT_SQL = {
    "relevance_score": "jo.relevance_score",
    "published_at": "jo.published_at",
    "updated_at": "jo.updated_at",
    "created_at": "jo.created_at",
    "title": "jo.raw_title",
    "company_name": "c.name",
    "status": "jo.status",
}

QUALIFIED_JOB_OPENING_SELECT = ", ".join(f"jo.{column}" for column in JOB_OPENING_COLUMNS)
PROFILE_TERM_STOPWORDS = {
    "agent",
    "avec",
    "dans",
    "debut",
    "junior",
    "poste",
    "pour",
    "sans",
    "senior",
    "stage",
    "temps",
}


def _error_response(status_code: int, *, error: str, code: str) -> JSONResponse:
    return api_error_response(status_code, code=code, message=error)


def _opening_not_found(opening_id: int) -> JSONResponse:
    return _error_response(
        404,
        error=f"Opening not found: {opening_id}",
        code="OPENING_NOT_FOUND",
    )


def _build_opening_filters(
    *,
    company_id: int | None,
    remote_type: str | None,
    contract_type: str | None,
    min_relevance: float | None,
    status: str | None,
    search: str | None,
) -> tuple[list[str], list[object]]:
    filters: list[str] = []
    params: list[object] = []

    if company_id is not None:
        filters.append("jo.company_id = ?")
        params.append(company_id)

    if remote_type:
        filters.append("jo.remote_type = ?")
        params.append(remote_type)

    if contract_type:
        filters.append("jo.contract_type = ?")
        params.append(contract_type)

    if min_relevance is not None:
        filters.append("COALESCE(jo.relevance_score, 0) >= ?")
        params.append(min_relevance)

    if status:
        filters.append("jo.status = ?")
        params.append(status)
    else:
        filters.append("(jo.status IS NULL OR jo.status <> ?)")
        params.append("rejected")

    if search:
        like_value = f"%{search.strip()}%"
        filters.append(
            "("
            "jo.raw_title LIKE ? OR "
            "jo.normalized_title LIKE ? OR "
            "jo.raw_location LIKE ? OR "
            "jo.normalized_location LIKE ? OR "
            "jo.description_text LIKE ? OR "
            "c.name LIKE ? OR "
            "c.canonical_name LIKE ? OR "
            "sr.source_name LIKE ?"
            ")"
        )
        params.extend([like_value] * 8)

    return filters, params


def _term_tokens(values: list[str]) -> list[str]:
    tokens: list[str] = []
    for value in values:
        for token in re.findall(r"[A-Za-z0-9]{4,}", value.lower()):
            if token in PROFILE_TERM_STOPWORDS:
                continue
            if token not in tokens:
                tokens.append(token)
    return tokens[:16]


def _profile_terms_for_user(
    connection: sqlite3.Connection,
    *,
    user_id: int,
) -> tuple[list[str], list[str], list[str], list[str], str]:
    cv_profile = get_cv_profile(connection, user_id=user_id)
    user_profile = get_profile(connection, user_id=user_id)
    role_values: list[str] = []
    skill_values: list[str] = []
    blocked_values: list[str] = []
    location_values: list[str] = []
    remote_level = "any"

    if cv_profile is not None:
        role_values.extend(cv_profile.target_roles)
        skill_values.extend(cv_profile.core_skills)
    if user_profile is not None:
        location_values.extend(user_profile.onsite_zones)
        remote_level = user_profile.remote_level or "any"
        skill_values.extend(user_profile.skills_required)
        skill_values.extend(user_profile.skills_nice_to_have)
        blocked_values.extend(user_profile.blacklisted_keywords)
        blocked_values.extend(user_profile.blacklisted_companies)
        blocked_values.extend(user_profile.blacklisted_sectors)

    return (
        _term_tokens(role_values),
        _term_tokens(skill_values),
        _term_tokens(blocked_values),
        _term_tokens(location_values),
        remote_level.lower(),
    )


def _build_profile_filters(
    connection: sqlite3.Connection,
    *,
    user_id: int,
    enforce_location: bool = True,
) -> tuple[list[str], list[object]]:
    role_terms, skill_terms, blocked_terms, location_terms, remote_level = _profile_terms_for_user(
        connection,
        user_id=user_id,
    )
    filters: list[str] = []
    params: list[object] = []

    if role_terms:
        role_clauses: list[str] = []
        for term in role_terms:
            role_clauses.append(
                "("
                "LOWER(COALESCE(jo.raw_title, '')) LIKE ? OR "
                "LOWER(COALESCE(jo.normalized_title, '')) LIKE ?"
                ")"
            )
            like = f"%{term}%"
            params.extend([like, like])
        filters.append(f"({' OR '.join(role_clauses)})")
    elif skill_terms:
        skill_clauses: list[str] = []
        for term in skill_terms:
            skill_clauses.append(
                "("
                "LOWER(COALESCE(jo.raw_title, '')) LIKE ? OR "
                "LOWER(COALESCE(jo.normalized_title, '')) LIKE ? OR "
                "LOWER(COALESCE(jo.description_text, '')) LIKE ?"
                ")"
            )
            like = f"%{term}%"
            params.extend([like, like, like])
        filters.append(f"({' OR '.join(skill_clauses)})")

    for term in blocked_terms:
        filters.append(
            "LOWER("
            "COALESCE(jo.raw_title, '') || ' ' || "
            "COALESCE(jo.normalized_title, '') || ' ' || "
            "COALESCE(jo.description_text, '') || ' ' || "
            "COALESCE(c.name, '')"
            ") NOT LIKE ?"
        )
        params.append(f"%{term}%")

    if enforce_location and location_terms:
        location_clauses: list[str] = []
        for term in location_terms:
            location_clauses.append(
                "("
                "LOWER(COALESCE(jo.raw_location, '')) LIKE ? OR "
                "LOWER(COALESCE(jo.normalized_location, '')) LIKE ?"
                ")"
            )
            like = f"%{term}%"
            params.extend([like, like])
        if remote_level in {"any", "partial", "full", "worldwide"}:
            location_clauses.append("LOWER(COALESCE(jo.remote_type, '')) LIKE ?")
            params.append("%remote%")
        filters.append(f"({' OR '.join(location_clauses)})")

    return filters, params


def _fetch_opening_rows(
    connection: sqlite3.Connection,
    *,
    filters: list[str],
    params: list[object],
    sort_sql: str,
    order: str,
    limit: int,
    offset: int,
) -> tuple[list[tuple[object, ...]], int]:
    where_clause = f" WHERE {' AND '.join(filters)}" if filters else ""
    count_row = connection.execute(
        f"""
        SELECT COUNT(*)
        FROM job_openings jo
        LEFT JOIN companies c ON c.id = jo.company_id
        LEFT JOIN sources_registry sr ON sr.id = jo.source_id
        {where_clause};
        """,
        params,
    ).fetchone()
    total = int(count_row[0]) if count_row is not None else 0

    rows = connection.execute(
        f"""
        SELECT
            {QUALIFIED_JOB_OPENING_SELECT},
            c.name AS company_name,
            c.canonical_name AS company_canonical_name,
            sr.source_name AS source_name
        FROM job_openings jo
        LEFT JOIN companies c ON c.id = jo.company_id
        LEFT JOIN sources_registry sr ON sr.id = jo.source_id
        {where_clause}
        ORDER BY {sort_sql} {order.upper()}, jo.id ASC
        LIMIT ? OFFSET ?;
        """,
        [*params, limit, offset],
    ).fetchall()
    return rows, total


def _sanitize_rejection_reasons(
    raw: object,
    *,
    user_profile: UserProfileRecord | None,
) -> object:
    if not isinstance(raw, str) or "outside Toulouse area" not in raw:
        return raw
    if user_profile is not None and user_profile.onsite_zones:
        replacement = (
            "Onsite/hybrid outside target area: "
            + ", ".join(user_profile.onsite_zones[:3])
        )
    else:
        replacement = "Onsite/hybrid outside target area"
    try:
        parsed = json.loads(raw)
    except (TypeError, json.JSONDecodeError):
        return raw.replace("Onsite/hybrid outside Toulouse area", replacement)
    if not isinstance(parsed, list):
        return raw
    cleaned = [
        replacement if item == "Onsite/hybrid outside Toulouse area" else item
        for item in parsed
    ]
    return json.dumps(cleaned, ensure_ascii=False)


def _serialize_opening_row(
    row: tuple[object, ...],
    *,
    user_profile: UserProfileRecord | None = None,
) -> dict[str, object]:
    base_size = len(JobOpeningRecord.__dataclass_fields__)
    opening = JobOpeningRecord.from_row(row[:base_size])
    record = asdict(opening)
    record["rejection_reasons"] = _sanitize_rejection_reasons(
        record.get("rejection_reasons"),
        user_profile=user_profile,
    )
    record["company_name"] = row[base_size]
    record["company_canonical_name"] = row[base_size + 1]
    record["source_name"] = row[base_size + 2]
    record["opening_url"] = opening.canonical_url or opening.posting_url
    return record


def _list_openings(
    connection: sqlite3.Connection,
    *,
    user_id: int,
    company_id: int | None,
    remote_type: str | None,
    contract_type: str | None,
    min_relevance: float | None,
    status: str | None,
    search: str | None,
    sort: str,
    order: str,
    limit: int,
    offset: int,
) -> tuple[list[dict[str, object]], int]:
    filters, params = _build_opening_filters(
        company_id=company_id,
        remote_type=remote_type,
        contract_type=contract_type,
        min_relevance=min_relevance,
        status=status,
        search=search,
    )
    profile_filters, profile_params = _build_profile_filters(
        connection,
        user_id=user_id,
    )
    filters.extend(profile_filters)
    params.extend(profile_params)
    sort_sql = SORT_SQL[sort]

    rows, total = _fetch_opening_rows(
        connection,
        filters=filters,
        params=params,
        sort_sql=sort_sql,
        order=order,
        limit=limit,
        offset=offset,
    )
    if total == 0 and search is None and status is None:
        relaxed_profile_filters, relaxed_profile_params = _build_profile_filters(
            connection,
            user_id=user_id,
            enforce_location=False,
        )
        relaxed_filters = [
            *_build_opening_filters(
                company_id=company_id,
                remote_type=remote_type,
                contract_type=contract_type,
                min_relevance=min_relevance,
                status=status,
                search=search,
            )[0],
            *relaxed_profile_filters,
        ]
        relaxed_params = [
            *_build_opening_filters(
                company_id=company_id,
                remote_type=remote_type,
                contract_type=contract_type,
                min_relevance=min_relevance,
                status=status,
                search=search,
            )[1],
            *relaxed_profile_params,
        ]
        rows, total = _fetch_opening_rows(
            connection,
            filters=relaxed_filters,
            params=relaxed_params,
            sort_sql=sort_sql,
            order=order,
            limit=limit,
            offset=offset,
        )

    user_profile = get_profile(connection, user_id=user_id)
    return [_serialize_opening_row(row, user_profile=user_profile) for row in rows], total


def _get_opening_detail(
    connection: sqlite3.Connection,
    *,
    opening_id: int,
    user_id: int,
) -> dict[str, object] | None:
    row = connection.execute(
        f"""
        SELECT
            {QUALIFIED_JOB_OPENING_SELECT},
            c.name AS company_name,
            c.canonical_name AS company_canonical_name,
            sr.source_name AS source_name,
            COUNT(a.id) AS applications_count
        FROM job_openings jo
        LEFT JOIN companies c ON c.id = jo.company_id
        LEFT JOIN sources_registry sr ON sr.id = jo.source_id
        LEFT JOIN applications a ON a.job_opening_id = jo.id AND a.user_id = ?
        WHERE jo.id = ?
        GROUP BY jo.id, c.name, c.canonical_name, sr.source_name;
        """,
        (user_id, opening_id),
    ).fetchone()
    if row is None:
        return None

    record = _serialize_opening_row(
        row,
        user_profile=get_profile(connection, user_id=user_id),
    )
    record["applications_count"] = int(row[len(JobOpeningRecord.__dataclass_fields__) + 3])
    return record


@router.get(
    "/openings",
    response_model=PaginatedResponse,
    responses=STANDARD_ERROR_RESPONSES,
)
def list_openings(
    company_id: int | None = Query(default=None),
    remote_type: str | None = Query(default=None),
    contract_type: str | None = Query(default=None),
    min_relevance: float | None = Query(default=None),
    status: str | None = Query(default=None),
    search: str | None = Query(default=None),
    sort: str = Query(default="relevance_score"),
    order: str = Query(default="desc"),
    limit: int = Query(default=DEFAULT_LIMIT, ge=1, le=MAX_LIMIT),
    offset: int = Query(default=0, ge=0),
    current_user: AuthUser = Depends(get_current_user),
    connection: sqlite3.Connection = Depends(get_db),
) -> dict[str, object]:
    if sort not in SORT_SQL:
        return _error_response(
            400,
            error=f"Unsupported sort field: {sort}",
            code="INVALID_SORT",
        )
    if order not in {"asc", "desc"}:
        return _error_response(
            400,
            error=f"Unsupported order value: {order}",
            code="INVALID_ORDER",
        )

    data, total = _list_openings(
        connection,
        user_id=current_user.id,
        company_id=company_id,
        remote_type=remote_type,
        contract_type=contract_type,
        min_relevance=min_relevance,
        status=status,
        search=search,
        sort=sort,
        order=order,
        limit=limit,
        offset=offset,
    )
    return paginated_response(data, total=total, limit=limit, offset=offset)


@router.get(
    "/openings/{opening_id}",
    responses={404: {"model": APIErrorEnvelope}},
)
def get_opening(
    opening_id: int,
    current_user: AuthUser = Depends(get_current_user),
    connection: sqlite3.Connection = Depends(get_db),
) -> dict[str, object]:
    detail = _get_opening_detail(
        connection,
        opening_id=opening_id,
        user_id=current_user.id,
    )
    if detail is None:
        return _opening_not_found(opening_id)
    return {"data": detail}
