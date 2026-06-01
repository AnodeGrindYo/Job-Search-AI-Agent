from __future__ import annotations

import csv
import io
import sqlite3
from argparse import Namespace
from pathlib import Path
from typing import Literal

from fastapi import APIRouter, Depends, Query, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field

from app.cli._google_sheets_auth import build_sheets_client
from app.cli._openings_export_common import (
    EXPORT_FIELDS as OPENING_EXPORT_FIELDS,
    collect_filters as collect_opening_filters,
    query_openings,
    rows_to_records as opening_rows_to_records,
)
from app.cli.applications._export_common import (
    EXPORT_FIELDS as APPLICATION_EXPORT_FIELDS,
    collect_filters as collect_application_filters,
    query_applications,
    rows_to_records as application_rows_to_records,
)
from app.cli.applications.shortlist_export import (
    DEFAULT_ACTIONABLE_STATUSES,
    SHORTLIST_FIELDS as APPLICATION_SHORTLIST_FIELDS,
    SHORTLIST_FIELDS_NO_NOTES as APPLICATION_SHORTLIST_FIELDS_NO_NOTES,
    _collect_filters as collect_application_shortlist_filters,
    _query_shortlist as query_application_shortlist,
    _rows_to_shortlist_records as application_shortlist_rows_to_records,
    _sort_key as application_shortlist_sort_key,
)
from app.cli.companies._export_common import (
    EXPORT_FIELDS as COMPANY_EXPORT_FIELDS,
    collect_filters as collect_company_filters,
    query_companies,
    rows_to_records as company_rows_to_records,
)
from app.cli.companies.shortlist_export import (
    DEFAULT_FIT_SCORE_THRESHOLD,
    DEFAULT_PRIORITY_SCORE_THRESHOLD,
    SHORTLIST_FIELDS as COMPANY_SHORTLIST_FIELDS,
    SHORTLIST_FIELDS_NO_NOTES as COMPANY_SHORTLIST_FIELDS_NO_NOTES,
    _build_shortlist_query as build_company_shortlist_query,
    _collect_filters as collect_company_shortlist_filters,
    _rows_to_records as company_shortlist_rows_to_records,
)
from app.cli.init_sheet import _write_to_worksheet as write_init_sheet_worksheet
from app.cli.master_tracker_sync_sheet import (
    _write_to_worksheet as write_master_tracker_sheet,
)
from app.cli.openings_sync_sheet import _write_to_worksheet as write_openings_sheet
from app.cli.applications.sync_sheet import _write_to_worksheet as write_applications_sheet
from app.cli.companies.sync_sheet import _write_to_worksheet as write_companies_sheet
from app.reporting.master_tracker import (
    MASTER_TRACKER_COLUMNS,
    build_master_tracker_projection,
    count_row_types,
    filter_tracker_rows,
)
from app.reporting.proof_pack import build_proof_pack
from app.auth.session import require_admin
from app.server.dependencies import get_db, get_runtime_config


router = APIRouter(prefix="/admin", tags=["admin"], dependencies=[Depends(require_admin)])

ExportFormat = Literal["json", "csv"]
SheetProjection = Literal["applications", "openings", "companies", "master-tracker"]


class ProofPackPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    output_dir: str | None = None
    company_id: int | None = None
    canonical_name: str | None = None
    status: str | None = None
    row_type: str | None = None
    only_actionable: bool = False
    only_needs_review: bool = False
    limit: int | None = Field(default=None, ge=1)
    include_json: bool = True
    include_csv: bool = True
    confirm_personal_data_export: bool = False


class SheetSyncPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    spreadsheet_id: str
    worksheet_name: str | None = None
    confirm_sheets_write: bool = False
    confirm_sqlite_source_of_truth: bool = False
    confirm_personal_data_export: bool = False

    status: str | None = None
    company_id: int | None = None
    opening_id: int | None = None
    company: int | None = None
    source_name: str | None = None
    remote_type: str | None = None
    min_score: float | None = None
    company_type: str | None = None
    has_toulouse_presence: str | None = None
    canonical_name: str | None = None
    row_type: str | None = None
    only_actionable: bool = False
    only_needs_review: bool = False
    limit: int | None = Field(default=None, ge=1)


class InitSheetPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    spreadsheet_id: str | None = None
    title: str | None = None
    worksheet_name: str | None = None
    confirm_sheets_write: bool = False
    confirm_sqlite_source_of_truth: bool = False
    confirm_personal_data_export: bool = False


def _error_response(status_code: int, *, error: str, code: str) -> JSONResponse:
    return JSONResponse(status_code=status_code, content={"error": error, "code": code})


def _require_personal_data_consent(confirmed: bool) -> JSONResponse | None:
    if confirmed:
        return None
    return _error_response(
        403,
        error="Personal-data export requires confirm_personal_data_export=true.",
        code="PERSONAL_DATA_EXPORT_CONSENT_REQUIRED",
    )


def _require_sheet_write_consent(
    payload: SheetSyncPayload | InitSheetPayload,
    *,
    requires_personal_data: bool,
) -> JSONResponse | None:
    if not payload.confirm_sheets_write:
        return _error_response(
            403,
            error="Google Sheets write requires confirm_sheets_write=true.",
            code="SHEETS_WRITE_CONSENT_REQUIRED",
        )
    if not payload.confirm_sqlite_source_of_truth:
        return _error_response(
            403,
            error="Google Sheets write requires confirming SQLite remains the source of truth.",
            code="SQLITE_SOURCE_OF_TRUTH_CONFIRMATION_REQUIRED",
        )
    if requires_personal_data and not payload.confirm_personal_data_export:
        return _require_personal_data_consent(False)
    return None


def _csv_content(fields: list[str] | tuple[str, ...], records: list[dict]) -> str:
    stream = io.StringIO()
    writer = csv.DictWriter(stream, fieldnames=list(fields), lineterminator="\n")
    writer.writeheader()
    for record in records:
        writer.writerow({field: record.get(field) for field in fields})
    return stream.getvalue()


def _export_response(
    *,
    records: list[dict],
    fields: list[str] | tuple[str, ...],
    format: ExportFormat,
    filters_applied: dict,
    extra: dict | None = None,
) -> dict[str, object]:
    payload: dict[str, object] = {
        "status": "ok",
        "format": format,
        "exported_count": len(records),
        "filters_applied": filters_applied,
        "columns": list(fields),
    }
    if format == "csv":
        payload["content"] = _csv_content(fields, records)
    else:
        payload["data"] = [{field: record.get(field) for field in fields} for record in records]
    if extra:
        payload.update(extra)
    return payload


def _master_tracker_records(
    connection: sqlite3.Connection,
    *,
    company_id: int | None,
    canonical_name: str | None,
    status: str | None,
    row_type: str | None,
    only_actionable: bool,
    only_needs_review: bool,
    limit: int | None,
) -> tuple[list[dict], dict[str, int]]:
    rows = filter_tracker_rows(
        build_master_tracker_projection(connection),
        company_id=company_id,
        canonical_name=canonical_name,
        status=status,
        row_type=row_type,
        only_actionable=only_actionable,
        only_needs_review=only_needs_review,
        limit=limit,
    )
    return [row.to_dict() for row in rows], count_row_types(rows)


def _resolve_proof_pack_output_dir(request: Request, value: str | None) -> Path:
    runtime_config = request.app.state.runtime_config
    base_dir = (runtime_config.paths.data_dir / "exports").resolve()
    output_dir = base_dir / "proof_pack" if value is None else base_dir / value
    resolved = output_dir.resolve()
    if resolved != base_dir and base_dir not in resolved.parents:
        raise ValueError("Proof-pack output_dir must stay under the local exports directory.")
    return resolved


@router.get("/exports/applications")
def export_applications(
    format: ExportFormat = Query(default="json"),
    status: str | None = Query(default=None),
    company_id: int | None = Query(default=None),
    opening_id: int | None = Query(default=None),
    limit: int | None = Query(default=None, ge=1),
    confirm_personal_data_export: bool = Query(default=False),
    connection: sqlite3.Connection = Depends(get_db),
):
    error = _require_personal_data_consent(confirm_personal_data_export)
    if error is not None:
        return error
    args = Namespace(status=status, company_id=company_id, opening_id=opening_id, limit=limit)
    records = application_rows_to_records(query_applications(connection, args))
    return _export_response(
        records=records,
        fields=APPLICATION_EXPORT_FIELDS,
        format=format,
        filters_applied=collect_application_filters(args),
    )


