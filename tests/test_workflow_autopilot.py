"""Tests for ``workflow autopilot`` and the enhanced continuous worker pipeline
(INIT-0058).

Tests cover:
    - Autopilot CLI handler (once/loop/stop)
    - New pipeline steps: seed_discovery, crawl_openings
    - Evidence harvest fetcher fix
    - 8-step cycle ordering
    - Budget propagation
    - run_crawl_sources module
    - Integration with existing worker infrastructure

All underlying pipeline step functions and network I/O are mocked.
No live network, no Google Sheets, no real external I/O.
"""

from __future__ import annotations

import argparse
import json
import os
import sqlite3
import tempfile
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
    _CYCLE_STEP_NAMES,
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
from app.cli.workflow_autopilot import (
    handle_workflow_autopilot,
    handle_workflow_stop_autopilot,
)


# ---------------------------------------------------------------------------
# Mock step results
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
    """Return context managers that mock all 14 pipeline steps to succeed."""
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


class _BaseAutopilotTest(unittest.TestCase):
    """Base with common setUp/tearDown."""

    def setUp(self):
        self._saved_db_path = os.environ.pop("FASTJOBCRAWLER_DB_PATH", None)
        self.root_dir = Path(tempfile.mkdtemp(prefix="fjc_test_ap_")).resolve()
        config = load_config(self.root_dir)
        self.data_dir = config.paths.data_dir
        self.sqlite_path = config.database.sqlite_path
        bootstrap_from_config(config)

    def tearDown(self):
        if self._saved_db_path is not None:
            os.environ["FASTJOBCRAWLER_DB_PATH"] = self._saved_db_path
        elif "FASTJOBCRAWLER_DB_PATH" in os.environ:
            del os.environ["FASTJOBCRAWLER_DB_PATH"]
        for fn in (LOCK_FILENAME, STOP_FILENAME):
            p = self.data_dir / fn
            if p.exists():
                p.unlink()


# ===========================================================================
# Step names and ordering
# ===========================================================================

class TestStepNames(unittest.TestCase):
    def test_cycle_step_names_has_13_entries(self):
        self.assertEqual(len(_CYCLE_STEP_NAMES), 13)

    def test_all_step_names_has_14_entries(self):
        self.assertEqual(len(_STEP_NAMES), 14)

    def test_step_order(self):
        expected = [
            "seed_discovery",
            "source_expansion",
            "candidate_promotion",
            "crawl_openings",
            "qualification",
            "cv_generation",
            "company_evidence_harvest",
            "company_intelligence",
            "candidate_generation",
            "auto_apply",
            "followup_dispatch",
            "response_detection",
            "master_tracker_refresh",
            "sheets_sync",
        ]
        self.assertEqual(_STEP_NAMES, expected)

    def test_cycle_steps_exclude_sheets_sync(self):
        self.assertNotIn("sheets_sync", _CYCLE_STEP_NAMES)
        self.assertIn("sheets_sync", _STEP_NAMES)

    def test_new_steps_present(self):
        self.assertIn("seed_discovery", _CYCLE_STEP_NAMES)
        self.assertIn("crawl_openings", _CYCLE_STEP_NAMES)
        self.assertIn("qualification", _CYCLE_STEP_NAMES)
        self.assertIn("cv_generation", _CYCLE_STEP_NAMES)

    def test_seed_discovery_is_first(self):
        self.assertEqual(_CYCLE_STEP_NAMES[0], "seed_discovery")

    def test_qualification_after_crawl_openings(self):
        crawl_idx = _CYCLE_STEP_NAMES.index("crawl_openings")
        qualification_idx = _CYCLE_STEP_NAMES.index("qualification")
        self.assertEqual(qualification_idx, crawl_idx + 1)

    def test_cv_generation_after_qualification(self):
        qualification_idx = _CYCLE_STEP_NAMES.index("qualification")
        cv_idx = _CYCLE_STEP_NAMES.index("cv_generation")
        self.assertEqual(cv_idx, qualification_idx + 1)

    def test_evidence_harvest_after_cv_generation(self):
        cv_idx = _CYCLE_STEP_NAMES.index("cv_generation")
        evidence_idx = _CYCLE_STEP_NAMES.index("company_evidence_harvest")
        self.assertEqual(evidence_idx, cv_idx + 1)

    def test_crawl_openings_after_candidate_promotion(self):
        promo_idx = _CYCLE_STEP_NAMES.index("candidate_promotion")
        crawl_idx = _CYCLE_STEP_NAMES.index("crawl_openings")
        self.assertEqual(crawl_idx, promo_idx + 1)


