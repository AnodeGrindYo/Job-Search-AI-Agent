"""Tests for the master tracker sync-sheet CLI command.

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
from app.reporting.master_tracker import MASTER_TRACKER_COLUMNS


class MasterTrackerSyncSheetCLITests(unittest.TestCase):
    """Subprocess-based tests for the sync-sheet CLI surface."""

    def setUp(self):
        self.root_dir = Path(tempfile.mkdtemp(prefix="fjc_test_mt_sync_")).resolve()
        config = load_config(self.root_dir)
        self.sqlite_path = config.database.sqlite_path
        bootstrap_from_config(config)
        self.env = os.environ.copy()
        self.env["PYTHONPATH"] = str(Path(__file__).parent.parent / "src")
        self.env["FASTJOBCRAWLER_SKIP_BOOTSTRAP"] = "1"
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

    def run_cli(self, args):
        cmd = [
            sys.executable, "-m", "app.cli.main",
            "--root-dir", str(self.root_dir),
            "--confirm-legacy",
            "reporting", "master-tracker-sync-sheet",
            *args,
        ]
        return subprocess.run(cmd, capture_output=True, text=True, env=self.env)

    def test_missing_spreadsheet_id_rejected(self):
        """CLI rejects invocation without --spreadsheet-id."""
        result = self.run_cli([])
        self.assertNotEqual(result.returncode, 0)

    def test_missing_credentials_returns_exit_code_2(self):
        """Exit code 2 when no Google credentials file is configured."""
        result = self.run_cli(["--spreadsheet-id", "abc123"])
        self.assertEqual(result.returncode, 2)
        self.assertIn("credentials", result.stderr.lower())


class MasterTrackerSyncSheetUnitTests(unittest.TestCase):
    """In-process tests with mocked gspread boundary."""

    def setUp(self):
        self.root_dir = Path(tempfile.mkdtemp(prefix="fjc_test_mt_sync_u_")).resolve()
        config = load_config(self.root_dir)
        self.sqlite_path = config.database.sqlite_path
        bootstrap_from_config(config)

        self.creds_path = os.path.join(str(self.root_dir), "fake_sa.json")
        with open(self.creds_path, "w") as f:
            json.dump({"type": "service_account"}, f)

        self.captured_writes = {}

    def tearDown(self):
        shutil.rmtree(self.root_dir)

    def _conn(self):
        return sqlite3.connect(self.sqlite_path)

    def _seed_company(self, company_id=1, name="TestCo", canonical_name=None,
                      careers_url=None, spontaneous=0, spontaneous_url=None,
                      domain=None, headquarters_city=None, company_type=None,
                      sector=None, size_band=None, inclusion_reason=None):
        conn = self._conn()
        now = "2026-01-01 00:00:00"
        cn = canonical_name or f"co_{company_id}"
        conn.execute(
            "INSERT OR IGNORE INTO companies "
            "(id, name, canonical_name, domain, company_type, sector, size_band, "
            "headquarters_city, careers_url, has_toulouse_presence, "
            "spontaneous_application_possible, spontaneous_application_url, "
            "inclusion_reason, created_at, updated_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 0, ?, ?, ?, ?, ?)",
            (company_id, name, cn, domain, company_type, sector, size_band,
             headquarters_city, careers_url, spontaneous, spontaneous_url,
             inclusion_reason, now, now),
        )
        conn.commit()
        conn.close()

    def _seed_opening(self, opening_id=1, company_id=1, title="Dev Python",
                      posting_url="https://example.com/job/1", source_id=None,
                      remote_type=None, salary_raw=None, location=None,
                      relevance_score=None, published_at=None):
        conn = self._conn()
        now = "2026-01-01 00:00:00"
        conn.execute(
            "INSERT OR IGNORE INTO job_openings "
            "(id, company_id, raw_title, posting_url, raw_location, remote_type, "
            "salary_raw, published_at, relevance_score, source_id, status, created_at, updated_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'active', ?, ?)",
            (opening_id, company_id, title, posting_url, location, remote_type,
             salary_raw, published_at, relevance_score, source_id, now, now),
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

    def _seed_source(self, source_id=1, source_name="TestSource", source_url="https://test.com"):
        conn = self._conn()
        now = "2026-01-01 00:00:00"
        conn.execute(
            "INSERT OR IGNORE INTO sources_registry "
            "(id, source_name, source_url, source_type, created_at, updated_at) "
            "VALUES (?, ?, ?, 'job_board', ?, ?)",
            (source_id, source_name, source_url, now, now),
        )
        conn.commit()
        conn.close()

    def _seed_intelligence(self, company_id=1, technical_signals=None,
                           ai_signals=None, local_presence=None,
                           confidence=None, why_relevant=None):
        conn = self._conn()
        now = "2026-01-01 00:00:00"
        conn.execute(
            "INSERT OR IGNORE INTO company_intelligence "
            "(company_id, technical_signals, ai_signals, "
            "local_presence_details, investigation_confidence, "
            "why_relevant_for_user, created_at, updated_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (company_id, technical_signals, ai_signals,
             local_presence, confidence, why_relevant, now, now),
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
        from app.cli.master_tracker_sync_sheet import handle_master_tracker_sync_sheet

        mock_client, mock_spreadsheet, mock_worksheet = self._make_mock_client(
            worksheet_exists=worksheet_exists,
        )

        ns = argparse.Namespace(
            root_dir=self.root_dir,
            spreadsheet_id="test_spreadsheet_123",
            worksheet_name=None,
            company_id=None,
            canonical_name=None,
            status=None,
            row_type=None,
            only_actionable=False,
            only_needs_review=False,
            limit=None,
        )
        if extra_args:
            for k, v in extra_args.items():
                setattr(ns, k, v)

        with patch.dict(os.environ, {"GOOGLE_APPLICATION_CREDENTIALS": self.creds_path}):
            with patch(
                "app.cli.master_tracker_sync_sheet.build_sheets_client",
                return_value=mock_client,
            ):
                import io
                captured_stdout = io.StringIO()
                old_stdout = sys.stdout
                sys.stdout = captured_stdout
                try:
                    rc = handle_master_tracker_sync_sheet(ns)
                finally:
                    sys.stdout = old_stdout

        return rc, captured_stdout.getvalue(), mock_client, mock_spreadsheet, mock_worksheet

    # ------------------------------------------------------------------
    # 1. Missing spreadsheet-id rejected
    # ------------------------------------------------------------------

    def test_missing_spreadsheet_id_rejected(self):
        """handler returns 2 when spreadsheet_id is missing."""
        import argparse
        from app.cli.master_tracker_sync_sheet import handle_master_tracker_sync_sheet

        ns = argparse.Namespace(
            root_dir=self.root_dir,
            spreadsheet_id=None,
            worksheet_name=None,
            company_id=None,
            canonical_name=None,
            status=None,
            row_type=None,
            only_actionable=False,
            only_needs_review=False,
            limit=None,
        )
        rc = handle_master_tracker_sync_sheet(ns)
        self.assertEqual(rc, 2)

    # ------------------------------------------------------------------
    # 2. Missing credentials rejected
    # ------------------------------------------------------------------

    def test_missing_credentials_rejected(self):
        """handler returns 2 when no credentials are configured."""
        import argparse
        from app.cli.master_tracker_sync_sheet import handle_master_tracker_sync_sheet

        ns = argparse.Namespace(
            root_dir=self.root_dir,
            spreadsheet_id="test123",
            worksheet_name=None,
            company_id=None,
            canonical_name=None,
            status=None,
            row_type=None,
            only_actionable=False,
            only_needs_review=False,
            limit=None,
        )
        with patch.dict(os.environ, {"APPDATA": str(self.root_dir)}, clear=False):
            # Ensure no credential env vars are set; APPDATA redirected to temp
            # so gspread cannot find any cached OAuth tokens or credentials.json
            os.environ.pop("GOOGLE_APPLICATION_CREDENTIALS", None)
            os.environ.pop("FASTJOBCRAWLER_GOOGLE_CREDENTIALS", None)
            rc = handle_master_tracker_sync_sheet(ns)
        self.assertEqual(rc, 2)

    # ------------------------------------------------------------------
    # 3. Empty DB writes header only
    # ------------------------------------------------------------------

    def test_sync_empty_db_writes_header_only(self):
        rc, stdout, _, _, _ = self._run_handler()
        self.assertEqual(rc, 0)
        rows = self.captured_writes.get("rows", [])
        self.assertEqual(len(rows), 1)  # header only
        self.assertEqual(rows[0], list(MASTER_TRACKER_COLUMNS))

    # ------------------------------------------------------------------
    # 4. application_opening rows sync correctly
    # ------------------------------------------------------------------

    def test_application_opening_rows_sync(self):
        self._seed_company(1, "Acme Corp", careers_url="https://acme.com/careers")
        self._seed_opening(10, 1, "Senior Dev", "https://acme.com/job/10")
        self._seed_application(app_id=1, company_id=1, opening_id=10,
                               status="sent", notes="Cover letter sent")
        rc, stdout, _, _, _ = self._run_handler()
        self.assertEqual(rc, 0)
        rows = self.captured_writes["rows"]
        self.assertEqual(len(rows), 2)  # header + 1 data row
        header = rows[0]
        data = rows[1]
        self.assertEqual(header, list(MASTER_TRACKER_COLUMNS))
        # Check row_type
        rt_idx = list(MASTER_TRACKER_COLUMNS).index("row_type")
        self.assertEqual(data[rt_idx], "application_opening")
        # Check company_name
        cn_idx = list(MASTER_TRACKER_COLUMNS).index("company_name")
        self.assertEqual(data[cn_idx], "Acme Corp")
        # Check application_status
        as_idx = list(MASTER_TRACKER_COLUMNS).index("application_status")
        self.assertEqual(data[as_idx], "sent")

    # ------------------------------------------------------------------
    # 5. opening_only rows sync correctly
    # ------------------------------------------------------------------

    def test_opening_only_rows_sync(self):
        self._seed_company(1, "TestCo")
        self._seed_opening(10, 1, "ML Engineer", "https://testco.com/ml")
        rc, stdout, _, _, _ = self._run_handler()
        self.assertEqual(rc, 0)
        rows = self.captured_writes["rows"]
        self.assertEqual(len(rows), 2)
        rt_idx = list(MASTER_TRACKER_COLUMNS).index("row_type")
        self.assertEqual(rows[1][rt_idx], "opening_only")
        ot_idx = list(MASTER_TRACKER_COLUMNS).index("opening_title")
        self.assertEqual(rows[1][ot_idx], "ML Engineer")

    # ------------------------------------------------------------------
    # 6. company_only rows sync correctly
    # ------------------------------------------------------------------

    def test_company_only_rows_sync(self):
        self._seed_company(1, "SoloCo", careers_url="https://soloco.com/jobs")
        rc, stdout, _, _, _ = self._run_handler()
        self.assertEqual(rc, 0)
        rows = self.captured_writes["rows"]
        self.assertEqual(len(rows), 2)
        rt_idx = list(MASTER_TRACKER_COLUMNS).index("row_type")
        self.assertEqual(rows[1][rt_idx], "company_only")

    # ------------------------------------------------------------------
    # 7. Worksheet creation path
    # ------------------------------------------------------------------

    def test_worksheet_creation_path(self):
        rc, _, _, mock_spreadsheet, _ = self._run_handler(worksheet_exists=False)
        self.assertEqual(rc, 0)
        mock_spreadsheet.add_worksheet.assert_called_once()

    # ------------------------------------------------------------------
    # 8. Existing worksheet rewrite path
    # ------------------------------------------------------------------

    def test_existing_worksheet_rewrite(self):
        self._seed_company(1, "Co1")
        self._seed_opening(10, 1, "Job A")
        rc, _, _, mock_spreadsheet, mock_worksheet = self._run_handler(worksheet_exists=True)
        self.assertEqual(rc, 0)
        mock_spreadsheet.worksheet.assert_called_once()
        mock_worksheet.clear.assert_called_once()
        mock_worksheet.update.assert_called_once()

    # ------------------------------------------------------------------
    # 9. RAW input mode used
    # ------------------------------------------------------------------

    def test_update_uses_raw_option(self):
        rc, _, _, _, _ = self._run_handler()
        self.assertEqual(rc, 0)
        self.assertEqual(self.captured_writes["kwargs"].get("value_input_option"), "RAW")

    # ------------------------------------------------------------------
    # 10. Column order matches MASTER_TRACKER_COLUMNS exactly
    # ------------------------------------------------------------------

    def test_column_order_matches_master_tracker_columns(self):
        self._seed_company(1, "Co1")
        self._seed_opening(10, 1, "Dev")
        rc, _, _, _, _ = self._run_handler()
        self.assertEqual(rc, 0)
        header = self.captured_writes["rows"][0]
        self.assertEqual(header, list(MASTER_TRACKER_COLUMNS))

    # ------------------------------------------------------------------
    # 11. Row order deterministic across reruns
    # ------------------------------------------------------------------

    def test_deterministic_row_order(self):
        self._seed_company(1, "Alpha", canonical_name="alpha")
        self._seed_company(2, "Beta", canonical_name="beta")
        self._seed_opening(10, 1, "Job A", "https://alpha.com/a")
        self._seed_opening(20, 2, "Job B", "https://beta.com/b")
        self._seed_application(app_id=1, company_id=1, opening_id=10, status="sent")
        self._seed_application(app_id=2, company_id=2, opening_id=20, status="draft")

        rc1, _, _, _, _ = self._run_handler()
        rows1 = self.captured_writes["rows"]
        self.captured_writes = {}

        rc2, _, _, _, _ = self._run_handler()
        rows2 = self.captured_writes["rows"]

        self.assertEqual(rc1, 0)
        self.assertEqual(rc2, 0)
        self.assertEqual(rows1, rows2)

    # ------------------------------------------------------------------
    # 12. company-id filter forwarded correctly
    # ------------------------------------------------------------------

    def test_company_id_filter(self):
        self._seed_company(1, "Co1", canonical_name="co1")
        self._seed_company(2, "Co2", canonical_name="co2")
        self._seed_opening(10, 1, "Job A")
        self._seed_opening(20, 2, "Job B")
        rc, stdout, _, _, _ = self._run_handler(extra_args={"company_id": 2})
        self.assertEqual(rc, 0)
        rows = self.captured_writes["rows"]
        cid_idx = list(MASTER_TRACKER_COLUMNS).index("company_id")
        for data_row in rows[1:]:
            self.assertEqual(data_row[cid_idx], 2)

    # ------------------------------------------------------------------
    # 13. canonical-name filter forwarded correctly
    # ------------------------------------------------------------------

    def test_canonical_name_filter(self):
        self._seed_company(1, "Co1", canonical_name="alpha")
        self._seed_company(2, "Co2", canonical_name="beta")
        self._seed_opening(10, 1, "Job A")
        self._seed_opening(20, 2, "Job B")
        rc, stdout, _, _, _ = self._run_handler(extra_args={"canonical_name": "alpha"})
        self.assertEqual(rc, 0)
        rows = self.captured_writes["rows"]
        cn_idx = list(MASTER_TRACKER_COLUMNS).index("company_canonical_name")
        for data_row in rows[1:]:
            self.assertEqual(data_row[cn_idx], "alpha")

    # ------------------------------------------------------------------
    # 14. status filter forwarded correctly
    # ------------------------------------------------------------------

    def test_status_filter(self):
        self._seed_company(1, "Co1")
        self._seed_opening(10, 1, "Job A")
        self._seed_opening(20, 1, "Job B")
        self._seed_application(app_id=1, company_id=1, opening_id=10, status="sent")
        self._seed_application(app_id=2, company_id=1, opening_id=20, status="draft")
        rc, _, _, _, _ = self._run_handler(extra_args={"status": "sent"})
        self.assertEqual(rc, 0)
        rows = self.captured_writes["rows"]
        as_idx = list(MASTER_TRACKER_COLUMNS).index("application_status")
        for data_row in rows[1:]:
            self.assertEqual(data_row[as_idx], "sent")

    # ------------------------------------------------------------------
    # 15. row-type filter forwarded correctly
    # ------------------------------------------------------------------

    def test_row_type_filter(self):
        self._seed_company(1, "Co1")
        self._seed_company(2, "Co2", careers_url="https://co2.com/careers")
        self._seed_opening(10, 1, "Job A")
        # Co2 has no opening -> company_only
        rc, _, _, _, _ = self._run_handler(extra_args={"row_type": "company_only"})
        self.assertEqual(rc, 0)
        rows = self.captured_writes["rows"]
        rt_idx = list(MASTER_TRACKER_COLUMNS).index("row_type")
        for data_row in rows[1:]:
            self.assertEqual(data_row[rt_idx], "company_only")

    # ------------------------------------------------------------------
    # 16. only-actionable filter forwarded correctly
    # ------------------------------------------------------------------

    def test_only_actionable_filter(self):
        self._seed_company(1, "Co1", careers_url="https://co1.com/careers")
        self._seed_company(2, "Co2")  # No careers_url, no spontaneous
        rc, _, _, _, _ = self._run_handler(extra_args={"only_actionable": True})
        self.assertEqual(rc, 0)
        rows = self.captured_writes["rows"]
        act_idx = list(MASTER_TRACKER_COLUMNS).index("actionable_now")
        for data_row in rows[1:]:
            self.assertTrue(data_row[act_idx])

    # ------------------------------------------------------------------
    # 17. only-needs-review filter forwarded correctly
    # ------------------------------------------------------------------

    def test_only_needs_review_filter(self):
        # Company with no careers_url and no spontaneous -> needs_manual_review
        self._seed_company(1, "NeedReview")
        rc, _, _, _, _ = self._run_handler(extra_args={"only_needs_review": True})
        self.assertEqual(rc, 0)
        rows = self.captured_writes["rows"]
        nr_idx = list(MASTER_TRACKER_COLUMNS).index("needs_manual_review")
        for data_row in rows[1:]:
            self.assertTrue(data_row[nr_idx])

    # ------------------------------------------------------------------
    # 18. limit filter forwarded correctly
    # ------------------------------------------------------------------

    def test_limit_filter(self):
        for i in range(5):
            cid = 100 + i
            self._seed_company(cid, f"Co{i}", canonical_name=f"co_{cid}")
            self._seed_opening(200 + i, cid, f"Job {i}")
        rc, _, _, _, _ = self._run_handler(extra_args={"limit": 3})
        self.assertEqual(rc, 0)
        rows = self.captured_writes["rows"]
        self.assertEqual(len(rows), 4)  # header + 3 data rows

    # ------------------------------------------------------------------
    # 19. Summary JSON shape
    # ------------------------------------------------------------------

    def test_summary_json_shape(self):
        self._seed_company(1, "Co1")
        self._seed_opening(10, 1, "Job A")
        self._seed_application(app_id=1, company_id=1, opening_id=10, status="sent")
        rc, stdout, _, _, _ = self._run_handler(extra_args={"status": "sent"})
        self.assertEqual(rc, 0)
        summary = json.loads(stdout)
        self.assertEqual(summary["status"], "ok")
        self.assertEqual(summary["spreadsheet_id"], "test_spreadsheet_123")
        self.assertEqual(summary["worksheet_name"], "master_tracker")
        self.assertIn("synced_count", summary)
        self.assertIn("row_type_counts", summary)
        self.assertIn("filters_applied", summary)
        self.assertEqual(summary["filters_applied"]["status"], "sent")

    # ------------------------------------------------------------------
    # 20. row_type_counts summary correctness
    # ------------------------------------------------------------------

    def test_row_type_counts_summary(self):
        self._seed_company(1, "Co1", canonical_name="alpha")
        self._seed_company(2, "Co2", canonical_name="beta",
                           careers_url="https://co2.com/careers")
        self._seed_opening(10, 1, "Job A")
        self._seed_application(app_id=1, company_id=1, opening_id=10, status="sent")
        # Co2 has no opening -> company_only
        rc, stdout, _, _, _ = self._run_handler()
        self.assertEqual(rc, 0)
        summary = json.loads(stdout)
        counts = summary["row_type_counts"]
        self.assertEqual(counts.get("application_opening", 0), 1)
        self.assertEqual(counts.get("company_only", 0), 1)

    # ------------------------------------------------------------------
    # 21. synced_count correctness
    # ------------------------------------------------------------------

    def test_synced_count_correctness(self):
        for i in range(4):
            cid = 100 + i
            self._seed_company(cid, f"Co{i}", canonical_name=f"synced_co_{cid}")
            self._seed_opening(200 + i, cid, f"Job {i}")
        rc, stdout, _, _, _ = self._run_handler()
        self.assertEqual(rc, 0)
        summary = json.loads(stdout)
        self.assertEqual(summary["synced_count"], 4)

    # ------------------------------------------------------------------
    # 22. Integration: uses existing master tracker projection builder
    # ------------------------------------------------------------------

    def test_integration_uses_master_tracker_projection(self):
        """Verify the rows written match what the projection builder produces."""
        self._seed_company(1, "IntegCo", canonical_name="integco",
                           careers_url="https://integco.com/careers")
        self._seed_opening(10, 1, "Dev Python", "https://integco.com/dev")
        self._seed_application(app_id=1, company_id=1, opening_id=10,
                               status="sent", notes="Test note")

        # Get rows from projection builder directly
        from app.reporting.master_tracker import (
            build_master_tracker_projection,
            filter_tracker_rows,
        )
        conn = self._conn()
        expected_rows = build_master_tracker_projection(conn)
        conn.close()
        expected_records = [r.to_dict() for r in expected_rows]

        # Run sync handler
        rc, _, _, _, _ = self._run_handler()
        self.assertEqual(rc, 0)

        written = self.captured_writes["rows"]
        header = written[0]
        data_rows = written[1:]

        self.assertEqual(header, list(MASTER_TRACKER_COLUMNS))
        self.assertEqual(len(data_rows), len(expected_records))

        for i, rec in enumerate(expected_records):
            expected_sheet_row = []
            for col in MASTER_TRACKER_COLUMNS:
                v = rec[col]
                if v is None:
                    v = ""
                expected_sheet_row.append(v)
            self.assertEqual(data_rows[i], expected_sheet_row)

    # ------------------------------------------------------------------
    # 23. Regression: worksheet cleared before write (full refresh)
    # ------------------------------------------------------------------

    def test_worksheet_cleared_before_write(self):
        self._seed_company(1, "Co1")
        self._seed_opening(10, 1, "Job A")
        rc, _, _, _, mock_worksheet = self._run_handler()
        self.assertEqual(rc, 0)
        mock_worksheet.clear.assert_called_once()

    # ------------------------------------------------------------------
    # Additional: default worksheet name
    # ------------------------------------------------------------------

    def test_default_worksheet_name(self):
        rc, stdout, _, _, _ = self._run_handler()
        self.assertEqual(rc, 0)
        summary = json.loads(stdout)
        self.assertEqual(summary["worksheet_name"], "master_tracker")

    # ------------------------------------------------------------------
    # Additional: custom worksheet name
    # ------------------------------------------------------------------

    def test_custom_worksheet_name(self):
        rc, stdout, _, _, _ = self._run_handler(
            extra_args={"worksheet_name": "my_tracker"},
        )
        self.assertEqual(rc, 0)
        summary = json.loads(stdout)
        self.assertEqual(summary["worksheet_name"], "my_tracker")

    # ------------------------------------------------------------------
    # Additional: empty filters in summary
    # ------------------------------------------------------------------

    def test_summary_empty_filters(self):
        rc, stdout, _, _, _ = self._run_handler()
        self.assertEqual(rc, 0)
        summary = json.loads(stdout)
        self.assertEqual(summary["filters_applied"], {})
        self.assertEqual(summary["synced_count"], 0)

    # ------------------------------------------------------------------
    # Additional: gspread failure returns exit code 2
    # ------------------------------------------------------------------

    def test_gspread_failure_returns_exit_code_2(self):
        import argparse
        from app.cli.master_tracker_sync_sheet import handle_master_tracker_sync_sheet

        ns = argparse.Namespace(
            root_dir=self.root_dir,
            spreadsheet_id="test_spreadsheet_123",
            worksheet_name=None,
            company_id=None,
            canonical_name=None,
            status=None,
            row_type=None,
            only_actionable=False,
            only_needs_review=False,
            limit=None,
        )

        def exploding_client(_):
            raise RuntimeError("API down")

        with patch.dict(os.environ, {"GOOGLE_APPLICATION_CREDENTIALS": self.creds_path}):
            with patch(
                "app.cli.master_tracker_sync_sheet.build_sheets_client",
                side_effect=exploding_client,
            ):
                import io
                captured_stderr = io.StringIO()
                old_stderr = sys.stderr
                sys.stderr = captured_stderr
                try:
                    rc = handle_master_tracker_sync_sheet(ns)
                finally:
                    sys.stderr = old_stderr

        self.assertEqual(rc, 2)

    # ------------------------------------------------------------------
    # Additional: booleans preserved in sheet rows
    # ------------------------------------------------------------------

    def test_booleans_preserved_in_sheet(self):
        self._seed_company(1, "Co1", careers_url="https://co1.com/careers")
        rc, _, _, _, _ = self._run_handler()
        self.assertEqual(rc, 0)
        rows = self.captured_writes["rows"]
        act_idx = list(MASTER_TRACKER_COLUMNS).index("actionable_now")
        # company_only with careers_url is actionable
        self.assertIsInstance(rows[1][act_idx], bool)

    # ------------------------------------------------------------------
    # Additional: None values become empty string
    # ------------------------------------------------------------------

    def test_none_values_become_empty_string(self):
        self._seed_company(1, "Co1")
        rc, _, _, _, _ = self._run_handler()
        self.assertEqual(rc, 0)
        rows = self.captured_writes["rows"]
        data = rows[1]
        # domain is None for this company
        domain_idx = list(MASTER_TRACKER_COLUMNS).index("company_domain")
        self.assertEqual(data[domain_idx], "")

    # ------------------------------------------------------------------
    # Additional: mixed row types in one sync
    # ------------------------------------------------------------------

    def test_mixed_row_types(self):
        # Company with application+opening, another with opening only, another company-only
        self._seed_company(1, "AppliedCo", canonical_name="appliedco",
                           careers_url="https://appliedco.com/careers")
        self._seed_company(2, "OpenCo", canonical_name="openco")
        self._seed_company(3, "SoloCo", canonical_name="soloco",
                           careers_url="https://soloco.com/jobs")
        self._seed_opening(10, 1, "Dev A", "https://appliedco.com/a")
        self._seed_opening(20, 2, "Dev B", "https://openco.com/b")
        self._seed_application(app_id=1, company_id=1, opening_id=10, status="sent")
        rc, stdout, _, _, _ = self._run_handler()
        self.assertEqual(rc, 0)
        summary = json.loads(stdout)
        self.assertEqual(summary["synced_count"], 3)
        counts = summary["row_type_counts"]
        self.assertEqual(counts.get("application_opening", 0), 1)
        self.assertEqual(counts.get("opening_only", 0), 1)
        self.assertEqual(counts.get("company_only", 0), 1)


if __name__ == "__main__":
    unittest.main()
