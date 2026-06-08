"""Tests for the openings sync-sheet CLI command.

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


class OpeningsSyncSheetCLITests(unittest.TestCase):
    """Subprocess-based tests for the sync-sheet CLI surface."""

    def setUp(self):
        self.root_dir = Path(tempfile.mkdtemp(prefix="fjc_test_osync_sheet_")).resolve()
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
            "--confirm-external-write",
            "openings", "sync-sheet",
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


class OpeningsSyncSheetUnitTests(unittest.TestCase):
    """In-process tests with mocked gspread boundary."""

    def setUp(self):
        self._saved_db_path = os.environ.pop("FASTJOBCRAWLER_DB_PATH", None)
        self._saved_sqlite_path = os.environ.pop("FASTJOBCRAWLER_SQLITE_PATH", None)
        self.root_dir = Path(tempfile.mkdtemp(prefix="fjc_test_osync_sheet_u_")).resolve()
        config = load_config(self.root_dir)
        self.sqlite_path = config.database.sqlite_path
        bootstrap_from_config(config)

        self.creds_path = os.path.join(str(self.root_dir), "fake_sa.json")
        with open(self.creds_path, "w") as f:
            json.dump({"type": "service_account"}, f)

        self.captured_writes = {}

    def tearDown(self):
        shutil.rmtree(self.root_dir)
        if self._saved_db_path is not None:
            os.environ["FASTJOBCRAWLER_DB_PATH"] = self._saved_db_path
        else:
            os.environ.pop("FASTJOBCRAWLER_DB_PATH", None)
        if self._saved_sqlite_path is not None:
            os.environ["FASTJOBCRAWLER_SQLITE_PATH"] = self._saved_sqlite_path
        else:
            os.environ.pop("FASTJOBCRAWLER_SQLITE_PATH", None)

    def _conn(self):
        return sqlite3.connect(self.sqlite_path)

    def _seed_source(self, source_id=1, source_name="Source 1"):
        conn = self._conn()
        conn.execute(
            "INSERT OR IGNORE INTO sources_registry (id, source_name, source_type, status) "
            "VALUES (?, ?, 'job_board', 'active')",
            (source_id, source_name),
        )
        conn.commit()
        conn.close()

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

    def _seed_opening(self, company_id=1, source_id=1, raw_title="Dev Python",
                      posting_url="https://example.com/job/1", canonical_url=None,
                      remote_type="remote", raw_location="Paris",
                      relevance_score=0.9, published_at="2026-01-15"):
        conn = self._conn()
        now = "2026-01-01 00:00:00"
        conn.execute(
            "INSERT INTO job_openings "
            "(company_id, source_id, raw_title, posting_url, canonical_url, "
            "remote_type, raw_location, relevance_score, published_at, status, created_at, updated_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 'active', ?, ?)",
            (company_id, source_id, raw_title, posting_url, canonical_url,
             remote_type, raw_location, relevance_score, published_at, now, now),
        )
        conn.commit()
        conn.close()

    def _make_mock_client(self, worksheet_exists=True):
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
        import argparse
        from app.cli.openings_sync_sheet import handle_openings_sync_sheet

        mock_client, mock_spreadsheet, mock_worksheet = self._make_mock_client(
            worksheet_exists=worksheet_exists,
        )

        ns = argparse.Namespace(
            root_dir=self.root_dir,
            spreadsheet_id="test_spreadsheet_789",
            worksheet_name=None,
            company=None,
            source_name=None,
            remote_type=None,
            min_score=None,
            limit=None,
        )
        if extra_args:
            for k, v in extra_args.items():
                setattr(ns, k, v)

        with patch.dict(os.environ, {"GOOGLE_APPLICATION_CREDENTIALS": self.creds_path}):
            with patch(
                "app.cli.openings_sync_sheet.build_sheets_client",
                return_value=mock_client,
            ):
                import io
                captured_stdout = io.StringIO()
                old_stdout = sys.stdout
                sys.stdout = captured_stdout
                try:
                    rc = handle_openings_sync_sheet(ns)
                finally:
                    sys.stdout = old_stdout

        return rc, captured_stdout.getvalue(), mock_client, mock_spreadsheet, mock_worksheet

    # --- Empty table ---

    def test_sync_empty_table_writes_header_only(self):
        rc, stdout, _, _, _ = self._run_handler()
        self.assertEqual(rc, 0)
        rows = self.captured_writes.get("rows", [])
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0], [
            "opening_id", "title", "company_name", "opening_url",
            "source_name", "remote_type", "location_raw", "score", "published_at",
        ])

    # --- Single opening ---

    def test_sync_one_opening_writes_header_and_row(self):
        self._seed_company(1, "Acme Corp")
        self._seed_source(1, "JobBoard A")
        self._seed_opening(
            company_id=1, source_id=1, raw_title="Senior Dev",
            posting_url="https://acme.com/job/10",
            canonical_url="https://acme.com/canonical/10",
            remote_type="remote", raw_location="Toulouse",
            relevance_score=0.95, published_at="2026-03-01",
        )
        rc, stdout, _, _, _ = self._run_handler()
        self.assertEqual(rc, 0)
        rows = self.captured_writes["rows"]
        self.assertEqual(len(rows), 2)
        header = rows[0]
        data = rows[1]
        self.assertEqual(header[0], "opening_id")
        self.assertEqual(data[1], "Senior Dev")
        self.assertEqual(data[2], "Acme Corp")
        self.assertEqual(data[3], "https://acme.com/canonical/10")
        self.assertEqual(data[4], "JobBoard A")
        self.assertEqual(data[5], "remote")
        self.assertEqual(data[6], "Toulouse")
        self.assertEqual(data[7], 0.95)
        self.assertEqual(data[8], "2026-03-01")

    # --- Joined/enriched fields ---

    def test_sync_includes_company_source_opening_fields(self):
        self._seed_company(5, "SpecialCo")
        self._seed_source(3, "RemoteBoard")
        self._seed_opening(
            company_id=5, source_id=3, raw_title="ML Engineer",
            posting_url="https://special.com/ml",
            remote_type="hybrid", raw_location="Lyon",
            relevance_score=0.82, published_at="2026-02-15",
        )
        rc, stdout, _, _, _ = self._run_handler()
        self.assertEqual(rc, 0)
        data = self.captured_writes["rows"][1]
        self.assertEqual(data[2], "SpecialCo")
        self.assertEqual(data[4], "RemoteBoard")
        self.assertEqual(data[1], "ML Engineer")
        self.assertEqual(data[5], "hybrid")

    # --- Filter: --company ---

    def test_sync_respects_company_filter(self):
        self._seed_company(1, "Co1")
        self._seed_company(2, "Co2")
        self._seed_source(1)
        self._seed_opening(company_id=1, source_id=1, raw_title="Job A", relevance_score=0.9)
        self._seed_opening(company_id=2, source_id=1, raw_title="Job B", relevance_score=0.8)
        rc, _, _, _, _ = self._run_handler(extra_args={"company": 1})
        self.assertEqual(rc, 0)
        rows = self.captured_writes["rows"]
        self.assertEqual(len(rows), 2)  # header + 1
        self.assertEqual(rows[1][2], "Co1")

    # --- Filter: --source-name ---

    def test_sync_respects_source_name_filter(self):
        self._seed_company(1, "TestCo")
        self._seed_source(1, "SourceA")
        self._seed_source(2, "SourceB")
        self._seed_opening(company_id=1, source_id=1, raw_title="Job A", relevance_score=0.9)
        self._seed_opening(company_id=1, source_id=2, raw_title="Job B", relevance_score=0.8)
        rc, _, _, _, _ = self._run_handler(extra_args={"source_name": "SourceA"})
        self.assertEqual(rc, 0)
        rows = self.captured_writes["rows"]
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[1][4], "SourceA")

    # --- Filter: --remote-type ---

    def test_sync_respects_remote_type_filter(self):
        self._seed_company(1)
        self._seed_source(1)
        self._seed_opening(company_id=1, source_id=1, raw_title="Job A",
                          remote_type="remote", relevance_score=0.9)
        self._seed_opening(company_id=1, source_id=1, raw_title="Job B",
                          remote_type="onsite", relevance_score=0.8)
        rc, _, _, _, _ = self._run_handler(extra_args={"remote_type": "remote"})
        self.assertEqual(rc, 0)
        rows = self.captured_writes["rows"]
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[1][5], "remote")

    # --- Filter: --min-score ---

    def test_sync_respects_min_score_filter(self):
        self._seed_company(1)
        self._seed_source(1)
        self._seed_opening(company_id=1, source_id=1, raw_title="High Score",
                          relevance_score=0.95)
        self._seed_opening(company_id=1, source_id=1, raw_title="Low Score",
                          relevance_score=0.3)
        rc, _, _, _, _ = self._run_handler(extra_args={"min_score": 0.8})
        self.assertEqual(rc, 0)
        rows = self.captured_writes["rows"]
        self.assertEqual(len(rows), 2)
        self.assertGreaterEqual(rows[1][7], 0.8)

    # --- Filter: --limit ---

    def test_sync_respects_limit(self):
        self._seed_company(1)
        self._seed_source(1)
        for i in range(5):
            self._seed_opening(company_id=1, source_id=1, raw_title=f"Job {i}",
                              relevance_score=0.9 - i * 0.1,
                              posting_url=f"https://example.com/job/{i}")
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
        self._seed_source(1)
        self._seed_opening(company_id=1, source_id=1, raw_title="Job A",
                          relevance_score=0.9, posting_url="https://a.com/1")
        self._seed_opening(company_id=2, source_id=1, raw_title="Job B",
                          relevance_score=0.8, posting_url="https://b.com/1")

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
        self._seed_source(1)
        self._seed_opening(company_id=1, source_id=1, raw_title="Job A", relevance_score=0.9)
        rc, stdout, _, _, _ = self._run_handler(extra_args={"min_score": 0.5})
        self.assertEqual(rc, 0)
        summary = json.loads(stdout)
        self.assertEqual(summary["status"], "ok")
        self.assertEqual(summary["spreadsheet_id"], "test_spreadsheet_789")
        self.assertEqual(summary["worksheet_name"], "Openings")
        self.assertEqual(summary["synced_count"], 1)
        self.assertIn("filters_applied", summary)
        self.assertEqual(summary["filters_applied"]["min_score"], 0.5)

    def test_summary_json_empty_filters(self):
        rc, stdout, _, _, _ = self._run_handler()
        self.assertEqual(rc, 0)
        summary = json.loads(stdout)
        self.assertEqual(summary["filters_applied"], {})
        self.assertEqual(summary["synced_count"], 0)

    # --- Clear before write (full refresh) ---

    def test_worksheet_cleared_before_write(self):
        self._seed_company(1)
        self._seed_source(1)
        self._seed_opening(company_id=1, source_id=1, raw_title="Job A", relevance_score=0.9)
        rc, _, _, _, mock_worksheet = self._run_handler()
        self.assertEqual(rc, 0)
        mock_worksheet.clear.assert_called_once()

    # --- RAW value_input_option ---

    def test_update_uses_raw_option(self):
        rc, _, _, _, _ = self._run_handler()
        self.assertEqual(rc, 0)
        self.assertEqual(self.captured_writes["kwargs"].get("value_input_option"), "RAW")

    # --- URL fallback: posting_url when canonical_url is None ---

    def test_uses_posting_url_when_canonical_url_is_none(self):
        self._seed_company(1)
        self._seed_source(1)
        self._seed_opening(
            company_id=1, source_id=1, raw_title="Fallback Job",
            posting_url="https://example.com/posting99", canonical_url=None,
            relevance_score=0.7,
        )
        rc, _, _, _, _ = self._run_handler()
        self.assertEqual(rc, 0)
        data = self.captured_writes["rows"][1]
        self.assertEqual(data[3], "https://example.com/posting99")


if __name__ == "__main__":
    unittest.main()