@router.get("/exports/applications/shortlist")
def export_application_shortlist(
    format: ExportFormat = Query(default="json"),
    status: list[str] | None = Query(default=None),
    company_id: int | None = Query(default=None),
    opening_id: int | None = Query(default=None),
    channel: str | None = Query(default=None),
    limit: int | None = Query(default=None, ge=1),
    include_notes: bool = Query(default=True),
    confirm_personal_data_export: bool = Query(default=False),
    connection: sqlite3.Connection = Depends(get_db),
):
    if include_notes:
        error = _require_personal_data_consent(confirm_personal_data_export)
        if error is not None:
            return error
    statuses = status or list(DEFAULT_ACTIONABLE_STATUSES)
    args = Namespace(
        status=status,
        company_id=company_id,
        opening_id=opening_id,
        channel=channel,
        limit=limit,
    )
    records = application_shortlist_rows_to_records(
        query_application_shortlist(connection, statuses, args),
        include_notes,
    )
    records.sort(key=application_shortlist_sort_key)
    if limit is not None:
        records = records[:limit]
    fields = APPLICATION_SHORTLIST_FIELDS if include_notes else APPLICATION_SHORTLIST_FIELDS_NO_NOTES
    return _export_response(
        records=records,
        fields=fields,
        format=format,
        filters_applied=collect_application_shortlist_filters(args),
        extra={"statuses_used": statuses},
    )


@router.get("/exports/openings")
def export_openings(
    format: ExportFormat = Query(default="json"),
    company: int | None = Query(default=None),
    source_name: str | None = Query(default=None),
    remote_type: str | None = Query(default=None),
    min_score: float | None = Query(default=None),
    limit: int | None = Query(default=None, ge=1),
    connection: sqlite3.Connection = Depends(get_db),
) -> dict[str, object]:
    args = Namespace(
        company=company,
        source_name=source_name,
        remote_type=remote_type,
        min_score=min_score,
        limit=limit,
    )
    records = opening_rows_to_records(query_openings(connection, args))
    return _export_response(
        records=records,
        fields=OPENING_EXPORT_FIELDS,
        format=format,
        filters_applied=collect_opening_filters(args),
    )


@router.get("/exports/companies/shortlist")
def export_company_shortlist(
    format: ExportFormat = Query(default="json"),
    canonical_name: str | None = Query(default=None),
    company_type: str | None = Query(default=None),
    sector: str | None = Query(default=None),
    headquarters_city: str | None = Query(default=None),
    has_toulouse_presence: str | None = Query(default=None),
    min_fit_score: float | None = Query(default=None),
    min_priority_score: float | None = Query(default=None),
    only_without_application: str | None = Query(default=None),
    only_with_openings: str | None = Query(default=None),
    limit: int | None = Query(default=None, ge=1),
    include_notes: bool = Query(default=True),
    confirm_personal_data_export: bool = Query(default=False),
    connection: sqlite3.Connection = Depends(get_db),
):
    if include_notes:
        error = _require_personal_data_consent(confirm_personal_data_export)
        if error is not None:
            return error
    fit_threshold = min_fit_score if min_fit_score is not None else DEFAULT_FIT_SCORE_THRESHOLD
    priority_threshold = (
        min_priority_score
        if min_priority_score is not None
        else DEFAULT_PRIORITY_SCORE_THRESHOLD
    )
    args = Namespace(
        canonical_name=canonical_name,
        company_type=company_type,
        sector=sector,
        headquarters_city=headquarters_city,
        has_toulouse_presence=has_toulouse_presence,
        min_fit_score=min_fit_score,
        min_priority_score=min_priority_score,
        only_without_application=only_without_application,
        only_with_openings=only_with_openings,
        limit=limit,
    )
    query, params = build_company_shortlist_query(args, fit_threshold, priority_threshold)
    records = company_shortlist_rows_to_records(
        connection.execute(query, params).fetchall(),
        include_notes,
    )
    if limit is not None:
        records = records[:limit]
    fields = COMPANY_SHORTLIST_FIELDS if include_notes else COMPANY_SHORTLIST_FIELDS_NO_NOTES
    return _export_response(
        records=records,
        fields=fields,
        format=format,
        filters_applied=collect_company_shortlist_filters(args),
        extra={"thresholds_used": {"fit_score": fit_threshold, "priority_score": priority_threshold}},
    )


