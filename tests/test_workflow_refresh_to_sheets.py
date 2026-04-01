"""Tests for the workflow refresh-to-sheets orchestration command.

All underlying handlers are mocked at the handler boundary — no live
crawling or Google Sheets API access required.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from io import StringIO
from pathlib import Path
from unittest.mock import patch

from app.cli.workflow_refresh_to_sheets import handle_workflow_refresh_to_sheets
from app.config import load_config
from app.db import bootstrap_from_config


def _ok_crawl_summary():
    return {
        "status": "ok",
        "total_selected": 2,
        "total_crawled": 2,
        "total_failed": 0,
        "total_parsed": 10,
        "total_persisted": 8,
        "sources": [],
    }


def _ok_openings_sync_summary():
    return {
        "filters_applied": {},
        "spreadsheet_id": "sheet123",
        "status": "ok",
        "synced_count": 5,
        "worksheet_name": "Openings",
    }


def _ok_applications_sync_summary():
    return {
        "filters_applied": {},
        "spreadsheet_id": "sheet123",
        "status": "ok",
        "synced_count": 3,
        "worksheet_name": "Applications",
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
        spreadsheet_id="sheet123",
        openings_worksheet=None,
        applications_worksheet=None,
        source_id=None,
        source_name=None,
        source_type=None,
        root_url=None,
        status=None,
        access_mode=None,
        crawl_priority=None,
        target_scope=None,
        company=None,
        remote_type=None,
        min_score=None,
        limit=None,
    )
    defaults.update(overrides)
    return argparse.Namespace(**defaults)


class WorkflowRefreshToSheetsHappyPathTests(unittest.TestCase):
    """Tests verifying the full orchestration chain succeeds."""

    @patch("app.cli.workflow_refresh_to_sheets.handle_applications_sync_sheet")
    @patch("app.cli.workflow_refresh_to_sheets.handle_openings_sync_sheet")
    @patch("app.cli.workflow_refresh_to_sheets.handle_crawl_run")
    def test_happy_path_returns_0_and_deterministic_summary(
        self, mock_crawl, mock_openings, mock_apps
    ):
        mock_crawl.side_effect = _make_handler_mock(0, _ok_crawl_summary())
        mock_openings.side_effect = _make_handler_mock(0, _ok_openings_sync_summary())
        mock_apps.side_effect = _make_handler_mock(0, _ok_applications_sync_summary())

        buf = StringIO()
        args = _make_args()
        with _redirect_stdout(buf):
            exit_code = handle_workflow_refresh_to_sheets(args)

        self.assertEqual(exit_code, 0)
        result = json.loads(buf.getvalue().strip())
        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["spreadsheet_id"], "sheet123")
        self.assertIn("crawl_summary", result)
        self.assertIn("openings_sync_summary", result)
        self.assertIn("applications_sync_summary", result)

    @patch("app.cli.workflow_refresh_to_sheets.handle_applications_sync_sheet")
    @patch("app.cli.workflow_refresh_to_sheets.handle_openings_sync_sheet")
    @patch("app.cli.workflow_refresh_to_sheets.handle_crawl_run")
    def test_summary_contains_all_required_keys(
        self, mock_crawl, mock_openings, mock_apps
    ):
        mock_crawl.side_effect = _make_handler_mock(0, _ok_crawl_summary())
        mock_openings.side_effect = _make_handler_mock(0, _ok_openings_sync_summary())
        mock_apps.side_effect = _make_handler_mock(0, _ok_applications_sync_summary())

        buf = StringIO()
        with _redirect_stdout(buf):
            handle_workflow_refresh_to_sheets(_make_args())

        result = json.loads(buf.getvalue().strip())
        required_keys = {
            "status", "spreadsheet_id", "openings_worksheet",
            "applications_worksheet", "crawl_summary",
            "openings_sync_summary", "applications_sync_summary",
        }
        self.assertTrue(required_keys.issubset(result.keys()))

    @patch("app.cli.workflow_refresh_to_sheets.handle_applications_sync_sheet")
    @patch("app.cli.workflow_refresh_to_sheets.handle_openings_sync_sheet")
    @patch("app.cli.workflow_refresh_to_sheets.handle_crawl_run")
    def test_worksheet_names_default_correctly(
        self, mock_crawl, mock_openings, mock_apps
    ):
        mock_crawl.side_effect = _make_handler_mock(0, _ok_crawl_summary())
        mock_openings.side_effect = _make_handler_mock(0, _ok_openings_sync_summary())
        mock_apps.side_effect = _make_handler_mock(0, _ok_applications_sync_summary())

        buf = StringIO()
        with _redirect_stdout(buf):
            handle_workflow_refresh_to_sheets(_make_args())

        result = json.loads(buf.getvalue().strip())
        self.assertEqual(result["openings_worksheet"], "Openings")
        self.assertEqual(result["applications_worksheet"], "Applications")

    @patch("app.cli.workflow_refresh_to_sheets.handle_applications_sync_sheet")
    @patch("app.cli.workflow_refresh_to_sheets.handle_openings_sync_sheet")
    @patch("app.cli.workflow_refresh_to_sheets.handle_crawl_run")
    def test_custom_worksheet_names_propagate(
        self, mock_crawl, mock_openings, mock_apps
    ):
        mock_crawl.side_effect = _make_handler_mock(0, _ok_crawl_summary())
        mock_openings.side_effect = _make_handler_mock(0, _ok_openings_sync_summary())
        mock_apps.side_effect = _make_handler_mock(0, _ok_applications_sync_summary())

        buf = StringIO()
        args = _make_args(
            openings_worksheet="MyOpenings",
            applications_worksheet="MyApps",
        )
        with _redirect_stdout(buf):
            handle_workflow_refresh_to_sheets(args)

        result = json.loads(buf.getvalue().strip())
        self.assertEqual(result["openings_worksheet"], "MyOpenings")
        self.assertEqual(result["applications_worksheet"], "MyApps")

        # Verify worksheet names were passed to the handlers
        openings_call_args = mock_openings.call_args[0][0]
        self.assertEqual(openings_call_args.worksheet_name, "MyOpenings")
        apps_call_args = mock_apps.call_args[0][0]
        self.assertEqual(apps_call_args.worksheet_name, "MyApps")


class WorkflowRefreshToSheetsFailFastTests(unittest.TestCase):
    """Tests verifying fail-fast behavior at each step."""

    @patch("app.cli.workflow_refresh_to_sheets.handle_applications_sync_sheet")
    @patch("app.cli.workflow_refresh_to_sheets.handle_openings_sync_sheet")
    @patch("app.cli.workflow_refresh_to_sheets.handle_crawl_run")
    def test_crawl_failure_stops_chain(
        self, mock_crawl, mock_openings, mock_apps
    ):
        mock_crawl.side_effect = _make_handler_mock(
            1, {"status": "error", "error": "network"}
        )

        buf = StringIO()
        with _redirect_stdout(buf):
            exit_code = handle_workflow_refresh_to_sheets(_make_args())

        self.assertEqual(exit_code, 2)
        mock_openings.assert_not_called()
        mock_apps.assert_not_called()

        result = json.loads(buf.getvalue().strip())
        self.assertEqual(result["status"], "error")
        self.assertEqual(result["step_failed"], "crawl_run")
        self.assertIsNone(result["openings_sync_summary"])
        self.assertIsNone(result["applications_sync_summary"])

    @patch("app.cli.workflow_refresh_to_sheets.handle_applications_sync_sheet")
    @patch("app.cli.workflow_refresh_to_sheets.handle_openings_sync_sheet")
    @patch("app.cli.workflow_refresh_to_sheets.handle_crawl_run")
    def test_openings_sync_failure_stops_before_applications(
        self, mock_crawl, mock_openings, mock_apps
    ):
        mock_crawl.side_effect = _make_handler_mock(0, _ok_crawl_summary())
        mock_openings.side_effect = _make_handler_mock(
            2, {"status": "error", "error": "sheets auth"}
        )

        buf = StringIO()
        with _redirect_stdout(buf):
            exit_code = handle_workflow_refresh_to_sheets(_make_args())

        self.assertEqual(exit_code, 2)
        mock_apps.assert_not_called()

        result = json.loads(buf.getvalue().strip())
        self.assertEqual(result["status"], "error")
        self.assertEqual(result["step_failed"], "openings_sync_sheet")
        self.assertIsNotNone(result["crawl_summary"])
        self.assertIsNone(result["applications_sync_summary"])

    @patch("app.cli.workflow_refresh_to_sheets.handle_applications_sync_sheet")
    @patch("app.cli.workflow_refresh_to_sheets.handle_openings_sync_sheet")
    @patch("app.cli.workflow_refresh_to_sheets.handle_crawl_run")
    def test_applications_sync_failure_returns_2(
        self, mock_crawl, mock_openings, mock_apps
    ):
        mock_crawl.side_effect = _make_handler_mock(0, _ok_crawl_summary())
        mock_openings.side_effect = _make_handler_mock(0, _ok_openings_sync_summary())
        mock_apps.side_effect = _make_handler_mock(
            2, {"status": "error", "error": "quota exceeded"}
        )

        buf = StringIO()
        with _redirect_stdout(buf):
            exit_code = handle_workflow_refresh_to_sheets(_make_args())

        self.assertEqual(exit_code, 2)

        result = json.loads(buf.getvalue().strip())
        self.assertEqual(result["status"], "error")
        self.assertEqual(result["step_failed"], "applications_sync_sheet")
        self.assertIsNotNone(result["crawl_summary"])
        self.assertIsNotNone(result["openings_sync_summary"])


class WorkflowRefreshToSheetsArgPassthroughTests(unittest.TestCase):
    """Tests verifying correct argument forwarding to sub-handlers."""

    @patch("app.cli.workflow_refresh_to_sheets.handle_applications_sync_sheet")
    @patch("app.cli.workflow_refresh_to_sheets.handle_openings_sync_sheet")
    @patch("app.cli.workflow_refresh_to_sheets.handle_crawl_run")
    def test_crawl_args_forwarded(self, mock_crawl, mock_openings, mock_apps):
        mock_crawl.side_effect = _make_handler_mock(0, _ok_crawl_summary())
        mock_openings.side_effect = _make_handler_mock(0, _ok_openings_sync_summary())
        mock_apps.side_effect = _make_handler_mock(0, _ok_applications_sync_summary())

        buf = StringIO()
        args = _make_args(source_id=42, source_name="test_source")
        with _redirect_stdout(buf):
            handle_workflow_refresh_to_sheets(args)

        crawl_call_args = mock_crawl.call_args[0][0]
        self.assertEqual(crawl_call_args.source_id, 42)
        self.assertEqual(crawl_call_args.source_name, "test_source")

    @patch("app.cli.workflow_refresh_to_sheets.handle_applications_sync_sheet")
    @patch("app.cli.workflow_refresh_to_sheets.handle_openings_sync_sheet")
    @patch("app.cli.workflow_refresh_to_sheets.handle_crawl_run")
    def test_openings_sync_gets_spreadsheet_and_filters(
        self, mock_crawl, mock_openings, mock_apps
    ):
        mock_crawl.side_effect = _make_handler_mock(0, _ok_crawl_summary())
        mock_openings.side_effect = _make_handler_mock(0, _ok_openings_sync_summary())
        mock_apps.side_effect = _make_handler_mock(0, _ok_applications_sync_summary())

        buf = StringIO()
        args = _make_args(
            company=7,
            remote_type="full_remote",
            min_score=0.5,
            limit=100,
        )
        with _redirect_stdout(buf):
            handle_workflow_refresh_to_sheets(args)

        openings_call_args = mock_openings.call_args[0][0]
        self.assertEqual(openings_call_args.spreadsheet_id, "sheet123")
        self.assertEqual(openings_call_args.company, 7)
        self.assertEqual(openings_call_args.remote_type, "full_remote")
        self.assertEqual(openings_call_args.min_score, 0.5)
        self.assertEqual(openings_call_args.limit, 100)

    @patch("app.cli.workflow_refresh_to_sheets.handle_applications_sync_sheet")
    @patch("app.cli.workflow_refresh_to_sheets.handle_openings_sync_sheet")
    @patch("app.cli.workflow_refresh_to_sheets.handle_crawl_run")
    def test_applications_sync_gets_spreadsheet_and_limit(
        self, mock_crawl, mock_openings, mock_apps
    ):
        mock_crawl.side_effect = _make_handler_mock(0, _ok_crawl_summary())
        mock_openings.side_effect = _make_handler_mock(0, _ok_openings_sync_summary())
        mock_apps.side_effect = _make_handler_mock(0, _ok_applications_sync_summary())

        buf = StringIO()
        args = _make_args(limit=50)
        with _redirect_stdout(buf):
            handle_workflow_refresh_to_sheets(args)

        apps_call_args = mock_apps.call_args[0][0]
        self.assertEqual(apps_call_args.spreadsheet_id, "sheet123")
        self.assertEqual(apps_call_args.worksheet_name, "Applications")
        self.assertEqual(apps_call_args.limit, 50)


class WorkflowRefreshToSheetsEdgeCaseTests(unittest.TestCase):
    """Edge case and summary shape tests."""

    @patch("app.cli.workflow_refresh_to_sheets.handle_applications_sync_sheet")
    @patch("app.cli.workflow_refresh_to_sheets.handle_openings_sync_sheet")
    @patch("app.cli.workflow_refresh_to_sheets.handle_crawl_run")
    def test_empty_data_succeeds_when_handlers_succeed(
        self, mock_crawl, mock_openings, mock_apps
    ):
        """No-op/empty data still returns 0 when all handlers succeed."""
        empty_crawl = {
            "status": "ok",
            "total_selected": 0,
            "total_crawled": 0,
            "total_failed": 0,
            "total_parsed": 0,
            "total_persisted": 0,
            "sources": [],
        }
        empty_openings = {
            "filters_applied": {},
            "spreadsheet_id": "sheet123",
            "status": "ok",
            "synced_count": 0,
            "worksheet_name": "Openings",
        }
        empty_apps = {
            "filters_applied": {},
            "spreadsheet_id": "sheet123",
            "status": "ok",
            "synced_count": 0,
            "worksheet_name": "Applications",
        }
        mock_crawl.side_effect = _make_handler_mock(0, empty_crawl)
        mock_openings.side_effect = _make_handler_mock(0, empty_openings)
        mock_apps.side_effect = _make_handler_mock(0, empty_apps)

        buf = StringIO()
        with _redirect_stdout(buf):
            exit_code = handle_workflow_refresh_to_sheets(_make_args())

        self.assertEqual(exit_code, 0)
        result = json.loads(buf.getvalue().strip())
        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["crawl_summary"]["total_persisted"], 0)
        self.assertEqual(result["openings_sync_summary"]["synced_count"], 0)
        self.assertEqual(result["applications_sync_summary"]["synced_count"], 0)

    @patch("app.cli.workflow_refresh_to_sheets.handle_applications_sync_sheet")
    @patch("app.cli.workflow_refresh_to_sheets.handle_openings_sync_sheet")
    @patch("app.cli.workflow_refresh_to_sheets.handle_crawl_run")
    def test_summary_is_deterministic_json(
        self, mock_crawl, mock_openings, mock_apps
    ):
        """Output is a single valid JSON line with sorted keys."""
        mock_crawl.side_effect = _make_handler_mock(0, _ok_crawl_summary())
        mock_openings.side_effect = _make_handler_mock(0, _ok_openings_sync_summary())
        mock_apps.side_effect = _make_handler_mock(0, _ok_applications_sync_summary())

        buf = StringIO()
        with _redirect_stdout(buf):
            handle_workflow_refresh_to_sheets(_make_args())

        raw = buf.getvalue().strip()
        lines = raw.splitlines()
        self.assertEqual(len(lines), 1, "Summary must be a single JSON line")
        result = json.loads(lines[0])
        # Verify keys are sorted (deterministic)
        keys = list(result.keys())
        self.assertEqual(keys, sorted(keys))

    @patch("app.cli.workflow_refresh_to_sheets.handle_applications_sync_sheet")
    @patch("app.cli.workflow_refresh_to_sheets.handle_openings_sync_sheet")
    @patch("app.cli.workflow_refresh_to_sheets.handle_crawl_run")
    def test_orchestration_reuses_handler_summaries(
        self, mock_crawl, mock_openings, mock_apps
    ):
        """Final summary embeds each step's summary, not re-derived data."""
        crawl_summary = _ok_crawl_summary()
        openings_summary = _ok_openings_sync_summary()
        apps_summary = _ok_applications_sync_summary()

        mock_crawl.side_effect = _make_handler_mock(0, crawl_summary)
        mock_openings.side_effect = _make_handler_mock(0, openings_summary)
        mock_apps.side_effect = _make_handler_mock(0, apps_summary)

        buf = StringIO()
        with _redirect_stdout(buf):
            handle_workflow_refresh_to_sheets(_make_args())

        result = json.loads(buf.getvalue().strip())
        self.assertEqual(result["crawl_summary"], crawl_summary)
        self.assertEqual(result["openings_sync_summary"], openings_summary)
        self.assertEqual(result["applications_sync_summary"], apps_summary)


