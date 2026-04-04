"""CLI handler for creating/initializing a Google Sheets spreadsheet and syncing the master tracker."""

from __future__ import annotations

import argparse
import json
import sys

from app.cli._google_sheets_auth import build_sheets_client
from app.reporting.master_tracker import (
    MASTER_TRACKER_COLUMNS,
    build_master_tracker_projection,
)


def _write_to_worksheet(client, spreadsheet, worksheet_name: str, records: list[dict]):
    """Write header + data rows to a worksheet, creating it if needed."""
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
        row = []
        for f in MASTER_TRACKER_COLUMNS:
            v = rec.get(f)
            row.append("" if v is None else v)
        data_rows.append(row)

    all_rows = [header] + data_rows
    worksheet.clear()
    if all_rows:
        worksheet.update(all_rows, value_input_option="RAW")


def handle_init_sheet(args: argparse.Namespace) -> int:
    """Create or open a spreadsheet, sync master tracker projection to it."""
    from app.config import load_config
    from app.db import bootstrap_from_config, connect_database

    spreadsheet_id = getattr(args, "spreadsheet_id", None)
    title = getattr(args, "title", None) or "FastJobCrawler Master Tracker"
    worksheet_name = getattr(args, "worksheet_name", None) or "master_tracker"

    config = load_config(args.root_dir)
    sqlite_path = bootstrap_from_config(config)
    connection = connect_database(sqlite_path)
    try:
        all_rows = build_master_tracker_projection(connection)
    finally:
        connection.close()

    records = [r.to_dict() for r in all_rows]

    try:
        client = build_sheets_client()

        if spreadsheet_id:
            spreadsheet = client.open_by_key(spreadsheet_id)
        else:
            spreadsheet = client.create(title)

        _write_to_worksheet(client, spreadsheet, worksheet_name, records)

        summary = {
            "status": "ok",
            "spreadsheet_id": spreadsheet.id,
            "spreadsheet_url": spreadsheet.url,
            "title": spreadsheet.title,
            "worksheet_name": worksheet_name,
            "synced_count": len(records),
        }
        print(json.dumps(summary, sort_keys=True))
        return 0

    except Exception as exc:
        print(f"Google Sheets init failed: {exc}", file=sys.stderr)
        return 2
