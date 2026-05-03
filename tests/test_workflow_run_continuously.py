"""Tests for ``workflow run-continuously`` and ``workflow stop-worker``
(INIT-0057).

All underlying pipeline step functions are mocked at the module boundary.
No live network, no Google Sheets, no real external I/O.
"""

from __future__ import annotations

import argparse
import json
import os
import tempfile
import time
import unittest
from io import StringIO
from pathlib import Path
from unittest.mock import MagicMock, patch, call

from app.config import load_config
from app.db import bootstrap_from_config, connect_database
from app.db.persistence.workflow_runs import (
    get_workflow_run_by_id,
    list_workflow_run_steps,
    list_workflow_runs,
)
from app.workers.continuous import (
    LOCK_FILENAME,
    STOP_FILENAME,
    CycleBudget,
    WorkerConfig,
    _STEP_NAMES,
    _WORKFLOW_NAME,
    acquire_lock,
    clear_stop,
    is_stop_requested,
    read_lock,
    release_lock,
    request_stop,
    run_single_cycle,
    run_worker,
)
from app.cli.workflow_run_continuously import (
    handle_workflow_run_continuously,
    handle_workflow_stop_worker,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _ok_seed_discovery(conn, budget, dry_run):
    return {"pages_scanned": 2, "candidates_created": 5}


def _ok_expansion(conn, budget, dry_run):
    return {"status": "ok", "processed_source_count": 2}


def _ok_promotion(conn, budget, dry_run):
    return {"candidates_promoted": 2, "dry_run": False}


def _ok_crawl_openings(conn, budget, dry_run):
    return {"total_selected": 2, "total_parsed": 10, "total_persisted": 8}


def _ok_qualification(conn, budget, dry_run):
    return {"status": "ok", "qualified": 5, "rejected": 3, "dry_run": dry_run}


def _ok_cv_generation(conn, budget, dry_run):
    return {"status": "ok", "selected": 5, "generated": 3, "skipped_existing": 2}


def _ok_evidence(conn, budget, dry_run):
    return {"status": "ok", "total_harvested": 2}


def _ok_intelligence(conn, budget, dry_run):
    return {"status": "ok", "total_built": 2}


def _ok_candidate_generation(conn, budget, dry_run):
    return {"status": "ok", "generated": 0}


def _ok_auto_apply(conn, budget, dry_run):
    return {"status": "ok", "selected": 0, "sent": 0}


def _ok_tracker_refresh(conn, budget, dry_run):
    return {"total_rows": 4, "row_type_counts": {"application_opening": 2, "opening_only": 2}}


def _ok_sheets_sync(conn, config):
    return {"status": "ok", "synced_count": 4}


def _make_args(**overrides):
    defaults = dict(
        root_dir=None,
        once=False,
        max_cycles=None,
        sleep_seconds=0,
        continue_on_error=False,
        dry_run=False,
        spreadsheet_id=None,
        worksheet_name="master_tracker",
        max_sources_expand=None,
        max_candidate_promotions=None,
        max_sources_crawl=None,
        max_cv_generations=None,
        max_companies_harvest=None,
        max_companies_intelligence=None,
        max_motivation_letters=None,
        max_auto_applications=None,
        page_limit=None,
        links_per_page_limit=None,
        min_confidence=0.0,
    )
    defaults.update(overrides)
    return argparse.Namespace(**defaults)


def _all_steps_patches():
    """Return context managers that mock all 13 pipeline steps to succeed."""
    return [
        patch("app.workers.continuous._run_step_seed_discovery", side_effect=_ok_seed_discovery),
        patch("app.workers.continuous._run_step_source_expansion", side_effect=_ok_expansion),
        patch("app.workers.continuous._run_step_candidate_promotion", side_effect=_ok_promotion),
        patch("app.workers.continuous._run_step_crawl_openings", side_effect=_ok_crawl_openings),
        patch("app.workers.continuous._run_step_qualification", side_effect=_ok_qualification),
        patch("app.workers.continuous._run_step_cv_generation", side_effect=_ok_cv_generation),
        patch("app.workers.continuous._run_step_company_evidence_harvest", side_effect=_ok_evidence),
        patch("app.workers.continuous._run_step_company_intelligence", side_effect=_ok_intelligence),
        patch("app.workers.continuous._run_step_candidate_generation", side_effect=_ok_candidate_generation),
        patch("app.workers.continuous._run_step_auto_apply", side_effect=_ok_auto_apply),
        patch("app.workers.continuous._run_step_followup_dispatch", return_value={"status": "ok", "dispatched": 0, "failed": 0, "dry_run": True}),
        patch("app.workers.continuous._run_step_response_detection", return_value={"status": "skipped", "reason": "imap not configured"}),
        patch("app.workers.continuous._run_step_master_tracker_refresh", side_effect=_ok_tracker_refresh),
        patch("app.workers.continuous._run_step_sheets_sync", side_effect=_ok_sheets_sync),
    ]


class _BaseWorkerTest(unittest.TestCase):
    """Base with common setUp/tearDown."""

    def setUp(self):
        self._saved_db_path = os.environ.pop("FASTJOBCRAWLER_DB_PATH", None)
        self.root_dir = Path(tempfile.mkdtemp(prefix="fjc_test_cw_")).resolve()
        config = load_config(self.root_dir)
        self.data_dir = config.paths.data_dir
        self.sqlite_path = config.database.sqlite_path
        bootstrap_from_config(config)

    def tearDown(self):
        if self._saved_db_path is not None:
            os.environ["FASTJOBCRAWLER_DB_PATH"] = self._saved_db_path
        elif "FASTJOBCRAWLER_DB_PATH" in os.environ:
            del os.environ["FASTJOBCRAWLER_DB_PATH"]
        # Cleanup lock/stop files
        for fn in (LOCK_FILENAME, STOP_FILENAME):
            p = self.data_dir / fn
            if p.exists():
                p.unlink()


# ===========================================================================
# Lock management tests
# ===========================================================================

class TestLockAcquireRelease(_BaseWorkerTest):
    def test_acquire_lock_success(self):
        self.assertTrue(acquire_lock(self.data_dir))
        self.assertTrue((self.data_dir / LOCK_FILENAME).exists())
        info = read_lock(self.data_dir)
        self.assertIn("pid", info)
        self.assertIn("started_at", info)
        release_lock(self.data_dir)
        self.assertFalse((self.data_dir / LOCK_FILENAME).exists())

    def test_second_acquire_rejected(self):
        self.assertTrue(acquire_lock(self.data_dir))
        self.assertFalse(acquire_lock(self.data_dir))
        release_lock(self.data_dir)

    def test_release_idempotent(self):
        release_lock(self.data_dir)
        release_lock(self.data_dir)  # no error


class TestReadLockEmpty(_BaseWorkerTest):
    def test_read_lock_when_no_lock(self):
        self.assertIsNone(read_lock(self.data_dir))


# ===========================================================================
# Stop file tests
# ===========================================================================

class TestStopFile(_BaseWorkerTest):
    def test_stop_not_requested_initially(self):
        self.assertFalse(is_stop_requested(self.data_dir))

    def test_request_and_check_stop(self):
        request_stop(self.data_dir)
        self.assertTrue(is_stop_requested(self.data_dir))

    def test_clear_stop(self):
        request_stop(self.data_dir)
        clear_stop(self.data_dir)
        self.assertFalse(is_stop_requested(self.data_dir))

    def test_clear_stop_when_none(self):
        clear_stop(self.data_dir)  # no error


# ===========================================================================
# Single cycle tests
# ===========================================================================

class TestSingleCycleSuccess(_BaseWorkerTest):
    def test_all_steps_recorded(self):
        conn = connect_database(self.sqlite_path)
        config = WorkerConfig(mode="once", dry_run=False)

        patches = _all_steps_patches()
        for p in patches:
            p.start()
        try:
            result = run_single_cycle(conn, config, 0, self.data_dir)
        finally:
            for p in patches:
                p.stop()
            conn.close()

        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["cycle"], 0)
        self.assertIsNone(result["step_failed"])
        self.assertFalse(result["stopped_early"])
        self.assertIsNotNone(result["run_id"])

        # Verify ledger
        conn2 = connect_database(self.sqlite_path)
        try:
            run = get_workflow_run_by_id(conn2, result["run_id"])
            self.assertEqual(run.status, "ok")
            self.assertEqual(run.workflow_name, _WORKFLOW_NAME)
            self.assertIsNotNone(run.finished_at)

            steps = list_workflow_run_steps(conn2, result["run_id"])
            self.assertEqual(len(steps), 14)
            for step in steps:
                self.assertEqual(step.status, "ok")
        finally:
            conn2.close()


