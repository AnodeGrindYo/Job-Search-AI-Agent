from __future__ import annotations

import sqlite3
from dataclasses import asdict

from fastapi import APIRouter, Depends, Query
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field

from app.auth.session import get_current_user, require_admin
from app.db.persistence import (
    SourceCandidateRecord,
    SourceRecord,
    VALID_REVIEW_STATUSES,
    create_source,
    get_source_by_id,
    get_source_candidate_by_id,
    get_source_crawl_planning_override,
    get_source_by_lookup_key,
    update_source_candidate_review,
    update_source_partial,
)
from app.db.persistence.source_candidates import SOURCE_CANDIDATE_COLUMNS
from app.db.persistence.sources_registry import SOURCE_COLUMNS
from app.server.api_contract import (
    PaginatedResponse,
    STANDARD_ERROR_RESPONSES,
    api_error_response,
    paginated_response,
)
from app.server.dependencies import get_db
from app.sources.discovery import bulk_promote_candidates, promote_candidate_to_source
from app.sources.discovery_priority import score_source_candidates
from app.sources.planning import SourceCrawlPlanningOverride
from app.sources.registry import SourceRegistryRepository


sources_router = APIRouter(tags=["sources"], dependencies=[Depends(get_current_user)])
candidates_router = APIRouter(tags=["candidates"], dependencies=[Depends(get_current_user)])

DEFAULT_LIMIT = 50
MAX_LIMIT = 500

SOURCE_SORT_SQL = {
    "source_name": "s.source_name",
    "source_type": "s.source_type",
    "status": "s.status",
    "yield_score": "s.yield_score",
    "success_rate": "s.success_rate",
    "openings_extracted_count": "s.openings_extracted_count",
    "openings_relevant_count": "s.openings_relevant_count",
}

CANDIDATE_SORT_SQL = {
    "domain": "sc.domain",
    "discovered_url": "sc.discovered_url",
    "confidence_score": "sc.confidence_score",
    "llm_score": "sc.llm_score",
    "priority_score": "sc.id",
    "created_at": "sc.created_at",
    "updated_at": "sc.updated_at",
    "review_status": "sc.review_status",
}

QUALIFIED_SOURCE_SELECT = ", ".join(f"s.{column}" for column in SOURCE_COLUMNS)
QUALIFIED_CANDIDATE_SELECT = ", ".join(f"sc.{column}" for column in SOURCE_CANDIDATE_COLUMNS)


class SourceCreatePayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    source_name: str
    source_type: str
    root_url: str | None = None
    access_mode: str | None = None
    query_template: str | None = None
    parser_name: str | None = None
    status: str = "pending"
    success_rate: float | None = None
    last_checked_at: str | None = None
    next_check_at: str | None = None
    notes: str | None = None


class SourceUpdatePayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    source_name: str | None = None
    source_type: str | None = None
    root_url: str | None = None
    access_mode: str | None = None
    query_template: str | None = None
    parser_name: str | None = None
    status: str | None = None
    success_rate: float | None = None
    last_checked_at: str | None = None
    next_check_at: str | None = None
    notes: str | None = None


class SourceStatusPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    status: str


class SourceCrawlPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    dry_run: bool = False
    enable_llm_extraction: bool = False
    page_limit: int | None = Field(default=None, ge=1)
    links_per_page_limit: int | None = Field(default=None, ge=1)


class SourcePlanningPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    crawl_priority: str | None = None
    source_classification: str | None = None
    target_page_type: str | None = None
    target_scope: str | None = None
    parser_strategy: str | None = None
    pagination_expectation: str | None = None
    notes: list[str] | None = None
    todos: list[str] | None = None


class BulkPromotePayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    promotable_only: bool = True
    min_confidence: float | None = None
    min_llm_score: float | None = None
    source_type_candidate: str | None = None
    limit: int | None = None
    dry_run: bool = False


class CandidateReviewPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    review_status: str
    review_notes: str | None = None


def _error_response(status_code: int, *, error: str, code: str) -> JSONResponse:
    return api_error_response(status_code, code=code, message=error)


def _source_not_found(source_id: int) -> JSONResponse:
    return _error_response(
        404,
        error=f"Source not found: {source_id}",
        code="SOURCE_NOT_FOUND",
    )


