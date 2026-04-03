"""Shared Google Sheets authentication for all sync/export-sheets handlers.

Supports two methods:
1. Service account JSON (preferred for CI/automation)
   - Set GOOGLE_APPLICATION_CREDENTIALS or FASTJOBCRAWLER_GOOGLE_CREDENTIALS
2. OAuth2 desktop flow (fallback for interactive use)
   - Place OAuth client_id JSON at %APPDATA%/gspread/credentials.json (Windows)
     or ~/.config/gspread/credentials.json (Linux/Mac)
   - First run opens browser for consent and caches token
"""
from __future__ import annotations

import os
from pathlib import Path


def resolve_credentials_path() -> str | None:
    """Return the path to a Google service-account JSON file, or None."""
    path = os.environ.get("GOOGLE_APPLICATION_CREDENTIALS")
    if path and os.path.isfile(path):
        return path
    path = os.environ.get("FASTJOBCRAWLER_GOOGLE_CREDENTIALS")
    if path and os.path.isfile(path):
        return path
    return None


def build_sheets_client():
    """Build an authorized gspread client.

    Tries service-account first, falls back to OAuth2 desktop flow.
    Raises RuntimeError with a clear message if neither works.
    """
    import gspread

    sa_path = resolve_credentials_path()
    if sa_path:
        return gspread.service_account(filename=sa_path)

    # Fallback: OAuth2 desktop flow (interactive, opens browser on first run)
    # Only attempt if OAuth credentials file exists to avoid hanging in
    # non-interactive environments (CI, tests, subprocesses).
    oauth_creds = Path(_default_oauth_credentials_path())
    if oauth_creds.is_file():
        try:
            return gspread.oauth()
        except Exception:
            pass

    raise RuntimeError(
        "Google Sheets credentials not found. Either:\n"
        "  1. Set FASTJOBCRAWLER_GOOGLE_CREDENTIALS or GOOGLE_APPLICATION_CREDENTIALS\n"
        "     to a service-account JSON file path, OR\n"
        "  2. Place an OAuth client_id JSON at the gspread default location:\n"
        f"     {_default_oauth_credentials_path()}\n"
        "     and run the command interactively (browser consent required on first use)."
    )


def _default_oauth_credentials_path() -> str:
    """Return the default gspread OAuth credentials file path."""
    if os.name == "nt":
        base = Path(os.environ.get("APPDATA", Path.home()))
    else:
        base = Path.home() / ".config"
    return str(base / "gspread" / "credentials.json")
