"""CLI handler for synchronizing the master tracker projection to a Google Sheets worksheet."""

from __future__ import annotations

import argparse
import json
import os
import sys

from app.reporting.master_tracker import (
    MASTER_TRACKER_COLUMNS,
    build_master_tracker_projection,
    count_row_types,
    filter_tracker_rows,
)


def _resolve_credentials_path():
    """Return the path to a Google service-account JSON file, or None."""
    path = os.environ.get("GOOGLE_APPLICATION_CREDENTIALS")
    if path and os.path.isfile(path):
        return path
    path = os.environ.get("FASTJOBCRAWLER_GOOGLE_CREDENTIALS")
    if path and os.path.isfile(path):
        return path
    return None


def _build_sheets_client(credentials_path: str):
    """Construct an authorized gspread client from a service-account JSON file."""
    import gspread
    return gspread.service_account(filename=credentials_path)


def _scalar(value):
    """Coerce a value to a plain JSON-safe scalar for Sheets."""
    if value is None:
        return ""
    if isinstance(value, bool):
        return value
    return value


def _write_to_worksheet(client, spreadsheet_id: str, worksheet_name: str, records: list[dict]):
    """Write header + data rows to a worksheet, creating it if needed.

    Performs a full-refresh: clear then rewrite.
    """
    spreadsheet = client.open_by_key(spreadsheet_id)

    try:
        worksheet = spreadsheet.worksheet(worksheet_name)
    except Exception:
        worksheet = spreadsheet.add_worksheet(
            title=worksheet_name,
            rows=max(len(records) + 1, 100),
            cols=len(MASTER_TRACKER_COLUMNS),
        )

    header = list(MASTER_TRACKER_COLUMNS)
    data_rows = []
    for rec in records:
        data_rows.append([_scalar(rec.get(f)) for f in MASTER_TRACKER_COLUMNS])

    all_rows = [header] + data_rows
    worksheet.clear()
    if all_rows:
        worksheet.update(all_rows, value_input_option="RAW")


def _collect_filters(args: argparse.Namespace) -> dict:
    """Collect applied filters into a summary dict."""
    filters: dict = {}
    for name in ("company_id", "canonical_name", "status", "row_type", "limit"):
        val = getattr(args, name, None)
        if val is not None:
            filters[name] = val
    if getattr(args, "only_actionable", False):
        filters["only_actionable"] = True
    if getattr(args, "only_needs_review", False):
        filters["only_needs_review"] = True
    return filters


def handle_master_tracker_sync_sheet(args: argparse.Namespace) -> int:
    """Synchronize master tracker projection to a Google Sheets worksheet (full refresh)."""
    from app.config import load_config
    from app.db import bootstrap_from_config, connect_database

    spreadsheet_id = getattr(args, "spreadsheet_id", None)
    if not spreadsheet_id:
        print("Missing required argument: --spreadsheet-id", file=sys.stderr)
        return 2

    worksheet_name = getattr(args, "worksheet_name", None) or "master_tracker"

    credentials_path = _resolve_credentials_path()
    if not credentials_path:
        print(
            "Google credentials not found. Set GOOGLE_APPLICATION_CREDENTIALS or "
            "FASTJOBCRAWLER_GOOGLE_CREDENTIALS to a valid service-account JSON file path.",
            file=sys.stderr,
        )
        return 2

    config = load_config(args.root_dir)
    sqlite_path = bootstrap_from_config(config)
    connection = connect_database(sqlite_path)
    try:
        all_rows = build_master_tracker_projection(connection)
    finally:
        connection.close()

    filtered = filter_tracker_rows(
        all_rows,
        company_id=getattr(args, "company_id", None),
        canonical_name=getattr(args, "canonical_name", None),
        status=getattr(args, "status", None),
        row_type=getattr(args, "row_type", None),
        only_actionable=getattr(args, "only_actionable", False),
        only_needs_review=getattr(args, "only_needs_review", False),
        limit=getattr(args, "limit", None),
    )

    records = [r.to_dict() for r in filtered]

    try:
        client = _build_sheets_client(credentials_path)
        _write_to_worksheet(client, spreadsheet_id, worksheet_name, records)
    except Exception as exc:
        print(f"Google Sheets sync failed: {exc}", file=sys.stderr)
        return 2

    filters_applied = _collect_filters(args)
    row_type_counts = count_row_types(filtered)
    summary = {
        "filters_applied": filters_applied,
        "row_type_counts": row_type_counts,
        "spreadsheet_id": spreadsheet_id,
        "status": "ok",
        "synced_count": len(records),
        "worksheet_name": worksheet_name,
    }
    print(json.dumps(summary, sort_keys=True))
    return 0