# ===========================================================================
# Autopilot CLI handler tests
# ===========================================================================

class TestAutopilotOnce(_BaseAutopilotTest):
    @patch("sys.stdout", new_callable=StringIO)
    @patch("app.workers.continuous._print")
    def test_once_mode_via_autopilot(self, mock_wprint, mock_stdout):
        args = _make_args(root_dir=self.root_dir, once=True)

        patches = _all_steps_patches()
        for p in patches:
            p.start()
        try:
            code = handle_workflow_autopilot(args)
        finally:
            for p in patches:
                p.stop()

        self.assertEqual(code, 0)
        data = json.loads(mock_stdout.getvalue())
        self.assertEqual(data["status"], "ok")
        self.assertEqual(data["mode"], "once")
        self.assertEqual(data["cycles_completed"], 1)


class TestAutopilotLoop(_BaseAutopilotTest):
    @patch("sys.stdout", new_callable=StringIO)
    @patch("app.workers.continuous._sleep")
    @patch("app.workers.continuous._print")
    def test_loop_mode_via_autopilot(self, mock_wprint, mock_sleep, mock_stdout):
        args = _make_args(root_dir=self.root_dir, once=False, max_cycles=2, sleep_seconds=1)

        patches = _all_steps_patches()
        for p in patches:
            p.start()
        try:
            code = handle_workflow_autopilot(args)
        finally:
            for p in patches:
                p.stop()

        self.assertEqual(code, 0)
        data = json.loads(mock_stdout.getvalue())
        self.assertEqual(data["status"], "ok")
        self.assertEqual(data["mode"], "loop")
        self.assertEqual(data["cycles_completed"], 2)


class TestAutopilotRejected(_BaseAutopilotTest):
    @patch("sys.stdout", new_callable=StringIO)
    def test_rejected_returns_exit_1(self, mock_stdout):
        acquire_lock(self.data_dir)
        args = _make_args(root_dir=self.root_dir, once=True)
        code = handle_workflow_autopilot(args)

        self.assertEqual(code, 1)
        data = json.loads(mock_stdout.getvalue())
        self.assertEqual(data["status"], "rejected")
        release_lock(self.data_dir)


class TestAutopilotError(_BaseAutopilotTest):
    @patch("sys.stdout", new_callable=StringIO)
    @patch("app.workers.continuous._print")
    def test_error_returns_exit_2(self, mock_wprint, mock_stdout):
        args = _make_args(root_dir=self.root_dir, once=True)

        with patch("app.workers.continuous._run_step_seed_discovery", side_effect=RuntimeError("boom")):
            code = handle_workflow_autopilot(args)

        self.assertEqual(code, 2)
        data = json.loads(mock_stdout.getvalue())
        self.assertEqual(data["status"], "error")


class TestAutopilotDryRun(_BaseAutopilotTest):
    @patch("sys.stdout", new_callable=StringIO)
    @patch("app.workers.continuous._print")
    def test_dry_run_flag_propagated(self, mock_wprint, mock_stdout):
        args = _make_args(root_dir=self.root_dir, once=True, dry_run=True)

        patches = _all_steps_patches()
        for p in patches:
            p.start()
        try:
            code = handle_workflow_autopilot(args)
        finally:
            for p in patches:
                p.stop()

        self.assertEqual(code, 0)
        data = json.loads(mock_stdout.getvalue())
        self.assertTrue(data["dry_run"])


# ===========================================================================
# Stop autopilot tests
# ===========================================================================