class TestSingleCycleStepFailure(_BaseWorkerTest):
    def test_failure_at_evidence_harvest(self):
        conn = connect_database(self.sqlite_path)
        config = WorkerConfig(mode="once")

        with patch("app.workers.continuous._run_step_seed_discovery", side_effect=_ok_seed_discovery), \
             patch("app.workers.continuous._run_step_source_expansion", side_effect=_ok_expansion), \
             patch("app.workers.continuous._run_step_candidate_promotion", side_effect=_ok_promotion), \
             patch("app.workers.continuous._run_step_crawl_openings", side_effect=_ok_crawl_openings), \
             patch("app.workers.continuous._run_step_qualification", side_effect=_ok_qualification), \
             patch("app.workers.continuous._run_step_cv_generation", side_effect=_ok_cv_generation), \
             patch("app.workers.continuous._run_step_company_evidence_harvest", side_effect=RuntimeError("harvest boom")):
            result = run_single_cycle(conn, config, 0, self.data_dir)
        conn.close()

        self.assertEqual(result["status"], "error")
        self.assertEqual(result["step_failed"], "company_evidence_harvest")
        self.assertIn("harvest boom", result["error_message"])

        # Unreached steps should be None
        self.assertIsNone(result["steps"]["company_intelligence"])
        self.assertIsNone(result["steps"]["candidate_generation"])
        self.assertIsNone(result["steps"]["auto_apply"])
        self.assertIsNone(result["steps"]["master_tracker_refresh"])
        self.assertIsNone(result["steps"]["sheets_sync"])


