from __future__ import annotations

import sqlite3
from dataclasses import asdict

from fastapi import APIRouter, Depends, Query
from fastapi.responses import JSONResponse

from app.db.persistence import ApplicationRecord, get_application_by_id
from app.db.persistence.applications import APPLICATION_COLUMNS
from app.server.dependencies import get_db


router = APIRouter(tags=["applications"])

DEFAULT_LIMIT = 50
MAX_LIMIT = 500

SORT_SQL = {
    "applied_at": "a.applied_at",
    "status": "a.status",
    "company_name": "c.name",
    "opening_title": "jo.raw_title",
    "id": "a.id",
}

QUALIFIED_APPLICATION_SELECT = ", ".join(f"a.{column}" for column in APPLICATION_COLUMNS)


def _error_response(status_code: int, *, error: str, code: str) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content={"error": error, "code": code},
    )


def _application_not_found(application_id: int) -> JSONResponse:
    return _error_response(
        404,
        error=f"Application not found: {application_id}",
        code="APPLICATION_NOT_FOUND",
    )


def _build_application_filters(
    *,
    status: str | None,
    company_id: int | None,
    opening_id: int | None,
) -> tuple[list[str], list[object]]:
    filters: list[str] = []
    params: list[object] = []

    if status:
        filters.append("a.status = ?")
        params.append(status)

    if company_id is not None:
        filters.append("a.company_id = ?")
        params.append(company_id)

    if opening_id is not None:
        filters.append("a.job_opening_id = ?")
        params.append(opening_id)

    return filters, params


def _serialize_application_row(row: tuple[object, ...]) -> dict[str, object]:
    application = ApplicationRecord.from_row(row[: len(ApplicationRecord.__dataclass_fields__)])
    record = asdict(application)
    record["company_name"] = row[14]
    record["company_canonical_name"] = row[15]
    record["opening_title"] = row[16]
    record["opening_url"] = row[17] or row[18]
    return record


def _list_applications(
    connection: sqlite3.Connection,
    *,
    status: str | None,
    company_id: int | None,
    opening_id: int | None,
    sort: str,
    order: str,
    limit: int,
    offset: int,
) -> tuple[list[dict[str, object]], int]:
    filters, params = _build_application_filters(
        status=status,
        company_id=company_id,
        opening_id=opening_id,
    )
    where_clause = f" WHERE {' AND '.join(filters)}" if filters else ""
    sort_sql = SORT_SQL[sort]

    count_row = connection.execute(
        f"""
        SELECT COUNT(*)
        FROM applications a
        LEFT JOIN companies c ON c.id = a.company_id
        LEFT JOIN job_openings jo ON jo.id = a.job_opening_id
        {where_clause};
        """,
        params,
    ).fetchone()
    total = int(count_row[0]) if count_row is not None else 0

    rows = connection.execute(
        f"""
        SELECT
            {QUALIFIED_APPLICATION_SELECT},
            c.name AS company_name,
            c.canonical_name AS company_canonical_name,
            jo.raw_title AS opening_title,
            jo.canonical_url AS opening_canonical_url,
            jo.posting_url AS opening_posting_url
        FROM applications a
        LEFT JOIN companies c ON c.id = a.company_id
        LEFT JOIN job_openings jo ON jo.id = a.job_opening_id
        {where_clause}
        ORDER BY {sort_sql} {order.upper()}, a.id ASC
        LIMIT ? OFFSET ?;
        """,
        [*params, limit, offset],
    ).fetchall()

    return [_serialize_application_row(row) for row in rows], total


def _get_application_detail(
    connection: sqlite3.Connection,
    application: ApplicationRecord,
) -> dict[str, object]:
    row = connection.execute(
        f"""
        SELECT
            {QUALIFIED_APPLICATION_SELECT},
            c.name AS company_name,
            c.canonical_name AS company_canonical_name,
            jo.raw_title AS opening_title,
            jo.canonical_url AS opening_canonical_url,
            jo.posting_url AS opening_posting_url
        FROM applications a
        LEFT JOIN companies c ON c.id = a.company_id
        LEFT JOIN job_openings jo ON jo.id = a.job_opening_id
        WHERE a.id = ?;
        """,
        (application.id,),
    ).fetchone()
    if row is None:  # pragma: no cover - defensive guard
        raise RuntimeError(f"failed to load application detail for id={application.id}")
    return _serialize_application_row(row)


@router.get("/applications")
def list_applications(
    status: str | None = Query(default=None),
    company_id: int | None = Query(default=None),
    opening_id: int | None = Query(default=None),
    sort: str = Query(default="applied_at"),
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

    data, total = _list_applications(
        connection,
        status=status,
        company_id=company_id,
        opening_id=opening_id,
        sort=sort,
        order=order,
        limit=limit,
        offset=offset,
    )
    return {"data": data, "total": total, "limit": limit, "offset": offset}


@router.get("/applications/{application_id}")
def get_application(
    application_id: int,
    connection: sqlite3.Connection = Depends(get_db),
) -> dict[str, object]:
    application = get_application_by_id(connection, application_id)
    if application is None:
        return _application_not_found(application_id)
    return {"data": _get_application_detail(connection, application)}