class TestStopAutopilot(_BaseAutopilotTest):
    @patch("sys.stdout", new_callable=StringIO)
    def test_stop_no_worker(self, mock_stdout):
        args = _make_args(root_dir=self.root_dir)
        code = handle_workflow_stop_autopilot(args)
        self.assertEqual(code, 1)
        data = json.loads(mock_stdout.getvalue())
        self.assertEqual(data["status"], "no_worker")

    @patch("sys.stdout", new_callable=StringIO)
    def test_stop_active_worker(self, mock_stdout):
        acquire_lock(self.data_dir)
        args = _make_args(root_dir=self.root_dir)
        code = handle_workflow_stop_autopilot(args)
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
        code = handle_workflow_stop_autopilot(args)
        self.assertEqual(code, 0)
        data = json.loads(mock_stdout.getvalue())
        self.assertEqual(data["status"], "already_requested")
        release_lock(self.data_dir)
        clear_stop(self.data_dir)


# ===========================================================================
# Budget propagation tests
# ===========================================================================

class TestBudgetPropagation(_BaseAutopilotTest):
    @patch("app.workers.continuous._print")
    def test_budget_values_reach_step_functions(self, mock_print):
        config = WorkerConfig(
            mode="once",
            budget=CycleBudget(
                max_sources_to_expand=5,
                max_candidate_promotions=10,
                max_sources_to_crawl=3,
                max_cv_generations=6,
                max_companies_to_harvest=7,
                max_companies_to_build_intelligence=4,
                max_auto_applications=8,
            ),
        )

        captured_budgets = []

        def _capture_budget(name):
            def fn(conn, budget, dry_run):
                captured_budgets.append((name, budget))
                return {"status": "ok"}
            return fn

        patches = [
            patch("app.workers.continuous._run_step_seed_discovery", side_effect=_capture_budget("seed_discovery")),
            patch("app.workers.continuous._run_step_source_expansion", side_effect=_capture_budget("source_expansion")),
            patch("app.workers.continuous._run_step_candidate_promotion", side_effect=_capture_budget("candidate_promotion")),
            patch("app.workers.continuous._run_step_crawl_openings", side_effect=_capture_budget("crawl_openings")),
            patch("app.workers.continuous._run_step_qualification", side_effect=_capture_budget("qualification")),
            patch("app.workers.continuous._run_step_cv_generation", side_effect=_capture_budget("cv_generation")),
            patch("app.workers.continuous._run_step_company_evidence_harvest", side_effect=_capture_budget("company_evidence_harvest")),
            patch("app.workers.continuous._run_step_company_intelligence", side_effect=_capture_budget("company_intelligence")),
            patch("app.workers.continuous._run_step_candidate_generation", side_effect=_capture_budget("candidate_generation")),
            patch("app.workers.continuous._run_step_auto_apply", side_effect=_capture_budget("auto_apply")),
            patch("app.workers.continuous._run_step_master_tracker_refresh", side_effect=_capture_budget("master_tracker_refresh")),
            patch("app.workers.continuous._run_step_sheets_sync", side_effect=_ok_sheets_sync),
        ]
        for p in patches:
            p.start()
        try:
            result = run_worker(self.data_dir, self.sqlite_path, config)
        finally:
            for p in patches:
                p.stop()

        self.assertEqual(result["status"], "ok")
        self.assertEqual(len(captured_budgets), 11)
        for name, budget in captured_budgets:
            self.assertEqual(budget.max_sources_to_expand, 5)
            self.assertEqual(budget.max_candidate_promotions, 10)
            self.assertEqual(budget.max_sources_to_crawl, 3)
            self.assertEqual(budget.max_cv_generations, 6)
            self.assertEqual(budget.max_companies_to_harvest, 7)
            self.assertEqual(budget.max_companies_to_build_intelligence, 4)
            self.assertEqual(budget.max_auto_applications, 8)


# ===========================================================================
# Full cycle ledger with 11 steps
# ===========================================================================