class TestSingleCycleStopMidCycle(_BaseWorkerTest):
    def test_stop_detected_between_steps(self):
        conn = connect_database(self.sqlite_path)
        config = WorkerConfig(mode="once")

        call_count = [0]

        def _fake_is_stop(data_dir):
            call_count[0] += 1
            # After 3 steps complete, stop is requested
            if call_count[0] >= 4:
                return True
            return False

        with patch("app.workers.continuous._run_step_seed_discovery", side_effect=_ok_seed_discovery), \
             patch("app.workers.continuous._run_step_source_expansion", side_effect=_ok_expansion), \
             patch("app.workers.continuous._run_step_candidate_promotion", side_effect=_ok_promotion), \
             patch("app.workers.continuous._run_step_crawl_openings", side_effect=_ok_crawl_openings), \
             patch("app.workers.continuous._run_step_qualification", side_effect=_ok_qualification), \
             patch("app.workers.continuous._run_step_cv_generation", side_effect=_ok_cv_generation), \
             patch("app.workers.continuous._run_step_company_evidence_harvest", side_effect=_ok_evidence), \
             patch("app.workers.continuous.is_stop_requested", side_effect=_fake_is_stop):
            result = run_single_cycle(conn, config, 0, self.data_dir)
        conn.close()

        self.assertTrue(result["stopped_early"])
        self.assertEqual(result["status"], "stopped")


# ===========================================================================
# Sheets sync tolerance tests
# ===========================================================================