def _candidate_not_found(candidate_id: int) -> JSONResponse:
    return _error_response(
        404,
        error=f"Candidate not found: {candidate_id}",
        code="CANDIDATE_NOT_FOUND",
    )


def _source_lookup_conflict(
    *,
    source_name: str,
    source_type: str,
    root_url: str | None,
) -> JSONResponse:
    return _error_response(
        409,
        error=(
            "Source already exists for lookup key: "
            f"({source_name}, {source_type}, {root_url})"
        ),
        code="SOURCE_LOOKUP_CONFLICT",
    )


def _serialize_source_row(
    connection: sqlite3.Connection,
    row: tuple[object, ...],
) -> dict[str, object]:
    source_column_count = len(SOURCE_COLUMNS)
    source = SourceRecord.from_row(row[:source_column_count])
    record = asdict(source)
    record["openings_count"] = int(row[source_column_count])
    record["promoted_candidates_count"] = int(row[source_column_count + 1])
    record["has_planning_override"] = bool(row[source_column_count + 2])
    return record


def _serialize_candidate_row(
    row: tuple[object, ...],
    *,
    priority_payload: dict[str, object] | None = None,
) -> dict[str, object]:
    candidate = SourceCandidateRecord.from_row(
        row[: len(SourceCandidateRecord.__dataclass_fields__)]
    )
    record = asdict(candidate)
    promoted_offset = len(SOURCE_CANDIDATE_COLUMNS)
    record["promoted_source_name"] = row[promoted_offset]
    record["promoted_source_type"] = row[promoted_offset + 1]
    if priority_payload is not None:
        record.update(priority_payload)
    return record


def _build_candidate_priority_payloads(
    connection: sqlite3.Connection,
    rows: list[tuple[object, ...]],
) -> dict[int, dict[str, object]]:
    candidates = [
        SourceCandidateRecord.from_row(
            row[: len(SourceCandidateRecord.__dataclass_fields__)]
        )
        for row in rows
    ]
    priority_map = score_source_candidates(connection, candidates)
    payloads: dict[int, dict[str, object]] = {}
    for candidate in candidates:
        priority = priority_map[candidate.id]
        payloads[candidate.id] = {
            "priority_score": priority.priority_score,
            "priority_band": priority.priority_band,
            "priority_reasons": list(priority.priority_reasons),
            "session_quality_score": priority.session_quality_score,
        }
    return payloads


def _build_source_filters(
    *,
    source_type: str | None,
    status: str | None,
    access_mode: str | None,
) -> tuple[list[str], list[object]]:
    filters: list[str] = []
    params: list[object] = []

    if source_type:
        filters.append("s.source_type = ?")
        params.append(source_type)

    if status:
        filters.append("s.status = ?")
        params.append(status)

    if access_mode:
        filters.append("s.access_mode = ?")
        params.append(access_mode)

    return filters, params


def _build_candidate_filters(
    *,
    source_type: str | None,
    is_promotable: bool | None,
    rejected: bool | None,
    promoted: bool | None,
    domain: str | None,
    min_confidence: float | None,
    min_llm_score: float | None,
    review_status: str | None,
    discovery_session_id: str | None,
) -> tuple[list[str], list[object]]:
    filters: list[str] = []
    params: list[object] = []

    if source_type:
        filters.append("sc.source_type_candidate = ?")
        params.append(source_type)

    if is_promotable is True:
        filters.append("sc.is_promotable = 1")
    elif is_promotable is False:
        filters.append("sc.is_promotable = 0")

    if rejected is True:
        filters.append("sc.rejection_reason IS NOT NULL")
    elif rejected is False:
        filters.append("sc.rejection_reason IS NULL")

    if promoted is True:
        filters.append("sc.promoted_source_id IS NOT NULL")
    elif promoted is False:
        filters.append("sc.promoted_source_id IS NULL")

    if domain:
        filters.append("sc.domain = ?")
        params.append(domain)

    if min_confidence is not None:
        filters.append("COALESCE(sc.confidence_score, 0) >= ?")
        params.append(min_confidence)

    if min_llm_score is not None:
        filters.append("COALESCE(sc.llm_score, 0) >= ?")
        params.append(min_llm_score)

    if review_status:
        normalized_review_status = review_status.strip().lower()
        filters.append("sc.review_status = ?")
        params.append(normalized_review_status)

    if discovery_session_id:
        filters.append("sc.discovery_session_id = ?")
        params.append(discovery_session_id)

    return filters, params