class TestFullCycleLedger(_BaseAutopilotTest):
    @patch("app.workers.continuous._print")
    def test_11_steps_recorded_in_ledger(self, mock_print):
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

        conn = connect_database(self.sqlite_path)
        try:
            runs = list_workflow_runs(conn, workflow_name=_WORKFLOW_NAME)
            self.assertEqual(len(runs), 1)

            steps = list_workflow_run_steps(conn, runs[0].id)
            self.assertEqual(len(steps), 14)
            step_names = [s.step_name for s in steps]
            self.assertEqual(step_names, _STEP_NAMES)
            for step in steps:
                self.assertEqual(step.status, "ok")
        finally:
            conn.close()


# ===========================================================================
# Step execution order
# ===========================================================================

class TestStepExecutionOrder(_BaseAutopilotTest):
    @patch("app.workers.continuous._print")
    def test_steps_executed_in_order(self, mock_print):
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


# ===========================================================================
# JSON summary shape
# ===========================================================================

class TestJSONSummaryShape(_BaseAutopilotTest):
    @patch("app.workers.continuous._print")
    def test_cycle_result_includes_all_steps(self, mock_print):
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

        self.assertIsInstance(cycle_result["steps"], dict)
        for sn in _STEP_NAMES:
            self.assertIn(sn, cycle_result["steps"])


# ===========================================================================
# run_crawl_sources module tests
# ===========================================================================

class TestRunCrawlSources(unittest.TestCase):
    def setUp(self):
        self.root_dir = Path(tempfile.mkdtemp(prefix="fjc_test_rcs_")).resolve()
        self._saved_db_path = os.environ.pop("FASTJOBCRAWLER_DB_PATH", None)
        config = load_config(self.root_dir)
        self.sqlite_path = config.database.sqlite_path
        bootstrap_from_config(config)

    def tearDown(self):
        if self._saved_db_path is not None:
            os.environ["FASTJOBCRAWLER_DB_PATH"] = self._saved_db_path
        elif "FASTJOBCRAWLER_DB_PATH" in os.environ:
            del os.environ["FASTJOBCRAWLER_DB_PATH"]

    def test_no_sources_returns_zero_summary(self):
        from app.crawlers.run_sources import run_crawl_sources

        conn = connect_database(self.sqlite_path)
        try:
            result = run_crawl_sources(
                conn,
                fetch_fn=lambda url: None,
                dry_run=False,
            )
        finally:
            conn.close()

        self.assertEqual(result["total_selected"], 0)
        self.assertEqual(result["total_parsed"], 0)
        self.assertEqual(result["total_persisted"], 0)

    def test_dry_run_skips_persistence(self):
        from app.crawlers.run_sources import run_crawl_sources

        conn = connect_database(self.sqlite_path)
        try:
            result = run_crawl_sources(
                conn,
                fetch_fn=lambda url: "<html>mock</html>",
                dry_run=True,
            )
        finally:
            conn.close()

        self.assertEqual(result["total_persisted"], 0)

    def test_max_sources_limits_selection(self):
        from app.crawlers.run_sources import run_crawl_sources
        from app.db.persistence.sources_registry import create_source

        conn = connect_database(self.sqlite_path)
        try:
            # Create sources; only ones with parsers will be selected
            for i in range(5):
                create_source(
                    conn,
                    source_name=f"test_source_{i}",
                    root_url=f"https://example.com/jobs/{i}",
                    source_type="job_board",
                    access_mode="html",
                    status="active",
                )
            conn.commit()

            result = run_crawl_sources(
                conn,
                fetch_fn=lambda url: "<html>test</html>",
                max_sources=2,
                dry_run=True,
            )
        finally:
            conn.close()

        # No matching parsers so total_selected should be 0
        # (test sources don't have registered parsers)
        self.assertEqual(result["total_selected"], 0)

    def test_source_ids_filter(self):
        from app.crawlers.run_sources import run_crawl_sources

        conn = connect_database(self.sqlite_path)
        try:
            result = run_crawl_sources(
                conn,
                fetch_fn=lambda url: None,
                source_ids=[999],
                dry_run=False,
            )
        finally:
            conn.close()

        self.assertEqual(result["total_selected"], 0)

    def test_summary_dict_has_required_keys(self):
        from app.crawlers.run_sources import run_crawl_sources

        conn = connect_database(self.sqlite_path)
        try:
            result = run_crawl_sources(
                conn,
                fetch_fn=lambda url: None,
                dry_run=False,
            )
        finally:
            conn.close()

        required_keys = {
            "total_selected", "total_crawled", "total_failed",
            "total_parsed", "total_persisted", "sources",
        }
        self.assertTrue(required_keys.issubset(result.keys()))

    def test_seeded_wwr_sources_are_all_selected_for_crawl(self):
        """After seeding, all 5 WWR sources should be eligible and selected."""
        from app.crawlers.run_sources import run_crawl_sources
        from app.sources import SourceRegistryRepository, seed_curated_sources

        conn = connect_database(self.sqlite_path)
        try:
            repository = SourceRegistryRepository(conn)
            seed_curated_sources(repository)

            fetched_urls = []

            def mock_fetch(url):
                fetched_urls.append(url)
                return None  # simulate fetch failure (we just want to see selection)

            result = run_crawl_sources(
                conn,
                fetch_fn=mock_fetch,
                dry_run=False,
            )

            wwr_urls = [
                u for u in fetched_urls
                if "weworkremotely.com" in u
            ]
            self.assertEqual(len(wwr_urls), 5, f"Expected 5 WWR URLs fetched, got: {wwr_urls}")

            wwr_sources = [
                s for s in result["sources"]
                if s["source_name"] == "We Work Remotely"
            ]
            self.assertEqual(len(wwr_sources), 5)
        finally:
            conn.close()

    def test_seeded_worldwide_ai_sources_are_selected_for_crawl(self):
        """The first worldwide parser-backed batch is eligible for automation."""
        from app.crawlers.run_sources import run_crawl_sources
        from app.sources import SourceRegistryRepository, seed_curated_sources

        conn = connect_database(self.sqlite_path)
        try:
            repository = SourceRegistryRepository(conn)
            seed_curated_sources(repository)

            fetched_urls = []

            def mock_fetch(url):
                fetched_urls.append(url)
                return None

            result = run_crawl_sources(
                conn,
                fetch_fn=mock_fetch,
                dry_run=False,
            )

            self.assertIn("https://www.aijobs.com/", fetched_urls)
            self.assertIn("https://aijobs.net/", fetched_urls)
            selected_names = [
                source["source_name"]
                for source in result["sources"]
            ]
            self.assertIn("AIJobs.com", selected_names)
            self.assertIn("AIJobs.net", selected_names)
        finally:
            conn.close()


