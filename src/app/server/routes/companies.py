from __future__ import annotations

import sqlite3
from dataclasses import asdict

from fastapi import APIRouter, Depends, Query
from fastapi.responses import JSONResponse

from app.db.persistence import (
    COMPANY_COLUMNS,
    CompanyRecord,
    JobOpeningRecord,
    get_company_by_id,
    get_company_intelligence_by_company_id,
    list_applications_for_company,
)
from app.db.persistence.job_openings import JOB_OPENING_SELECT
from app.server.dependencies import get_db


router = APIRouter(tags=["companies"])

DEFAULT_LIMIT = 50
MAX_LIMIT = 500

SORT_SQL = {
    "score": "COALESCE(c.priority_score, c.fit_score)",
    "priority_score": "c.priority_score",
    "fit_score": "c.fit_score",
    "name": "c.name",
    "canonical_name": "c.canonical_name",
    "created_at": "c.created_at",
    "updated_at": "c.updated_at",
}

QUALIFIED_COMPANY_SELECT = ", ".join(f"c.{column}" for column in COMPANY_COLUMNS)


def _error_response(status_code: int, *, error: str, code: str) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content={"error": error, "code": code},
    )


def _company_not_found(company_id: int) -> JSONResponse:
    return _error_response(
        404,
        error=f"Company not found: {company_id}",
        code="COMPANY_NOT_FOUND",
    )


def _build_company_filters(
    *,
    search: str | None,
    min_score: float | None,
    has_intelligence: bool | None,
) -> tuple[list[str], list[object]]:
    filters: list[str] = []
    params: list[object] = []

    if search:
        like_value = f"%{search.strip()}%"
        filters.append(
            "("
            "c.name LIKE ? OR "
            "c.canonical_name LIKE ? OR "
            "c.domain LIKE ? OR "
            "c.sector LIKE ? OR "
            "c.headquarters_city LIKE ?"
            ")"
        )
        params.extend([like_value, like_value, like_value, like_value, like_value])

    if min_score is not None:
        filters.append("COALESCE(c.priority_score, c.fit_score) >= ?")
        params.append(min_score)

    if has_intelligence is True:
        filters.append(
            "EXISTS (SELECT 1 FROM company_intelligence ci_filter WHERE ci_filter.company_id = c.id)"
        )
    elif has_intelligence is False:
        filters.append(
            "NOT EXISTS (SELECT 1 FROM company_intelligence ci_filter WHERE ci_filter.company_id = c.id)"
        )

    return filters, params


def _list_companies(
    connection: sqlite3.Connection,
    *,
    search: str | None,
    min_score: float | None,
    has_intelligence: bool | None,
    sort: str,
    order: str,
    limit: int,
    offset: int,
) -> tuple[list[dict[str, object]], int]:
    filters, params = _build_company_filters(
        search=search,
        min_score=min_score,
        has_intelligence=has_intelligence,
    )
    where_clause = f" WHERE {' AND '.join(filters)}" if filters else ""
    sort_sql = SORT_SQL[sort]

    count_row = connection.execute(
        f"SELECT COUNT(*) FROM companies c{where_clause};",
        params,
    ).fetchone()
    total = int(count_row[0]) if count_row is not None else 0

    rows = connection.execute(
        f"""
        SELECT
            {QUALIFIED_COMPANY_SELECT},
            COUNT(DISTINCT jo.id) AS openings_count,
            COUNT(DISTINCT a.id) AS applications_count,
            CASE
                WHEN EXISTS (
                    SELECT 1
                    FROM company_intelligence ci_exists
                    WHERE ci_exists.company_id = c.id
                ) THEN 1
                ELSE 0
            END AS has_intelligence
        FROM companies c
        LEFT JOIN job_openings jo ON jo.company_id = c.id
        LEFT JOIN applications a ON a.company_id = c.id
        {where_clause}
        GROUP BY c.id
        ORDER BY {sort_sql} {order.upper()}, c.id ASC
        LIMIT ? OFFSET ?;
        """,
        [*params, limit, offset],
    ).fetchall()

    records: list[dict[str, object]] = []
    for row in rows:
        company = CompanyRecord.from_row(row[: len(CompanyRecord.__dataclass_fields__)])
        record = asdict(company)
        record["openings_count"] = row[26]
        record["applications_count"] = row[27]
        record["has_intelligence"] = bool(row[28])
        records.append(record)
    return records, total


