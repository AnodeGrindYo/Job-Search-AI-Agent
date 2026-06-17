"""Composite workflow and artifact generation API routes.

These routes expose multi-step CLI workflows as single API calls.  Each route
maps to a named CLI workflow and applies the same consent gates that the CLI
does, surfaced as payload boolean flags.

Routes
------
POST /workflow/composite/company-to-sheet
    Create or update an application from a company, then sync to Sheets.
POST /workflow/composite/opening-to-sheet
    Create or update an application from a job opening, then sync to Sheets.
POST /workflow/composite/refresh-to-sheets
    Sync openings and applications projections to Google Sheets.
    (Crawl is triggered separately via POST /admin/sources/crawl-run.)
POST /workflow/artifacts/generate-letters
    Run the motivation letter generation pipeline (LLM-backed).
POST /workflow/artifacts/convert-letters-pdf
    Convert generated Markdown letters to PDF.
"""
from __future__ import annotations

import sqlite3
from pathlib import Path

from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse
from pydantic import BaseModel, ConfigDict, Field

from app.auth.session import AuthUser, get_current_user
from app.cli._google_sheets_auth import build_sheets_client
from app.cli._openings_export_common import (
    collect_filters as collect_opening_filters,
    query_openings,
    rows_to_records as opening_rows_to_records,
)
from app.cli.applications._export_common import (
    collect_filters as collect_application_filters,
    query_applications,
    rows_to_records as application_rows_to_records,
)
from app.cli.applications.sync_sheet import _write_to_worksheet as write_applications_sheet
from app.cli.openings_sync_sheet import _write_to_worksheet as write_openings_sheet
from app.db.persistence.applications import create_application
from app.db.persistence.companies import get_company_by_id
from app.db.persistence.job_openings import get_job_opening_by_id
from app.llm.letter_pdf import convert_letters_dir
from app.llm.motivation_writer import run_motivation_pipeline
from app.server.dependencies import get_db, get_runtime_config

router = APIRouter(tags=["workflow"], dependencies=[Depends(get_current_user)])


# ---------------------------------------------------------------------------
# Helper utilities
# ---------------------------------------------------------------------------


def _error_response(status_code: int, *, error: str, code: str) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content={"error": error, "code": code},
    )


def _require_sheet_write_consent(
    confirm_sheets_write: bool,
    confirm_sqlite_source_of_truth: bool,
) -> JSONResponse | None:
    if not confirm_sheets_write:
        return _error_response(
            403,
            error="Google Sheets write requires confirm_sheets_write=true.",
            code="SHEETS_WRITE_CONSENT_REQUIRED",
        )
    if not confirm_sqlite_source_of_truth:
        return _error_response(
            403,
            error="Google Sheets write requires confirming SQLite remains the source of truth.",
            code="SQLITE_SOURCE_OF_TRUTH_CONFIRMATION_REQUIRED",
        )
    return None


def _letters_dir_for_user(runtime_config, *, user_id: int) -> Path:
    """Return the owner-scoped REST letters artifact directory."""
    return runtime_config.paths.data_dir / "letters" / f"user_{user_id}"


# ---------------------------------------------------------------------------
# Payload models
# ---------------------------------------------------------------------------


class CompanyToSheetPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    company_id: int
    spreadsheet_id: str
    status: str = "draft"
    notes: str | None = None
    channel: str | None = None
    application_date: str | None = None
    applications_worksheet: str = "Applications"
    sync_openings: bool = False
    openings_worksheet: str = "Openings"
    dry_run: bool = False
    confirm_sheets_write: bool = False
    confirm_sqlite_source_of_truth: bool = False


class OpeningToSheetPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    opening_id: int
    spreadsheet_id: str
    status: str = "draft"
    notes: str | None = None
    channel: str | None = None
    application_date: str | None = None
    applications_worksheet: str = "Applications"
    sync_openings: bool = False
    openings_worksheet: str = "Openings"
    dry_run: bool = False
    confirm_sheets_write: bool = False
    confirm_sqlite_source_of_truth: bool = False


class RefreshToSheetsPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    spreadsheet_id: str
    openings_worksheet: str = "Openings"
    applications_worksheet: str = "Applications"
    dry_run: bool = False
    confirm_sheets_write: bool = False
    confirm_sqlite_source_of_truth: bool = False


class GenerateLettersPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    dry_run: bool = False
    limit: int | None = Field(default=None, ge=1)
    model: str | None = None
    confirm_llm_usage: bool = False


class ConvertLettersPdfPayload(BaseModel):
    model_config = ConfigDict(extra="forbid")


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------