# ===========================================================================
# Evidence harvest fetcher fix
# ===========================================================================

class TestEvidenceHarvestFetcherFix(unittest.TestCase):
    def test_worker_step_passes_real_fetcher(self):
        """Verify the worker step calls run_evidence_harvest_pipeline with
        a fetcher that is NOT the _null_fetcher."""
        from app.workers.continuous import _run_step_company_evidence_harvest

        captured_kwargs = {}

        def _capture_pipeline(*args, **kwargs):
            captured_kwargs.update(kwargs)
            return {"status": "ok", "total_harvested": 0}

        budget = CycleBudget(max_companies_to_harvest=5)
        mock_conn = MagicMock()

        # The import is inside the function body, so patch at definition site
        with patch("app.enrichment.company_evidence_harvest.run_evidence_harvest_pipeline", side_effect=_capture_pipeline):
            _run_step_company_evidence_harvest(mock_conn, budget, False)

        self.assertIn("fetcher", captured_kwargs)
        self.assertIsNotNone(captured_kwargs["fetcher"])
        self.assertTrue(callable(captured_kwargs["fetcher"]))

    def test_workflow_build_proof_tracker_passes_fetcher(self):
        """Verify the workflow build-proof-tracker step passes a fetcher."""
        from app.cli.workflow_build_proof_tracker import _run_company_evidence_harvest

        captured_kwargs = {}

        def _capture_pipeline(*args, **kwargs):
            captured_kwargs.update(kwargs)
            return {"status": "ok", "total_harvested": 0}

        mock_conn = MagicMock()
        args = argparse.Namespace(
            only_missing_company_evidence=True,
            company_limit=3,
            dry_run=False,
        )

        with patch("app.enrichment.company_evidence_harvest.run_evidence_harvest_pipeline", side_effect=_capture_pipeline):
            _run_company_evidence_harvest(mock_conn, args)

        self.assertIn("fetcher", captured_kwargs)
        self.assertIsNotNone(captured_kwargs["fetcher"])
        self.assertTrue(callable(captured_kwargs["fetcher"]))


