"""Tests for ``workflow recurring-proof-run``, ``workflow list-runs``,
and ``workflow inspect-run`` CLI commands (INIT-0055).

All underlying pipeline functions are mocked at the module boundary.
No live network, no Google Sheets, no real external I/O.
"""

from __future__ import annotations

import argparse
import json
import os
import tempfile
import unittest
from io import StringIO
from pathlib import Path
from unittest.mock import MagicMock, patch

from app.cli.workflow_recurring_proof_run import (
    _STEP_NAMES,
    _WORKFLOW_NAME,
    _run_single_iteration,
    handle_workflow_recurring_proof_run,
)
from app.cli.workflow_run_ledger import (
    handle_workflow_inspect_run,
    handle_workflow_list_runs,
)
from app.config import load_config
from app.db import bootstrap_from_config, connect_database
from app.db.persistence.workflow_runs import (
    create_workflow_run,
    get_workflow_run_by_id,
    list_workflow_run_steps,
    list_workflow_runs,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _ok_expansion():
    return {"status": "ok", "processed_source_count": 2}


def _ok_promotion():
    return {"candidates_promoted": 2, "dry_run": False}


def _ok_yield():
    return {"sources_computed": 3, "dry_run": False}


def _ok_evidence():
    return {"status": "ok", "total_harvested": 2}


def _ok_intelligence():
    return {"status": "ok", "total_built": 2}


def _ok_tracker_sync():
    return {"synced_count": 4, "spreadsheet_id": "SHEET1", "worksheet_name": "master_tracker"}


def _make_args(**overrides):
    defaults = dict(
        root_dir=None,
        spreadsheet_id="SHEET1",
        worksheet_name="master_tracker",
        iterations=1,
        interval_seconds=0,
        continue_on_error=False,
        dry_run=False,
        source_limit=None,
        candidate_limit=None,
        company_limit=None,
        page_limit=None,
        links_per_page_limit=None,
        min_confidence=0.0,
        only_missing_company_intelligence=False,
        only_missing_company_evidence=False,
        include_external_domains=True,
    )
    defaults.update(overrides)
    return argparse.Namespace(**defaults)


def _all_steps_succeed():
    return [
        patch("app.cli.workflow_build_proof_tracker._run_source_expansion", return_value=_ok_expansion()),
        patch("app.cli.workflow_build_proof_tracker._run_candidate_promotion", return_value=_ok_promotion()),
        patch("app.cli.workflow_build_proof_tracker._run_yield_computation", return_value=_ok_yield()),
        patch("app.cli.workflow_build_proof_tracker._run_company_evidence_harvest", return_value=_ok_evidence()),
        patch("app.cli.workflow_build_proof_tracker._run_company_intelligence", return_value=_ok_intelligence()),
        patch("app.cli.workflow_build_proof_tracker._run_master_tracker_sync", return_value=_ok_tracker_sync()),
    ]


class _BaseRecurringTest(unittest.TestCase):
    """Base with common setUp/tearDown for recurring tests."""

    def setUp(self):
        self._saved_db_path = os.environ.pop("FASTJOBCRAWLER_DB_PATH", None)
        self.root_dir = Path(tempfile.mkdtemp(prefix="fjc_test_rec_")).resolve()
        config = load_config(self.root_dir)
        self.sqlite_path = config.database.sqlite_path
        bootstrap_from_config(config)
        self.env = os.environ.copy()

    def tearDown(self):
        if self._saved_db_path is not None:
            os.environ["FASTJOBCRAWLER_DB_PATH"] = self._saved_db_path
        elif "FASTJOBCRAWLER_DB_PATH" in os.environ:
            del os.environ["FASTJOBCRAWLER_DB_PATH"]


class TestSingleIterationSuccess(_BaseRecurringTest):
    def test_single_iteration_records_run_and_steps(self):
        conn = connect_database(self.sqlite_path)
        args = _make_args(root_dir=self.root_dir)

        patches = _all_steps_succeed()
        for p in patches:
            p.start()
        try:
            result = _run_single_iteration(conn, args, 0)
        finally:
            for p in patches:
                p.stop()
            conn.close()

        self.assertEqual(result["status"], "ok")
        self.assertIsNone(result["step_failed"])
        self.assertIsNotNone(result["run_id"])
        self.assertEqual(result["iteration"], 0)

        conn2 = connect_database(self.sqlite_path)
        try:
            run = get_workflow_run_by_id(conn2, result["run_id"])
            self.assertEqual(run.status, "ok")
            self.assertIsNotNone(run.finished_at)
            self.assertIsNotNone(run.duration_seconds)
            self.assertIsNotNone(run.summary_json)

            steps = list_workflow_run_steps(conn2, result["run_id"])
            self.assertEqual(len(steps), 6)
            for step in steps:
                self.assertEqual(step.status, "ok")
                self.assertIsNotNone(step.finished_at)
        finally:
            conn2.close()


class TestSingleIterationFailure(_BaseRecurringTest):
    def test_iteration_failure_records_error(self):
        conn = connect_database(self.sqlite_path)
        args = _make_args(root_dir=self.root_dir)

        with patch("app.cli.workflow_build_proof_tracker._run_source_expansion", side_effect=RuntimeError("boom")):
            result = _run_single_iteration(conn, args, 0)
        conn.close()

        self.assertEqual(result["status"], "error")
        self.assertEqual(result["step_failed"], "source_expansion")
        self.assertEqual(result["error_message"], "boom")

        conn2 = connect_database(self.sqlite_path)
        try:
            run = get_workflow_run_by_id(conn2, result["run_id"])
            self.assertEqual(run.status, "error")
            self.assertEqual(run.error_message, "boom")

            steps = list_workflow_run_steps(conn2, result["run_id"])
            error_steps = [s for s in steps if s.status == "error"]
            self.assertEqual(len(error_steps), 1)
            self.assertEqual(error_steps[0].step_name, "source_expansion")
        finally:
            conn2.close()


class TestHandleRecurringHappyPath(_BaseRecurringTest):
    @patch("sys.stdout", new_callable=StringIO)
    def test_single_iteration_success(self, mock_stdout):
        args = _make_args(root_dir=self.root_dir, iterations=1)

        patches = _all_steps_succeed()
        for p in patches:
            p.start()
        try:
            code = handle_workflow_recurring_proof_run(args)
        finally:
            for p in patches:
                p.stop()

        self.assertEqual(code, 0)
        data = json.loads(mock_stdout.getvalue())
        self.assertEqual(data["final_status"], "ok")
        self.assertEqual(data["iterations_requested"], 1)
        self.assertEqual(data["iterations_completed"], 1)
        self.assertEqual(data["iterations_failed"], 0)
        self.assertEqual(len(data["run_ids"]), 1)
        self.assertEqual(data["workflow_name"], _WORKFLOW_NAME)
        self.assertEqual(data["spreadsheet_id"], "SHEET1")
        self.assertEqual(data["worksheet_name"], "master_tracker")

    @patch("sys.stdout", new_callable=StringIO)
    def test_multiple_iterations_success(self, mock_stdout):
        args = _make_args(root_dir=self.root_dir, iterations=3)

        patches = _all_steps_succeed()
        for p in patches:
            p.start()
        try:
            code = handle_workflow_recurring_proof_run(args)
        finally:
            for p in patches:
                p.stop()

        self.assertEqual(code, 0)
        data = json.loads(mock_stdout.getvalue())
        self.assertEqual(data["iterations_completed"], 3)
        self.assertEqual(data["iterations_failed"], 0)
        self.assertEqual(len(data["run_ids"]), 3)

    @patch("sys.stdout", new_callable=StringIO)
    def test_dry_run_propagated(self, mock_stdout):
        args = _make_args(root_dir=self.root_dir, dry_run=True)

        patches = _all_steps_succeed()
        for p in patches:
            p.start()
        try:
            code = handle_workflow_recurring_proof_run(args)
        finally:
            for p in patches:
                p.stop()

        self.assertEqual(code, 0)
        data = json.loads(mock_stdout.getvalue())
        self.assertTrue(data["dry_run"])

        conn = connect_database(self.sqlite_path)
        try:
            runs = list_workflow_runs(conn)
            self.assertEqual(len(runs), 1)
            self.assertEqual(runs[0].dry_run, 1)
        finally:
            conn.close()


class TestHandleRecurringFailFast(_BaseRecurringTest):
    @patch("sys.stdout", new_callable=StringIO)
    def test_fail_fast_stops_iterations(self, mock_stdout):
        call_count = [0]
        original_ok = _ok_expansion()

        def expansion_fail_second(conn, args):
            call_count[0] += 1
            if call_count[0] >= 2:
                raise RuntimeError("second iteration explosion")
            return original_ok

        args = _make_args(root_dir=self.root_dir, iterations=5)

        with patch("app.cli.workflow_build_proof_tracker._run_source_expansion", side_effect=expansion_fail_second), \
             patch("app.cli.workflow_build_proof_tracker._run_candidate_promotion", return_value=_ok_promotion()), \
             patch("app.cli.workflow_build_proof_tracker._run_yield_computation", return_value=_ok_yield()), \
             patch("app.cli.workflow_build_proof_tracker._run_company_evidence_harvest", return_value=_ok_evidence()), \
             patch("app.cli.workflow_build_proof_tracker._run_company_intelligence", return_value=_ok_intelligence()), \
             patch("app.cli.workflow_build_proof_tracker._run_master_tracker_sync", return_value=_ok_tracker_sync()):
            code = handle_workflow_recurring_proof_run(args)

        self.assertEqual(code, 2)
        data = json.loads(mock_stdout.getvalue())
        self.assertEqual(data["final_status"], "error")
        self.assertEqual(data["iterations_completed"], 1)
        self.assertEqual(data["iterations_failed"], 1)
        self.assertEqual(len(data["run_ids"]), 2)


class TestHandleRecurringContinueOnError(_BaseRecurringTest):
    @patch("sys.stdout", new_callable=StringIO)
    def test_continue_on_error_keeps_going(self, mock_stdout):
        call_count = [0]

        def expansion_fail_second(conn, args):
            call_count[0] += 1
            if call_count[0] == 2:
                raise RuntimeError("second boom")
            return _ok_expansion()

        args = _make_args(root_dir=self.root_dir, iterations=3, continue_on_error=True)

        with patch("app.cli.workflow_build_proof_tracker._run_source_expansion", side_effect=expansion_fail_second), \
             patch("app.cli.workflow_build_proof_tracker._run_candidate_promotion", return_value=_ok_promotion()), \
             patch("app.cli.workflow_build_proof_tracker._run_yield_computation", return_value=_ok_yield()), \
             patch("app.cli.workflow_build_proof_tracker._run_company_evidence_harvest", return_value=_ok_evidence()), \
             patch("app.cli.workflow_build_proof_tracker._run_company_intelligence", return_value=_ok_intelligence()), \
             patch("app.cli.workflow_build_proof_tracker._run_master_tracker_sync", return_value=_ok_tracker_sync()):
            code = handle_workflow_recurring_proof_run(args)

        self.assertEqual(code, 0)
        data = json.loads(mock_stdout.getvalue())
        self.assertEqual(data["final_status"], "partial")
        self.assertEqual(data["iterations_completed"], 2)
        self.assertEqual(data["iterations_failed"], 1)
        self.assertEqual(len(data["run_ids"]), 3)


class TestHandleRecurringMissingArgs(_BaseRecurringTest):
    @patch("sys.stderr", new_callable=StringIO)
    def test_missing_spreadsheet_id(self, mock_stderr):
        args = _make_args(root_dir=self.root_dir, spreadsheet_id=None)
        code = handle_workflow_recurring_proof_run(args)
        self.assertEqual(code, 2)


class TestStepRecording(_BaseRecurringTest):
    def test_all_six_steps_recorded(self):
        conn = connect_database(self.sqlite_path)
        args = _make_args(root_dir=self.root_dir)

        patches = _all_steps_succeed()
        for p in patches:
            p.start()
        try:
            result = _run_single_iteration(conn, args, 0)
        finally:
            for p in patches:
                p.stop()
            conn.close()

        conn2 = connect_database(self.sqlite_path)
        try:
            steps = list_workflow_run_steps(conn2, result["run_id"])
            step_names = [s.step_name for s in steps]
            self.assertEqual(step_names, _STEP_NAMES)
        finally:
            conn2.close()

    def test_failed_step_records_only_up_to_failure(self):
        conn = connect_database(self.sqlite_path)
        args = _make_args(root_dir=self.root_dir)

        with patch("app.cli.workflow_build_proof_tracker._run_source_expansion", return_value=_ok_expansion()), \
             patch("app.cli.workflow_build_proof_tracker._run_candidate_promotion", side_effect=RuntimeError("fail")):
            result = _run_single_iteration(conn, args, 0)
        conn.close()

        conn2 = connect_database(self.sqlite_path)
        try:
            steps = list_workflow_run_steps(conn2, result["run_id"])
            self.assertEqual(len(steps), 2)
            self.assertEqual(steps[0].status, "ok")
            self.assertEqual(steps[1].status, "error")
            self.assertEqual(steps[1].error_message, "fail")
        finally:
            conn2.close()


class TestIntervalSleep(_BaseRecurringTest):
    @patch("sys.stdout", new_callable=StringIO)
    @patch("app.cli.workflow_recurring_proof_run._sleep")
    def test_sleep_called_between_iterations(self, mock_sleep, mock_stdout):
        args = _make_args(root_dir=self.root_dir, iterations=2, interval_seconds=60)

        patches = _all_steps_succeed()
        for p in patches:
            p.start()
        try:
            code = handle_workflow_recurring_proof_run(args)
        finally:
            for p in patches:
                p.stop()

        self.assertEqual(code, 0)
        mock_sleep.assert_called_once_with(60)

    @patch("sys.stdout", new_callable=StringIO)
    @patch("app.cli.workflow_recurring_proof_run._sleep")
    def test_no_sleep_before_first_iteration(self, mock_sleep, mock_stdout):
        args = _make_args(root_dir=self.root_dir, iterations=1, interval_seconds=60)

        patches = _all_steps_succeed()
        for p in patches:
            p.start()
        try:
            code = handle_workflow_recurring_proof_run(args)
        finally:
            for p in patches:
                p.stop()

        self.assertEqual(code, 0)
        mock_sleep.assert_not_called()


class TestDeterministicJsonOutput(_BaseRecurringTest):
    @patch("sys.stdout", new_callable=StringIO)
    def test_json_keys_sorted(self, mock_stdout):
        args = _make_args(root_dir=self.root_dir)

        patches = _all_steps_succeed()
        for p in patches:
            p.start()
        try:
            handle_workflow_recurring_proof_run(args)
        finally:
            for p in patches:
                p.stop()

        raw = mock_stdout.getvalue().strip()
        data = json.loads(raw)
        expected_keys = sorted(data.keys())
        self.assertEqual(list(data.keys()), expected_keys)

    @patch("sys.stdout", new_callable=StringIO)
    def test_output_is_valid_json(self, mock_stdout):
        args = _make_args(root_dir=self.root_dir)

        patches = _all_steps_succeed()
        for p in patches:
            p.start()
        try:
            handle_workflow_recurring_proof_run(args)
        finally:
            for p in patches:
                p.stop()

        json.loads(mock_stdout.getvalue())


# ---------------------------------------------------------------------------
# List-runs and inspect-run tests
# ---------------------------------------------------------------------------

class TestHandleListRuns(_BaseRecurringTest):
    @patch("sys.stdout", new_callable=StringIO)
    def test_empty_list(self, mock_stdout):
        args = _make_args(root_dir=self.root_dir, workflow_name=None, status=None, limit=None)
        code = handle_workflow_list_runs(args)
        self.assertEqual(code, 0)
        data = json.loads(mock_stdout.getvalue())
        self.assertEqual(data, [])

    @patch("sys.stdout", new_callable=StringIO)
    def test_returns_runs(self, mock_stdout):
        conn = connect_database(self.sqlite_path)
        create_workflow_run(conn, workflow_name="wf1")
        create_workflow_run(conn, workflow_name="wf2")
        conn.commit()
        conn.close()

        args = _make_args(root_dir=self.root_dir, workflow_name=None, status=None, limit=None)
        code = handle_workflow_list_runs(args)
        self.assertEqual(code, 0)
        data = json.loads(mock_stdout.getvalue())
        self.assertEqual(len(data), 2)

    @patch("sys.stdout", new_callable=StringIO)
    def test_filter_by_workflow_name(self, mock_stdout):
        conn = connect_database(self.sqlite_path)
        create_workflow_run(conn, workflow_name="alpha")
        create_workflow_run(conn, workflow_name="beta")
        conn.commit()
        conn.close()

        args = _make_args(root_dir=self.root_dir, workflow_name="alpha", status=None, limit=None)
        code = handle_workflow_list_runs(args)
        self.assertEqual(code, 0)
        data = json.loads(mock_stdout.getvalue())
        self.assertEqual(len(data), 1)
        self.assertEqual(data[0]["workflow_name"], "alpha")

    @patch("sys.stdout", new_callable=StringIO)
    def test_filter_by_status(self, mock_stdout):
        conn = connect_database(self.sqlite_path)
        from app.db.persistence.workflow_runs import finish_workflow_run
        r1 = create_workflow_run(conn, workflow_name="wf")
        finish_workflow_run(conn, r1.id, status="ok")
        r2 = create_workflow_run(conn, workflow_name="wf")
        finish_workflow_run(conn, r2.id, status="error")
        conn.commit()
        conn.close()

        args = _make_args(root_dir=self.root_dir, workflow_name=None, status="error", limit=None)
        code = handle_workflow_list_runs(args)
        self.assertEqual(code, 0)
        data = json.loads(mock_stdout.getvalue())
        self.assertEqual(len(data), 1)
        self.assertEqual(data[0]["status"], "error")

    @patch("sys.stdout", new_callable=StringIO)
    def test_limit(self, mock_stdout):
        conn = connect_database(self.sqlite_path)
        for _ in range(5):
            create_workflow_run(conn, workflow_name="wf")
        conn.commit()
        conn.close()

        args = _make_args(root_dir=self.root_dir, workflow_name=None, status=None, limit=2)
        code = handle_workflow_list_runs(args)
        self.assertEqual(code, 0)
        data = json.loads(mock_stdout.getvalue())
        self.assertEqual(len(data), 2)


class TestHandleInspectRun(_BaseRecurringTest):
    @patch("sys.stdout", new_callable=StringIO)
    def test_inspect_existing_run_with_steps(self, mock_stdout):
        conn = connect_database(self.sqlite_path)
        from app.db.persistence.workflow_runs import (
            create_workflow_run_step,
            finish_workflow_run,
            finish_workflow_run_step,
        )
        run = create_workflow_run(conn, workflow_name="test-wf")
        step1 = create_workflow_run_step(conn, workflow_run_id=run.id, step_name="expansion")
        finish_workflow_run_step(conn, step1.id, status="ok", duration_seconds=1.0)
        step2 = create_workflow_run_step(conn, workflow_run_id=run.id, step_name="promotion")
        finish_workflow_run_step(conn, step2.id, status="error", error_message="fail")
        finish_workflow_run(conn, run.id, status="error", error_message="fail")
        conn.commit()
        conn.close()

        args = _make_args(root_dir=self.root_dir, run_id=run.id)
        code = handle_workflow_inspect_run(args)
        self.assertEqual(code, 0)
        data = json.loads(mock_stdout.getvalue())
        self.assertEqual(data["id"], run.id)
        self.assertEqual(data["workflow_name"], "test-wf")
        self.assertEqual(data["status"], "error")
        self.assertIn("steps", data)
        self.assertEqual(len(data["steps"]), 2)
        self.assertEqual(data["steps"][0]["step_name"], "expansion")
        self.assertEqual(data["steps"][1]["step_name"], "promotion")

    @patch("sys.stdout", new_callable=StringIO)
    def test_inspect_nonexistent_run(self, mock_stdout):
        args = _make_args(root_dir=self.root_dir, run_id=99999)
        code = handle_workflow_inspect_run(args)
        self.assertEqual(code, 1)
        data = json.loads(mock_stdout.getvalue())
        self.assertIn("error", data)

    @patch("sys.stderr", new_callable=StringIO)
    def test_missing_run_id(self, mock_stderr):
        args = _make_args(root_dir=self.root_dir, run_id=None)
        code = handle_workflow_inspect_run(args)
        self.assertEqual(code, 2)

    @patch("sys.stdout", new_callable=StringIO)
    def test_inspect_output_is_sorted_json(self, mock_stdout):
        conn = connect_database(self.sqlite_path)
        run = create_workflow_run(conn, workflow_name="wf")
        conn.commit()
        conn.close()

        args = _make_args(root_dir=self.root_dir, run_id=run.id)
        handle_workflow_inspect_run(args)
        data = json.loads(mock_stdout.getvalue())
        top_keys = [k for k in data.keys() if k != "steps"]
        self.assertEqual(top_keys, sorted(top_keys))


if __name__ == "__main__":
    unittest.main()
