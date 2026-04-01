"""CLI handler for the workflow refresh-to-sheets orchestration command.

Chains: crawl run -> openings sync-sheet -> applications sync-sheet.
Fail-fast: if any step fails, the chain stops and exit code 2 is returned.
"""
from __future__ import annotations

import argparse
import io
import json
import sys
from contextlib import redirect_stdout

from app.cli.crawl_run import handle_crawl_run
from app.cli.openings_sync_sheet import handle_openings_sync_sheet
from app.cli.applications.sync_sheet import handle_applications_sync_sheet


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


def handle_workflow_refresh_to_sheets(args: argparse.Namespace) -> int:
    """Orchestrate crawl run -> openings sync-sheet -> applications sync-sheet."""

    spreadsheet_id = args.spreadsheet_id
    openings_worksheet = getattr(args, "openings_worksheet", None) or "Openings"
    applications_worksheet = getattr(args, "applications_worksheet", None) or "Applications"

    # --- Step 1: crawl run ---
    crawl_args = argparse.Namespace(
        root_dir=args.root_dir,
        source_id=getattr(args, "source_id", None),
        source_name=getattr(args, "source_name", None),
        source_type=getattr(args, "source_type", None),
        root_url=getattr(args, "root_url", None),
        status=getattr(args, "status", None),
        access_mode=getattr(args, "access_mode", None),
        crawl_priority=getattr(args, "crawl_priority", None),
        target_scope=getattr(args, "target_scope", None),
    )

    crawl_exit, crawl_stdout = _capture_handler(handle_crawl_run, crawl_args)
    crawl_summary = _parse_json_summary(crawl_stdout)

    if crawl_exit != 0:
        error_detail = crawl_summary or {"raw": crawl_stdout.strip()}
        result = {
            "applications_sync_summary": None,
            "applications_worksheet": applications_worksheet,
            "crawl_summary": error_detail,
            "openings_sync_summary": None,
            "openings_worksheet": openings_worksheet,
            "spreadsheet_id": spreadsheet_id,
            "status": "error",
            "step_failed": "crawl_run",
        }
        print(json.dumps(result, sort_keys=True))
        return 2

    # --- Step 2: openings sync-sheet ---
    openings_args = argparse.Namespace(
        root_dir=args.root_dir,
        spreadsheet_id=spreadsheet_id,
        worksheet_name=openings_worksheet,
        company=getattr(args, "company", None),
        source_name=getattr(args, "source_name", None),
        remote_type=getattr(args, "remote_type", None),
        min_score=getattr(args, "min_score", None),
        limit=getattr(args, "limit", None),
    )

    openings_exit, openings_stdout = _capture_handler(handle_openings_sync_sheet, openings_args)
    openings_sync_summary = _parse_json_summary(openings_stdout)

    if openings_exit != 0:
        error_detail = openings_sync_summary or {"raw": openings_stdout.strip()}
        result = {
            "applications_sync_summary": None,
            "applications_worksheet": applications_worksheet,
            "crawl_summary": crawl_summary,
            "openings_sync_summary": error_detail,
            "openings_worksheet": openings_worksheet,
            "spreadsheet_id": spreadsheet_id,
            "status": "error",
            "step_failed": "openings_sync_sheet",
        }
        print(json.dumps(result, sort_keys=True))
        return 2

    # --- Step 3: applications sync-sheet ---
    applications_args = argparse.Namespace(
        root_dir=args.root_dir,
        spreadsheet_id=spreadsheet_id,
        worksheet_name=applications_worksheet,
        status=None,
        company_id=None,
        opening_id=None,
        limit=getattr(args, "limit", None),
    )

    apps_exit, apps_stdout = _capture_handler(handle_applications_sync_sheet, applications_args)
    applications_sync_summary = _parse_json_summary(apps_stdout)

    if apps_exit != 0:
        error_detail = applications_sync_summary or {"raw": apps_stdout.strip()}
        result = {
            "applications_sync_summary": error_detail,
            "applications_worksheet": applications_worksheet,
            "crawl_summary": crawl_summary,
            "openings_sync_summary": openings_sync_summary,
            "openings_worksheet": openings_worksheet,
            "spreadsheet_id": spreadsheet_id,
            "status": "error",
            "step_failed": "applications_sync_sheet",
        }
        print(json.dumps(result, sort_keys=True))
        return 2

    # --- All steps succeeded ---
    result = {
        "applications_sync_summary": applications_sync_summary,
        "applications_worksheet": applications_worksheet,
        "crawl_summary": crawl_summary,
        "openings_sync_summary": openings_sync_summary,
        "openings_worksheet": openings_worksheet,
        "spreadsheet_id": spreadsheet_id,
        "status": "ok",
    }
    print(json.dumps(result, sort_keys=True))
    return 0