def _list_openings_for_company(
    connection: sqlite3.Connection,
    company_id: int,
) -> list[dict[str, object]]:
    rows = connection.execute(
        f"""
        SELECT {JOB_OPENING_SELECT}
        FROM job_openings
        WHERE company_id = ?
        ORDER BY id ASC;
        """,
        (company_id,),
    ).fetchall()
    return [asdict(JobOpeningRecord.from_row(row)) for row in rows]


def _build_company_detail(
    connection: sqlite3.Connection,
    company: CompanyRecord,
) -> dict[str, object]:
    count_row = connection.execute(
        """
        SELECT
            (SELECT COUNT(*) FROM job_openings WHERE company_id = ?) AS openings_count,
            (SELECT COUNT(*) FROM applications WHERE company_id = ?) AS applications_count,
            EXISTS(
                SELECT 1 FROM company_intelligence WHERE company_id = ?
            ) AS has_intelligence;
        """,
        (company.id, company.id, company.id),
    ).fetchone()
    record = asdict(company)
    record["openings_count"] = int(count_row[0]) if count_row is not None else 0
    record["applications_count"] = int(count_row[1]) if count_row is not None else 0
    record["has_intelligence"] = bool(count_row[2]) if count_row is not None else False
    return record


@router.get("/companies")
def list_companies(
    search: str | None = Query(default=None),
    min_score: float | None = Query(default=None),
    has_intelligence: bool | None = Query(default=None),
    sort: str = Query(default="score"),
    order: str = Query(default="desc"),
    limit: int = Query(default=DEFAULT_LIMIT, ge=1, le=MAX_LIMIT),
    offset: int = Query(default=0, ge=0),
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

    data, total = _list_companies(
        connection,
        search=search,
        min_score=min_score,
        has_intelligence=has_intelligence,
        sort=sort,
        order=order,
        limit=limit,
        offset=offset,
    )
    return {"data": data, "total": total, "limit": limit, "offset": offset}


@router.get("/companies/{company_id}")
def get_company(
    company_id: int,
    connection: sqlite3.Connection = Depends(get_db),
) -> dict[str, object]:
    company = get_company_by_id(connection, company_id)
    if company is None:
        return _company_not_found(company_id)
    return {"data": _build_company_detail(connection, company)}


@router.get("/companies/{company_id}/intelligence")
def get_company_intelligence(
    company_id: int,
    connection: sqlite3.Connection = Depends(get_db),
) -> dict[str, object]:
    company = get_company_by_id(connection, company_id)
    if company is None:
        return _company_not_found(company_id)

    intelligence = get_company_intelligence_by_company_id(connection, company_id)
    if intelligence is None:
        return _error_response(
            404,
            error=f"Company intelligence not found for company: {company_id}",
            code="COMPANY_INTELLIGENCE_NOT_FOUND",
        )
    return {"data": asdict(intelligence)}


@router.get("/companies/{company_id}/openings")
def list_company_openings(
    company_id: int,
    connection: sqlite3.Connection = Depends(get_db),
) -> dict[str, object]:
    company = get_company_by_id(connection, company_id)
    if company is None:
        return _company_not_found(company_id)
    return {"data": _list_openings_for_company(connection, company_id)}


@router.get("/companies/{company_id}/applications")
def list_company_applications(
    company_id: int,
    connection: sqlite3.Connection = Depends(get_db),
) -> dict[str, object]:
    company = get_company_by_id(connection, company_id)
    if company is None:
        return _company_not_found(company_id)
    data = [asdict(record) for record in list_applications_for_company(connection, company_id)]
    return {"data": data}