def _list_sources(
    connection: sqlite3.Connection,
    *,
    source_type: str | None,
    status: str | None,
    access_mode: str | None,
    sort: str,
    order: str,
    limit: int,
    offset: int,
) -> tuple[list[dict[str, object]], int]:
    filters, params = _build_source_filters(
        source_type=source_type,
        status=status,
        access_mode=access_mode,
    )
    where_clause = f" WHERE {' AND '.join(filters)}" if filters else ""
    sort_sql = SOURCE_SORT_SQL[sort]

    count_row = connection.execute(
        f"SELECT COUNT(*) FROM sources_registry s{where_clause};",
        params,
    ).fetchone()
    total = int(count_row[0]) if count_row is not None else 0

    rows = connection.execute(
        f"""
        SELECT
            {QUALIFIED_SOURCE_SELECT},
            (
                SELECT COUNT(*)
                FROM job_openings jo
                WHERE jo.source_id = s.id
            ) AS openings_count,
            (
                SELECT COUNT(*)
                FROM source_candidates sc_promoted
                WHERE sc_promoted.promoted_source_id = s.id
            ) AS promoted_candidates_count,
            EXISTS(
                SELECT 1
                FROM source_crawl_planning_overrides po
                WHERE po.source_id = s.id
            ) AS has_planning_override
        FROM sources_registry s
        {where_clause}
        ORDER BY {sort_sql} {order.upper()}, s.id ASC
        LIMIT ? OFFSET ?;
        """,
        [*params, limit, offset],
    ).fetchall()

    return [_serialize_source_row(connection, row) for row in rows], total


def _get_source_detail(
    connection: sqlite3.Connection,
    source: SourceRecord,
) -> dict[str, object]:
    row = connection.execute(
        f"""
        SELECT
            {QUALIFIED_SOURCE_SELECT},
            (
                SELECT COUNT(*)
                FROM job_openings jo
                WHERE jo.source_id = s.id
            ) AS openings_count,
            (
                SELECT COUNT(*)
                FROM source_candidates sc_promoted
                WHERE sc_promoted.promoted_source_id = s.id
            ) AS promoted_candidates_count,
            EXISTS(
                SELECT 1
                FROM source_crawl_planning_overrides po
                WHERE po.source_id = s.id
            ) AS has_planning_override
        FROM sources_registry s
        WHERE s.id = ?;
        """,
        (source.id,),
    ).fetchone()
    if row is None:  # pragma: no cover - defensive guard
        raise RuntimeError(f"failed to load source detail for id={source.id}")

    record = _serialize_source_row(connection, row)
    planning_override = get_source_crawl_planning_override(connection, source_id=source.id)
    record["planning_override"] = asdict(planning_override) if planning_override else None
    return record


