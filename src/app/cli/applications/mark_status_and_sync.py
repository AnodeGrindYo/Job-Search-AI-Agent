"""CLI handler for applications mark-status-and-sync (INIT-0043).

Updates an application status and immediately syncs the applications sheet.
Fail-fast: if the update fails, sync is skipped.
"""
from __future__ import annotations

import argparse
import io
import json
import sys
from contextlib import redirect_stdout

from app.cli.applications.update import update_application
from app.cli.applications.sync_sheet import handle_applications_sync_sheet


def _capture_handler(handler, args: argparse.Namespace) -> tuple[int, str]:
    """Run a CLI handler capturing its stdout. Returns (exit_code, captured_stdout)."""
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


def handle_applications_mark_status_and_sync(args: argparse.Namespace) -> int:
    """Update application status then sync to Google Sheets."""
    application_id = args.application_id
    status = args.status
    spreadsheet_id = args.spreadsheet_id
    worksheet_name = getattr(args, "worksheet_name", None) or "Applications"
    notes = getattr(args, "notes", None)
    channel = getattr(args, "channel", None)

    # --- Step 1: update application ---
    update_args = argparse.Namespace(
        root_dir=args.root_dir,
        application_id=application_id,
        status=status,
        application_date=None,
        channel=channel,
        notes=notes,
    )

    update_exit, update_stdout = _capture_handler(update_application, update_args)
    update_summary = _parse_json_summary(update_stdout)

    if update_exit != 0:
        error_detail = update_summary or {"raw": update_stdout.strip()}
        result = {
            "application_id": application_id,
            "new_status": status,
            "spreadsheet_id": spreadsheet_id,
            "status": "error",
            "step_failed": "update",
            "sync_summary": None,
            "update_summary": error_detail,
            "worksheet_name": worksheet_name,
        }
        print(json.dumps(result, sort_keys=True))
        return 2

    # --- Step 2: sync sheet ---
    sync_args = argparse.Namespace(
        root_dir=args.root_dir,
        spreadsheet_id=spreadsheet_id,
        worksheet_name=worksheet_name,
        status=None,
        company_id=None,
        opening_id=None,
        limit=None,
    )

    sync_exit, sync_stdout = _capture_handler(handle_applications_sync_sheet, sync_args)
    sync_summary = _parse_json_summary(sync_stdout)

    if sync_exit != 0:
        error_detail = sync_summary or {"raw": sync_stdout.strip()}
        result = {
            "application_id": application_id,
            "new_status": status,
            "spreadsheet_id": spreadsheet_id,
            "status": "error",
            "step_failed": "sync",
            "sync_summary": error_detail,
            "update_summary": update_summary,
            "worksheet_name": worksheet_name,
        }
        print(json.dumps(result, sort_keys=True))
        return 2

    # --- Both steps succeeded ---
    result = {
        "application_id": application_id,
        "new_status": status,
        "spreadsheet_id": spreadsheet_id,
        "status": "ok",
        "sync_summary": sync_summary,
        "update_summary": update_summary,
        "worksheet_name": worksheet_name,
    }
    print(json.dumps(result, sort_keys=True))
    return 0
