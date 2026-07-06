from __future__ import annotations

import sqlite3
from dataclasses import asdict

from fastapi import APIRouter, Depends, Query
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field

from app.cli.companies.import_csv import import_companies_from_rows
from app.cli.companies.sync_from_openings import sync_companies_from_openings
from app.db.persistence import (
    COMPANY_COLUMNS,
    CompanyRecord,
    JobOpeningRecord,
    get_company_by_id,
    get_company_intelligence_by_company_id,
    list_applications_for_company,
    update_company_partial,
)
from app.db.persistence.job_openings import JOB_OPENING_SELECT
from app.enrichment.company_evidence_harvest import (
    run_evidence_harvest_pipeline,
    simple_http_fetcher,
)
from app.enrichment.company_intelligence import run_intelligence_pipeline
from app.auth.session import get_current_user, require_admin
from app.server.api_contract import (
    PaginatedResponse,
    STANDARD_ERROR_RESPONSES,
    api_error_response,
    paginated_response,
)
from app.server.dependencies import get_db


router = APIRouter(tags=["companies"], dependencies=[Depends(get_current_user)])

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
UPDATABLE_COMPANY_FIELDS = {
    "name",
    "canonical_name",
    "domain",
    "siret_or_identifier",
    "company_type",
    "sector",
    "size_band",
    "headquarters_city",
    "has_toulouse_presence",
    "toulouse_relevance_score",
    "careers_url",
    "ats_type",
    "spontaneous_application_possible",
    "spontaneous_application_url",
    "spontaneous_application_email",
    "best_positioning_angle",
    "secondary_positioning_angle",
    "fit_score",
    "priority_score",
    "last_investigated_at",
    "next_refresh_at",
    "notes",
    "inclusion_reason",
}


class CompanyUpdatePayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str | None = None
    canonical_name: str | None = None
    domain: str | None = None
    siret_or_identifier: str | None = None
    company_type: str | None = None
    sector: str | None = None
    size_band: str | None = None
    headquarters_city: str | None = None
    has_toulouse_presence: bool | None = None
    toulouse_relevance_score: float | None = None
    careers_url: str | None = None
    ats_type: str | None = None
    spontaneous_application_possible: bool | None = None
    spontaneous_application_url: str | None = None
    spontaneous_application_email: str | None = None
    best_positioning_angle: str | None = None
    secondary_positioning_angle: str | None = None
    fit_score: float | None = None
    priority_score: float | None = None
    last_investigated_at: str | None = None
    next_refresh_at: str | None = None
    notes: str | None = None
    inclusion_reason: str | None = None


class CompanyRecrawlPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    max_pages_per_company: int = Field(default=10, ge=1, le=100)
    include_opening_urls: bool = True
    include_source_urls: bool = False
    skip_llm: bool = True
    dry_run: bool = False


def _error_response(status_code: int, *, error: str, code: str) -> JSONResponse:
    return api_error_response(status_code, code=code, message=error)


def _company_not_found(company_id: int) -> JSONResponse:
    return _error_response(
        404,
        error=f"Company not found: {company_id}",
        code="COMPANY_NOT_FOUND",
    )