@router.post("/workflow/composite/company-to-sheet")
def composite_company_to_sheet(
    payload: CompanyToSheetPayload,
    current_user: AuthUser = Depends(get_current_user),
    connection: sqlite3.Connection = Depends(get_db),
):
    """Create/update an application from a company then sync to Sheets.

    dry_run=True: validate inputs and preview without creating records or writing Sheets.
    dry_run=False (default): requires confirm_sheets_write + confirm_sqlite_source_of_truth.
    """
    company = get_company_by_id(connection, payload.company_id)
    if company is None:
        return _error_response(404, error=f"Company {payload.company_id} not found.", code="COMPANY_NOT_FOUND")

    if payload.dry_run:
        return {
            "data": {
                "status": "dry_run",
                "dry_run": True,
                "company_id": payload.company_id,
                "company_name": company.name,
                "would_create_application": True,
                "would_sync_sheets": True,
                "spreadsheet_id": payload.spreadsheet_id,
            }
        }

    error = _require_sheet_write_consent(
        payload.confirm_sheets_write,
        payload.confirm_sqlite_source_of_truth,
    )
    if error is not None:
        return error

    application = create_application(
        connection,
        user_id=current_user.id,
        company_id=payload.company_id,
        application_type="spontaneous",
        applied_at=payload.application_date,
        status=payload.status,
        notes=payload.notes,
        contact_used=payload.channel,
    )
    connection.commit()

    from argparse import Namespace
    apps_args = Namespace(
        status=None,
        company_id=payload.company_id,
        opening_id=None,
        user_id=current_user.id,
        limit=None,
    )
    app_records = application_rows_to_records(query_applications(connection, apps_args))

    try:
        client = build_sheets_client()
        write_applications_sheet(client, payload.spreadsheet_id, payload.applications_worksheet, app_records)
        openings_synced = 0
        if payload.sync_openings:
            openings_args = Namespace(company=payload.company_id, source_name=None, remote_type=None, min_score=None, limit=None)
            opening_records = opening_rows_to_records(query_openings(connection, openings_args))
            write_openings_sheet(client, payload.spreadsheet_id, payload.openings_worksheet, opening_records)
            openings_synced = len(opening_records)
    except Exception as exc:
        return _error_response(502, error=f"Google Sheets sync failed: {exc}", code="SHEETS_SYNC_FAILED")

    return {
        "data": {
            "status": "ok",
            "company_id": payload.company_id,
            "application_id": application.id,
            "spreadsheet_id": payload.spreadsheet_id,
            "applications_worksheet": payload.applications_worksheet,
            "applications_synced": len(app_records),
            "openings_synced": openings_synced if payload.sync_openings else None,
            "sqlite_is_source_of_truth": True,
        }
    }


@router.post("/workflow/composite/opening-to-sheet")
def composite_opening_to_sheet(
    payload: OpeningToSheetPayload,
    current_user: AuthUser = Depends(get_current_user),
    connection: sqlite3.Connection = Depends(get_db),
):
    """Create/update an application from a job opening then sync to Sheets.

    dry_run=True: validate inputs and preview without creating records or writing Sheets.
    dry_run=False (default): requires confirm_sheets_write + confirm_sqlite_source_of_truth.
    """
    opening = get_job_opening_by_id(connection, payload.opening_id)
    if opening is None:
        return _error_response(404, error=f"Opening {payload.opening_id} not found.", code="OPENING_NOT_FOUND")

    if payload.dry_run:
        return {
            "data": {
                "status": "dry_run",
                "dry_run": True,
                "opening_id": payload.opening_id,
                "company_id": opening.company_id,
                "would_create_application": True,
                "would_sync_sheets": True,
                "spreadsheet_id": payload.spreadsheet_id,
            }
        }

    error = _require_sheet_write_consent(
        payload.confirm_sheets_write,
        payload.confirm_sqlite_source_of_truth,
    )
    if error is not None:
        return error

    application = create_application(
        connection,
        user_id=current_user.id,
        company_id=opening.company_id,
        application_type="opening",
        job_opening_id=payload.opening_id,
        applied_at=payload.application_date,
        status=payload.status,
        notes=payload.notes,
        contact_used=payload.channel,
    )
    connection.commit()

    from argparse import Namespace
    apps_args = Namespace(
        status=None,
        company_id=opening.company_id,
        opening_id=payload.opening_id,
        user_id=current_user.id,
        limit=None,
    )
    app_records = application_rows_to_records(query_applications(connection, apps_args))

    try:
        client = build_sheets_client()
        write_applications_sheet(client, payload.spreadsheet_id, payload.applications_worksheet, app_records)
        openings_synced = 0
        if payload.sync_openings:
            openings_args = Namespace(company=opening.company_id, source_name=None, remote_type=None, min_score=None, limit=None)
            opening_records = opening_rows_to_records(query_openings(connection, openings_args))
            write_openings_sheet(client, payload.spreadsheet_id, payload.openings_worksheet, opening_records)
            openings_synced = len(opening_records)
    except Exception as exc:
        return _error_response(502, error=f"Google Sheets sync failed: {exc}", code="SHEETS_SYNC_FAILED")

    return {
        "data": {
            "status": "ok",
            "opening_id": payload.opening_id,
            "company_id": opening.company_id,
            "application_id": application.id,
            "spreadsheet_id": payload.spreadsheet_id,
            "applications_worksheet": payload.applications_worksheet,
            "applications_synced": len(app_records),
            "openings_synced": openings_synced if payload.sync_openings else None,
            "sqlite_is_source_of_truth": True,
        }
    }