# ===========================================================================
# Seed discovery step tests
# ===========================================================================

class TestSeedDiscoveryStep(_BaseAutopilotTest):
    def test_step_function_exists(self):
        from app.workers.continuous import _run_step_seed_discovery
        self.assertTrue(callable(_run_step_seed_discovery))

    def test_dry_run_returns_skipped(self):
        from app.workers.continuous import _run_step_seed_discovery

        conn = connect_database(self.sqlite_path)
        try:
            result = _run_step_seed_discovery(conn, CycleBudget(), dry_run=True)
        finally:
            conn.close()

        self.assertEqual(result["status"], "skipped")
        self.assertEqual(result["reason"], "dry_run")


class TestCrawlOpeningsStep(_BaseAutopilotTest):
    def test_step_function_exists(self):
        from app.workers.continuous import _run_step_crawl_openings
        self.assertTrue(callable(_run_step_crawl_openings))

    def test_step_calls_run_crawl_sources(self):
        from app.workers.continuous import _run_step_crawl_openings

        mock_result = {"total_selected": 0, "total_parsed": 0, "total_persisted": 0}

        with patch("app.crawlers.run_sources.run_crawl_sources", return_value=mock_result) as mock_fn:
            conn = connect_database(self.sqlite_path)
            try:
                budget = CycleBudget(max_sources_to_crawl=5)
                result = _run_step_crawl_openings(conn, budget, dry_run=False)
            finally:
                conn.close()

            mock_fn.assert_called_once()
            call_kwargs = mock_fn.call_args
            self.assertEqual(call_kwargs.kwargs["max_sources"], 5)
            self.assertFalse(call_kwargs.kwargs["dry_run"])


class TestQualificationStep(_BaseAutopilotTest):
    def test_step_function_exists(self):
        from app.workers.continuous import _run_step_qualification
        self.assertTrue(callable(_run_step_qualification))

    def test_step_calls_qualify_openings(self):
        from app.workers.continuous import _run_step_qualification

        mock_result = {"status": "ok", "qualified": 1, "rejected": 0}

        with patch("app.qualification.qualifier.qualify_openings", return_value=mock_result) as mock_fn:
            conn = connect_database(self.sqlite_path)
            try:
                result = _run_step_qualification(conn, CycleBudget(), dry_run=True)
            finally:
                conn.close()

            self.assertEqual(result, mock_result)
            mock_fn.assert_called_once_with(
                conn, user_id=1, dry_run=True, status_filter="discovered"
            )