@router.get("/reporting/master-tracker")
def export_master_tracker(
    format: ExportFormat = Query(default="json"),
    company_id: int | None = Query(default=None),
    canonical_name: str | None = Query(default=None),
    status: str | None = Query(default=None),
    row_type: str | None = Query(default=None),
    only_actionable: bool = Query(default=False),
    only_needs_review: bool = Query(default=False),
    limit: int | None = Query(default=None, ge=1),
    confirm_personal_data_export: bool = Query(default=False),
    connection: sqlite3.Connection = Depends(get_db),
):
    error = _require_personal_data_consent(confirm_personal_data_export)
    if error is not None:
        return error
    records, row_type_counts = _master_tracker_records(
        connection,
        company_id=company_id,
        canonical_name=canonical_name,
        status=status,
        row_type=row_type,
        only_actionable=only_actionable,
        only_needs_review=only_needs_review,
        limit=limit,
    )
    filters_applied: dict[str, object] = {}
    for name, value in (
        ("company_id", company_id),
        ("canonical_name", canonical_name),
        ("status", status),
        ("row_type", row_type),
        ("limit", limit),
    ):
        if value is not None:
            filters_applied[name] = value
    if only_actionable:
        filters_applied["only_actionable"] = True
    if only_needs_review:
        filters_applied["only_needs_review"] = True
    return _export_response(
        records=records,
        fields=MASTER_TRACKER_COLUMNS,
        format=format,
        filters_applied=filters_applied,
        extra={"row_type_counts": row_type_counts},
    )


@router.post("/reporting/proof-pack")
def create_proof_pack(
    payload: ProofPackPayload,
    request: Request,
    connection: sqlite3.Connection = Depends(get_db),
):
    error = _require_personal_data_consent(payload.confirm_personal_data_export)
    if error is not None:
        return error
    if not payload.include_json and not payload.include_csv:
        return _error_response(
            400,
            error="At least one of include_json or include_csv must be enabled.",
            code="INVALID_PROOF_PACK_FORMATS",
        )
    try:
        output_dir = _resolve_proof_pack_output_dir(request, payload.output_dir)
    except ValueError as exc:
        return _error_response(400, error=str(exc), code="INVALID_OUTPUT_DIR")
    result = build_proof_pack(
        connection,
        str(output_dir),
        company_id=payload.company_id,
        canonical_name=payload.canonical_name,
        status=payload.status,
        row_type=payload.row_type,
        only_actionable=payload.only_actionable,
        only_needs_review=payload.only_needs_review,
        limit=payload.limit,
        include_json=payload.include_json,
        include_csv=payload.include_csv,
    )
    return {"data": result}