def _company_conflict(canonical_name: str) -> JSONResponse:
    return _error_response(
        409,
        error=f"Canonical name already exists: {canonical_name}",
        code="COMPANY_CANONICAL_NAME_CONFLICT",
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


def _normalize_company_updates(payload: CompanyUpdatePayload) -> dict[str, object]:
    updates = payload.model_dump(exclude_unset=True)
    if not updates:
        raise ValueError("Empty update payload")

    for field_name in ("name", "canonical_name"):
        if field_name in updates:
            value = updates[field_name]
            if value is None or not str(value).strip():
                raise ValueError(f"{field_name} cannot be empty")
            updates[field_name] = str(value).strip()

    return {
        key: value
        for key, value in updates.items()
        if key in UPDATABLE_COMPANY_FIELDS
    }


def _run_company_recrawl(
    connection: sqlite3.Connection,
    *,
    company_id: int,
    payload: CompanyRecrawlPayload,
) -> dict[str, object]:
    from app.enrichment.company_evidence_harvest import run_evidence_harvest_pipeline
    from app.enrichment.company_intelligence import run_intelligence_pipeline

    harvest = run_evidence_harvest_pipeline(
        connection,
        company_id=company_id,
        only_missing=False,
        limit=1,
        max_pages_per_company=payload.max_pages_per_company,
        include_opening_urls=payload.include_opening_urls,
        include_source_urls=payload.include_source_urls,
        dry_run=payload.dry_run,
    )
    intelligence = run_intelligence_pipeline(
        connection,
        company_id=company_id,
        only_missing=False,
        limit=1,
        skip_llm=payload.skip_llm,
    )
    company = get_company_by_id(connection, company_id)
    if company is None:  # pragma: no cover - defensive guard
        raise RuntimeError("company disappeared during recrawl")
    return {
        "company_id": company_id,
        "company": _build_company_detail(connection, company),
        "harvest": harvest,
        "intelligence": intelligence,
        "skip_llm": payload.skip_llm,
        "dry_run": payload.dry_run,
    }


@router.get(
    "/companies",
    response_model=PaginatedResponse,
    responses=STANDARD_ERROR_RESPONSES,
)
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
    return paginated_response(data, total=total, limit=limit, offset=offset)


@router.get("/companies/{company_id}")
def get_company(
    company_id: int,
    connection: sqlite3.Connection = Depends(get_db),
) -> dict[str, object]:
    company = get_company_by_id(connection, company_id)
    if company is None:
        return _company_not_found(company_id)
    return {"data": _build_company_detail(connection, company)}


@router.put("/companies/{company_id}", dependencies=[Depends(require_admin)])
def update_company(
    company_id: int,
    payload: CompanyUpdatePayload,
    connection: sqlite3.Connection = Depends(get_db),
) -> dict[str, object]:
    if get_company_by_id(connection, company_id) is None:
        return _company_not_found(company_id)

    try:
        updates = _normalize_company_updates(payload)
        company = update_company_partial(
            connection,
            company_id=company_id,
            updates=updates,
        )
    except ValueError as exc:
        return _error_response(
            400,
            error=str(exc),
            code="INVALID_COMPANY_UPDATE",
        )
    except sqlite3.IntegrityError:
        conflict_name = payload.canonical_name or "unknown"
        return _company_conflict(conflict_name)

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


@router.post("/companies/{company_id}/recrawl", dependencies=[Depends(require_admin)])
def recrawl_company(
    company_id: int,
    payload: CompanyRecrawlPayload,
    connection: sqlite3.Connection = Depends(get_db),
) -> dict[str, object]:
    company = get_company_by_id(connection, company_id)
    if company is None:
        return _company_not_found(company_id)
    return {"data": _run_company_recrawl(connection, company_id=company_id, payload=payload)}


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


# ---------------------------------------------------------------------------
# Admin / enrichment endpoints — EVO-0099
# ---------------------------------------------------------------------------


class CompanyImportPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    rows: list[dict[str, str]]
    name_col: str = "Entreprise"
    city_col: str | None = "Commune (à préciser)"
    type_col: str | None = "Type"
    url_col: str | None = "Lien candidature / carrière"
    default_city: str | None = None
    default_type: str = "ESN"
    register_sources: bool = True


@router.post("/companies/import", dependencies=[Depends(require_admin)])
def import_companies(
    payload: CompanyImportPayload,
    connection: sqlite3.Connection = Depends(get_db),
) -> dict:
    """Import companies from a JSON rows payload (CSV-row equivalent).

    No external network or LLM calls are made.  The rows are upserted
    into the local database directly.
    """
    result = import_companies_from_rows(
        connection,
        payload.rows,
        name_col=payload.name_col,
        city_col=payload.city_col,
        type_col=payload.type_col,
        url_col=payload.url_col,
        default_city=payload.default_city,
        default_type=payload.default_type,
        register_sources=payload.register_sources,
    )
    return result


@router.post("/companies/sync-from-openings", dependencies=[Depends(require_admin)])
def sync_companies_from_openings_route(
    connection: sqlite3.Connection = Depends(get_db),
) -> dict:
    """Backfill company domain fields derived from linked job opening URLs.

    Derives a domain from the first known posting URL for each company
    that has linked openings but no domain set.  Writes directly to the
    local database.  No external network or LLM calls are made.
    """
    return sync_companies_from_openings(connection)


class CompanyBatchBuildPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    company_id: int | None = None
    canonical_name: str | None = None
    only_missing: bool = False
    limit: int | None = Field(default=None, ge=1, le=1000)
    skip_llm: bool = True
    confirm: bool = False


@router.post("/companies/batch/build-intelligence", dependencies=[Depends(require_admin)])
def batch_build_intelligence(
    payload: CompanyBatchBuildPayload,
    connection: sqlite3.Connection = Depends(get_db),
) -> dict:
    """Batch-build LLM company intelligence records.

    Requires ``confirm=true`` when ``skip_llm=false`` because the
    operation issues LLM calls that consume tokens.
    """
    if not payload.skip_llm and not payload.confirm:
        return JSONResponse(
            status_code=400,
            content={
                "error": (
                    "LLM calls require explicit consent: set confirm=true "
                    "to proceed with skip_llm=false."
                ),
                "code": "LLM_CONSENT_REQUIRED",
            },
        )
    result = run_intelligence_pipeline(
        connection,
        company_id=payload.company_id,
        canonical_name=payload.canonical_name,
        only_missing=payload.only_missing,
        limit=payload.limit,
        skip_llm=payload.skip_llm,
    )
    return result


class CompanyBatchHarvestPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    company_id: int | None = None
    canonical_name: str | None = None
    only_missing: bool = False
    limit: int | None = Field(default=None, ge=1, le=1000)
    max_pages_per_company: int = Field(default=10, ge=1, le=100)
    include_opening_urls: bool = False
    include_source_urls: bool = False
    dry_run: bool = True
    confirm: bool = False


@router.post("/companies/batch/harvest-intelligence", dependencies=[Depends(require_admin)])
def batch_harvest_intelligence(
    payload: CompanyBatchHarvestPayload,
    connection: sqlite3.Connection = Depends(get_db),
) -> dict:
    """Batch-harvest company evidence pages for intelligence building.

    Requires ``confirm=true`` when ``dry_run=false`` because the
    operation issues real HTTP requests to external company websites.
    """
    if not payload.dry_run and not payload.confirm:
        return JSONResponse(
            status_code=400,
            content={
                "error": (
                    "Network fetch requires explicit consent: set confirm=true "
                    "to proceed with dry_run=false."
                ),
                "code": "NETWORK_CONSENT_REQUIRED",
            },
        )
    fetcher = simple_http_fetcher if not payload.dry_run else None
    result = run_evidence_harvest_pipeline(
        connection,
        company_id=payload.company_id,
        canonical_name=payload.canonical_name,
        only_missing=payload.only_missing,
        limit=payload.limit,
        max_pages_per_company=payload.max_pages_per_company,
        include_opening_urls=payload.include_opening_urls,
        include_source_urls=payload.include_source_urls,
        dry_run=payload.dry_run,
        fetcher=fetcher,
    )
    return result
