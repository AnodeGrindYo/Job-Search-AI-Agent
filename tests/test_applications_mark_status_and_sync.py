"""Tests for applications mark-status-and-sync CLI command (INIT-0043).

All underlying handlers are mocked at the handler boundary — no live
Google Sheets API access required.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from unittest.mock import patch

from app.cli.applications.mark_status_and_sync import handle_applications_mark_status_and_sync


# ---------------------------------------------------------------------------
#  Helpers
# ---------------------------------------------------------------------------

def _ok_update_summary():
    return {
        "application_id": 10,
        "channel": None,
        "company_id": 3,
        "mode": "opening_application",
        "notes": None,
        "opening_id": 5,
        "status": "interview",
        "application_date": "2026-03-01 09:00:00+00:00",
    }


def _ok_sync_summary():
    return {
        "filters_applied": {},
        "spreadsheet_id": "sheet_abc",
        "status": "ok",
        "synced_count": 4,
        "worksheet_name": "Applications",
    }


def _make_handler_mock(exit_code, summary):
    """Return a function that prints a JSON summary and returns exit_code."""
    def handler(args):
        print(json.dumps(summary, sort_keys=True))
        return exit_code
    return handler


def _make_failing_handler(exit_code, stderr_msg=""):
    """Return a function that prints to stderr and returns exit_code."""
    def handler(args):
        import sys as _sys
        if stderr_msg:
            print(stderr_msg, file=_sys.stderr)
        return exit_code
    return handler


def _make_args(**overrides):
    """Build a minimal argparse.Namespace for the handler."""
    defaults = dict(
        root_dir=None,
        application_id=10,
        status="interview",
        spreadsheet_id="sheet_abc",
        worksheet_name=None,
        notes=None,
        channel=None,
    )
    defaults.update(overrides)
    return argparse.Namespace(**defaults)


# Patch targets
_PATCH_UPDATE = "app.cli.applications.mark_status_and_sync.update_application"
_PATCH_SYNC = "app.cli.applications.mark_status_and_sync.handle_applications_sync_sheet"


# ---------------------------------------------------------------------------
#  1. Happy path: status change + sync
# ---------------------------------------------------------------------------

class TestHappyPath(unittest.TestCase):

    @patch(_PATCH_SYNC)
    @patch(_PATCH_UPDATE)
    def test_returns_0_and_ok_json(self, mock_update, mock_sync):
        mock_update.side_effect = _make_handler_mock(0, _ok_update_summary())
        mock_sync.side_effect = _make_handler_mock(0, _ok_sync_summary())

        buf = StringIO()
        with redirect_stdout(buf):
            exit_code = handle_applications_mark_status_and_sync(_make_args())

        self.assertEqual(exit_code, 0)
        result = json.loads(buf.getvalue().strip())
        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["application_id"], 10)
        self.assertEqual(result["new_status"], "interview")
        self.assertEqual(result["spreadsheet_id"], "sheet_abc")
        self.assertEqual(result["worksheet_name"], "Applications")
        self.assertIsNotNone(result["update_summary"])
        self.assertIsNotNone(result["sync_summary"])

    @patch(_PATCH_SYNC)
    @patch(_PATCH_UPDATE)
    def test_update_receives_correct_args(self, mock_update, mock_sync):
        mock_update.side_effect = _make_handler_mock(0, _ok_update_summary())
        mock_sync.side_effect = _make_handler_mock(0, _ok_sync_summary())

        buf = StringIO()
        with redirect_stdout(buf):
            handle_applications_mark_status_and_sync(
                _make_args(application_id=42, status="sent")
            )

        update_ns = mock_update.call_args[0][0]
        self.assertEqual(update_ns.application_id, 42)
        self.assertEqual(update_ns.status, "sent")

    @patch(_PATCH_SYNC)
    @patch(_PATCH_UPDATE)
    def test_sync_receives_spreadsheet_args(self, mock_update, mock_sync):
        mock_update.side_effect = _make_handler_mock(0, _ok_update_summary())
        mock_sync.side_effect = _make_handler_mock(0, _ok_sync_summary())

        buf = StringIO()
        with redirect_stdout(buf):
            handle_applications_mark_status_and_sync(
                _make_args(spreadsheet_id="sp99", worksheet_name="MySheet")
            )

        sync_ns = mock_sync.call_args[0][0]
        self.assertEqual(sync_ns.spreadsheet_id, "sp99")
        self.assertEqual(sync_ns.worksheet_name, "MySheet")


# ---------------------------------------------------------------------------
#  2. Happy path with notes
# ---------------------------------------------------------------------------

class TestHappyPathWithNotes(unittest.TestCase):

    @patch(_PATCH_SYNC)
    @patch(_PATCH_UPDATE)
    def test_notes_forwarded_to_update(self, mock_update, mock_sync):
        mock_update.side_effect = _make_handler_mock(0, _ok_update_summary())
        mock_sync.side_effect = _make_handler_mock(0, _ok_sync_summary())

        buf = StringIO()
        with redirect_stdout(buf):
            handle_applications_mark_status_and_sync(
                _make_args(notes="Had a great first call")
            )

        update_ns = mock_update.call_args[0][0]
        self.assertEqual(update_ns.notes, "Had a great first call")


# ---------------------------------------------------------------------------
#  3. Happy path with channel
# ---------------------------------------------------------------------------

class TestHappyPathWithChannel(unittest.TestCase):

    @patch(_PATCH_SYNC)
    @patch(_PATCH_UPDATE)
    def test_channel_forwarded_to_update(self, mock_update, mock_sync):
        mock_update.side_effect = _make_handler_mock(0, _ok_update_summary())
        mock_sync.side_effect = _make_handler_mock(0, _ok_sync_summary())

        buf = StringIO()
        with redirect_stdout(buf):
            handle_applications_mark_status_and_sync(
                _make_args(channel="linkedin")
            )

        update_ns = mock_update.call_args[0][0]
        self.assertEqual(update_ns.channel, "linkedin")


# ---------------------------------------------------------------------------
#  4. Application not found
# ---------------------------------------------------------------------------

class TestApplicationNotFound(unittest.TestCase):

    @patch(_PATCH_SYNC)
    @patch(_PATCH_UPDATE)
    def test_update_returns_2_means_not_found(self, mock_update, mock_sync):
        mock_update.side_effect = _make_failing_handler(2, "Application not found: 999")

        buf = StringIO()
        with redirect_stdout(buf):
            exit_code = handle_applications_mark_status_and_sync(
                _make_args(application_id=999)
            )

        self.assertEqual(exit_code, 2)
        result = json.loads(buf.getvalue().strip())
        self.assertEqual(result["status"], "error")
        self.assertEqual(result["step_failed"], "update")
        mock_sync.assert_not_called()


# ---------------------------------------------------------------------------
#  5. Invalid status (update handler rejects)
# ---------------------------------------------------------------------------

class TestInvalidStatus(unittest.TestCase):

    @patch(_PATCH_SYNC)
    @patch(_PATCH_UPDATE)
    def test_update_failure_for_bad_status(self, mock_update, mock_sync):
        mock_update.side_effect = _make_failing_handler(1, "Error: invalid status")

        buf = StringIO()
        with redirect_stdout(buf):
            exit_code = handle_applications_mark_status_and_sync(
                _make_args(status="INVALID_GARBAGE")
            )

        self.assertEqual(exit_code, 2)
        result = json.loads(buf.getvalue().strip())
        self.assertEqual(result["status"], "error")
        self.assertEqual(result["step_failed"], "update")
        mock_sync.assert_not_called()


# ---------------------------------------------------------------------------
#  6. Update failure stops sync
# ---------------------------------------------------------------------------

class TestUpdateFailureStopsSync(unittest.TestCase):

    @patch(_PATCH_SYNC)
    @patch(_PATCH_UPDATE)
    def test_sync_never_called_on_update_error(self, mock_update, mock_sync):
        mock_update.side_effect = _make_failing_handler(1)

        buf = StringIO()
        with redirect_stdout(buf):
            exit_code = handle_applications_mark_status_and_sync(_make_args())

        self.assertEqual(exit_code, 2)
        mock_sync.assert_not_called()
        result = json.loads(buf.getvalue().strip())
        self.assertEqual(result["step_failed"], "update")
        self.assertIsNone(result["sync_summary"])


# ---------------------------------------------------------------------------
#  7. Sync failure after successful update
# ---------------------------------------------------------------------------

class TestSyncFailureAfterUpdate(unittest.TestCase):

    @patch(_PATCH_SYNC)
    @patch(_PATCH_UPDATE)
    def test_sync_failure_returns_2_with_both_summaries(self, mock_update, mock_sync):
        mock_update.side_effect = _make_handler_mock(0, _ok_update_summary())
        mock_sync.side_effect = _make_failing_handler(2, "Google Sheets sync failed")

        buf = StringIO()
        with redirect_stdout(buf):
            exit_code = handle_applications_mark_status_and_sync(_make_args())

        self.assertEqual(exit_code, 2)
        result = json.loads(buf.getvalue().strip())
        self.assertEqual(result["status"], "error")
        self.assertEqual(result["step_failed"], "sync")
        self.assertIsNotNone(result["update_summary"])


# ---------------------------------------------------------------------------
#  8. Deterministic JSON summary shape
# ---------------------------------------------------------------------------

class TestJsonSummaryShape(unittest.TestCase):

    REQUIRED_OK_KEYS = {
        "application_id", "new_status", "spreadsheet_id",
        "status", "sync_summary", "update_summary", "worksheet_name",
    }

    REQUIRED_ERROR_KEYS = REQUIRED_OK_KEYS | {"step_failed"}

    @patch(_PATCH_SYNC)
    @patch(_PATCH_UPDATE)
    def test_ok_shape(self, mock_update, mock_sync):
        mock_update.side_effect = _make_handler_mock(0, _ok_update_summary())
        mock_sync.side_effect = _make_handler_mock(0, _ok_sync_summary())

        buf = StringIO()
        with redirect_stdout(buf):
            handle_applications_mark_status_and_sync(_make_args())

        result = json.loads(buf.getvalue().strip())
        self.assertTrue(self.REQUIRED_OK_KEYS.issubset(result.keys()))
        self.assertNotIn("step_failed", result)

    @patch(_PATCH_SYNC)
    @patch(_PATCH_UPDATE)
    def test_error_shape_has_step_failed(self, mock_update, mock_sync):
        mock_update.side_effect = _make_failing_handler(2)

        buf = StringIO()
        with redirect_stdout(buf):
            handle_applications_mark_status_and_sync(_make_args())

        result = json.loads(buf.getvalue().strip())
        self.assertTrue(self.REQUIRED_ERROR_KEYS.issubset(result.keys()))

    @patch(_PATCH_SYNC)
    @patch(_PATCH_UPDATE)
    def test_json_keys_sorted(self, mock_update, mock_sync):
        mock_update.side_effect = _make_handler_mock(0, _ok_update_summary())
        mock_sync.side_effect = _make_handler_mock(0, _ok_sync_summary())

        buf = StringIO()
        with redirect_stdout(buf):
            handle_applications_mark_status_and_sync(_make_args())

        raw = buf.getvalue().strip()
        result = json.loads(raw)
        keys = list(result.keys())
        self.assertEqual(keys, sorted(keys))


# ---------------------------------------------------------------------------
#  9. CLI integration path
# ---------------------------------------------------------------------------

class TestCLIIntegration(unittest.TestCase):

    def test_subcommand_is_registered(self):
        """Verify the mark-status-and-sync subcommand is reachable via CLI."""
        env = {
            **{k: v for k, v in __import__("os").environ.items()},
            "PYTHONPATH": str(Path(__file__).parent.parent / "src"),
        }
        result = subprocess.run(
            [sys.executable, "-m", "app.cli.main",
             "applications", "mark-status-and-sync", "--help"],
            capture_output=True, text=True, env=env,
        )
        self.assertEqual(result.returncode, 0)
        self.assertIn("--application-id", result.stdout)
        self.assertIn("--status", result.stdout)
        self.assertIn("--spreadsheet-id", result.stdout)

    def test_missing_required_args_rejected(self):
        """CLI rejects invocation without required args."""
        env = {
            **{k: v for k, v in __import__("os").environ.items()},
            "PYTHONPATH": str(Path(__file__).parent.parent / "src"),
        }
        result = subprocess.run(
            [sys.executable, "-m", "app.cli.main",
             "applications", "mark-status-and-sync"],
            capture_output=True, text=True, env=env,
        )
        self.assertNotEqual(result.returncode, 0)


# ---------------------------------------------------------------------------
#  10. Default worksheet name
# ---------------------------------------------------------------------------

class TestDefaultWorksheetName(unittest.TestCase):

    @patch(_PATCH_SYNC)
    @patch(_PATCH_UPDATE)
    def test_default_worksheet_is_applications(self, mock_update, mock_sync):
        mock_update.side_effect = _make_handler_mock(0, _ok_update_summary())
        mock_sync.side_effect = _make_handler_mock(0, _ok_sync_summary())

        buf = StringIO()
        with redirect_stdout(buf):
            handle_applications_mark_status_and_sync(_make_args(worksheet_name=None))

        result = json.loads(buf.getvalue().strip())
        self.assertEqual(result["worksheet_name"], "Applications")

    @patch(_PATCH_SYNC)
    @patch(_PATCH_UPDATE)
    def test_custom_worksheet_name(self, mock_update, mock_sync):
        mock_update.side_effect = _make_handler_mock(0, _ok_update_summary())
        mock_sync.side_effect = _make_handler_mock(0, _ok_sync_summary())

        buf = StringIO()
        with redirect_stdout(buf):
            handle_applications_mark_status_and_sync(
                _make_args(worksheet_name="Pipeline")
            )

        result = json.loads(buf.getvalue().strip())
        self.assertEqual(result["worksheet_name"], "Pipeline")


if __name__ == "__main__":
    unittest.main()