@router.post("/workflow/composite/refresh-to-sheets")
def composite_refresh_to_sheets(
    payload: RefreshToSheetsPayload,
    current_user: AuthUser = Depends(get_current_user),
    connection: sqlite3.Connection = Depends(get_db),
):
    """Sync openings and applications projections to Google Sheets.

    dry_run=True: count what would be synced without writing to Sheets.
    dry_run=False (default): requires confirm_sheets_write + confirm_sqlite_source_of_truth.
    Note: crawl is triggered separately via POST /admin/sources/crawl-run.
    """
    from argparse import Namespace

    openings_args = Namespace(company=None, source_name=None, remote_type=None, min_score=None, limit=None)
    opening_records = opening_rows_to_records(query_openings(connection, openings_args))

    apps_args = Namespace(status=None, company_id=None, opening_id=None, user_id=current_user.id, limit=None)
    app_records = application_rows_to_records(query_applications(connection, apps_args))

    if payload.dry_run:
        return {
            "data": {
                "status": "dry_run",
                "dry_run": True,
                "spreadsheet_id": payload.spreadsheet_id,
                "would_sync_openings": len(opening_records),
                "would_sync_applications": len(app_records),
            }
        }

    error = _require_sheet_write_consent(
        payload.confirm_sheets_write,
        payload.confirm_sqlite_source_of_truth,
    )
    if error is not None:
        return error

    try:
        client = build_sheets_client()
        write_openings_sheet(client, payload.spreadsheet_id, payload.openings_worksheet, opening_records)
        write_applications_sheet(client, payload.spreadsheet_id, payload.applications_worksheet, app_records)
    except Exception as exc:
        return _error_response(502, error=f"Google Sheets sync failed: {exc}", code="SHEETS_SYNC_FAILED")

    return {
        "data": {
            "status": "ok",
            "spreadsheet_id": payload.spreadsheet_id,
            "openings_worksheet": payload.openings_worksheet,
            "applications_worksheet": payload.applications_worksheet,
            "openings_synced": len(opening_records),
            "applications_synced": len(app_records),
            "sqlite_is_source_of_truth": True,
        }
    }


@router.post("/workflow/artifacts/generate-letters")
def artifact_generate_letters(
    payload: GenerateLettersPayload,
    current_user: AuthUser = Depends(get_current_user),
    connection: sqlite3.Connection = Depends(get_db),
    runtime_config=Depends(get_runtime_config),
):
    """Run the motivation letter generation pipeline."""
    if not payload.confirm_llm_usage:
        return _error_response(
            403,
            error="Letter generation requires confirm_llm_usage=true.",
            code="LLM_USAGE_CONSENT_REQUIRED",
        )

    user_data_dir: Path = runtime_config.paths.root_dir / "user_data"
    output_dir: Path = _letters_dir_for_user(runtime_config, user_id=current_user.id)

    model_name = payload.model or "qwen3:8b"

    result = run_motivation_pipeline(
        connection,
        user_data_dir,
        output_dir,
        model=model_name,
        dry_run=payload.dry_run,
        limit=payload.limit,
        user_id=current_user.id,
    )

    return {"data": {"status": "ok", **result}}


@router.post("/workflow/artifacts/convert-letters-pdf")
def artifact_convert_letters_pdf(
    payload: ConvertLettersPdfPayload,
    current_user: AuthUser = Depends(get_current_user),
    runtime_config=Depends(get_runtime_config),
):
    """Convert generated Markdown letters to PDF."""
    letters_dir: Path = _letters_dir_for_user(runtime_config, user_id=current_user.id)

    if not letters_dir.exists():
        return _error_response(
            404,
            error=f"Letters directory not found: {letters_dir}",
            code="LETTERS_DIR_NOT_FOUND",
        )

    result = convert_letters_dir(letters_dir)

    return {"data": {"status": "ok", **result}}
