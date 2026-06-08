"""Tests for the applications export-sheets CLI command.

All Google Sheets interactions are mocked — no live API access required.
"""
import json
import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

from app.config import load_config
from app.db import bootstrap_from_config


class ApplicationsExportSheetsCLITests(unittest.TestCase):
    """Subprocess-based tests for the export-sheets CLI surface."""

    def setUp(self):
        self.root_dir = Path(tempfile.mkdtemp(prefix="fjc_test_exp_sheets_")).resolve()
        config = load_config(self.root_dir)
        self.sqlite_path = config.database.sqlite_path
        bootstrap_from_config(config)
        self.env = os.environ.copy()
        self.env["PYTHONPATH"] = str(Path(__file__).parent.parent / "src")
        self.env["FASTJOBCRAWLER_SKIP_BOOTSTRAP"] = "1"
        # Remove any real credentials to keep tests isolated
        self.env.pop("GOOGLE_APPLICATION_CREDENTIALS", None)
        self.env.pop("FASTJOBCRAWLER_GOOGLE_CREDENTIALS", None)
        # Preserve user site-packages when APPDATA is overridden for gspread isolation.
        # On Windows, Python derives the user site-packages path from APPDATA. Overriding
        # APPDATA without setting PYTHONUSERBASE causes user-installed packages (e.g. bs4)
        # to be silently dropped from sys.path in the subprocess.
        real_appdata = os.environ.get("APPDATA", "")
        if real_appdata:
            self.env["PYTHONUSERBASE"] = os.path.join(real_appdata, "Python")
        # Isolate OAuth cache so build_sheets_client cannot find cached tokens
        self.env["APPDATA"] = str(self.root_dir)
        # Prevent stale DB path from other tests contaminating the subprocess env
        self.env.pop("FASTJOBCRAWLER_DB_PATH", None)
        self.env.pop("FASTJOBCRAWLER_SQLITE_PATH", None)

    def tearDown(self):
        shutil.rmtree(self.root_dir)

    def _conn(self):
        return sqlite3.connect(self.sqlite_path)

    def run_cli(self, args):
        cmd = [
            sys.executable, "-m", "app.cli.main",
            "--root-dir", str(self.root_dir),
            "applications", "export-sheets",
            *args,
        ]
        return subprocess.run(cmd, capture_output=True, text=True, env=self.env)

    # --- Missing arguments / credentials ---

    def test_missing_spreadsheet_id_rejected(self):
        """CLI rejects invocation without --spreadsheet-id."""
        result = self.run_cli([])
        self.assertNotEqual(result.returncode, 0)

    def test_missing_credentials_returns_exit_code_2(self):
        """Exit code 2 when no Google credentials file is configured."""
        result = self.run_cli(["--spreadsheet-id", "abc123", "--confirm-external-write"])
        self.assertEqual(result.returncode, 2)
        self.assertIn("credentials", result.stderr.lower())


