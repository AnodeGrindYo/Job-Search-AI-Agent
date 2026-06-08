"""Tests for workflow build-proof-tracker orchestration command (INIT-0054).

All underlying pipeline functions are mocked at the module boundary —
no live network, no Google Sheets API access, no real SQLite writes.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile
import unittest
from io import StringIO
from pathlib import Path
from unittest.mock import MagicMock, patch, call

from app.cli.workflow_build_proof_tracker import (
    _STEPS,
    _run_candidate_promotion,
    _run_company_evidence_harvest,
    _run_company_intelligence,
    _run_master_tracker_sync,
    _run_source_expansion,
    _run_yield_computation,
    handle_workflow_build_proof_tracker,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _ok_expansion():
    return {
        "candidate_count_by_type": {"company_careers": 2},
        "candidate_count_filtered_out": 0,
        "candidate_count_persisted": 3,
        "candidate_count_skipped_existing_root_url": 1,
        "candidate_count_total": 4,
        "dry_run": False,
        "filters_applied": {},
        "processed_source_count": 2,
        "selected_source_count": 2,
        "sources": [],
        "status": "ok",
    }


def _ok_promotion():
    return {
        "candidates_seen": 5,
        "candidates_eligible": 3,
        "candidates_promoted": 2,
        "candidates_skipped_existing": 1,
        "candidates_skipped_already_promoted": 0,
        "candidates_rejected": 0,
        "dry_run": False,
    }


def _ok_yield():
    return {
        "sources_computed": 3,
        "dry_run": False,
    }


def _ok_evidence():
    return {
        "company_ids_harvested": [1, 2],
        "company_ids_skipped": [],
        "errors": [],
        "filters_applied": [],
        "status": "ok",
        "total_errors": 0,
        "total_harvested": 2,
        "total_selected": 2,
        "total_skipped": 0,
    }


def _ok_intelligence():
    return {
        "company_ids_built": [1, 2],
        "company_ids_skipped": [],
        "filters_applied": [],
        "status": "ok",
        "total_built": 2,
        "total_selected": 2,
        "total_skipped": 0,
    }


def _ok_tracker_sync():
    return {
        "row_type_counts": {"application_opening": 3, "company_only": 1},
        "spreadsheet_id": "SHEET1",
        "synced_count": 4,
        "worksheet_name": "master_tracker",
    }


def _make_args(**overrides):
    defaults = dict(
        root_dir=None,
        spreadsheet_id="SHEET1",
        worksheet_name=None,
        source_limit=None,
        candidate_limit=None,
        company_limit=None,
        page_limit=None,
        links_per_page_limit=None,
        min_confidence=0.0,
        only_missing_company_intelligence=False,
        only_missing_company_evidence=False,
        dry_run=False,
        include_external_domains=True,
    )
    defaults.update(overrides)
    return argparse.Namespace(**defaults)


# Reusable mock connection that does nothing
def _mock_connection():
    conn = MagicMock()
    conn.commit = MagicMock()
    conn.rollback = MagicMock()
    conn.close = MagicMock()
    return conn


# ---------------------------------------------------------------------------
# Test class
# ---------------------------------------------------------------------------

class TestBuildProofTracker(unittest.TestCase):
    """Unit tests for handle_workflow_build_proof_tracker."""

    # =======================================================================
    # 1. Happy path – all steps succeed
    # =======================================================================

    @patch("app.cli.workflow_build_proof_tracker._run_master_tracker_sync", return_value=_ok_tracker_sync())
    @patch("app.cli.workflow_build_proof_tracker._run_company_intelligence", return_value=_ok_intelligence())
    @patch("app.cli.workflow_build_proof_tracker._run_company_evidence_harvest", return_value=_ok_evidence())
    @patch("app.cli.workflow_build_proof_tracker._run_yield_computation", return_value=_ok_yield())
    @patch("app.cli.workflow_build_proof_tracker._run_candidate_promotion", return_value=_ok_promotion())
    @patch("app.cli.workflow_build_proof_tracker._run_source_expansion", return_value=_ok_expansion())
    @patch("app.db.connect_database")
    @patch("app.db.bootstrap_from_config", return_value=":memory:")
    @patch("app.config.load_config")
    def test_happy_path_all_steps_succeed(
        self, mock_config, mock_bootstrap, mock_connect, mock_exp, mock_promo, mock_yield, mock_ev, mock_intel, mock_sync
    ):
        mock_connect.return_value = _mock_connection()
        args = _make_args()

        buf = StringIO()
        with patch("sys.stdout", buf):
            code = handle_workflow_build_proof_tracker(args)

        self.assertEqual(code, 0)
        data = json.loads(buf.getvalue())
        self.assertEqual(data["status"], "ok")
        self.assertIsNone(data["step_failed"])
        self.assertEqual(data["spreadsheet_id"], "SHEET1")
        self.assertEqual(data["worksheet_name"], "master_tracker")
        self.assertFalse(data["dry_run"])
        # All step summaries populated
        self.assertIsNotNone(data["source_expansion"])
        self.assertIsNotNone(data["candidate_promotion"])
        self.assertIsNotNone(data["yield_computation"])
        self.assertIsNotNone(data["company_evidence_harvest"])
        self.assertIsNotNone(data["company_intelligence"])
        self.assertIsNotNone(data["master_tracker_sync"])

    # =======================================================================
    # 2. Fail-fast: source expansion failure
    # =======================================================================

    @patch("app.cli.workflow_build_proof_tracker._run_source_expansion", side_effect=RuntimeError("network error"))
    @patch("app.db.connect_database")
    @patch("app.db.bootstrap_from_config", return_value=":memory:")
    @patch("app.config.load_config")
    def test_fail_fast_source_expansion(self, mock_config, mock_bootstrap, mock_connect, mock_exp):
        mock_connect.return_value = _mock_connection()
        args = _make_args()

        buf = StringIO()
        with patch("sys.stdout", buf):
            code = handle_workflow_build_proof_tracker(args)

        self.assertEqual(code, 2)
        data = json.loads(buf.getvalue())
        self.assertEqual(data["status"], "error")
        self.assertEqual(data["step_failed"], "source_expansion")
        self.assertIn("error", data["source_expansion"])
        # Steps after failure are None
        self.assertIsNone(data["candidate_promotion"])
        self.assertIsNone(data["yield_computation"])
        self.assertIsNone(data["company_evidence_harvest"])
        self.assertIsNone(data["company_intelligence"])
        self.assertIsNone(data["master_tracker_sync"])

    # =======================================================================
    # 3. Fail-fast: candidate promotion failure
    # =======================================================================

    @patch("app.cli.workflow_build_proof_tracker._run_candidate_promotion", side_effect=ValueError("bad data"))
    @patch("app.cli.workflow_build_proof_tracker._run_source_expansion", return_value=_ok_expansion())
    @patch("app.db.connect_database")
    @patch("app.db.bootstrap_from_config", return_value=":memory:")
    @patch("app.config.load_config")
    def test_fail_fast_candidate_promotion(self, mock_config, mock_bootstrap, mock_connect, mock_exp, mock_promo):
        mock_connect.return_value = _mock_connection()
        args = _make_args()

        buf = StringIO()
        with patch("sys.stdout", buf):
            code = handle_workflow_build_proof_tracker(args)

        self.assertEqual(code, 2)
        data = json.loads(buf.getvalue())
        self.assertEqual(data["step_failed"], "candidate_promotion")
        # Source expansion completed
        self.assertIsNotNone(data["source_expansion"])
        # Rest is None
        self.assertIsNone(data["yield_computation"])
        self.assertIsNone(data["company_evidence_harvest"])
        self.assertIsNone(data["company_intelligence"])
        self.assertIsNone(data["master_tracker_sync"])

    # =======================================================================
    # 4. Fail-fast: evidence harvest failure
    # =======================================================================

    @patch("app.cli.workflow_build_proof_tracker._run_company_evidence_harvest", side_effect=RuntimeError("harvest boom"))
    @patch("app.cli.workflow_build_proof_tracker._run_yield_computation", return_value=_ok_yield())
    @patch("app.cli.workflow_build_proof_tracker._run_candidate_promotion", return_value=_ok_promotion())
    @patch("app.cli.workflow_build_proof_tracker._run_source_expansion", return_value=_ok_expansion())
    @patch("app.db.connect_database")
    @patch("app.db.bootstrap_from_config", return_value=":memory:")
    @patch("app.config.load_config")
    def test_fail_fast_evidence_harvest(self, mock_config, mock_bootstrap, mock_connect, mock_exp, mock_promo, mock_yield, mock_ev):
        mock_connect.return_value = _mock_connection()
        args = _make_args()

        buf = StringIO()
        with patch("sys.stdout", buf):
            code = handle_workflow_build_proof_tracker(args)

        self.assertEqual(code, 2)
        data = json.loads(buf.getvalue())
        self.assertEqual(data["step_failed"], "company_evidence_harvest")
        self.assertIsNotNone(data["source_expansion"])
        self.assertIsNotNone(data["candidate_promotion"])
        self.assertIsNotNone(data["yield_computation"])
        self.assertIsNone(data["company_intelligence"])
        self.assertIsNone(data["master_tracker_sync"])

    # =======================================================================
    # 5. Fail-fast: company intelligence failure
    # =======================================================================

    @patch("app.cli.workflow_build_proof_tracker._run_company_intelligence", side_effect=ValueError("intel fail"))
    @patch("app.cli.workflow_build_proof_tracker._run_company_evidence_harvest", return_value=_ok_evidence())
    @patch("app.cli.workflow_build_proof_tracker._run_yield_computation", return_value=_ok_yield())
    @patch("app.cli.workflow_build_proof_tracker._run_candidate_promotion", return_value=_ok_promotion())
    @patch("app.cli.workflow_build_proof_tracker._run_source_expansion", return_value=_ok_expansion())
    @patch("app.db.connect_database")
    @patch("app.db.bootstrap_from_config", return_value=":memory:")
    @patch("app.config.load_config")
    def test_fail_fast_company_intelligence(self, mock_config, mock_bootstrap, mock_connect, mock_exp, mock_promo, mock_yield, mock_ev, mock_intel):
        mock_connect.return_value = _mock_connection()
        args = _make_args()

        buf = StringIO()
        with patch("sys.stdout", buf):
            code = handle_workflow_build_proof_tracker(args)

        self.assertEqual(code, 2)
        data = json.loads(buf.getvalue())
        self.assertEqual(data["step_failed"], "company_intelligence")
        self.assertIsNotNone(data["source_expansion"])
        self.assertIsNotNone(data["candidate_promotion"])
        self.assertIsNotNone(data["yield_computation"])
        self.assertIsNotNone(data["company_evidence_harvest"])
        self.assertIsNone(data["master_tracker_sync"])

    # =======================================================================
    # 6. Fail-fast: master tracker sync failure
    # =======================================================================

    @patch("app.cli.workflow_build_proof_tracker._run_master_tracker_sync", side_effect=RuntimeError("sheets down"))
    @patch("app.cli.workflow_build_proof_tracker._run_company_intelligence", return_value=_ok_intelligence())
    @patch("app.cli.workflow_build_proof_tracker._run_company_evidence_harvest", return_value=_ok_evidence())
    @patch("app.cli.workflow_build_proof_tracker._run_yield_computation", return_value=_ok_yield())
    @patch("app.cli.workflow_build_proof_tracker._run_candidate_promotion", return_value=_ok_promotion())
    @patch("app.cli.workflow_build_proof_tracker._run_source_expansion", return_value=_ok_expansion())
    @patch("app.db.connect_database")
    @patch("app.db.bootstrap_from_config", return_value=":memory:")
    @patch("app.config.load_config")
    def test_fail_fast_master_tracker_sync(self, mock_config, mock_bootstrap, mock_connect, mock_exp, mock_promo, mock_yield, mock_ev, mock_intel, mock_sync):
        mock_connect.return_value = _mock_connection()
        args = _make_args()

        buf = StringIO()
        with patch("sys.stdout", buf):
            code = handle_workflow_build_proof_tracker(args)

        self.assertEqual(code, 2)
        data = json.loads(buf.getvalue())
        self.assertEqual(data["step_failed"], "master_tracker_sync")
        # All prior steps completed
        self.assertIsNotNone(data["source_expansion"])
        self.assertIsNotNone(data["candidate_promotion"])
        self.assertIsNotNone(data["yield_computation"])
        self.assertIsNotNone(data["company_evidence_harvest"])
        self.assertIsNotNone(data["company_intelligence"])
        # Sync step has error
        self.assertIn("error", data["master_tracker_sync"])

    # =======================================================================
    # 7. Dry-run behavior
    # =======================================================================

    @patch("app.cli.workflow_build_proof_tracker._run_master_tracker_sync", return_value=_ok_tracker_sync())
    @patch("app.cli.workflow_build_proof_tracker._run_company_intelligence", return_value=_ok_intelligence())
    @patch("app.cli.workflow_build_proof_tracker._run_company_evidence_harvest", return_value=_ok_evidence())
    @patch("app.cli.workflow_build_proof_tracker._run_yield_computation", return_value=_ok_yield())
    @patch("app.cli.workflow_build_proof_tracker._run_candidate_promotion", return_value=_ok_promotion())
    @patch("app.cli.workflow_build_proof_tracker._run_source_expansion", return_value=_ok_expansion())
    @patch("app.db.connect_database")
    @patch("app.db.bootstrap_from_config", return_value=":memory:")
    @patch("app.config.load_config")
    def test_dry_run_flag_propagated(
        self, mock_config, mock_bootstrap, mock_connect, mock_exp, mock_promo, mock_yield, mock_ev, mock_intel, mock_sync
    ):
        conn = _mock_connection()
        mock_connect.return_value = conn
        args = _make_args(dry_run=True)

        buf = StringIO()
        with patch("sys.stdout", buf):
            code = handle_workflow_build_proof_tracker(args)

        self.assertEqual(code, 0)
        data = json.loads(buf.getvalue())
        self.assertTrue(data["dry_run"])
        # Verify args passed to each step contained dry_run=True
        for mock_fn in (mock_exp, mock_promo, mock_yield, mock_ev, mock_intel, mock_sync):
            call_args = mock_fn.call_args
            passed_args = call_args[0][1]  # second positional is args namespace
            self.assertTrue(passed_args.dry_run)

    # =======================================================================
    # 8. Argument passthrough to bounded stages
    # =======================================================================

    @patch("app.cli.workflow_build_proof_tracker._run_master_tracker_sync", return_value=_ok_tracker_sync())
    @patch("app.cli.workflow_build_proof_tracker._run_company_intelligence", return_value=_ok_intelligence())
    @patch("app.cli.workflow_build_proof_tracker._run_company_evidence_harvest", return_value=_ok_evidence())
    @patch("app.cli.workflow_build_proof_tracker._run_yield_computation", return_value=_ok_yield())
    @patch("app.cli.workflow_build_proof_tracker._run_candidate_promotion", return_value=_ok_promotion())
    @patch("app.cli.workflow_build_proof_tracker._run_source_expansion", return_value=_ok_expansion())
    @patch("app.db.connect_database")
    @patch("app.db.bootstrap_from_config", return_value=":memory:")
    @patch("app.config.load_config")
    def test_argument_passthrough(
        self, mock_config, mock_bootstrap, mock_connect, mock_exp, mock_promo, mock_yield, mock_ev, mock_intel, mock_sync
    ):
        mock_connect.return_value = _mock_connection()
        args = _make_args(
            source_limit=5,
            candidate_limit=10,
            company_limit=3,
            page_limit=2,
            links_per_page_limit=20,
            min_confidence=0.6,
            only_missing_company_intelligence=True,
            only_missing_company_evidence=True,
        )

        buf = StringIO()
        with patch("sys.stdout", buf):
            code = handle_workflow_build_proof_tracker(args)

        self.assertEqual(code, 0)
        # Verify the same args namespace was passed to each step
        for mock_fn in (mock_exp, mock_promo, mock_yield, mock_ev, mock_intel, mock_sync):
            call_args = mock_fn.call_args
            passed_args = call_args[0][1]
            self.assertEqual(passed_args.source_limit, 5)
            self.assertEqual(passed_args.candidate_limit, 10)
            self.assertEqual(passed_args.company_limit, 3)
            self.assertEqual(passed_args.min_confidence, 0.6)

    # =======================================================================
    # 9. Deterministic JSON shape
    # =======================================================================

    @patch("app.cli.workflow_build_proof_tracker._run_master_tracker_sync", return_value=_ok_tracker_sync())
    @patch("app.cli.workflow_build_proof_tracker._run_company_intelligence", return_value=_ok_intelligence())
    @patch("app.cli.workflow_build_proof_tracker._run_company_evidence_harvest", return_value=_ok_evidence())
    @patch("app.cli.workflow_build_proof_tracker._run_yield_computation", return_value=_ok_yield())
    @patch("app.cli.workflow_build_proof_tracker._run_candidate_promotion", return_value=_ok_promotion())
    @patch("app.cli.workflow_build_proof_tracker._run_source_expansion", return_value=_ok_expansion())
    @patch("app.db.connect_database")
    @patch("app.db.bootstrap_from_config", return_value=":memory:")
    @patch("app.config.load_config")
    def test_deterministic_json_shape(
        self, mock_config, mock_bootstrap, mock_connect, mock_exp, mock_promo, mock_yield, mock_ev, mock_intel, mock_sync
    ):
        mock_connect.return_value = _mock_connection()
        args = _make_args()

        buf = StringIO()
        with patch("sys.stdout", buf):
            handle_workflow_build_proof_tracker(args)

        data = json.loads(buf.getvalue())
        expected_keys = sorted([
            "candidate_promotion",
            "company_evidence_harvest",
            "company_intelligence",
            "dry_run",
            "master_tracker_sync",
            "source_expansion",
            "spreadsheet_id",
            "status",
            "step_failed",
            "worksheet_name",
            "yield_computation",
        ])
        self.assertEqual(sorted(data.keys()), expected_keys)
        # Keys are sorted in the output
        raw = buf.getvalue().strip()
        reparsed = json.dumps(json.loads(raw), sort_keys=True)
        self.assertEqual(raw, reparsed)

    # =======================================================================
    # 10. No subprocess use
    # =======================================================================

    def test_no_subprocess_in_module(self):
        """Verify the orchestration module does not import or use subprocess."""
        import app.cli.workflow_build_proof_tracker as mod
        import inspect
        source = inspect.getsource(mod)
        self.assertNotIn("subprocess", source)

    # =======================================================================
    # 11. CLI integration test through app.cli.main
    # =======================================================================

    @patch("app.cli.workflow_build_proof_tracker._run_master_tracker_sync", return_value=_ok_tracker_sync())
    @patch("app.cli.workflow_build_proof_tracker._run_company_intelligence", return_value=_ok_intelligence())
    @patch("app.cli.workflow_build_proof_tracker._run_company_evidence_harvest", return_value=_ok_evidence())
    @patch("app.cli.workflow_build_proof_tracker._run_yield_computation", return_value=_ok_yield())
    @patch("app.cli.workflow_build_proof_tracker._run_candidate_promotion", return_value=_ok_promotion())
    @patch("app.cli.workflow_build_proof_tracker._run_source_expansion", return_value=_ok_expansion())
    @patch("app.db.connect_database")
    @patch("app.db.bootstrap_from_config", return_value=":memory:")
    @patch("app.config.load_config")
    def test_cli_integration(
        self, mock_config, mock_bootstrap, mock_connect, mock_exp, mock_promo, mock_yield, mock_ev, mock_intel, mock_sync
    ):
        mock_connect.return_value = _mock_connection()
        from app.cli.main import main

        buf = StringIO()
        with patch("sys.stdout", buf):
            code = main(
                [
                    "workflow",
                    "build-proof-tracker",
                    "--spreadsheet-id",
                    "XYZ",
                    "--confirm-external-write",
                ]
            )

        self.assertEqual(code, 0)
        data = json.loads(buf.getvalue())
        self.assertEqual(data["status"], "ok")
        self.assertEqual(data["spreadsheet_id"], "XYZ")

    # =======================================================================
    # 12. Re-run / idempotence
    # =======================================================================

    @patch("app.cli.workflow_build_proof_tracker._run_master_tracker_sync", return_value=_ok_tracker_sync())
    @patch("app.cli.workflow_build_proof_tracker._run_company_intelligence", return_value=_ok_intelligence())
    @patch("app.cli.workflow_build_proof_tracker._run_company_evidence_harvest", return_value=_ok_evidence())
    @patch("app.cli.workflow_build_proof_tracker._run_yield_computation", return_value=_ok_yield())
    @patch("app.cli.workflow_build_proof_tracker._run_candidate_promotion", return_value=_ok_promotion())
    @patch("app.cli.workflow_build_proof_tracker._run_source_expansion", return_value=_ok_expansion())
    @patch("app.db.connect_database")
    @patch("app.db.bootstrap_from_config", return_value=":memory:")
    @patch("app.config.load_config")
    def test_idempotent_rerun(
        self, mock_config, mock_bootstrap, mock_connect, mock_exp, mock_promo, mock_yield, mock_ev, mock_intel, mock_sync
    ):
        """Two consecutive runs with identical args yield identical structure/status."""
        mock_connect.return_value = _mock_connection()
        args = _make_args()

        buf1 = StringIO()
        with patch("sys.stdout", buf1):
            code1 = handle_workflow_build_proof_tracker(args)

        buf2 = StringIO()
        with patch("sys.stdout", buf2):
            code2 = handle_workflow_build_proof_tracker(args)

        self.assertEqual(code1, 0)
        self.assertEqual(code2, 0)
        d1 = json.loads(buf1.getvalue())
        d2 = json.loads(buf2.getvalue())
        self.assertEqual(d1["status"], d2["status"])
        self.assertEqual(sorted(d1.keys()), sorted(d2.keys()))

    # =======================================================================
    # 13. Zero-result stages are not errors
    # =======================================================================

    @patch("app.cli.workflow_build_proof_tracker._run_master_tracker_sync", return_value={
        "spreadsheet_id": "SHEET1", "worksheet_name": "master_tracker", "synced_count": 0, "row_type_counts": {}
    })
    @patch("app.cli.workflow_build_proof_tracker._run_company_intelligence", return_value={
        "status": "ok", "total_selected": 0, "total_built": 0, "total_skipped": 0,
        "company_ids_built": [], "company_ids_skipped": [], "filters_applied": []
    })
    @patch("app.cli.workflow_build_proof_tracker._run_company_evidence_harvest", return_value={
        "status": "ok", "total_selected": 0, "total_harvested": 0, "total_skipped": 0,
        "total_errors": 0, "company_ids_harvested": [], "company_ids_skipped": [],
        "errors": [], "filters_applied": []
    })
    @patch("app.cli.workflow_build_proof_tracker._run_yield_computation", return_value={
        "sources_computed": 0, "dry_run": False,
    })
    @patch("app.cli.workflow_build_proof_tracker._run_candidate_promotion", return_value={
        "candidates_seen": 0, "candidates_eligible": 0, "candidates_promoted": 0,
        "candidates_skipped_existing": 0, "candidates_skipped_already_promoted": 0,
        "candidates_rejected": 0, "dry_run": False,
    })
    @patch("app.cli.workflow_build_proof_tracker._run_source_expansion", return_value={
        "status": "ok", "selected_source_count": 0, "processed_source_count": 0,
        "candidate_count_total": 0, "candidate_count_persisted": 0,
        "candidate_count_skipped_existing_root_url": 0, "candidate_count_filtered_out": 0,
        "candidate_count_by_type": {}, "sources": [], "filters_applied": {}, "dry_run": False,
    })
    @patch("app.db.connect_database")
    @patch("app.db.bootstrap_from_config", return_value=":memory:")
    @patch("app.config.load_config")
    def test_zero_results_not_errors(
        self, mock_config, mock_bootstrap, mock_connect, mock_exp, mock_promo, mock_yield, mock_ev, mock_intel, mock_sync
    ):
        mock_connect.return_value = _mock_connection()
        args = _make_args()

        buf = StringIO()
        with patch("sys.stdout", buf):
            code = handle_workflow_build_proof_tracker(args)

        self.assertEqual(code, 0)
        data = json.loads(buf.getvalue())
        self.assertEqual(data["status"], "ok")
        self.assertIsNone(data["step_failed"])

    # =======================================================================
    # 14. Missing spreadsheet-id returns exit 2
    # =======================================================================

    def test_missing_spreadsheet_id(self):
        args = _make_args(spreadsheet_id=None)

        buf = StringIO()
        with patch("sys.stderr", buf):
            code = handle_workflow_build_proof_tracker(args)

        self.assertEqual(code, 2)

    # =======================================================================
    # 15. Steps list has exactly 5 stages
    # =======================================================================

    def test_steps_count(self):
        self.assertEqual(len(_STEPS), 6)
        step_names = [name for name, _ in _STEPS]
        self.assertEqual(step_names, [
            "source_expansion",
            "candidate_promotion",
            "yield_computation",
            "company_evidence_harvest",
            "company_intelligence",
            "master_tracker_sync",
        ])
        # All function names resolve to actual callables
        import app.cli.workflow_build_proof_tracker as mod
        for _, fn_name in _STEPS:
            self.assertTrue(callable(getattr(mod, fn_name)))

    # =======================================================================
    # 16. Connection is always closed
    # =======================================================================

    @patch("app.cli.workflow_build_proof_tracker._run_source_expansion", side_effect=RuntimeError("boom"))
    @patch("app.db.connect_database")
    @patch("app.db.bootstrap_from_config", return_value=":memory:")
    @patch("app.config.load_config")
    def test_connection_closed_on_error(self, mock_config, mock_bootstrap, mock_connect, mock_exp):
        conn = _mock_connection()
        mock_connect.return_value = conn
        args = _make_args()

        buf = StringIO()
        with patch("sys.stdout", buf):
            handle_workflow_build_proof_tracker(args)

        conn.close.assert_called_once()

    @patch("app.cli.workflow_build_proof_tracker._run_master_tracker_sync", return_value=_ok_tracker_sync())
    @patch("app.cli.workflow_build_proof_tracker._run_company_intelligence", return_value=_ok_intelligence())
    @patch("app.cli.workflow_build_proof_tracker._run_company_evidence_harvest", return_value=_ok_evidence())
    @patch("app.cli.workflow_build_proof_tracker._run_yield_computation", return_value=_ok_yield())
    @patch("app.cli.workflow_build_proof_tracker._run_candidate_promotion", return_value=_ok_promotion())
    @patch("app.cli.workflow_build_proof_tracker._run_source_expansion", return_value=_ok_expansion())
    @patch("app.db.connect_database")
    @patch("app.db.bootstrap_from_config", return_value=":memory:")
    @patch("app.config.load_config")
    def test_connection_closed_on_success(self, mock_config, mock_bootstrap, mock_connect, mock_exp, mock_promo, mock_yield, mock_ev, mock_intel, mock_sync):
        conn = _mock_connection()
        mock_connect.return_value = conn
        args = _make_args()

        buf = StringIO()
        with patch("sys.stdout", buf):
            handle_workflow_build_proof_tracker(args)

        conn.close.assert_called_once()

    # =======================================================================
    # 17. Custom worksheet name propagated
    # =======================================================================

    @patch("app.cli.workflow_build_proof_tracker._run_master_tracker_sync", return_value=_ok_tracker_sync())
    @patch("app.cli.workflow_build_proof_tracker._run_company_intelligence", return_value=_ok_intelligence())
    @patch("app.cli.workflow_build_proof_tracker._run_company_evidence_harvest", return_value=_ok_evidence())
    @patch("app.cli.workflow_build_proof_tracker._run_yield_computation", return_value=_ok_yield())
    @patch("app.cli.workflow_build_proof_tracker._run_candidate_promotion", return_value=_ok_promotion())
    @patch("app.cli.workflow_build_proof_tracker._run_source_expansion", return_value=_ok_expansion())
    @patch("app.db.connect_database")
    @patch("app.db.bootstrap_from_config", return_value=":memory:")
    @patch("app.config.load_config")
    def test_custom_worksheet_name(
        self, mock_config, mock_bootstrap, mock_connect, mock_exp, mock_promo, mock_yield, mock_ev, mock_intel, mock_sync
    ):
        mock_connect.return_value = _mock_connection()
        args = _make_args(worksheet_name="MyTracker")

        buf = StringIO()
        with patch("sys.stdout", buf):
            code = handle_workflow_build_proof_tracker(args)

        self.assertEqual(code, 0)
        data = json.loads(buf.getvalue())
        self.assertEqual(data["worksheet_name"], "MyTracker")

    # =======================================================================
    # 18. Error step has error dict with message
    # =======================================================================

    @patch("app.cli.workflow_build_proof_tracker._run_source_expansion", side_effect=RuntimeError("specific msg"))
    @patch("app.db.connect_database")
    @patch("app.db.bootstrap_from_config", return_value=":memory:")
    @patch("app.config.load_config")
    def test_error_step_includes_message(self, mock_config, mock_bootstrap, mock_connect, mock_exp):
        mock_connect.return_value = _mock_connection()
        args = _make_args()

        buf = StringIO()
        with patch("sys.stdout", buf):
            code = handle_workflow_build_proof_tracker(args)

        self.assertEqual(code, 2)
        data = json.loads(buf.getvalue())
        self.assertEqual(data["source_expansion"]["error"], "specific msg")


# ---------------------------------------------------------------------------
# Step-level unit tests (optional deeper coverage)
# ---------------------------------------------------------------------------

class TestSourceExpansionStep(unittest.TestCase):
    """Direct tests on _run_source_expansion."""

    @patch("app.sources.expand_registry.run_expand_registry")
    @patch("app.sources.expand_registry.validate_config")
    @patch("app.sources.expand_registry.serialize_report")
    def test_calls_core_apis(self, mock_serialize, mock_validate, mock_run):
        from app.sources.expand_registry import ExpandRegistryReport
        mock_run.return_value = MagicMock()
        mock_serialize.return_value = _ok_expansion()
        conn = _mock_connection()
        args = _make_args(source_limit=3, page_limit=2, links_per_page_limit=10, min_confidence=0.5)

        result = _run_source_expansion(conn, args)

        mock_validate.assert_called_once()
        mock_run.assert_called_once()
        self.assertEqual(result, _ok_expansion())
        # dry_run=False should trigger commit
        conn.commit.assert_called_once()

    @patch("app.sources.expand_registry.run_expand_registry")
    @patch("app.sources.expand_registry.validate_config")
    @patch("app.sources.expand_registry.serialize_report")
    def test_dry_run_no_commit(self, mock_serialize, mock_validate, mock_run):
        mock_run.return_value = MagicMock()
        mock_serialize.return_value = _ok_expansion()
        conn = _mock_connection()
        args = _make_args(dry_run=True)

        _run_source_expansion(conn, args)

        conn.commit.assert_not_called()


class TestCandidatePromotionStep(unittest.TestCase):

    @patch("app.sources.discovery.bulk_promote_candidates")
    def test_calls_bulk_promote(self, mock_promote):
        from app.sources.discovery import BulkPromotionResult
        mock_promote.return_value = BulkPromotionResult(
            candidates_seen=5, candidates_eligible=3, candidates_promoted=2,
            candidates_skipped_existing=1, candidates_skipped_already_promoted=0,
            candidates_rejected=0, promoted_source_ids=(10, 11), details=()
        )
        conn = _mock_connection()
        args = _make_args(candidate_limit=10, min_confidence=0.4)

        result = _run_candidate_promotion(conn, args)

        mock_promote.assert_called_once()
        self.assertEqual(result["candidates_promoted"], 2)
        conn.commit.assert_called_once()


class TestCompanyEvidenceHarvestStep(unittest.TestCase):

    @patch("app.enrichment.company_evidence_harvest.run_evidence_harvest_pipeline")
    def test_calls_pipeline(self, mock_pipeline):
        mock_pipeline.return_value = _ok_evidence()
        conn = _mock_connection()
        args = _make_args(company_limit=5, only_missing_company_evidence=True)

        result = _run_company_evidence_harvest(conn, args)

        mock_pipeline.assert_called_once()
        call_kwargs = mock_pipeline.call_args
        self.assertTrue(call_kwargs[1]["only_missing"])
        self.assertEqual(call_kwargs[1]["limit"], 5)


class TestCompanyIntelligenceStep(unittest.TestCase):

    @patch("app.enrichment.company_intelligence.run_intelligence_pipeline")
    def test_calls_pipeline(self, mock_pipeline):
        mock_pipeline.return_value = _ok_intelligence()
        conn = _mock_connection()
        args = _make_args(company_limit=3, only_missing_company_intelligence=True)

        result = _run_company_intelligence(conn, args)

        mock_pipeline.assert_called_once()
        call_kwargs = mock_pipeline.call_args
        self.assertTrue(call_kwargs[1]["only_missing"])
        self.assertEqual(call_kwargs[1]["limit"], 3)


class TestYieldComputationStep(unittest.TestCase):
    """Direct tests on _run_yield_computation."""

    @patch("app.sources.quality_tracking.update_all_source_yields")
    def test_calls_update_and_commits(self, mock_update):
        from app.sources.quality_tracking import SourceYield
        mock_update.return_value = [
            SourceYield(source_id=1, openings_extracted=5, openings_relevant=3, yield_score=0.6),
        ]
        conn = _mock_connection()
        args = _make_args(dry_run=False)

        result = _run_yield_computation(conn, args)

        mock_update.assert_called_once_with(conn)
        conn.commit.assert_called_once()
        self.assertEqual(result["sources_computed"], 1)
        self.assertFalse(result["dry_run"])

    @patch("app.sources.quality_tracking.update_all_source_yields")
    def test_dry_run_no_commit(self, mock_update):
        mock_update.return_value = []
        conn = _mock_connection()
        args = _make_args(dry_run=True)

        result = _run_yield_computation(conn, args)

        mock_update.assert_called_once_with(conn)
        conn.commit.assert_not_called()
        self.assertTrue(result["dry_run"])


class TestMasterTrackerSyncStep(unittest.TestCase):

    @patch("app.reporting.master_tracker.count_row_types", return_value={"application_opening": 2})
    @patch("app.reporting.master_tracker.build_master_tracker_projection")
    def test_dry_run_skips_sheets(self, mock_build, mock_count):
        mock_row = MagicMock()
        mock_row.to_dict.return_value = {"row_type": "company_only"}
        mock_build.return_value = [mock_row]
        conn = _mock_connection()
        args = _make_args(dry_run=True)

        result = _run_master_tracker_sync(conn, args)

        self.assertEqual(result["synced_count"], 1)
        # gspread should NOT be imported/used in dry-run

    @patch("app.cli.workflow_build_proof_tracker.build_sheets_client", side_effect=RuntimeError("No credentials"))
    @patch("app.reporting.master_tracker.count_row_types", return_value={})
    @patch("app.reporting.master_tracker.build_master_tracker_projection", return_value=[])
    def test_missing_credentials_raises(self, mock_build, mock_count, mock_client):
        conn = _mock_connection()
        args = _make_args()

        with self.assertRaises(RuntimeError):
            _run_master_tracker_sync(conn, args)


if __name__ == "__main__":
    unittest.main()