def _list_candidates(
    connection: sqlite3.Connection,
    *,
    source_type: str | None,
    is_promotable: bool | None,
    rejected: bool | None,
    promoted: bool | None,
    domain: str | None,
    min_confidence: float | None,
    min_llm_score: float | None,
    review_status: str | None,
    discovery_session_id: str | None,
    sort: str,
    order: str,
    limit: int,
    offset: int,
) -> tuple[list[dict[str, object]], int]:
    filters, params = _build_candidate_filters(
        source_type=source_type,
        is_promotable=is_promotable,
        rejected=rejected,
        promoted=promoted,
        domain=domain,
        min_confidence=min_confidence,
        min_llm_score=min_llm_score,
        review_status=review_status,
        discovery_session_id=discovery_session_id,
    )
    where_clause = f" WHERE {' AND '.join(filters)}" if filters else ""
    sort_sql = CANDIDATE_SORT_SQL[sort]

    count_row = connection.execute(
        f"SELECT COUNT(*) FROM source_candidates sc{where_clause};",
        params,
    ).fetchone()
    total = int(count_row[0]) if count_row is not None else 0

    if sort == "priority_score":
        rows = connection.execute(
            f"""
            SELECT
                {QUALIFIED_CANDIDATE_SELECT},
                promoted.source_name AS promoted_source_name,
                promoted.source_type AS promoted_source_type
            FROM source_candidates sc
            LEFT JOIN sources_registry promoted ON promoted.id = sc.promoted_source_id
            {where_clause};
            """,
            params,
        ).fetchall()
        priority_payloads = _build_candidate_priority_payloads(connection, rows)
        serialized = [
            _serialize_candidate_row(
                row,
                priority_payload=priority_payloads.get(int(row[0])),
            )
            for row in rows
        ]
        if order.lower() == "desc":
            serialized.sort(
                key=lambda record: (
                    -float(record["priority_score"]),
                    record["domain"] or "",
                    record["discovered_url"],
                    int(record["id"]),
                )
            )
        else:
            serialized.sort(
                key=lambda record: (
                    float(record["priority_score"]),
                    record["domain"] or "",
                    record["discovered_url"],
                    int(record["id"]),
                )
            )
        paginated = serialized[offset: offset + limit]
        return paginated, total

    rows = connection.execute(
        f"""
        SELECT
            {QUALIFIED_CANDIDATE_SELECT},
            promoted.source_name AS promoted_source_name,
            promoted.source_type AS promoted_source_type
        FROM source_candidates sc
        LEFT JOIN sources_registry promoted ON promoted.id = sc.promoted_source_id
        {where_clause}
        ORDER BY {sort_sql} {order.upper()}, sc.id ASC
        LIMIT ? OFFSET ?;
        """,
        [*params, limit, offset],
    ).fetchall()
    priority_payloads = _build_candidate_priority_payloads(connection, rows)
    return [
        _serialize_candidate_row(
            row,
            priority_payload=priority_payloads.get(int(row[0])),
        )
        for row in rows
    ], total


def _get_candidate_detail(
    connection: sqlite3.Connection,
    candidate: SourceCandidateRecord,
) -> dict[str, object]:
    row = connection.execute(
        f"""
        SELECT
            {QUALIFIED_CANDIDATE_SELECT},
            promoted.source_name AS promoted_source_name,
            promoted.source_type AS promoted_source_type
        FROM source_candidates sc
        LEFT JOIN sources_registry promoted ON promoted.id = sc.promoted_source_id
        WHERE sc.id = ?;
        """,
        (candidate.id,),
    ).fetchone()
    if row is None:  # pragma: no cover - defensive guard
        raise RuntimeError(f"failed to load candidate detail for id={candidate.id}")
    priority_payloads = _build_candidate_priority_payloads(connection, [row])
    return _serialize_candidate_row(
        row,
        priority_payload=priority_payloads.get(candidate.id),
    )


def _normalize_required_text(value: str | None, *, field_name: str) -> str:
    if value is None or not isinstance(value, str) or not value.strip():
        raise ValueError(f"{field_name} must be a non-empty string")
    return value.strip()


def _normalize_optional_text(value: str | None) -> str | None:
    if value is None:
        return None
    trimmed = value.strip()
    return trimmed or None


def _normalize_create_payload(payload: SourceCreatePayload) -> dict[str, object]:
    data = payload.model_dump(exclude_unset=True)
    data["source_name"] = _normalize_required_text(
        data.get("source_name"),
        field_name="source_name",
    )
    data["source_type"] = _normalize_required_text(
        data.get("source_type"),
        field_name="source_type",
    )
    data["status"] = _normalize_required_text(
        str(data.get("status", "pending")),
        field_name="status",
    )
    for field_name in (
        "root_url",
        "access_mode",
        "query_template",
        "parser_name",
        "last_checked_at",
        "next_check_at",
        "notes",
    ):
        if field_name in data:
            data[field_name] = _normalize_optional_text(data[field_name])
    return data


def _normalize_update_payload(payload: SourceUpdatePayload) -> dict[str, object]:
    updates = payload.model_dump(exclude_unset=True)
    if not updates:
        raise ValueError("Empty update payload")
    for field_name in ("source_name", "source_type", "status"):
        if field_name in updates:
            updates[field_name] = _normalize_required_text(
                updates[field_name],
                field_name=field_name,
            )
    for field_name in (
        "root_url",
        "access_mode",
        "query_template",
        "parser_name",
        "last_checked_at",
        "next_check_at",
        "notes",
    ):
        if field_name in updates:
            updates[field_name] = _normalize_optional_text(updates[field_name])
    return updates


