"""CLI handler for synchronizing companies to a Google Sheets worksheet."""
from __future__ import annotations

import argparse
import json
import sys

from app.cli._google_sheets_auth import build_sheets_client
from app.cli.companies._export_common import (
    EXPORT_FIELDS,
    collect_filters,
    query_companies,
    rows_to_records,
)


def _write_to_worksheet(client, spreadsheet_id: str, worksheet_name: str, records: list[dict]):
    """Write header + data rows to a worksheet, creating it if needed."""
    spreadsheet = client.open_by_key(spreadsheet_id)

    try:
        worksheet = spreadsheet.worksheet(worksheet_name)
    except Exception:
        worksheet = spreadsheet.add_worksheet(
            title=worksheet_name, rows=max(len(records) + 1, 100), cols=len(EXPORT_FIELDS),
        )

    header = list(EXPORT_FIELDS)
    data_rows = []
    for rec in records:
        data_rows.append([_scalar(rec.get(f)) for f in EXPORT_FIELDS])

    all_rows = [header] + data_rows
    worksheet.clear()
    if all_rows:
        worksheet.update(all_rows, value_input_option="RAW")


def _scalar(value):
    """Coerce a value to a plain JSON-safe scalar for Sheets."""
    if value is None:
        return ""
    if isinstance(value, bool):
        return value
    return value


def handle_companies_sync_sheet(args: argparse.Namespace) -> int:
    """Synchronize companies to a Google Sheets worksheet (full refresh)."""
    from app.config import load_config
    from app.db import bootstrap_from_config, connect_database

    spreadsheet_id = getattr(args, "spreadsheet_id", None)
    if not spreadsheet_id:
        print("Missing required argument: --spreadsheet-id", file=sys.stderr)
        return 2

    worksheet_name = getattr(args, "worksheet_name", None) or "companies"

    config = load_config(args.root_dir)
    sqlite_path = bootstrap_from_config(config)
    connection = connect_database(sqlite_path)
    try:
        rows = query_companies(connection, args)
    finally:
        connection.close()

    records = rows_to_records(rows)

    try:
        client = build_sheets_client()
        _write_to_worksheet(client, spreadsheet_id, worksheet_name, records)
    except Exception as exc:
        print(f"Google Sheets sync failed: {exc}", file=sys.stderr)
        return 2

    filters_applied = collect_filters(args)
    summary = {
        "filters_applied": filters_applied,
        "spreadsheet_id": spreadsheet_id,
        "status": "ok",
        "synced_count": len(records),
        "worksheet_name": worksheet_name,
    }
    print(json.dumps(summary, sort_keys=True))
    return 0
