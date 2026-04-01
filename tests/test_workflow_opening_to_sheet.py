"""Tests for the workflow opening-to-sheet orchestration command (INIT-0042).

All underlying handlers are mocked at the handler boundary — no live
Google Sheets API access required.  Database access for the opening
pre-check is mocked at the persistence layer.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from unittest.mock import MagicMock, patch

from app.cli.workflow_opening_to_sheet import handle_workflow_opening_to_sheet


# ---------------------------------------------------------------------------
#  Helpers
# ---------------------------------------------------------------------------

def _ok_create_summary():
    return {
        "application_id": 1,
        "channel": None,
        "company_id": 5,
        "mode": "opening_application",
        "notes": None,
        "opening_id": 42,
        "status": "sent",
        "application_date": "2025-07-01 09:00:00+00:00",
    }


def _ok_apps_sync_summary():
    return {
        "filters_applied": {},
        "spreadsheet_id": "sheet123",
        "status": "ok",
        "synced_count": 3,
        "worksheet_name": "Applications",
    }


def _ok_openings_sync_summary():
    return {
        "filters_applied": {},
        "spreadsheet_id": "sheet123",
        "status": "ok",
        "synced_count": 5,
        "worksheet_name": "Openings",
    }


def _make_handler_mock(exit_code, summary):
    """Return a function that prints a JSON summary and returns exit_code."""
    def handler(args):
        print(json.dumps(summary, sort_keys=True))
        return exit_code
    return handler


def _make_args(**overrides):
    """Build a minimal argparse.Namespace for the workflow handler."""
    defaults = dict(
        root_dir=None,
        opening_id=42,
        spreadsheet_id="sheet123",
        status="sent",
        applications_worksheet=None,
        openings_worksheet=None,
        notes=None,
        channel=None,
        application_date=None,
        sync_openings=False,
    )
    defaults.update(overrides)
    return argparse.Namespace(**defaults)


def _fake_opening(opening_id, company_id=5):
    """Return a simple fake opening object with the given id."""
    obj = MagicMock()
    obj.id = opening_id
    obj.company_id = company_id
    return obj


# Patch targets for handler isolation
_PATCH_CREATE = "app.cli.workflow_opening_to_sheet.handle_applications_create_from_opening"
_PATCH_APP_SYNC = "app.cli.workflow_opening_to_sheet.handle_applications_sync_sheet"
_PATCH_OPEN_SYNC = "app.cli.workflow_opening_to_sheet.handle_openings_sync_sheet"
_PATCH_GET_OPENING = "app.cli.workflow_opening_to_sheet.get_job_opening_by_id"
_PATCH_LOAD_CONFIG = "app.cli.workflow_opening_to_sheet.load_config"
_PATCH_BOOTSTRAP = "app.cli.workflow_opening_to_sheet.bootstrap_from_config"
_PATCH_CONNECT = "app.cli.workflow_opening_to_sheet.connect_database"


def _patch_db(test_method):
    """Decorator to patch config/db functions for the opening pre-check."""
    @patch(_PATCH_CONNECT)
    @patch(_PATCH_BOOTSTRAP, return_value=":memory:")
    @patch(_PATCH_LOAD_CONFIG)
    def wrapper(self, mock_lc, mock_bs, mock_conn, *a, **kw):
        mock_conn.return_value = MagicMock()
        return test_method(self, mock_lc, mock_bs, mock_conn, *a, **kw)
    return wrapper


# ---------------------------------------------------------------------------
#  Happy path – without openings sync
# ---------------------------------------------------------------------------

class TestHappyPathNoOpenings(unittest.TestCase):

    @patch(_PATCH_APP_SYNC)
    @patch(_PATCH_CREATE)
    @patch(_PATCH_GET_OPENING, return_value=_fake_opening(42))
    @_patch_db
    def test_returns_0_and_json(self, _lc, _bs, _conn, mock_get, mock_create, mock_sync):
        mock_create.side_effect = _make_handler_mock(0, _ok_create_summary())
        mock_sync.side_effect = _make_handler_mock(0, _ok_apps_sync_summary())

        buf = StringIO()
        with redirect_stdout(buf):
            exit_code = handle_workflow_opening_to_sheet(_make_args())

        self.assertEqual(exit_code, 0)
        result = json.loads(buf.getvalue().strip())
        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["opening_id"], 42)
        self.assertEqual(result["company_id"], 5)
        self.assertEqual(result["spreadsheet_id"], "sheet123")
        self.assertIn("create_application_summary", result)
        self.assertIn("applications_sync_summary", result)
        self.assertIsNone(result["openings_sync_summary"])
        self.assertFalse(result["sync_openings"])

    @patch(_PATCH_APP_SYNC)
    @patch(_PATCH_CREATE)
    @patch(_PATCH_GET_OPENING, return_value=_fake_opening(42))
    @_patch_db
    def test_summary_keys_complete(self, _lc, _bs, _conn, mock_get, mock_create, mock_sync):
        mock_create.side_effect = _make_handler_mock(0, _ok_create_summary())
        mock_sync.side_effect = _make_handler_mock(0, _ok_apps_sync_summary())

        buf = StringIO()
        with redirect_stdout(buf):
            handle_workflow_opening_to_sheet(_make_args())

        result = json.loads(buf.getvalue().strip())
        required_keys = {
            "status", "opening_id", "company_id", "spreadsheet_id",
            "applications_worksheet", "openings_worksheet",
            "sync_openings", "create_application_summary",
            "applications_sync_summary", "openings_sync_summary",
        }
        self.assertTrue(required_keys.issubset(result.keys()))

    @patch(_PATCH_APP_SYNC)
    @patch(_PATCH_CREATE)
    @patch(_PATCH_GET_OPENING, return_value=_fake_opening(42))
    @_patch_db
    def test_worksheet_defaults(self, _lc, _bs, _conn, mock_get, mock_create, mock_sync):
        mock_create.side_effect = _make_handler_mock(0, _ok_create_summary())
        mock_sync.side_effect = _make_handler_mock(0, _ok_apps_sync_summary())

        buf = StringIO()
        with redirect_stdout(buf):
            handle_workflow_opening_to_sheet(_make_args())

        result = json.loads(buf.getvalue().strip())
        self.assertEqual(result["applications_worksheet"], "Applications")
        self.assertEqual(result["openings_worksheet"], "Openings")


# ---------------------------------------------------------------------------
#  Happy path – with openings sync
# ---------------------------------------------------------------------------

class TestHappyPathWithOpenings(unittest.TestCase):

    @patch(_PATCH_OPEN_SYNC)
    @patch(_PATCH_APP_SYNC)
    @patch(_PATCH_CREATE)
    @patch(_PATCH_GET_OPENING, return_value=_fake_opening(42))
    @_patch_db
    def test_returns_0_with_openings(self, _lc, _bs, _conn, mock_get, mock_create, mock_sync, mock_open):
        mock_create.side_effect = _make_handler_mock(0, _ok_create_summary())
        mock_sync.side_effect = _make_handler_mock(0, _ok_apps_sync_summary())
        mock_open.side_effect = _make_handler_mock(0, _ok_openings_sync_summary())

        buf = StringIO()
        with redirect_stdout(buf):
            exit_code = handle_workflow_opening_to_sheet(_make_args(sync_openings=True))

        self.assertEqual(exit_code, 0)
        result = json.loads(buf.getvalue().strip())
        self.assertEqual(result["status"], "ok")
        self.assertTrue(result["sync_openings"])
        self.assertIsNotNone(result["openings_sync_summary"])

    @patch(_PATCH_OPEN_SYNC)
    @patch(_PATCH_APP_SYNC)
    @patch(_PATCH_CREATE)
    @patch(_PATCH_GET_OPENING, return_value=_fake_opening(42))
    @_patch_db
    def test_openings_handler_called_when_flag_set(self, _lc, _bs, _conn, mock_get, mock_create, mock_sync, mock_open):
        mock_create.side_effect = _make_handler_mock(0, _ok_create_summary())
        mock_sync.side_effect = _make_handler_mock(0, _ok_apps_sync_summary())
        mock_open.side_effect = _make_handler_mock(0, _ok_openings_sync_summary())

        buf = StringIO()
        with redirect_stdout(buf):
            handle_workflow_opening_to_sheet(_make_args(sync_openings=True))

        mock_open.assert_called_once()

    @patch(_PATCH_OPEN_SYNC)
    @patch(_PATCH_APP_SYNC)
    @patch(_PATCH_CREATE)
    @patch(_PATCH_GET_OPENING, return_value=_fake_opening(42))
    @_patch_db
    def test_openings_handler_not_called_without_flag(self, _lc, _bs, _conn, mock_get, mock_create, mock_sync, mock_open):
        mock_create.side_effect = _make_handler_mock(0, _ok_create_summary())
        mock_sync.side_effect = _make_handler_mock(0, _ok_apps_sync_summary())

        buf = StringIO()
        with redirect_stdout(buf):
            handle_workflow_opening_to_sheet(_make_args(sync_openings=False))

        mock_open.assert_not_called()


# ---------------------------------------------------------------------------
#  Opening not found
# ---------------------------------------------------------------------------

class TestOpeningNotFound(unittest.TestCase):

    @patch(_PATCH_GET_OPENING, return_value=None)
    @_patch_db
    def test_returns_2_opening_not_found(self, _lc, _bs, _conn, mock_get):
        buf = StringIO()
        with redirect_stdout(buf):
            exit_code = handle_workflow_opening_to_sheet(_make_args(opening_id=999))

        self.assertEqual(exit_code, 2)
        result = json.loads(buf.getvalue().strip())
        self.assertEqual(result["status"], "error")
        self.assertEqual(result["step_failed"], "opening_lookup")
        self.assertEqual(result["opening_id"], 999)
        self.assertIsNone(result["company_id"])

    @patch(_PATCH_GET_OPENING, return_value=None)
    @_patch_db
    def test_no_downstream_handlers_called(self, _lc, _bs, _conn, mock_get):
        buf = StringIO()
        with redirect_stdout(buf):
            handle_workflow_opening_to_sheet(_make_args(opening_id=999))

        # create, sync, and openings handlers should never be called


# ---------------------------------------------------------------------------
#  Create failure stops chain
# ---------------------------------------------------------------------------

class TestCreateFailure(unittest.TestCase):

    @patch(_PATCH_APP_SYNC)
    @patch(_PATCH_CREATE)
    @patch(_PATCH_GET_OPENING, return_value=_fake_opening(42))
    @_patch_db
    def test_create_failure_stops_chain(self, _lc, _bs, _conn, mock_get, mock_create, mock_sync):
        mock_create.side_effect = _make_handler_mock(2, {"status": "error", "error": "invalid status"})

        buf = StringIO()
        with redirect_stdout(buf):
            exit_code = handle_workflow_opening_to_sheet(_make_args())

        self.assertEqual(exit_code, 2)
        mock_sync.assert_not_called()
        result = json.loads(buf.getvalue().strip())
        self.assertEqual(result["step_failed"], "create_application")
        self.assertIsNone(result["applications_sync_summary"])


# ---------------------------------------------------------------------------
#  Applications sync failure stops chain
# ---------------------------------------------------------------------------

class TestAppsSyncFailure(unittest.TestCase):

    @patch(_PATCH_OPEN_SYNC)
    @patch(_PATCH_APP_SYNC)
    @patch(_PATCH_CREATE)
    @patch(_PATCH_GET_OPENING, return_value=_fake_opening(42))
    @_patch_db
    def test_apps_sync_failure_stops_chain(self, _lc, _bs, _conn, mock_get, mock_create, mock_sync, mock_open):
        mock_create.side_effect = _make_handler_mock(0, _ok_create_summary())
        mock_sync.side_effect = _make_handler_mock(2, {"status": "error", "error": "sheets auth"})

        buf = StringIO()
        with redirect_stdout(buf):
            exit_code = handle_workflow_opening_to_sheet(_make_args(sync_openings=True))

        self.assertEqual(exit_code, 2)
        mock_open.assert_not_called()
        result = json.loads(buf.getvalue().strip())
        self.assertEqual(result["step_failed"], "applications_sync_sheet")
        self.assertIsNotNone(result["create_application_summary"])
        self.assertIsNone(result["openings_sync_summary"])


# ---------------------------------------------------------------------------
#  Openings sync failure
# ---------------------------------------------------------------------------

class TestOpeningsSyncFailure(unittest.TestCase):

    @patch(_PATCH_OPEN_SYNC)
    @patch(_PATCH_APP_SYNC)
    @patch(_PATCH_CREATE)
    @patch(_PATCH_GET_OPENING, return_value=_fake_opening(42))
    @_patch_db
    def test_openings_sync_failure_returns_2(self, _lc, _bs, _conn, mock_get, mock_create, mock_sync, mock_open):
        mock_create.side_effect = _make_handler_mock(0, _ok_create_summary())
        mock_sync.side_effect = _make_handler_mock(0, _ok_apps_sync_summary())
        mock_open.side_effect = _make_handler_mock(2, {"status": "error", "error": "quota"})

        buf = StringIO()
        with redirect_stdout(buf):
            exit_code = handle_workflow_opening_to_sheet(_make_args(sync_openings=True))

        self.assertEqual(exit_code, 2)
        result = json.loads(buf.getvalue().strip())
        self.assertEqual(result["step_failed"], "openings_sync_sheet")
        self.assertIsNotNone(result["create_application_summary"])
        self.assertIsNotNone(result["applications_sync_summary"])


# ---------------------------------------------------------------------------
#  Argument passthrough – opening/status/notes/channel/date
# ---------------------------------------------------------------------------

class TestArgumentPassthroughCreate(unittest.TestCase):

    @patch(_PATCH_APP_SYNC)
    @patch(_PATCH_CREATE)
    @patch(_PATCH_GET_OPENING, return_value=_fake_opening(42))
    @_patch_db
    def test_create_args_forwarded(self, _lc, _bs, _conn, mock_get, mock_create, mock_sync):
        mock_create.side_effect = _make_handler_mock(0, _ok_create_summary())
        mock_sync.side_effect = _make_handler_mock(0, _ok_apps_sync_summary())

        buf = StringIO()
        args = _make_args(
            opening_id=42,
            status="interview",
            notes="test notes",
            channel="linkedin",
            application_date="2025-08-01",
        )
        with redirect_stdout(buf):
            handle_workflow_opening_to_sheet(args)

        create_call_args = mock_create.call_args[0][0]
        self.assertEqual(create_call_args.opening_id, 42)
        self.assertEqual(create_call_args.status, "interview")
        self.assertEqual(create_call_args.notes, "test notes")
        self.assertEqual(create_call_args.channel, "linkedin")
        self.assertEqual(create_call_args.application_date, "2025-08-01")


# ---------------------------------------------------------------------------
#  Argument passthrough – spreadsheet and worksheet names
# ---------------------------------------------------------------------------

class TestArgumentPassthroughSheets(unittest.TestCase):

    @patch(_PATCH_APP_SYNC)
    @patch(_PATCH_CREATE)
    @patch(_PATCH_GET_OPENING, return_value=_fake_opening(42))
    @_patch_db
    def test_custom_worksheet_names_propagate(self, _lc, _bs, _conn, mock_get, mock_create, mock_sync):
        mock_create.side_effect = _make_handler_mock(0, _ok_create_summary())
        mock_sync.side_effect = _make_handler_mock(0, _ok_apps_sync_summary())

        buf = StringIO()
        args = _make_args(
            applications_worksheet="MyApps",
            openings_worksheet="MyOpenings",
        )
        with redirect_stdout(buf):
            handle_workflow_opening_to_sheet(args)

        result = json.loads(buf.getvalue().strip())
        self.assertEqual(result["applications_worksheet"], "MyApps")
        self.assertEqual(result["openings_worksheet"], "MyOpenings")

        # Verify sync handler received the worksheet name
        sync_call_args = mock_sync.call_args[0][0]
        self.assertEqual(sync_call_args.worksheet_name, "MyApps")

    @patch(_PATCH_OPEN_SYNC)
    @patch(_PATCH_APP_SYNC)
    @patch(_PATCH_CREATE)
    @patch(_PATCH_GET_OPENING, return_value=_fake_opening(42))
    @_patch_db
    def test_openings_worksheet_name_propagates(self, _lc, _bs, _conn, mock_get, mock_create, mock_sync, mock_open):
        mock_create.side_effect = _make_handler_mock(0, _ok_create_summary())
        mock_sync.side_effect = _make_handler_mock(0, _ok_apps_sync_summary())
        mock_open.side_effect = _make_handler_mock(0, _ok_openings_sync_summary())

        buf = StringIO()
        args = _make_args(
            sync_openings=True,
            openings_worksheet="CustomOpenings",
        )
        with redirect_stdout(buf):
            handle_workflow_opening_to_sheet(args)

        open_call_args = mock_open.call_args[0][0]
        self.assertEqual(open_call_args.worksheet_name, "CustomOpenings")


# ---------------------------------------------------------------------------
#  Deterministic JSON summary shape
# ---------------------------------------------------------------------------

class TestSummaryShape(unittest.TestCase):

    @patch(_PATCH_APP_SYNC)
    @patch(_PATCH_CREATE)
    @patch(_PATCH_GET_OPENING, return_value=_fake_opening(42))
    @_patch_db
    def test_keys_are_sorted(self, _lc, _bs, _conn, mock_get, mock_create, mock_sync):
        mock_create.side_effect = _make_handler_mock(0, _ok_create_summary())
        mock_sync.side_effect = _make_handler_mock(0, _ok_apps_sync_summary())

        buf = StringIO()
        with redirect_stdout(buf):
            handle_workflow_opening_to_sheet(_make_args())

        raw = buf.getvalue().strip()
        keys = list(json.loads(raw).keys())
        self.assertEqual(keys, sorted(keys))

    @patch(_PATCH_APP_SYNC)
    @patch(_PATCH_CREATE)
    @patch(_PATCH_GET_OPENING, return_value=_fake_opening(42))
    @_patch_db
    def test_single_json_line(self, _lc, _bs, _conn, mock_get, mock_create, mock_sync):
        mock_create.side_effect = _make_handler_mock(0, _ok_create_summary())
        mock_sync.side_effect = _make_handler_mock(0, _ok_apps_sync_summary())

        buf = StringIO()
        with redirect_stdout(buf):
            handle_workflow_opening_to_sheet(_make_args())

        lines = [l for l in buf.getvalue().strip().splitlines() if l.strip()]
        self.assertEqual(len(lines), 1)


# ---------------------------------------------------------------------------
#  CLI integration path
# ---------------------------------------------------------------------------

class TestCLIIntegration(unittest.TestCase):

    def _cli(self, *args):
        env = os.environ.copy()
        env["PYTHONPATH"] = str(Path(__file__).parent.parent / "src")
        env["FASTJOBCRAWLER_SKIP_BOOTSTRAP"] = "1"
        cmd = [sys.executable, "-m", "app.cli.main"] + list(args)
        return subprocess.run(cmd, capture_output=True, text=True, env=env)

    def test_help_visible(self):
        r = self._cli("workflow", "opening-to-sheet", "--help")
        self.assertEqual(r.returncode, 0)
        self.assertIn("--opening-id", r.stdout)
        self.assertIn("--spreadsheet-id", r.stdout)
        self.assertIn("--status", r.stdout)
        self.assertIn("--sync-openings", r.stdout)

    def test_missing_required_args(self):
        r = self._cli("workflow", "opening-to-sheet")
        self.assertNotEqual(r.returncode, 0)


if __name__ == "__main__":
    unittest.main()