@sources_router.get(
    "/sources",
    response_model=PaginatedResponse,
    responses=STANDARD_ERROR_RESPONSES,
)
def list_sources(
    source_type: str | None = Query(default=None),
    status: str | None = Query(default=None),
    access_mode: str | None = Query(default=None),
    sort: str = Query(default="source_name"),
    order: str = Query(default="asc"),
    limit: int = Query(default=DEFAULT_LIMIT, ge=1, le=MAX_LIMIT),
    offset: int = Query(default=0, ge=0),
    connection: sqlite3.Connection = Depends(get_db),
) -> dict[str, object]:
    if sort not in SOURCE_SORT_SQL:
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

    data, total = _list_sources(
        connection,
        source_type=source_type,
        status=status,
        access_mode=access_mode,
        sort=sort,
        order=order,
        limit=limit,
        offset=offset,
    )
    return paginated_response(data, total=total, limit=limit, offset=offset)


@sources_router.get("/sources/{source_id}")
def get_source(
    source_id: int,
    connection: sqlite3.Connection = Depends(get_db),
) -> dict[str, object]:
    source = get_source_by_id(connection, source_id)
    if source is None:
        return _source_not_found(source_id)
    return {"data": _get_source_detail(connection, source)}


@sources_router.post("/sources", dependencies=[Depends(require_admin)])
def create_registered_source(
    payload: SourceCreatePayload,
    connection: sqlite3.Connection = Depends(get_db),
) -> dict[str, object]:
    try:
        data = _normalize_create_payload(payload)
    except ValueError as exc:
        return _error_response(400, error=str(exc), code="INVALID_SOURCE_CREATE")

    existing = get_source_by_lookup_key(
        connection,
        source_name=str(data["source_name"]),
        source_type=str(data["source_type"]),
        root_url=data.get("root_url"),
    )
    if existing is not None:
        return _source_lookup_conflict(
            source_name=str(data["source_name"]),
            source_type=str(data["source_type"]),
            root_url=data.get("root_url"),
        )

    try:
        source = create_source(connection, **data)
        connection.commit()
    except ValueError as exc:
        return _error_response(400, error=str(exc), code="INVALID_SOURCE_CREATE")
    return {"data": _get_source_detail(connection, source)}


@sources_router.put("/sources/{source_id}", dependencies=[Depends(require_admin)])
def update_source(
    source_id: int,
    payload: SourceUpdatePayload,
    connection: sqlite3.Connection = Depends(get_db),
) -> dict[str, object]:
    source = get_source_by_id(connection, source_id)
    if source is None:
        return _source_not_found(source_id)

    try:
        updates = _normalize_update_payload(payload)
    except ValueError as exc:
        return _error_response(400, error=str(exc), code="INVALID_SOURCE_UPDATE")

    lookup_source_name = str(updates.get("source_name", source.source_name))
    lookup_source_type = str(updates.get("source_type", source.source_type))
    lookup_root_url = updates.get("root_url", source.root_url)
    conflict = get_source_by_lookup_key(
        connection,
        source_name=lookup_source_name,
        source_type=lookup_source_type,
        root_url=lookup_root_url,
    )
    if conflict is not None and conflict.id != source_id:
        return _source_lookup_conflict(
            source_name=lookup_source_name,
            source_type=lookup_source_type,
            root_url=lookup_root_url,
        )

    try:
        updated = update_source_partial(
            connection,
            source_id=source_id,
            updates=updates,
        )
        connection.commit()
    except ValueError as exc:
        return _error_response(400, error=str(exc), code="INVALID_SOURCE_UPDATE")

    if updated is None:
        return _source_not_found(source_id)
    return {"data": _get_source_detail(connection, updated)}