class TestProfileDrivenWorkerContext(_BaseAutopilotTest):
    """INIT-0154-C: the active TargetProfile must drive scoring/qualification
    per authenticated user — not the legacy user_id=1 / COMPATIBILITY_DEFAULT
    tech-Toulouse vocabulary."""

    def _create_user(self, conn, label):
        from app.db.persistence.users import create_user

        user = create_user(conn, f"{label}@example.test", label)
        conn.commit()
        return user.id

    def _seed_profile(self, conn, user_id, *, target_roles, target_locations,
                      target_countries, remote_policy="any"):
        from app.onboarding.wizard import save_profile_step

        save_profile_step(
            conn,
            user_id,
            {
                "display_name": f"User {user_id}",
                "target_roles": list(target_roles),
                "target_locations": list(target_locations),
                "target_countries": list(target_countries),
                "remote_policy": remote_policy,
            },
        )
        conn.commit()

    def test_crawl_openings_passes_active_profile_roles_and_locations_to_scoring(self):
        from app.workers.continuous import _run_step_crawl_openings
        import app.workers.continuous as continuous_module

        conn = connect_database(self.sqlite_path)
        try:
            user_id = self._create_user(conn, "profile-driven-waiter")
            self._seed_profile(
                conn, user_id,
                target_roles=("waiter", "commis de cuisine"),
                target_locations=("lyon",),
                target_countries=("fr",),
                remote_policy="no_remote",
            )
            mock_result = {"total_selected": 0, "total_parsed": 0, "total_persisted": 0}
            with patch("app.crawlers.run_sources.run_crawl_sources", return_value=mock_result) as mock_fn, \
                    patch.object(continuous_module, "_current_worker_config", WorkerConfig(user_id=user_id)):
                _run_step_crawl_openings(conn, CycleBudget(), dry_run=True)
        finally:
            conn.close()

        call_kwargs = mock_fn.call_args.kwargs
        self.assertEqual(call_kwargs["target_roles"], ("waiter", "commis de cuisine"))
        self.assertEqual(call_kwargs["target_locations"], ("lyon",))

    def test_two_complete_profiles_drive_materially_different_scoring_args(self):
        from app.workers.continuous import _run_step_crawl_openings
        import app.workers.continuous as continuous_module

        conn = connect_database(self.sqlite_path)
        try:
            user_a = self._create_user(conn, "profile-driven-restaurant")
            user_b = self._create_user(conn, "profile-driven-tech")
            self._seed_profile(
                conn, user_a,
                target_roles=("restaurant cook",),
                target_locations=("marseille",),
                target_countries=("fr",),
            )
            self._seed_profile(
                conn, user_b,
                target_roles=("python developer", "backend engineer"),
                target_locations=("berlin",),
                target_countries=("de",),
            )

            mock_result = {"total_selected": 0, "total_parsed": 0, "total_persisted": 0}
            captured: list[dict] = []

            def _capture(*args, **kwargs):
                captured.append(kwargs)
                return mock_result

            with patch("app.crawlers.run_sources.run_crawl_sources", side_effect=_capture):
                with patch.object(continuous_module, "_current_worker_config", WorkerConfig(user_id=user_a)):
                    _run_step_crawl_openings(conn, CycleBudget(), dry_run=True)
                with patch.object(continuous_module, "_current_worker_config", WorkerConfig(user_id=user_b)):
                    _run_step_crawl_openings(conn, CycleBudget(), dry_run=True)
        finally:
            conn.close()

        self.assertEqual(len(captured), 2)
        self.assertEqual(captured[0]["target_roles"], ("restaurant cook",))
        self.assertEqual(captured[0]["target_locations"], ("marseille",))
        self.assertEqual(captured[1]["target_roles"], ("python developer", "backend engineer"))
        self.assertEqual(captured[1]["target_locations"], ("berlin",))
        self.assertNotEqual(captured[0]["target_roles"], captured[1]["target_roles"])
        self.assertNotEqual(captured[0]["target_locations"], captured[1]["target_locations"])

    def test_missing_profile_degrades_to_generic_scoring_not_hidden_tech_toulouse_defaults(self):
        from app.workers.continuous import _run_step_crawl_openings
        import app.workers.continuous as continuous_module

        conn = connect_database(self.sqlite_path)
        try:
            user_id = self._create_user(conn, "profile-missing-onboarding")
            mock_result = {"total_selected": 0, "total_parsed": 0, "total_persisted": 0}
            with patch("app.crawlers.run_sources.run_crawl_sources", return_value=mock_result) as mock_fn, \
                    patch.object(continuous_module, "_current_worker_config", WorkerConfig(user_id=user_id)):
                _run_step_crawl_openings(conn, CycleBudget(), dry_run=True)
        finally:
            conn.close()

        call_kwargs = mock_fn.call_args.kwargs
        # COMPATIBILITY_DEFAULT must never leak its hardcoded
        # python-developer/data-engineer/Toulouse vocabulary into scoring as if
        # it were the user's real preference (INIT-0154-A/C) — generic mode
        # (None, None) is the safe degradation.
        self.assertIsNone(call_kwargs["target_roles"])
        self.assertIsNone(call_kwargs["target_locations"])

    def test_qualification_step_uses_authenticated_users_user_id(self):
        from app.workers.continuous import _run_step_qualification
        import app.workers.continuous as continuous_module

        conn = connect_database(self.sqlite_path)
        try:
            user_id = self._create_user(conn, "qualification-owner")
            mock_result = {"status": "ok", "qualified": 0, "rejected": 0}
            with patch("app.qualification.qualifier.qualify_openings", return_value=mock_result) as mock_fn, \
                    patch.object(continuous_module, "_current_worker_config", WorkerConfig(user_id=user_id)):
                _run_step_qualification(conn, CycleBudget(), dry_run=True)
        finally:
            conn.close()

        mock_fn.assert_called_once_with(conn, user_id=user_id, dry_run=True, status_filter="discovered")