class TestSheetsSyncSkipped(_BaseWorkerTest):
    def test_no_spreadsheet_id_skips_sync(self):
        conn = connect_database(self.sqlite_path)
        config = WorkerConfig(mode="once", spreadsheet_id=None)

        patches = [
            patch("app.workers.continuous._run_step_seed_discovery", side_effect=_ok_seed_discovery),
            patch("app.workers.continuous._run_step_source_expansion", side_effect=_ok_expansion),
            patch("app.workers.continuous._run_step_candidate_promotion", side_effect=_ok_promotion),
            patch("app.workers.continuous._run_step_crawl_openings", side_effect=_ok_crawl_openings),
            patch("app.workers.continuous._run_step_qualification", side_effect=_ok_qualification),
            patch("app.workers.continuous._run_step_cv_generation", side_effect=_ok_cv_generation),
            patch("app.workers.continuous._run_step_company_evidence_harvest", side_effect=_ok_evidence),
            patch("app.workers.continuous._run_step_company_intelligence", side_effect=_ok_intelligence),
            patch("app.workers.continuous._run_step_candidate_generation", side_effect=_ok_candidate_generation),
            patch("app.workers.continuous._run_step_auto_apply", side_effect=_ok_auto_apply),
            patch("app.workers.continuous._run_step_master_tracker_refresh", side_effect=_ok_tracker_refresh),
        ]
        for p in patches:
            p.start()
        try:
            # Don't mock sheets_sync — let the real one run (no spreadsheet_id)
            result = run_single_cycle(conn, config, 0, self.data_dir)
        finally:
            for p in patches:
                p.stop()
            conn.close()

        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["steps"]["sheets_sync"]["status"], "skipped")
        self.assertIn("no spreadsheet_id", result["steps"]["sheets_sync"]["reason"])


class TestSheetsSyncAuthFailure(_BaseWorkerTest):
    def test_auth_failure_does_not_crash_cycle(self):
        conn = connect_database(self.sqlite_path)
        config = WorkerConfig(mode="once", spreadsheet_id="FAKE_SHEET")

        with patch("app.workers.continuous._run_step_seed_discovery", side_effect=_ok_seed_discovery), \
             patch("app.workers.continuous._run_step_source_expansion", side_effect=_ok_expansion), \
             patch("app.workers.continuous._run_step_candidate_promotion", side_effect=_ok_promotion), \
             patch("app.workers.continuous._run_step_crawl_openings", side_effect=_ok_crawl_openings), \
             patch("app.workers.continuous._run_step_qualification", side_effect=_ok_qualification), \
             patch("app.workers.continuous._run_step_cv_generation", side_effect=_ok_cv_generation), \
             patch("app.workers.continuous._run_step_company_evidence_harvest", side_effect=_ok_evidence), \
             patch("app.workers.continuous._run_step_company_intelligence", side_effect=_ok_intelligence), \
             patch("app.workers.continuous._run_step_candidate_generation", side_effect=_ok_candidate_generation), \
             patch("app.workers.continuous._run_step_auto_apply", side_effect=_ok_auto_apply), \
             patch("app.workers.continuous._run_step_master_tracker_refresh", side_effect=_ok_tracker_refresh), \
             patch("app.workers.continuous._run_step_sheets_sync", return_value={"status": "skipped", "reason": "sheets auth failed: no creds"}):
            result = run_single_cycle(conn, config, 0, self.data_dir)
        conn.close()

        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["steps"]["sheets_sync"]["status"], "skipped")


# ===========================================================================
# run_worker tests — once mode
# ===========================================================================

class TestRunWorkerOnce(_BaseWorkerTest):
    @patch("app.workers.continuous._print")
    def test_once_mode_single_cycle(self, mock_print):
        config = WorkerConfig(mode="once")

        patches = _all_steps_patches()
        for p in patches:
            p.start()
        try:
            result = run_worker(self.data_dir, self.sqlite_path, config)
        finally:
            for p in patches:
                p.stop()

        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["mode"], "once")
        self.assertEqual(result["cycles_completed"], 1)
        self.assertEqual(result["cycles_failed"], 0)
        self.assertEqual(len(result["run_ids"]), 1)
        # Lock released
        self.assertFalse((self.data_dir / LOCK_FILENAME).exists())


# ===========================================================================
# run_worker tests — loop mode with max_cycles
# ===========================================================================