@sources_router.patch("/sources/{source_id}/status", dependencies=[Depends(require_admin)])
def update_source_status(
    source_id: int,
    payload: SourceStatusPayload,
    connection: sqlite3.Connection = Depends(get_db),
) -> dict[str, object]:
    if get_source_by_id(connection, source_id) is None:
        return _source_not_found(source_id)
    try:
        updated = update_source_partial(
            connection,
            source_id=source_id,
            updates={"status": _normalize_required_text(payload.status, field_name="status")},
        )
        connection.commit()
    except ValueError as exc:
        return _error_response(400, error=str(exc), code="INVALID_SOURCE_STATUS_UPDATE")

    if updated is None:
        return _source_not_found(source_id)
    return {"data": _get_source_detail(connection, updated)}


@sources_router.post("/sources/{source_id}/crawl", dependencies=[Depends(require_admin)])
def crawl_source_now(
    source_id: int,
    payload: SourceCrawlPayload,
    connection: sqlite3.Connection = Depends(get_db),
) -> dict[str, object]:
    source = get_source_by_id(connection, source_id)
    if source is None:
        return _source_not_found(source_id)

    from app.crawlers.crawl4ai_adapter import Crawl4AIAdapter
    from app.crawlers.run_sources import run_crawl_sources

    adapter = Crawl4AIAdapter()

    def fetch_fn(url: str) -> str | None:
        result = adapter.fetch_url(url)
        if not result.get("success"):
            return None
        html = result.get("html")
        return str(html) if html else None

    summary = run_crawl_sources(
        connection,
        fetch_fn=fetch_fn,
        source_ids=[source_id],
        dry_run=payload.dry_run,
        enable_llm_extraction=payload.enable_llm_extraction,
        page_limit=payload.page_limit,
        links_per_page_limit=payload.links_per_page_limit,
    )
    summary["requested_source_id"] = source_id
    return {"data": summary}


@sources_router.put("/sources/{source_id}/planning", dependencies=[Depends(require_admin)])
def set_source_planning_override(
    source_id: int,
    payload: SourcePlanningPayload,
    connection: sqlite3.Connection = Depends(get_db),
) -> dict[str, object]:
    if get_source_by_id(connection, source_id) is None:
        return _source_not_found(source_id)

    try:
        override = SourceCrawlPlanningOverride.from_mapping(
            payload.model_dump(exclude_unset=True)
        )
        repository = SourceRegistryRepository(connection)
        updated = repository.set_crawl_planning_override(
            source_id=source_id,
            override=override,
        )
        connection.commit()
    except ValueError as exc:
        return _error_response(
            400,
            error=str(exc),
            code="INVALID_SOURCE_PLANNING_OVERRIDE",
        )

    source = get_source_by_id(connection, updated.source_id)
    if source is None:  # pragma: no cover - defensive guard
        raise RuntimeError("source disappeared after planning override update")
    return {"data": _get_source_detail(connection, source)}


@sources_router.delete("/sources/{source_id}/planning", dependencies=[Depends(require_admin)])
def clear_source_planning_override(
    source_id: int,
    connection: sqlite3.Connection = Depends(get_db),
) -> dict[str, object]:
    if get_source_by_id(connection, source_id) is None:
        return _source_not_found(source_id)

    try:
        repository = SourceRegistryRepository(connection)
        updated = repository.clear_crawl_planning_override(source_id=source_id)
        connection.commit()
    except ValueError as exc:
        return _error_response(
            400,
            error=str(exc),
            code="INVALID_SOURCE_PLANNING_OVERRIDE",
        )

    source = get_source_by_id(connection, updated.source_id)
    if source is None:  # pragma: no cover - defensive guard
        raise RuntimeError("source disappeared after planning override clear")
    return {"data": _get_source_detail(connection, source)}