def _records_for_sheet_projection(
    projection: SheetProjection,
    connection: sqlite3.Connection,
    payload: SheetSyncPayload,
) -> tuple[list[dict], list[str] | tuple[str, ...], str, dict[str, object], dict[str, object]]:
    if projection == "applications":
        args = Namespace(
            status=payload.status,
            company_id=payload.company_id,
            opening_id=payload.opening_id,
            limit=payload.limit,
        )
        records = application_rows_to_records(query_applications(connection, args))
        return records, APPLICATION_EXPORT_FIELDS, payload.worksheet_name or "Applications", collect_application_filters(args), {}
    if projection == "openings":
        args = Namespace(
            company=payload.company,
            source_name=payload.source_name,
            remote_type=payload.remote_type,
            min_score=payload.min_score,
            limit=payload.limit,
        )
        records = opening_rows_to_records(query_openings(connection, args))
        return records, OPENING_EXPORT_FIELDS, payload.worksheet_name or "Openings", collect_opening_filters(args), {}
    if projection == "companies":
        args = Namespace(
            company_type=payload.company_type,
            has_toulouse_presence=payload.has_toulouse_presence,
            limit=payload.limit,
        )
        records = company_rows_to_records(query_companies(connection, args))
        return records, COMPANY_EXPORT_FIELDS, payload.worksheet_name or "companies", collect_company_filters(args), {}

    records, row_type_counts = _master_tracker_records(
        connection,
        company_id=payload.company_id,
        canonical_name=payload.canonical_name,
        status=payload.status,
        row_type=payload.row_type,
        only_actionable=payload.only_actionable,
        only_needs_review=payload.only_needs_review,
        limit=payload.limit,
    )
    filters: dict[str, object] = {}
    for name, value in (
        ("company_id", payload.company_id),
        ("canonical_name", payload.canonical_name),
        ("status", payload.status),
        ("row_type", payload.row_type),
        ("limit", payload.limit),
    ):
        if value is not None:
            filters[name] = value
    if payload.only_actionable:
        filters["only_actionable"] = True
    if payload.only_needs_review:
        filters["only_needs_review"] = True
    return records, MASTER_TRACKER_COLUMNS, payload.worksheet_name or "master_tracker", filters, {"row_type_counts": row_type_counts}


@router.post("/sheets/{projection}/sync")
def sync_sheet_projection(
    projection: SheetProjection,
    payload: SheetSyncPayload,
    connection: sqlite3.Connection = Depends(get_db),
):
    requires_personal_data = projection in {"applications", "master-tracker"}
    error = _require_sheet_write_consent(payload, requires_personal_data=requires_personal_data)
    if error is not None:
        return error
    records, fields, worksheet_name, filters_applied, extra = _records_for_sheet_projection(
        projection,
        connection,
        payload,
    )
    try:
        client = build_sheets_client()
        if projection == "applications":
            write_applications_sheet(client, payload.spreadsheet_id, worksheet_name, records)
        elif projection == "openings":
            write_openings_sheet(client, payload.spreadsheet_id, worksheet_name, records)
        elif projection == "companies":
            write_companies_sheet(client, payload.spreadsheet_id, worksheet_name, records)
        else:
            write_master_tracker_sheet(client, payload.spreadsheet_id, worksheet_name, records)
    except Exception as exc:
        return _error_response(502, error=f"Google Sheets sync failed: {exc}", code="SHEETS_SYNC_FAILED")

    data: dict[str, object] = {
        "status": "ok",
        "projection": projection,
        "spreadsheet_id": payload.spreadsheet_id,
        "worksheet_name": worksheet_name,
        "synced_count": len(records),
        "columns": list(fields),
        "filters_applied": filters_applied,
        "sqlite_is_source_of_truth": True,
    }
    data.update(extra)
    return {"data": data}


@router.post("/sheets/init")
def init_sheet(
    payload: InitSheetPayload,
    connection: sqlite3.Connection = Depends(get_db),
    runtime_config=Depends(get_runtime_config),
):
    error = _require_sheet_write_consent(payload, requires_personal_data=True)
    if error is not None:
        return error
    records = [row.to_dict() for row in build_master_tracker_projection(connection)]
    worksheet_name = payload.worksheet_name or "master_tracker"
    title = payload.title or "FastJobCrawler Master Tracker"
    try:
        client = build_sheets_client()
        spreadsheet = (
            client.open_by_key(payload.spreadsheet_id)
            if payload.spreadsheet_id
            else client.create(title)
        )
        write_init_sheet_worksheet(client, spreadsheet, worksheet_name, records)
    except Exception as exc:
        return _error_response(502, error=f"Google Sheets init failed: {exc}", code="SHEETS_INIT_FAILED")
    return {
        "data": {
            "status": "ok",
            "spreadsheet_id": spreadsheet.id,
            "spreadsheet_url": spreadsheet.url,
            "title": spreadsheet.title,
            "worksheet_name": worksheet_name,
            "synced_count": len(records),
            "sqlite_is_source_of_truth": True,
            "data_dir": str(runtime_config.paths.data_dir),
        }
    }