class TestRunWorkerLoopMaxCycles(_BaseWorkerTest):
    @patch("app.workers.continuous._print")
    @patch("app.workers.continuous._sleep")
    def test_loop_3_cycles(self, mock_sleep, mock_print):
        config = WorkerConfig(mode="loop", max_cycles=3, sleep_seconds=10)

        patches = _all_steps_patches()
        for p in patches:
            p.start()
        try:
            result = run_worker(self.data_dir, self.sqlite_path, config)
        finally:
            for p in patches:
                p.stop()

        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["mode"], "loop")
        self.assertEqual(result["cycles_completed"], 3)
        self.assertEqual(result["cycles_failed"], 0)
        self.assertEqual(len(result["run_ids"]), 3)
        # Sleep called between cycles (2 times for 3 cycles)
        self.assertEqual(mock_sleep.call_count, 2)
        # Lock released
        self.assertFalse((self.data_dir / LOCK_FILENAME).exists())


# ===========================================================================
# Stop file detection tests (worker level)
# ===========================================================================

class TestRunWorkerStopBeforeCycle(_BaseWorkerTest):
    @patch("app.workers.continuous._print")
    def test_stop_before_first_cycle(self, mock_print):
        request_stop(self.data_dir)
        config = WorkerConfig(mode="loop", max_cycles=5)

        # The stop file is cleared at start by run_worker, so we need to
        # re-request stop after clear_stop is called.
        # Actually run_worker calls clear_stop at start. Let's patch
        # is_stop_requested to return True on the first check.
        original_clear = clear_stop
        stop_set = [False]

        def _intercept_clear(d):
            original_clear(d)
            # Re-create stop file right after clearing
            request_stop(d)

        with patch("app.workers.continuous.clear_stop", side_effect=_intercept_clear):
            patches = _all_steps_patches()
            for p in patches:
                p.start()
            try:
                result = run_worker(self.data_dir, self.sqlite_path, config)
            finally:
                for p in patches:
                    p.stop()

        self.assertEqual(result["status"], "stopped")
        self.assertTrue(result["stopped"])
        self.assertEqual(result["cycles_completed"], 0)


class TestRunWorkerStopMidLoop(_BaseWorkerTest):
    @patch("app.workers.continuous._print")
    @patch("app.workers.continuous._sleep")
    def test_stop_after_2_cycles(self, mock_sleep, mock_print):
        config = WorkerConfig(mode="loop", max_cycles=10, sleep_seconds=5)

        cycle_count = [0]

        original_is_stop = is_stop_requested

        def _count_cycles_then_stop(data_dir):
            # After cycle completes, check is called during sleep check
            if cycle_count[0] >= 2:
                return True
            return False

        original_run = run_single_cycle

        def _counting_cycle(conn, cfg, idx, dd):
            result = original_run(conn, cfg, idx, dd)
            cycle_count[0] += 1
            return result

        patches = _all_steps_patches()
        for p in patches:
            p.start()
        try:
            with patch("app.workers.continuous.is_stop_requested", side_effect=_count_cycles_then_stop), \
                 patch("app.workers.continuous.run_single_cycle", side_effect=_counting_cycle):
                result = run_worker(self.data_dir, self.sqlite_path, config)
        finally:
            for p in patches:
                p.stop()

        self.assertEqual(result["status"], "stopped")
        self.assertTrue(result["stopped"])
        self.assertEqual(result["cycles_completed"], 2)


# ===========================================================================
# Lock rejection tests
# ===========================================================================

class TestRunWorkerLockRejection(_BaseWorkerTest):
    @patch("app.workers.continuous._print")
    def test_second_worker_rejected(self, mock_print):
        # Acquire lock manually (simulate a running worker)
        acquire_lock(self.data_dir)

        config = WorkerConfig(mode="once")
        result = run_worker(self.data_dir, self.sqlite_path, config)

        self.assertEqual(result["status"], "rejected")
        self.assertIn("already running", result["reason"])
        self.assertIsNotNone(result["lock_info"])

        # Cleanup
        release_lock(self.data_dir)


class TestLockReleasedOnSuccess(_BaseWorkerTest):
    @patch("app.workers.continuous._print")
    def test_lock_released_after_success(self, mock_print):
        config = WorkerConfig(mode="once")

        patches = _all_steps_patches()
        for p in patches:
            p.start()
        try:
            result = run_worker(self.data_dir, self.sqlite_path, config)
        finally:
            for p in patches:
                p.stop()

        self.assertEqual(result["status"], "ok")
        self.assertFalse((self.data_dir / LOCK_FILENAME).exists())