class TestCVGenerationStep(_BaseAutopilotTest):
    def test_step_function_exists(self):
        from app.workers.continuous import _run_step_cv_generation
        self.assertTrue(callable(_run_step_cv_generation))

    def test_step_calls_run_cv_generation(self):
        from app.workers.continuous import _run_step_cv_generation

        mock_result = {"status": "ok", "selected": 1, "generated": 1}

        with patch("app.cv_generation.run_cv_generation", return_value=mock_result) as mock_fn:
            conn = connect_database(self.sqlite_path)
            try:
                budget = CycleBudget(max_cv_generations=2)
                result = _run_step_cv_generation(conn, budget, dry_run=True)
            finally:
                conn.close()

            self.assertEqual(result, mock_result)
            mock_fn.assert_called_once_with(
                conn,
                limit=2,
                dry_run=True,
                status_filter="qualified",
                user_id=1,
            )


class TestAutoApplyStep(_BaseAutopilotTest):
    def test_step_function_exists(self):
        from app.workers.continuous import _run_step_auto_apply
        self.assertTrue(callable(_run_step_auto_apply))

    def test_step_calls_auto_apply_queue_with_budget_limit(self):
        from app.workers.continuous import _run_step_auto_apply

        mock_result = {"status": "dry_run", "selected": 2, "sent": 0}

        with patch("app.applier.queue.run_auto_apply_queue", return_value=mock_result) as mock_fn:
            conn = connect_database(self.sqlite_path)
            try:
                budget = CycleBudget(max_auto_applications=2)
                result = _run_step_auto_apply(conn, budget, dry_run=True)
            finally:
                conn.close()

            self.assertEqual(result, mock_result)
            mock_fn.assert_called_once()
            self.assertEqual(mock_fn.call_args.kwargs["limit"], 2)
            self.assertTrue(mock_fn.call_args.kwargs["dry_run"])
            self.assertIsNone(mock_fn.call_args.kwargs["email_transport"])
            self.assertIsNone(mock_fn.call_args.kwargs["webform_transport"])
            self.assertIsNone(mock_fn.call_args.kwargs["api_transport"])


# ===========================================================================
# No duplicate explosion (restart safety)
# ===========================================================================

class TestRestartSafety(_BaseAutopilotTest):
    @patch("app.workers.continuous._print")
    def test_two_once_cycles_produce_two_runs(self, mock_print):
        """Running autopilot once, then once again should create separate runs."""
        config = WorkerConfig(mode="once")

        patches = _all_steps_patches()
        for p in patches:
            p.start()
        try:
            result1 = run_worker(self.data_dir, self.sqlite_path, config)
            result2 = run_worker(self.data_dir, self.sqlite_path, config)
        finally:
            for p in patches:
                p.stop()

        self.assertEqual(result1["status"], "ok")
        self.assertEqual(result2["status"], "ok")
        self.assertNotEqual(result1["run_ids"], result2["run_ids"])


if __name__ == "__main__":
    unittest.main()