@candidates_router.get(
    "/candidates",
    response_model=PaginatedResponse,
    responses=STANDARD_ERROR_RESPONSES,
)
def list_candidates(
    source_type: str | None = Query(default=None),
    is_promotable: bool | None = Query(default=None),
    rejected: bool | None = Query(default=None),
    promoted: bool | None = Query(default=None),
    domain: str | None = Query(default=None),
    min_confidence: float | None = Query(default=None),
    min_llm_score: float | None = Query(default=None),
    review_status: str | None = Query(default=None),
    discovery_session_id: str | None = Query(default=None),
    sort: str = Query(default="domain"),
    order: str = Query(default="asc"),
    limit: int = Query(default=DEFAULT_LIMIT, ge=1, le=MAX_LIMIT),
    offset: int = Query(default=0, ge=0),
    connection: sqlite3.Connection = Depends(get_db),
) -> dict[str, object]:
    if sort not in CANDIDATE_SORT_SQL:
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
    if review_status is not None:
        normalized_review_status = review_status.strip().lower()
        if normalized_review_status not in VALID_REVIEW_STATUSES:
            return _error_response(
                400,
                error=(
                    "Unsupported review_status value: "
                    f"{review_status}. Expected one of {sorted(VALID_REVIEW_STATUSES)}"
                ),
                code="INVALID_REVIEW_STATUS",
            )
        review_status = normalized_review_status

    data, total = _list_candidates(
        connection,
        source_type=source_type,
        is_promotable=is_promotable,
        rejected=rejected,
        promoted=promoted,
        domain=domain,
        min_confidence=min_confidence,
        min_llm_score=min_llm_score,
        review_status=review_status,
        discovery_session_id=discovery_session_id,
        sort=sort,
        order=order,
        limit=limit,
        offset=offset,
    )
    return paginated_response(data, total=total, limit=limit, offset=offset)


@candidates_router.get("/candidates/{candidate_id}")
def get_candidate(
    candidate_id: int,
    connection: sqlite3.Connection = Depends(get_db),
) -> dict[str, object]:
    candidate = get_source_candidate_by_id(connection, candidate_id)
    if candidate is None:
        return _candidate_not_found(candidate_id)
    return {"data": _get_candidate_detail(connection, candidate)}


@candidates_router.patch("/candidates/{candidate_id}/review", dependencies=[Depends(require_admin)])
def review_candidate(
    candidate_id: int,
    payload: CandidateReviewPayload,
    connection: sqlite3.Connection = Depends(get_db),
) -> dict[str, object]:
    candidate = get_source_candidate_by_id(connection, candidate_id)
    if candidate is None:
        return _candidate_not_found(candidate_id)

    normalized_status = payload.review_status.strip().lower()
    if normalized_status not in {"accepted", "rejected"}:
        return _error_response(
            400,
            error=(
                "review_status must be one of "
                f"{sorted(s for s in VALID_REVIEW_STATUSES if s != 'pending')}"
            ),
            code="INVALID_CANDIDATE_REVIEW",
        )

    try:
        updated = update_source_candidate_review(
            connection,
            candidate_id=candidate_id,
            review_status=normalized_status,
            review_notes=payload.review_notes,
        )
        connection.commit()
    except ValueError as exc:
        return _error_response(
            400,
            error=str(exc),
            code="INVALID_CANDIDATE_REVIEW",
        )

    if updated is None:
        return _candidate_not_found(candidate_id)
    return {"data": _get_candidate_detail(connection, updated)}


@candidates_router.post("/candidates/{candidate_id}/promote", dependencies=[Depends(require_admin)])
def promote_candidate(
    candidate_id: int,
    connection: sqlite3.Connection = Depends(get_db),
) -> dict[str, object]:
    candidate = get_source_candidate_by_id(connection, candidate_id)
    if candidate is None:
        return _candidate_not_found(candidate_id)

    try:
        result = promote_candidate_to_source(connection, candidate_id)
        connection.commit()
    except ValueError as exc:
        return _error_response(
            400,
            error=str(exc),
            code="CANDIDATE_PROMOTION_REJECTED",
        )

    refreshed = get_source_candidate_by_id(connection, candidate_id)
    if refreshed is None:  # pragma: no cover - defensive guard
        raise RuntimeError("candidate disappeared after promotion")
    return {
        "data": {
            "result": result,
            "candidate": _get_candidate_detail(connection, refreshed),
        }
    }


@candidates_router.post("/candidates/bulk-promote", dependencies=[Depends(require_admin)])
def bulk_promote(
    payload: BulkPromotePayload,
    connection: sqlite3.Connection = Depends(get_db),
) -> dict[str, object]:
    result = bulk_promote_candidates(
        connection,
        promotable_only=payload.promotable_only,
        min_confidence=payload.min_confidence,
        min_llm_score=payload.min_llm_score,
        source_type_candidate=payload.source_type_candidate,
        limit=payload.limit,
        dry_run=payload.dry_run,
    )
    if not payload.dry_run:
        connection.commit()
    return {"data": asdict(result)}
