"""Tests for the reporting init-sheet CLI handler.

All Google Sheets interactions are mocked — no live API access required.
"""
import argparse
import io
import json
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

from app.config import load_config
from app.db import bootstrap_from_config


class InitSheetUnitTests(unittest.TestCase):
    """In-process tests with mocked gspread boundary."""

    def setUp(self):
        self.root_dir = Path(tempfile.mkdtemp(prefix="fjc_test_init_sheet_")).resolve()
        config = load_config(self.root_dir)
        self.sqlite_path = config.database.sqlite_path
        bootstrap_from_config(config)

        self.creds_path = os.path.join(str(self.root_dir), "fake_sa.json")
        with open(self.creds_path, "w") as f:
            json.dump({"type": "service_account"}, f)

        self.captured_writes = {}

    def tearDown(self):
        shutil.rmtree(self.root_dir)

    def _make_mock_client(self, create_new=False):
        """Build a mock gspread client."""
        mock_worksheet = MagicMock()
        mock_worksheet.clear = MagicMock()

        def capture_update(rows, **kwargs):
            self.captured_writes["rows"] = rows
            self.captured_writes["kwargs"] = kwargs
        mock_worksheet.update = MagicMock(side_effect=capture_update)

        mock_spreadsheet = MagicMock()
        mock_spreadsheet.id = "new_sheet_id_456" if create_new else "existing_id_123"
        mock_spreadsheet.url = f"https://docs.google.com/spreadsheets/d/{mock_spreadsheet.id}"
        mock_spreadsheet.title = "FastJobCrawler Master Tracker"
        mock_spreadsheet.worksheet = MagicMock(return_value=mock_worksheet)

        mock_client = MagicMock()
        mock_client.open_by_key = MagicMock(return_value=mock_spreadsheet)
        mock_client.create = MagicMock(return_value=mock_spreadsheet)

        return mock_client, mock_spreadsheet, mock_worksheet

    def _run_handler(self, spreadsheet_id=None, title=None, worksheet_name=None,
                     create_new=False):
        """Run the handler in-process with mocked gspread."""
        from app.cli.init_sheet import handle_init_sheet

        mock_client, mock_spreadsheet, mock_worksheet = self._make_mock_client(
            create_new=create_new,
        )

        ns = argparse.Namespace(
            root_dir=self.root_dir,
            spreadsheet_id=spreadsheet_id,
            title=title,
            worksheet_name=worksheet_name,
        )

        with patch.dict(os.environ, {"GOOGLE_APPLICATION_CREDENTIALS": self.creds_path}):
            with patch(
                "app.cli.init_sheet.build_sheets_client",
                return_value=mock_client,
            ):
                captured_stdout = io.StringIO()
                old_stdout = sys.stdout
                sys.stdout = captured_stdout
                try:
                    rc = handle_init_sheet(ns)
                finally:
                    sys.stdout = old_stdout

        return rc, captured_stdout.getvalue(), mock_client, mock_spreadsheet, mock_worksheet

    def test_creates_new_spreadsheet_when_no_id(self):
        rc, stdout, client, spreadsheet, _ = self._run_handler(create_new=True)
        self.assertEqual(rc, 0)
        client.create.assert_called_once()

    def test_opens_existing_spreadsheet_by_id(self):
        rc, stdout, client, spreadsheet, _ = self._run_handler(
            spreadsheet_id="existing_id_123",
        )
        self.assertEqual(rc, 0)
        client.open_by_key.assert_called_once_with("existing_id_123")
        client.create.assert_not_called()

    def test_output_json_has_status_ok(self):
        rc, stdout, _, _, _ = self._run_handler(spreadsheet_id="test_id")
        self.assertEqual(rc, 0)
        data = json.loads(stdout.strip())
        self.assertEqual(data["status"], "ok")

    def test_output_json_has_spreadsheet_id(self):
        rc, stdout, _, _, _ = self._run_handler(spreadsheet_id="test_id")
        data = json.loads(stdout.strip())
        self.assertIn("spreadsheet_id", data)

    def test_output_json_has_spreadsheet_url(self):
        rc, stdout, _, _, _ = self._run_handler(spreadsheet_id="test_id")
        data = json.loads(stdout.strip())
        self.assertIn("spreadsheet_url", data)

    def test_output_json_has_synced_count(self):
        rc, stdout, _, _, _ = self._run_handler(spreadsheet_id="test_id")
        data = json.loads(stdout.strip())
        self.assertIn("synced_count", data)
        self.assertIsInstance(data["synced_count"], int)

    def test_default_worksheet_name(self):
        rc, stdout, _, _, _ = self._run_handler(spreadsheet_id="test_id")
        data = json.loads(stdout.strip())
        self.assertEqual(data["worksheet_name"], "master_tracker")

    def test_custom_worksheet_name(self):
        rc, stdout, _, _, _ = self._run_handler(
            spreadsheet_id="test_id",
            worksheet_name="my_sheet",
        )
        data = json.loads(stdout.strip())
        self.assertEqual(data["worksheet_name"], "my_sheet")

    def test_writes_header_row(self):
        from app.reporting.master_tracker import MASTER_TRACKER_COLUMNS
        rc, _, _, _, worksheet = self._run_handler(spreadsheet_id="test_id")
        self.assertEqual(rc, 0)
        written_rows = self.captured_writes.get("rows", [])
        self.assertGreater(len(written_rows), 0)
        self.assertEqual(written_rows[0], list(MASTER_TRACKER_COLUMNS))

    def test_google_error_returns_exit_2(self):
        from app.cli.init_sheet import handle_init_sheet

        mock_client = MagicMock()
        mock_client.open_by_key = MagicMock(side_effect=Exception("API error"))

        ns = argparse.Namespace(
            root_dir=self.root_dir,
            spreadsheet_id="bad_id",
            title=None,
            worksheet_name=None,
        )

        with patch.dict(os.environ, {"GOOGLE_APPLICATION_CREDENTIALS": self.creds_path}):
            with patch(
                "app.cli.init_sheet.build_sheets_client",
                return_value=mock_client,
            ):
                captured_stderr = io.StringIO()
                old_stderr = sys.stderr
                sys.stderr = captured_stderr
                try:
                    rc = handle_init_sheet(ns)
                finally:
                    sys.stderr = old_stderr

        self.assertEqual(rc, 2)


if __name__ == "__main__":
    unittest.main()