class TestLockReleasedOnFailure(_BaseWorkerTest):
    @patch("app.workers.continuous._print")
    def test_lock_released_after_failure(self, mock_print):
        config = WorkerConfig(mode="once")

        with patch("app.workers.continuous._run_step_seed_discovery", side_effect=RuntimeError("boom")):
            result = run_worker(self.data_dir, self.sqlite_path, config)

        self.assertEqual(result["status"], "error")
        self.assertFalse((self.data_dir / LOCK_FILENAME).exists())


# ===========================================================================
# Continue-on-error tests
# ===========================================================================

class TestContinueOnError(_BaseWorkerTest):
    @patch("app.workers.continuous._print")
    @patch("app.workers.continuous._sleep")
    def test_continues_after_failure(self, mock_sleep, mock_print):
        config = WorkerConfig(mode="loop", max_cycles=3, sleep_seconds=0, continue_on_error=True)

        call_count = [0]

        def _fail_first_expansion(conn, budget, dry_run):
            call_count[0] += 1
            if call_count[0] == 1:
                raise RuntimeError("first cycle fails")
            return {"status": "ok", "processed_source_count": 1}

        with patch("app.workers.continuous._run_step_seed_discovery", side_effect=_ok_seed_discovery), \
             patch("app.workers.continuous._run_step_source_expansion", side_effect=_fail_first_expansion), \
             patch("app.workers.continuous._run_step_candidate_promotion", side_effect=_ok_promotion), \
             patch("app.workers.continuous._run_step_crawl_openings", side_effect=_ok_crawl_openings), \
             patch("app.workers.continuous._run_step_qualification", side_effect=_ok_qualification), \
             patch("app.workers.continuous._run_step_cv_generation", side_effect=_ok_cv_generation), \
             patch("app.workers.continuous._run_step_company_evidence_harvest", side_effect=_ok_evidence), \
             patch("app.workers.continuous._run_step_company_intelligence", side_effect=_ok_intelligence), \
             patch("app.workers.continuous._run_step_candidate_generation", side_effect=_ok_candidate_generation), \
             patch("app.workers.continuous._run_step_auto_apply", side_effect=_ok_auto_apply), \
             patch("app.workers.continuous._run_step_master_tracker_refresh", side_effect=_ok_tracker_refresh), \
             patch("app.workers.continuous._run_step_sheets_sync", side_effect=_ok_sheets_sync):
            result = run_worker(self.data_dir, self.sqlite_path, config)

        self.assertEqual(result["status"], "partial")
        self.assertEqual(result["cycles_completed"], 2)
        self.assertEqual(result["cycles_failed"], 1)
        self.assertEqual(len(result["run_ids"]), 3)


class TestFailFastBehavior(_BaseWorkerTest):
    @patch("app.workers.continuous._print")
    @patch("app.workers.continuous._sleep")
    def test_stops_on_first_failure_by_default(self, mock_sleep, mock_print):
        config = WorkerConfig(mode="loop", max_cycles=5, sleep_seconds=0, continue_on_error=False)

        with patch("app.workers.continuous._run_step_seed_discovery", side_effect=RuntimeError("boom")):
            result = run_worker(self.data_dir, self.sqlite_path, config)

        self.assertEqual(result["status"], "error")
        self.assertEqual(result["cycles_completed"], 0)
        self.assertEqual(result["cycles_failed"], 1)
        self.assertEqual(len(result["run_ids"]), 1)


# ===========================================================================
# Ledger recording tests
# ===========================================================================

