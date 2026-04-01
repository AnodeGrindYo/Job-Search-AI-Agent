"""CLI handler for the workflow company-to-sheet orchestration command.

Chains: applications create-from-company -> applications sync-sheet -> (optional) openings sync-sheet.
Fail-fast: if any step fails, the chain stops and exit code 2 is returned.
"""
from __future__ import annotations

import argparse
import io
import json
import sys
from contextlib import redirect_stdout

from app.cli.applications.create_from_company import handle_applications_create_from_company
from app.cli.applications.sync_sheet import handle_applications_sync_sheet
from app.cli.openings_sync_sheet import handle_openings_sync_sheet
from app.config import load_config
from app.db import bootstrap_from_config, connect_database
from app.db.persistence.companies import get_company_by_id


def _capture_handler(handler, args: argparse.Namespace) -> tuple[int, str]:
    """Run a CLI handler, capturing its stdout. Returns (exit_code, captured_stdout)."""
    buf = io.StringIO()
    with redirect_stdout(buf):
        exit_code = handler(args)
    return exit_code, buf.getvalue()


def _parse_json_summary(raw: str) -> dict | None:
    """Try to extract the last JSON object from captured stdout."""
    for line in reversed(raw.strip().splitlines()):
        line = line.strip()
        if line.startswith("{"):
            try:
                return json.loads(line)
            except json.JSONDecodeError:
                continue
    return None


def handle_workflow_company_to_sheet(args: argparse.Namespace) -> int:
    """Orchestrate create-from-company -> applications sync-sheet -> (optional) openings sync-sheet."""

    company_id = args.company_id
    spreadsheet_id = args.spreadsheet_id
    status = args.status
    applications_worksheet = getattr(args, "applications_worksheet", None) or "Applications"
    openings_worksheet = getattr(args, "openings_worksheet", None) or "Openings"
    sync_openings = getattr(args, "sync_openings", False)

    # --- Pre-check: company exists ---
    config = load_config(args.root_dir)
    sqlite_path = bootstrap_from_config(config)
    connection = connect_database(sqlite_path)
    try:
        company = get_company_by_id(connection, company_id)
    finally:
        connection.close()

    if company is None:
        print(f"Company not found: {company_id}", file=sys.stderr)
        result = {
            "applications_sync_summary": None,
            "applications_worksheet": applications_worksheet,
            "company_id": company_id,
            "create_application_summary": None,
            "openings_sync_summary": None,
            "openings_worksheet": openings_worksheet,
            "spreadsheet_id": spreadsheet_id,
            "status": "error",
            "step_failed": "company_lookup",
            "sync_openings": sync_openings,
        }
        print(json.dumps(result, sort_keys=True))
        return 2

    # --- Step 1: applications create-from-company ---
    create_args = argparse.Namespace(
        root_dir=args.root_dir,
        company_id=company_id,
        status=status,
        notes=getattr(args, "notes", None),
        channel=getattr(args, "channel", None),
        application_date=getattr(args, "application_date", None),
    )

    create_exit, create_stdout = _capture_handler(handle_applications_create_from_company, create_args)
    create_summary = _parse_json_summary(create_stdout)

    if create_exit != 0:
        error_detail = create_summary or {"raw": create_stdout.strip()}
        result = {
            "applications_sync_summary": None,
            "applications_worksheet": applications_worksheet,
            "company_id": company_id,
            "create_application_summary": error_detail,
            "openings_sync_summary": None,
            "openings_worksheet": openings_worksheet,
            "spreadsheet_id": spreadsheet_id,
            "status": "error",
            "step_failed": "create_application",
            "sync_openings": sync_openings,
        }
        print(json.dumps(result, sort_keys=True))
        return 2

    # --- Step 2: applications sync-sheet ---
    apps_sync_args = argparse.Namespace(
        root_dir=args.root_dir,
        spreadsheet_id=spreadsheet_id,
        worksheet_name=applications_worksheet,
        status=None,
        company_id=None,
        opening_id=None,
        limit=None,
    )

    apps_exit, apps_stdout = _capture_handler(handle_applications_sync_sheet, apps_sync_args)
    apps_sync_summary = _parse_json_summary(apps_stdout)

    if apps_exit != 0:
        error_detail = apps_sync_summary or {"raw": apps_stdout.strip()}
        result = {
            "applications_sync_summary": error_detail,
            "applications_worksheet": applications_worksheet,
            "company_id": company_id,
            "create_application_summary": create_summary,
            "openings_sync_summary": None,
            "openings_worksheet": openings_worksheet,
            "spreadsheet_id": spreadsheet_id,
            "status": "error",
            "step_failed": "applications_sync_sheet",
            "sync_openings": sync_openings,
        }
        print(json.dumps(result, sort_keys=True))
        return 2

    # --- Step 3 (optional): openings sync-sheet ---
    openings_sync_summary = None
    if sync_openings:
        openings_args = argparse.Namespace(
            root_dir=args.root_dir,
            spreadsheet_id=spreadsheet_id,
            worksheet_name=openings_worksheet,
            company=None,
            source_name=None,
            remote_type=None,
            min_score=None,
            limit=None,
        )

        openings_exit, openings_stdout = _capture_handler(handle_openings_sync_sheet, openings_args)
        openings_sync_summary = _parse_json_summary(openings_stdout)

        if openings_exit != 0:
            error_detail = openings_sync_summary or {"raw": openings_stdout.strip()}
            result = {
                "applications_sync_summary": apps_sync_summary,
                "applications_worksheet": applications_worksheet,
                "company_id": company_id,
                "create_application_summary": create_summary,
                "openings_sync_summary": error_detail,
                "openings_worksheet": openings_worksheet,
                "spreadsheet_id": spreadsheet_id,
                "status": "error",
                "step_failed": "openings_sync_sheet",
                "sync_openings": sync_openings,
            }
            print(json.dumps(result, sort_keys=True))
            return 2

    # --- All steps succeeded ---
    result = {
        "applications_sync_summary": apps_sync_summary,
        "applications_worksheet": applications_worksheet,
        "company_id": company_id,
        "create_application_summary": create_summary,
        "openings_sync_summary": openings_sync_summary,
        "openings_worksheet": openings_worksheet,
        "spreadsheet_id": spreadsheet_id,
        "status": "ok",
        "sync_openings": sync_openings,
    }
    print(json.dumps(result, sort_keys=True))
    return 0