class WorkflowRefreshToSheetsCLIIntegrationTests(unittest.TestCase):
    """Subprocess-based tests for the CLI surface."""

    def setUp(self):
        self.root_dir = Path(tempfile.mkdtemp(prefix="fjc_test_wf_rts_")).resolve()
        config = load_config(self.root_dir)
        self.sqlite_path = config.database.sqlite_path
        bootstrap_from_config(config)
        self.env = os.environ.copy()
        self.env["PYTHONPATH"] = str(Path(__file__).parent.parent / "src")
        self.env["FASTJOBCRAWLER_SKIP_BOOTSTRAP"] = "1"

    def tearDown(self):
        shutil.rmtree(self.root_dir)

    def run_cli(self, args):
        cmd = [
            sys.executable, "-m", "app.cli.main",
            "--root-dir", str(self.root_dir),
            "workflow", "refresh-to-sheets",
            *args,
        ]
        return subprocess.run(cmd, capture_output=True, text=True, env=self.env)

    def test_missing_spreadsheet_id_rejected(self):
        """CLI rejects invocation without --spreadsheet-id."""
        result = self.run_cli([])
        self.assertNotEqual(result.returncode, 0)


def _redirect_stdout(buf):
    """Context manager to redirect stdout to a StringIO buffer."""
    from contextlib import redirect_stdout
    return redirect_stdout(buf)


if __name__ == "__main__":
    unittest.main()