class TestLedgerRecording(_BaseWorkerTest):
    @patch("app.workers.continuous._print")
    def test_cycles_recorded_in_ledger(self, mock_print):
        config = WorkerConfig(mode="once")

        patches = _all_steps_patches()
        for p in patches:
            p.start()
        try:
            result = run_worker(self.data_dir, self.sqlite_path, config)
        finally:
            for p in patches:
                p.stop()

        conn = connect_database(self.sqlite_path)
        try:
            runs = list_workflow_runs(conn, workflow_name=_WORKFLOW_NAME)
            self.assertEqual(len(runs), 1)
            self.assertEqual(runs[0].workflow_name, _WORKFLOW_NAME)
            self.assertEqual(runs[0].triggered_by, "continuous-worker")
            self.assertEqual(runs[0].status, "ok")

            steps = list_workflow_run_steps(conn, runs[0].id)
            self.assertEqual(len(steps), 14)
            step_names = [s.step_name for s in steps]
            self.assertEqual(step_names, _STEP_NAMES)
        finally:
            conn.close()


# ===========================================================================
# JSON summary shape tests
# ===========================================================================

class TestJSONSummaryShape(_BaseWorkerTest):
    @patch("app.workers.continuous._print")
    def test_summary_has_required_keys(self, mock_print):
        config = WorkerConfig(mode="once")

        patches = _all_steps_patches()
        for p in patches:
            p.start()
        try:
            result = run_worker(self.data_dir, self.sqlite_path, config)
        finally:
            for p in patches:
                p.stop()

        required_keys = {
            "status", "mode", "cycles_completed", "cycles_failed",
            "max_cycles", "stopped", "run_ids", "dry_run",
        }
        self.assertTrue(required_keys.issubset(result.keys()))
        self.assertIsInstance(result["run_ids"], list)
        self.assertIsInstance(result["cycles_completed"], int)
        self.assertIsInstance(result["cycles_failed"], int)
        self.assertIsInstance(result["stopped"], bool)
        self.assertIsInstance(result["dry_run"], bool)

    @patch("app.workers.continuous._print")
    def test_cycle_result_has_required_keys(self, mock_print):
        conn = connect_database(self.sqlite_path)
        config = WorkerConfig(mode="once")

        patches = _all_steps_patches()
        for p in patches:
            p.start()
        try:
            cycle_result = run_single_cycle(conn, config, 0, self.data_dir)
        finally:
            for p in patches:
                p.stop()
            conn.close()

        required_keys = {
            "run_id", "cycle", "status", "step_failed",
            "stopped_early", "error_message", "duration_seconds", "steps",
        }
        self.assertTrue(required_keys.issubset(cycle_result.keys()))
        self.assertIsInstance(cycle_result["steps"], dict)
        for sn in _STEP_NAMES:
            self.assertIn(sn, cycle_result["steps"])


# ===========================================================================
# CLI handler tests
# ===========================================================================

class TestCLIHandlerOnce(_BaseWorkerTest):
    @patch("sys.stdout", new_callable=StringIO)
    @patch("app.workers.continuous._print")
    def test_once_mode_via_cli(self, mock_wprint, mock_stdout):
        args = _make_args(root_dir=self.root_dir, once=True)

        patches = _all_steps_patches()
        for p in patches:
            p.start()
        try:
            code = handle_workflow_run_continuously(args)
        finally:
            for p in patches:
                p.stop()

        self.assertEqual(code, 0)
        data = json.loads(mock_stdout.getvalue())
        self.assertEqual(data["status"], "ok")
        self.assertEqual(data["mode"], "once")
        self.assertEqual(data["cycles_completed"], 1)


class TestCLIHandlerLoop(_BaseWorkerTest):
    @patch("sys.stdout", new_callable=StringIO)
    @patch("app.workers.continuous._sleep")
    @patch("app.workers.continuous._print")
    def test_loop_mode_via_cli(self, mock_wprint, mock_sleep, mock_stdout):
        args = _make_args(root_dir=self.root_dir, once=False, max_cycles=2, sleep_seconds=1)

        patches = _all_steps_patches()
        for p in patches:
            p.start()
        try:
            code = handle_workflow_run_continuously(args)
        finally:
            for p in patches:
                p.stop()

        self.assertEqual(code, 0)
        data = json.loads(mock_stdout.getvalue())
        self.assertEqual(data["status"], "ok")
        self.assertEqual(data["mode"], "loop")
        self.assertEqual(data["cycles_completed"], 2)