class ApplicationsExportSheetsUnitTests(unittest.TestCase):
    """In-process tests with mocked gspread boundary."""

    def setUp(self):
        self.root_dir = Path(tempfile.mkdtemp(prefix="fjc_test_exp_sheets_u_")).resolve()
        config = load_config(self.root_dir)
        self.sqlite_path = config.database.sqlite_path
        bootstrap_from_config(config)

        # Fake credentials file
        self.creds_path = os.path.join(str(self.root_dir), "fake_sa.json")
        with open(self.creds_path, "w") as f:
            json.dump({"type": "service_account"}, f)

        # Store captured writes for assertions
        self.captured_writes = {}

    def tearDown(self):
        shutil.rmtree(self.root_dir)

    def _conn(self):
        return sqlite3.connect(self.sqlite_path)

    def _seed_company(self, company_id=1, name="TestCo"):
        conn = self._conn()
        now = "2026-01-01 00:00:00"
        conn.execute(
            "INSERT OR IGNORE INTO companies "
            "(id, name, canonical_name, has_toulouse_presence, spontaneous_application_possible, created_at, updated_at) "
            "VALUES (?, ?, ?, 0, 0, ?, ?)",
            (company_id, name, f"co_{company_id}", now, now),
        )
        conn.commit()
        conn.close()

    def _seed_opening(self, opening_id=1, company_id=1, title="Dev Python",
                      posting_url="https://example.com/job/1", canonical_url=None):
        conn = self._conn()
        now = "2026-01-01 00:00:00"
        conn.execute(
            "INSERT OR IGNORE INTO job_openings "
            "(id, company_id, raw_title, posting_url, canonical_url, status, created_at, updated_at) "
            "VALUES (?, ?, ?, ?, ?, 'active', ?, ?)",
            (opening_id, company_id, title, posting_url, canonical_url, now, now),
        )
        conn.commit()
        conn.close()

    def _seed_application(self, app_id=None, company_id=1, opening_id=None,
                          status="sent", applied_at="2026-03-15",
                          application_type="opening_application", notes=None):
        conn = self._conn()
        conn.execute(
            "INSERT INTO applications "
            "(id, company_id, job_opening_id, applied_at, application_type, status, notes) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (app_id, company_id, opening_id, applied_at, application_type, status, notes),
        )
        conn.commit()
        conn.close()

    def _make_mock_client(self, worksheet_exists=True):
        """Build a mock gspread client that captures written data."""
        mock_worksheet = MagicMock()
        mock_worksheet.clear = MagicMock()

        def capture_update(rows, **kwargs):
            self.captured_writes["rows"] = rows
            self.captured_writes["kwargs"] = kwargs
        mock_worksheet.update = MagicMock(side_effect=capture_update)

        mock_spreadsheet = MagicMock()
        if worksheet_exists:
            mock_spreadsheet.worksheet = MagicMock(return_value=mock_worksheet)
        else:
            mock_spreadsheet.worksheet = MagicMock(side_effect=Exception("not found"))
            mock_spreadsheet.add_worksheet = MagicMock(return_value=mock_worksheet)

        mock_client = MagicMock()
        mock_client.open_by_key = MagicMock(return_value=mock_spreadsheet)

        return mock_client, mock_spreadsheet, mock_worksheet

    def _run_handler(self, extra_args=None, worksheet_exists=True):
        """Run the handler in-process with mocked gspread."""
        import argparse
        from app.cli.applications.export_sheets import handle_applications_export_sheets

        mock_client, mock_spreadsheet, mock_worksheet = self._make_mock_client(
            worksheet_exists=worksheet_exists,
        )

        ns = argparse.Namespace(
            root_dir=self.root_dir,
            spreadsheet_id="test_spreadsheet_123",
            worksheet_name=None,
            status=None,
            company_id=None,
            opening_id=None,
            limit=None,
        )
        if extra_args:
            for k, v in extra_args.items():
                setattr(ns, k, v)

        with patch.dict(os.environ, {"GOOGLE_APPLICATION_CREDENTIALS": self.creds_path}):
            with patch(
                "app.cli.applications.export_sheets.build_sheets_client",
                return_value=mock_client,
            ):
                import io
                captured_stdout = io.StringIO()
                old_stdout = sys.stdout
                sys.stdout = captured_stdout
                try:
                    rc = handle_applications_export_sheets(ns)
                finally:
                    sys.stdout = old_stdout

        return rc, captured_stdout.getvalue(), mock_client, mock_spreadsheet, mock_worksheet

    # --- Empty table ---

    def test_export_empty_table_writes_header_only(self):
        rc, stdout, _, _, _ = self._run_handler()
        self.assertEqual(rc, 0)
        rows = self.captured_writes.get("rows", [])
        self.assertEqual(len(rows), 1)  # header only
        self.assertEqual(rows[0], [
            "application_id", "status", "application_date", "mode",
            "company_id", "company_name", "opening_id", "opening_title",
            "opening_url", "notes", "created_at", "updated_at",
        ])

    # --- Single application ---

    def test_export_one_application_writes_header_and_row(self):
        self._seed_company(1, "Acme Corp")
        self._seed_opening(10, 1, "Senior Dev", "https://acme.com/job/10")
        self._seed_application(app_id=1, company_id=1, opening_id=10,
                               status="sent", notes="Cover letter sent")
        rc, stdout, _, _, _ = self._run_handler()
        self.assertEqual(rc, 0)
        rows = self.captured_writes["rows"]
        self.assertEqual(len(rows), 2)  # header + 1 data row
        header = rows[0]
        data = rows[1]
        self.assertEqual(header[0], "application_id")
        self.assertEqual(data[0], 1)
        self.assertEqual(data[1], "sent")
        self.assertEqual(data[5], "Acme Corp")
        self.assertEqual(data[7], "Senior Dev")

    # --- Company data ---

    def test_export_includes_company_data(self):
        self._seed_company(5, "SpecialCo")
        self._seed_application(app_id=1, company_id=5, status="draft",
                               application_type="company_only_application")
        rc, stdout, _, _, _ = self._run_handler()
        self.assertEqual(rc, 0)
        data = self.captured_writes["rows"][1]
        self.assertEqual(data[4], 5)  # company_id
        self.assertEqual(data[5], "SpecialCo")  # company_name

    # --- Opening data ---

    def test_export_includes_opening_data(self):
        self._seed_company(1, "TestCo")
        self._seed_opening(20, 1, "ML Engineer", "https://testco.com/ml",
                           canonical_url="https://testco.com/ml-canonical")
        self._seed_application(app_id=1, company_id=1, opening_id=20, status="interview")
        rc, stdout, _, _, _ = self._run_handler()
        self.assertEqual(rc, 0)
        data = self.captured_writes["rows"][1]
        self.assertEqual(data[6], 20)  # opening_id
        self.assertEqual(data[7], "ML Engineer")  # opening_title
        self.assertEqual(data[8], "https://testco.com/ml-canonical")  # canonical takes precedence

    # --- Filter: status ---

    def test_export_respects_status_filter(self):
        self._seed_company(1)
        self._seed_application(app_id=1, company_id=1, status="sent",
                               application_type="company_only_application")
        self._seed_application(app_id=2, company_id=1, status="draft",
                               application_type="company_only_application")
        rc, _, _, _, _ = self._run_handler(extra_args={"status": "sent"})
        self.assertEqual(rc, 0)
        rows = self.captured_writes["rows"]
        self.assertEqual(len(rows), 2)  # header + 1 match
        self.assertEqual(rows[1][1], "sent")

    # --- Filter: company_id ---

    def test_export_respects_company_id_filter(self):
        self._seed_company(1, "Co1")
        self._seed_company(2, "Co2")
        self._seed_application(app_id=1, company_id=1, status="sent",
                               application_type="company_only_application")
        self._seed_application(app_id=2, company_id=2, status="sent",
                               application_type="company_only_application")
        rc, _, _, _, _ = self._run_handler(extra_args={"company_id": 2})
        self.assertEqual(rc, 0)
        rows = self.captured_writes["rows"]
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[1][5], "Co2")

    # --- Filter: opening_id ---

    def test_export_respects_opening_id_filter(self):
        self._seed_company(1)
        self._seed_opening(10, 1, "Job A")
        self._seed_opening(20, 1, "Job B")
        self._seed_application(app_id=1, company_id=1, opening_id=10, status="sent")
        self._seed_application(app_id=2, company_id=1, opening_id=20, status="sent")
        rc, _, _, _, _ = self._run_handler(extra_args={"opening_id": 10})
        self.assertEqual(rc, 0)
        rows = self.captured_writes["rows"]
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[1][7], "Job A")

    # --- Filter: limit ---

    def test_export_respects_limit(self):
        self._seed_company(1)
        for i in range(5):
            self._seed_application(app_id=100 + i, company_id=1, status="sent",
                                   application_type="company_only_application")
        rc, _, _, _, _ = self._run_handler(extra_args={"limit": 3})
        self.assertEqual(rc, 0)
        rows = self.captured_writes["rows"]
        self.assertEqual(len(rows), 4)  # header + 3 data rows

    # --- Worksheet creation ---

    def test_worksheet_creation_path(self):
        rc, _, _, mock_spreadsheet, _ = self._run_handler(worksheet_exists=False)
        self.assertEqual(rc, 0)
        mock_spreadsheet.add_worksheet.assert_called_once()

    # --- Determinism / idempotency ---

    def test_repeated_runs_are_deterministic(self):
        self._seed_company(1, "Co1")
        self._seed_company(2, "Co2")
        self._seed_application(app_id=1, company_id=1, status="sent",
                               application_type="company_only_application")
        self._seed_application(app_id=2, company_id=2, status="draft",
                               application_type="company_only_application")
        rc1, _, _, _, _ = self._run_handler()
        rows1 = self.captured_writes["rows"]
        self.captured_writes = {}

        rc2, _, _, _, _ = self._run_handler()
        rows2 = self.captured_writes["rows"]

        self.assertEqual(rc1, 0)
        self.assertEqual(rc2, 0)
        self.assertEqual(rows1, rows2)

    # --- Summary JSON shape ---

    def test_summary_json_shape(self):
        self._seed_company(1)
        self._seed_application(app_id=1, company_id=1, status="sent",
                               application_type="company_only_application")
        rc, stdout, _, _, _ = self._run_handler(extra_args={"status": "sent"})
        self.assertEqual(rc, 0)
        summary = json.loads(stdout)
        self.assertEqual(summary["status"], "ok")
        self.assertEqual(summary["spreadsheet_id"], "test_spreadsheet_123")
        self.assertEqual(summary["worksheet_name"], "Applications")
        self.assertEqual(summary["exported_count"], 1)
        self.assertIn("filters_applied", summary)
        self.assertEqual(summary["filters_applied"]["status"], "sent")

    def test_summary_json_empty_filters(self):
        rc, stdout, _, _, _ = self._run_handler()
        self.assertEqual(rc, 0)
        summary = json.loads(stdout)
        self.assertEqual(summary["filters_applied"], {})
        self.assertEqual(summary["exported_count"], 0)

    # --- Clear is called before writing (overwrite behavior) ---

    def test_worksheet_cleared_before_write(self):
        self._seed_company(1)
        self._seed_application(app_id=1, company_id=1, status="sent",
                               application_type="company_only_application")
        rc, _, _, _, mock_worksheet = self._run_handler()
        self.assertEqual(rc, 0)
        mock_worksheet.clear.assert_called_once()

    # --- RAW value_input_option ---

    def test_update_uses_raw_option(self):
        rc, _, _, _, _ = self._run_handler()
        self.assertEqual(rc, 0)
        self.assertEqual(self.captured_writes["kwargs"].get("value_input_option"), "RAW")


if __name__ == "__main__":
    unittest.main()
