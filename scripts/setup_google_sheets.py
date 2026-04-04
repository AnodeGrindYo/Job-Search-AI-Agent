#!/usr/bin/env python3
"""Create the FastJobCrawler Google Spreadsheet with pre-built worksheets.

Usage:
    python scripts/setup_google_sheets.py

Pre-requisites (one-time Google Cloud setup):
1. Go to https://console.cloud.google.com/
2. Create a project (or reuse one)
3. Enable these two APIs:
   - Google Sheets API: https://console.cloud.google.com/apis/library/sheets.googleapis.com
   - Google Drive API:  https://console.cloud.google.com/apis/library/drive.googleapis.com
4. Set up credentials (pick ONE):
   a) Service account (recommended for automation):
      - Create a service account, download the JSON key
      - Set env var: FASTJOBCRAWLER_GOOGLE_CREDENTIALS=path/to/key.json
   b) OAuth2 desktop (interactive, opens browser):
      - Create OAuth 2.0 Client ID (Desktop app)
      - Download the JSON and place it at:
        Windows: %APPDATA%/gspread/credentials.json
        Linux:   ~/.config/gspread/credentials.json
      - First run opens a browser for consent

This script creates a spreadsheet with worksheets:
  master_tracker, openings, applications, companies
and prints the spreadsheet ID + URL to use with the autopilot.
"""
from __future__ import annotations

import sys
from pathlib import Path

# Ensure src/ is importable
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from app.cli._google_sheets_auth import build_sheets_client


SPREADSHEET_TITLE = "FastJobCrawler - Job Search Tracker"
WORKSHEETS = ["master_tracker", "openings", "applications", "companies"]


def main() -> int:
    print("Authenticating with Google Sheets...")
    try:
        client = build_sheets_client()
    except RuntimeError as exc:
        print(f"\nERROR: {exc}", file=sys.stderr)
        return 1

    print(f"Auth OK ({type(client).__name__})")

    # Create spreadsheet via the Sheets API (works with both auth methods)
    body = {
        "properties": {"title": SPREADSHEET_TITLE},
        "sheets": [{"properties": {"title": name}} for name in WORKSHEETS],
    }

    print(f"Creating spreadsheet '{SPREADSHEET_TITLE}'...")
    try:
        response = client.http_client.request(
            "post",
            "https://sheets.googleapis.com/v4/spreadsheets",
            json=body,
        )
        data = response.json()
    except Exception as exc:
        print(f"\nERROR creating spreadsheet: {exc}", file=sys.stderr)
        print(
            "\nMake sure you have enabled the Google Sheets API and Google Drive API "
            "for your Google Cloud project. See the instructions at the top of this script.",
            file=sys.stderr,
        )
        return 1

    spreadsheet_id = data["spreadsheetId"]
    url = f"https://docs.google.com/spreadsheets/d/{spreadsheet_id}"

    print()
    print("=" * 60)
    print("  Spreadsheet created successfully!")
    print(f"  Title: {SPREADSHEET_TITLE}")
    print(f"  Worksheets: {', '.join(WORKSHEETS)}")
    print()
    print(f"  SPREADSHEET_ID={spreadsheet_id}")
    print(f"  URL: {url}")
    print("=" * 60)
    print()
    print("Use this ID with the autopilot:")
    print(f"  fastjobcrawler workflow autopilot --spreadsheet-id {spreadsheet_id}")
    print()
    print("Or save it for reuse:")
    print(f'  $env:FASTJOBCRAWLER_SPREADSHEET_ID="{spreadsheet_id}"')
    return 0


if __name__ == "__main__":
    sys.exit(main())