class TestCLIHandlerRejected(_BaseWorkerTest):
    @patch("sys.stdout", new_callable=StringIO)
    def test_rejected_returns_exit_1(self, mock_stdout):
        acquire_lock(self.data_dir)
        args = _make_args(root_dir=self.root_dir, once=True)
        code = handle_workflow_run_continuously(args)

        self.assertEqual(code, 1)
        data = json.loads(mock_stdout.getvalue())
        self.assertEqual(data["status"], "rejected")
        release_lock(self.data_dir)


class TestCLIStopWorker(_BaseWorkerTest):
    @patch("sys.stdout", new_callable=StringIO)
    def test_stop_no_worker(self, mock_stdout):
        args = _make_args(root_dir=self.root_dir)
        code = handle_workflow_stop_worker(args)
        self.assertEqual(code, 1)
        data = json.loads(mock_stdout.getvalue())
        self.assertEqual(data["status"], "no_worker")

    @patch("sys.stdout", new_callable=StringIO)
    def test_stop_with_active_worker(self, mock_stdout):
        acquire_lock(self.data_dir)
        args = _make_args(root_dir=self.root_dir)
        code = handle_workflow_stop_worker(args)
        self.assertEqual(code, 0)
        data = json.loads(mock_stdout.getvalue())
        self.assertEqual(data["status"], "stop_requested")
        self.assertTrue(is_stop_requested(self.data_dir))
        release_lock(self.data_dir)
        clear_stop(self.data_dir)

    @patch("sys.stdout", new_callable=StringIO)
    def test_stop_already_requested(self, mock_stdout):
        acquire_lock(self.data_dir)
        request_stop(self.data_dir)
        args = _make_args(root_dir=self.root_dir)
        code = handle_workflow_stop_worker(args)
        self.assertEqual(code, 0)
        data = json.loads(mock_stdout.getvalue())
        self.assertEqual(data["status"], "already_requested")
        release_lock(self.data_dir)
        clear_stop(self.data_dir)


# ===========================================================================
# Correct invocation of existing pipeline steps
# ===========================================================================

class TestPipelineStepsInvokedCorrectly(_BaseWorkerTest):
    @patch("app.workers.continuous._print")
    def test_step_functions_called_in_order(self, mock_print):
        config = WorkerConfig(mode="once")
        call_order = []

        def _track(name):
            def _fn(conn, budget, dry_run):
                call_order.append(name)
                return {"tracked": name}
            return _fn

        def _track_sync(conn, cfg):
            call_order.append("sheets_sync")
            return {"status": "ok"}

        with patch("app.workers.continuous._run_step_seed_discovery", side_effect=_track("seed_discovery")), \
             patch("app.workers.continuous._run_step_source_expansion", side_effect=_track("source_expansion")), \
             patch("app.workers.continuous._run_step_candidate_promotion", side_effect=_track("candidate_promotion")), \
             patch("app.workers.continuous._run_step_crawl_openings", side_effect=_track("crawl_openings")), \
             patch("app.workers.continuous._run_step_qualification", side_effect=_track("qualification")), \
             patch("app.workers.continuous._run_step_cv_generation", side_effect=_track("cv_generation")), \
             patch("app.workers.continuous._run_step_company_evidence_harvest", side_effect=_track("company_evidence_harvest")), \
             patch("app.workers.continuous._run_step_company_intelligence", side_effect=_track("company_intelligence")), \
             patch("app.workers.continuous._run_step_candidate_generation", side_effect=_track("candidate_generation")), \
             patch("app.workers.continuous._run_step_auto_apply", side_effect=_track("auto_apply")), \
             patch("app.workers.continuous._run_step_followup_dispatch", side_effect=_track("followup_dispatch")), \
             patch("app.workers.continuous._run_step_response_detection", side_effect=_track("response_detection")), \
             patch("app.workers.continuous._run_step_master_tracker_refresh", side_effect=_track("master_tracker_refresh")), \
             patch("app.workers.continuous._run_step_sheets_sync", side_effect=_track_sync):
            result = run_worker(self.data_dir, self.sqlite_path, config)

        self.assertEqual(call_order, _STEP_NAMES)


if __name__ == "__main__":
    unittest.main()
