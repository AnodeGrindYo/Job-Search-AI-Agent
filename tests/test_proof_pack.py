"""Tests for proof-pack export pipeline (INIT-0056).

Tests cover the reporting module logic and the CLI integration.
All tests use a real temporary SQLite database seeded via bootstrap.
"""

from __future__ import annotations

import csv
import json
import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from app.config import load_config
from app.db import bootstrap_from_config

from app.reporting.proof_pack import (
    PROOF_PACK_COLUMNS,
    build_proof_pack,
    build_proof_summary,
    enrich_row_with_evidence,
    _compute_proof_strength,
)
from app.reporting.master_tracker import (
    TrackerRow,
    build_master_tracker_projection,
    filter_tracker_rows,
)


# ---------------------------------------------------------------------------
# Shared DB helper base class
# ---------------------------------------------------------------------------

class _DBTestBase(unittest.TestCase):
    """Shared setup/teardown for tests needing a temp database."""

    def setUp(self):
        self.root_dir = Path(tempfile.mkdtemp(prefix="fjc_test_proof_pack_")).resolve()
        config = load_config(self.root_dir)
        self.sqlite_path = config.database.sqlite_path
        bootstrap_from_config(config)
        self.env = os.environ.copy()
        self.env["PYTHONPATH"] = str(Path(__file__).parent.parent / "src")
        self.env["FASTJOBCRAWLER_SKIP_BOOTSTRAP"] = "1"
        self.output_dir = os.path.join(str(self.root_dir), "proof_pack_out")

    def tearDown(self):
        shutil.rmtree(self.root_dir)

    def _conn(self):
        return sqlite3.connect(self.sqlite_path)

    def _seed_company(self, company_id=1, name="TestCo", canonical_name=None,
                      domain=None, headquarters_city=None, company_type=None,
                      sector=None, size_band=None, careers_url=None,
                      spontaneous_application_possible=0,
                      spontaneous_application_url=None,
                      inclusion_reason=None):
        conn = self._conn()
        now = "2026-01-01 00:00:00"
        if canonical_name is None:
            canonical_name = name.lower().replace(" ", "_")
        conn.execute(
            "INSERT OR IGNORE INTO companies "
            "(id, name, canonical_name, domain, headquarters_city, company_type, "
            "sector, size_band, careers_url, spontaneous_application_possible, "
            "spontaneous_application_url, inclusion_reason, "
            "has_toulouse_presence, created_at, updated_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, ?, ?)",
            (company_id, name, canonical_name, domain, headquarters_city,
             company_type, sector, size_band, careers_url,
             spontaneous_application_possible, spontaneous_application_url,
             inclusion_reason, now, now),
        )
        conn.commit()
        conn.close()

    def _seed_opening(self, opening_id=1, company_id=1, title="Dev Python",
                      posting_url="https://example.com/job/1",
                      canonical_url=None, source_id=None,
                      relevance_score=None, raw_location=None,
                      normalized_location=None, remote_type=None,
                      salary_raw=None, published_at=None, status="discovered"):
        conn = self._conn()
        now = "2026-01-01 00:00:00"
        conn.execute(
            "INSERT OR IGNORE INTO job_openings "
            "(id, company_id, source_id, raw_title, posting_url, canonical_url, "
            "relevance_score, raw_location, normalized_location, remote_type, "
            "salary_raw, published_at, status, created_at, updated_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (opening_id, company_id, source_id, title, posting_url, canonical_url,
             relevance_score, raw_location, normalized_location, remote_type,
             salary_raw, published_at, status, now, now),
        )
        conn.commit()
        conn.close()

    def _seed_application(self, app_id=None, company_id=1, opening_id=None,
                          status="draft", applied_at=None,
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

    def _seed_source(self, source_id=1, source_name="TestSource",
                     source_type="job_board"):
        conn = self._conn()
        conn.execute(
            "INSERT OR IGNORE INTO sources_registry "
            "(id, source_name, source_type, status) "
            "VALUES (?, ?, ?, 'active')",
            (source_id, source_name, source_type),
        )
        conn.commit()
        conn.close()

    def _seed_intelligence(self, company_id=1, summary_short=None,
                           technical_signals=None, ai_signals=None,
                           local_presence_details=None,
                           why_relevant_for_user=None,
                           investigation_status="completed",
                           investigation_confidence=None):
        conn = self._conn()
        conn.execute(
            "INSERT OR REPLACE INTO company_intelligence "
            "(company_id, summary_short, technical_signals, ai_signals, "
            "local_presence_details, why_relevant_for_user, "
            "investigation_status, investigation_confidence) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (company_id, summary_short, technical_signals, ai_signals,
             local_presence_details, why_relevant_for_user,
             investigation_status, investigation_confidence),
        )
        conn.commit()
        conn.close()


# -----------------------------------------------------------------------
# 1. Output directory creation
# -----------------------------------------------------------------------

class TestOutputDirectoryCreation(_DBTestBase):
    def test_creates_output_dir_when_missing(self):
        self.assertFalse(os.path.exists(self.output_dir))
        conn = self._conn()
        try:
            build_proof_pack(conn, self.output_dir)
        finally:
            conn.close()
        self.assertTrue(os.path.isdir(self.output_dir))

    def test_creates_nested_output_dir(self):
        nested = os.path.join(self.output_dir, "deep", "nested")
        conn = self._conn()
        try:
            build_proof_pack(conn, nested)
        finally:
            conn.close()
        self.assertTrue(os.path.isdir(nested))


# -----------------------------------------------------------------------
# 2. Deterministic filenames
# -----------------------------------------------------------------------

class TestDeterministicFilenames(_DBTestBase):
    def test_default_produces_five_files(self):
        self._seed_company(1, "Acme", careers_url="https://acme.com/careers")
        conn = self._conn()
        try:
            result = build_proof_pack(conn, self.output_dir)
        finally:
            conn.close()
        expected = [
            "master_tracker.csv",
            "applications_only.csv",
            "prospects_ready_to_apply.csv",
            "master_tracker.json",
            "proof_summary.json",
        ]
        self.assertEqual(sorted(result["files_written"]), sorted(expected))
        for fname in expected:
            self.assertTrue(
                os.path.isfile(os.path.join(self.output_dir, fname)),
                f"Missing file: {fname}",
            )

    def test_csv_only(self):
        conn = self._conn()
        try:
            result = build_proof_pack(conn, self.output_dir, include_json=False)
        finally:
            conn.close()
        for f in result["files_written"]:
            self.assertTrue(f.endswith(".csv"))
        self.assertNotIn("master_tracker.json", result["files_written"])
        self.assertNotIn("proof_summary.json", result["files_written"])

    def test_json_only(self):
        conn = self._conn()
        try:
            result = build_proof_pack(conn, self.output_dir, include_csv=False)
        finally:
            conn.close()
        for f in result["files_written"]:
            self.assertTrue(f.endswith(".json"))
        self.assertNotIn("master_tracker.csv", result["files_written"])


# -----------------------------------------------------------------------
# 3. Empty DB
# -----------------------------------------------------------------------

class TestEmptyDB(_DBTestBase):
    def test_empty_db_produces_empty_files(self):
        conn = self._conn()
        try:
            result = build_proof_pack(conn, self.output_dir)
        finally:
            conn.close()
        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["row_counts"]["master_tracker"], 0)
        self.assertEqual(result["row_counts"]["applications_only"], 0)
        self.assertEqual(result["row_counts"]["prospects_ready_to_apply"], 0)

        summary = result["proof_summary"]
        self.assertEqual(summary["total_rows"], 0)
        self.assertEqual(summary["applications_count"], 0)

    def test_empty_csv_has_header_only(self):
        conn = self._conn()
        try:
            build_proof_pack(conn, self.output_dir)
        finally:
            conn.close()
        with open(os.path.join(self.output_dir, "master_tracker.csv"), encoding="utf-8") as f:
            reader = csv.reader(f)
            rows = list(reader)
        self.assertEqual(len(rows), 1)  # header only
        self.assertEqual(tuple(rows[0]), PROOF_PACK_COLUMNS)


# -----------------------------------------------------------------------
# 4. Mixed DB with applications/openings/company-only rows
# -----------------------------------------------------------------------

class TestMixedDB(_DBTestBase):
    def setUp(self):
        super().setUp()
        self._seed_source(1, "IndeedFR")
        # Company with opening + application
        self._seed_company(1, "Airbus", canonical_name="airbus",
                           careers_url="https://airbus.com/careers")
        self._seed_opening(1, 1, "ML Engineer",
                           posting_url="https://airbus.com/jobs/1", source_id=1)
        self._seed_application(1, 1, opening_id=1, status="sent",
                               applied_at="2026-03-01")
        # Company with opening only
        self._seed_company(2, "Capgemini", canonical_name="capgemini")
        self._seed_opening(2, 2, "Java Dev",
                           posting_url="https://capgemini.com/jobs/1", source_id=1)
        # Company only
        self._seed_company(3, "Thales", canonical_name="thales")

    def test_mixed_db_row_counts(self):
        conn = self._conn()
        try:
            result = build_proof_pack(conn, self.output_dir)
        finally:
            conn.close()
        counts = result["row_counts"]
        self.assertEqual(counts["master_tracker"], 3)
        self.assertEqual(counts["applications_only"], 1)

    def test_proof_summary_content(self):
        conn = self._conn()
        try:
            result = build_proof_pack(conn, self.output_dir)
        finally:
            conn.close()
        summary = result["proof_summary"]
        self.assertEqual(summary["total_rows"], 3)
        self.assertEqual(summary["applications_count"], 1)
        self.assertIn("sent", summary["applications_by_status"])
        self.assertEqual(summary["companies_count"], 3)
        self.assertEqual(summary["openings_count"], 2)
        self.assertEqual(summary["sources_count"], 1)
        self.assertIn("generated_at", summary)

    def test_applications_only_csv_content(self):
        conn = self._conn()
        try:
            build_proof_pack(conn, self.output_dir)
        finally:
            conn.close()
        with open(os.path.join(self.output_dir, "applications_only.csv"),
                  encoding="utf-8") as f:
            reader = csv.DictReader(f)
            rows = list(reader)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["company_canonical_name"], "airbus")
        self.assertEqual(rows[0]["application_status"], "sent")

    def test_evidence_columns_present_in_csv(self):
        conn = self._conn()
        try:
            build_proof_pack(conn, self.output_dir)
        finally:
            conn.close()
        with open(os.path.join(self.output_dir, "master_tracker.csv"),
                  encoding="utf-8") as f:
            reader = csv.DictReader(f)
            row = next(reader)
        for col in ("evidence_source_count", "evidence_opening_count",
                     "evidence_application_count",
                     "evidence_company_intelligence_present",
                     "proof_strength"):
            self.assertIn(col, row, f"Missing evidence column: {col}")

    def test_proof_strength_values(self):
        conn = self._conn()
        try:
            build_proof_pack(conn, self.output_dir)
        finally:
            conn.close()
        with open(os.path.join(self.output_dir, "master_tracker.json"),
                  encoding="utf-8") as f:
            records = json.load(f)
        strengths = {r["company_canonical_name"]: r["proof_strength"]
                     for r in records}
        self.assertEqual(strengths["airbus"], "strong")  # has sent application
        self.assertEqual(strengths["capgemini"], "medium")  # has opening
        self.assertEqual(strengths["thales"], "light")  # company only

    def test_intelligence_counts_in_summary(self):
        self._seed_intelligence(1, summary_short="AI leader")
        conn = self._conn()
        try:
            result = build_proof_pack(conn, self.output_dir)
        finally:
            conn.close()
        summary = result["proof_summary"]
        self.assertEqual(summary["companies_with_intelligence_count"], 1)
        self.assertEqual(summary["companies_without_intelligence_count"], 2)

    def test_companies_with_openings_count(self):
        conn = self._conn()
        try:
            result = build_proof_pack(conn, self.output_dir)
        finally:
            conn.close()
        summary = result["proof_summary"]
        self.assertEqual(summary["companies_with_openings_count"], 2)
        self.assertEqual(summary["companies_without_openings_count"], 1)


# -----------------------------------------------------------------------
# 5. Filtering tests
# -----------------------------------------------------------------------

class TestFilterByCompanyId(_DBTestBase):
    def setUp(self):
        super().setUp()
        self._seed_company(1, "Airbus", canonical_name="airbus",
                           careers_url="https://airbus.com/careers")
        self._seed_company(2, "Thales", canonical_name="thales")
        self._seed_opening(1, 1, "ML Engineer",
                           posting_url="https://airbus.com/jobs/1")

    def test_filter_by_company_id(self):
        conn = self._conn()
        try:
            result = build_proof_pack(conn, self.output_dir, company_id=1)
        finally:
            conn.close()
        self.assertEqual(result["row_counts"]["master_tracker"], 1)
        self.assertEqual(result["filters_applied"]["company_id"], 1)


class TestFilterByCanonicalName(_DBTestBase):
    def setUp(self):
        super().setUp()
        self._seed_company(1, "Airbus", canonical_name="airbus")
        self._seed_company(2, "Thales", canonical_name="thales")

    def test_filter_by_canonical_name(self):
        conn = self._conn()
        try:
            result = build_proof_pack(conn, self.output_dir,
                                      canonical_name="thales")
        finally:
            conn.close()
        self.assertEqual(result["row_counts"]["master_tracker"], 1)
        self.assertEqual(result["filters_applied"]["canonical_name"], "thales")


class TestFilterByStatus(_DBTestBase):
    def setUp(self):
        super().setUp()
        self._seed_company(1, "Airbus", canonical_name="airbus")
        self._seed_opening(1, 1, "ML Engineer",
                           posting_url="https://airbus.com/jobs/1")
        self._seed_application(1, 1, opening_id=1, status="sent",
                               applied_at="2026-03-01")
        self._seed_company(2, "Thales", canonical_name="thales")
        self._seed_opening(2, 2, "Java Dev",
                           posting_url="https://thales.com/jobs/1")
        self._seed_application(2, 2, opening_id=2, status="draft")

    def test_filter_by_status(self):
        conn = self._conn()
        try:
            result = build_proof_pack(conn, self.output_dir, status="sent")
        finally:
            conn.close()
        self.assertEqual(result["row_counts"]["master_tracker"], 1)
        self.assertEqual(result["filters_applied"]["status"], "sent")


class TestFilterByRowType(_DBTestBase):
    def setUp(self):
        super().setUp()
        self._seed_company(1, "Airbus", canonical_name="airbus",
                           careers_url="https://airbus.com/careers")
        self._seed_opening(1, 1, "ML Engineer",
                           posting_url="https://airbus.com/jobs/1")
        self._seed_company(2, "Thales", canonical_name="thales")

    def test_filter_by_row_type_company_only(self):
        conn = self._conn()
        try:
            result = build_proof_pack(conn, self.output_dir,
                                      row_type="company_only")
        finally:
            conn.close()
        self.assertEqual(result["row_counts"]["master_tracker"], 1)

    def test_filter_by_row_type_opening_only(self):
        conn = self._conn()
        try:
            result = build_proof_pack(conn, self.output_dir,
                                      row_type="opening_only")
        finally:
            conn.close()
        self.assertEqual(result["row_counts"]["master_tracker"], 1)


class TestFilterOnlyActionable(_DBTestBase):
    def setUp(self):
        super().setUp()
        self._seed_company(1, "Airbus", canonical_name="airbus",
                           careers_url="https://airbus.com/careers")
        self._seed_company(2, "Thales", canonical_name="thales")

    def test_only_actionable(self):
        conn = self._conn()
        try:
            result = build_proof_pack(conn, self.output_dir,
                                      only_actionable=True)
        finally:
            conn.close()
        # Airbus has careers_url so actionable; Thales does not
        self.assertEqual(result["row_counts"]["master_tracker"], 1)
        self.assertTrue(result["filters_applied"]["only_actionable"])


class TestFilterOnlyNeedsReview(_DBTestBase):
    def setUp(self):
        super().setUp()
        self._seed_company(1, "Airbus", canonical_name="airbus",
                           careers_url="https://airbus.com/careers")
        self._seed_company(2, "Thales", canonical_name="thales")

    def test_only_needs_review(self):
        conn = self._conn()
        try:
            result = build_proof_pack(conn, self.output_dir,
                                      only_needs_review=True)
        finally:
            conn.close()
        # Thales: company_only with no careers_url and no spontaneous -> needs review
        self.assertGreaterEqual(result["row_counts"]["master_tracker"], 1)
        self.assertTrue(result["filters_applied"]["only_needs_review"])


class TestFilterLimit(_DBTestBase):
    def setUp(self):
        super().setUp()
        for i in range(1, 6):
            self._seed_company(i, f"Co{i}", canonical_name=f"co{i}")

    def test_limit(self):
        conn = self._conn()
        try:
            result = build_proof_pack(conn, self.output_dir, limit=2)
        finally:
            conn.close()
        self.assertEqual(result["row_counts"]["master_tracker"], 2)
        self.assertEqual(result["filters_applied"]["limit"], 2)


# -----------------------------------------------------------------------
# 6. Proof summary content
# -----------------------------------------------------------------------

class TestProofSummaryContent(_DBTestBase):
    def test_all_required_keys_present(self):
        self._seed_company(1, "Airbus", canonical_name="airbus")
        conn = self._conn()
        try:
            result = build_proof_pack(conn, self.output_dir)
        finally:
            conn.close()
        summary = result["proof_summary"]
        required_keys = [
            "generated_at", "total_rows", "applications_count",
            "opening_only_count", "company_only_count",
            "actionable_now_count", "needs_manual_review_count",
            "companies_count", "openings_count", "sources_count",
            "applications_by_status", "rows_by_type",
            "companies_with_intelligence_count",
            "companies_without_intelligence_count",
            "companies_with_openings_count",
            "companies_without_openings_count",
        ]
        for key in required_keys:
            self.assertIn(key, summary, f"Missing summary key: {key}")


# -----------------------------------------------------------------------
# 7. Prospects ready to apply content
# -----------------------------------------------------------------------

class TestProspectsReadyToApply(_DBTestBase):
    def setUp(self):
        super().setUp()
        # Actionable company with opening but no application
        self._seed_company(1, "Airbus", canonical_name="airbus",
                           careers_url="https://airbus.com/careers")
        self._seed_opening(1, 1, "ML Engineer",
                           posting_url="https://airbus.com/jobs/1")
        # Company with application (should NOT be in prospects)
        self._seed_company(2, "Thales", canonical_name="thales",
                           careers_url="https://thales.com/careers")
        self._seed_opening(2, 2, "Java Dev",
                           posting_url="https://thales.com/jobs/1")
        self._seed_application(1, 2, opening_id=2, status="sent",
                               applied_at="2026-03-01")
        # Non-actionable company (no careers, no opening url)
        self._seed_company(3, "NoAction", canonical_name="noaction")

    def test_prospects_includes_actionable_without_application(self):
        conn = self._conn()
        try:
            result = build_proof_pack(conn, self.output_dir)
        finally:
            conn.close()
        prospects_count = result["row_counts"]["prospects_ready_to_apply"]
        self.assertGreaterEqual(prospects_count, 1)

    def test_prospects_csv_content(self):
        conn = self._conn()
        try:
            build_proof_pack(conn, self.output_dir)
        finally:
            conn.close()
        with open(os.path.join(self.output_dir, "prospects_ready_to_apply.csv"),
                  encoding="utf-8") as f:
            reader = csv.DictReader(f)
            rows = list(reader)
        canonical_names = [r["company_canonical_name"] for r in rows]
        self.assertIn("airbus", canonical_names)
        # Thales has an application so should not be here
        for r in rows:
            self.assertIn(r["application_id"], ("", "None", None),
                          "Prospects must not have applications")


# -----------------------------------------------------------------------
# 8. Deterministic rerun output
# -----------------------------------------------------------------------

class TestDeterministicRerun(_DBTestBase):
    def setUp(self):
        super().setUp()
        self._seed_company(1, "Airbus", canonical_name="airbus",
                           careers_url="https://airbus.com/careers")
        self._seed_opening(1, 1, "ML Engineer",
                           posting_url="https://airbus.com/jobs/1")

    def test_two_runs_produce_same_output(self):
        conn = self._conn()
        try:
            result1 = build_proof_pack(conn, self.output_dir)
        finally:
            conn.close()
        # Read first CSV
        with open(os.path.join(self.output_dir, "master_tracker.csv"),
                  encoding="utf-8") as f:
            csv1 = f.read()

        # Second run (overwrite)
        conn = self._conn()
        try:
            result2 = build_proof_pack(conn, self.output_dir)
        finally:
            conn.close()
        with open(os.path.join(self.output_dir, "master_tracker.csv"),
                  encoding="utf-8") as f:
            csv2 = f.read()

        self.assertEqual(csv1, csv2)
        self.assertEqual(result1["row_counts"], result2["row_counts"])


# -----------------------------------------------------------------------
# 9. Proof strength unit tests
# -----------------------------------------------------------------------

class TestProofStrength(unittest.TestCase):
    def test_strong_for_sent_application(self):
        row = TrackerRow(application_status="sent")
        self.assertEqual(_compute_proof_strength(row), "strong")

    def test_strong_for_interview(self):
        row = TrackerRow(application_status="interview")
        self.assertEqual(_compute_proof_strength(row), "strong")

    def test_strong_for_offer(self):
        row = TrackerRow(application_status="offer")
        self.assertEqual(_compute_proof_strength(row), "strong")

    def test_medium_for_draft(self):
        row = TrackerRow(application_status="draft")
        self.assertEqual(_compute_proof_strength(row), "medium")

    def test_medium_for_opening(self):
        row = TrackerRow(opening_id=42)
        self.assertEqual(_compute_proof_strength(row), "medium")

    def test_medium_for_intelligence_targeting(self):
        row = TrackerRow(intelligence_targeting_bucket="high_priority")
        self.assertEqual(_compute_proof_strength(row), "medium")

    def test_light_for_company_only(self):
        row = TrackerRow(row_type="company_only")
        self.assertEqual(_compute_proof_strength(row), "light")

    def test_light_for_watchlist(self):
        row = TrackerRow(intelligence_targeting_bucket="watchlist")
        self.assertEqual(_compute_proof_strength(row), "light")


# -----------------------------------------------------------------------
# 10. Evidence enrichment unit tests
# -----------------------------------------------------------------------

class TestEnrichRowWithEvidence(unittest.TestCase):
    def test_enrichment_adds_evidence_columns(self):
        row = TrackerRow(company_id=1, row_type="opening_only", opening_id=10)
        enriched = enrich_row_with_evidence(
            row,
            company_source_counts={1: 3},
            company_opening_counts={1: 5},
            company_application_counts={1: 2},
            company_intelligence_flags={1: True},
        )
        self.assertEqual(enriched["evidence_source_count"], 3)
        self.assertEqual(enriched["evidence_opening_count"], 5)
        self.assertEqual(enriched["evidence_application_count"], 2)
        self.assertTrue(enriched["evidence_company_intelligence_present"])
        self.assertEqual(enriched["proof_strength"], "medium")

    def test_enrichment_defaults_for_unknown_company(self):
        row = TrackerRow(company_id=99, row_type="company_only")
        enriched = enrich_row_with_evidence(row, {}, {}, {}, {})
        self.assertEqual(enriched["evidence_source_count"], 0)
        self.assertEqual(enriched["evidence_opening_count"], 0)
        self.assertEqual(enriched["evidence_application_count"], 0)
        self.assertFalse(enriched["evidence_company_intelligence_present"])
        self.assertEqual(enriched["proof_strength"], "light")


# -----------------------------------------------------------------------
# 11. CLI integration tests
# -----------------------------------------------------------------------

class TestCLIIntegration(_DBTestBase):
    def _run_cli(self, *extra_args):
        cmd = [
            sys.executable, "-m", "app.cli.main",
            "--root-dir", str(self.root_dir),
            "reporting", "build-proof-pack",
            "--output-dir", self.output_dir,
        ] + list(extra_args)
        return subprocess.run(
            cmd, capture_output=True, text=True, env=self.env,
        )

    def test_basic_export(self):
        self._seed_company(1, "Airbus", canonical_name="airbus")
        result = self._run_cli()
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads(result.stdout)
        self.assertEqual(data["status"], "ok")
        self.assertIn("files_written", data)
        self.assertIn("row_counts", data)
        self.assertIn("filters_applied", data)

    def test_stdout_summary_shape(self):
        result = self._run_cli()
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads(result.stdout)
        for key in ("status", "output_dir", "files_written", "row_counts",
                     "filters_applied"):
            self.assertIn(key, data, f"Missing JSON key: {key}")

    def test_filter_args_pass_through(self):
        self._seed_company(1, "Airbus", canonical_name="airbus")
        self._seed_company(2, "Thales", canonical_name="thales")
        result = self._run_cli("--company-id", "1")
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads(result.stdout)
        self.assertEqual(data["row_counts"]["master_tracker"], 1)

    def test_only_actionable_flag(self):
        self._seed_company(1, "Airbus", canonical_name="airbus",
                           careers_url="https://airbus.com/careers")
        self._seed_company(2, "Thales", canonical_name="thales")
        result = self._run_cli("--only-actionable")
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads(result.stdout)
        self.assertEqual(data["row_counts"]["master_tracker"], 1)

    def test_no_csv_flag(self):
        result = self._run_cli("--no-csv")
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads(result.stdout)
        for f in data["files_written"]:
            self.assertTrue(f.endswith(".json"))

    def test_no_json_flag(self):
        result = self._run_cli("--no-json")
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads(result.stdout)
        for f in data["files_written"]:
            self.assertTrue(f.endswith(".csv"))

    def test_no_csv_and_no_json_returns_exit_2(self):
        result = self._run_cli("--no-csv", "--no-json")
        self.assertEqual(result.returncode, 2)

    def test_limit_filter(self):
        for i in range(1, 6):
            self._seed_company(i, f"Co{i}", canonical_name=f"co{i}")
        result = self._run_cli("--limit", "2")
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads(result.stdout)
        self.assertEqual(data["row_counts"]["master_tracker"], 2)

    def test_canonical_name_filter(self):
        self._seed_company(1, "Airbus", canonical_name="airbus")
        self._seed_company(2, "Thales", canonical_name="thales")
        result = self._run_cli("--canonical-name", "airbus")
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads(result.stdout)
        self.assertEqual(data["row_counts"]["master_tracker"], 1)

    def test_status_filter(self):
        self._seed_company(1, "Airbus", canonical_name="airbus")
        self._seed_opening(1, 1, "ML Engineer",
                           posting_url="https://airbus.com/jobs/1")
        self._seed_application(1, 1, opening_id=1, status="sent",
                               applied_at="2026-03-01")
        result = self._run_cli("--status", "sent")
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads(result.stdout)
        self.assertEqual(data["row_counts"]["master_tracker"], 1)

    def test_row_type_filter(self):
        self._seed_company(1, "Airbus", canonical_name="airbus")
        self._seed_opening(1, 1, "ML Engineer",
                           posting_url="https://airbus.com/jobs/1")
        self._seed_company(2, "Thales", canonical_name="thales")
        result = self._run_cli("--row-type", "company_only")
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads(result.stdout)
        self.assertEqual(data["row_counts"]["master_tracker"], 1)

    def test_only_needs_review_flag(self):
        self._seed_company(1, "Airbus", canonical_name="airbus",
                           careers_url="https://airbus.com/careers")
        self._seed_company(2, "Thales", canonical_name="thales")
        result = self._run_cli("--only-needs-review")
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads(result.stdout)
        self.assertGreaterEqual(data["row_counts"]["master_tracker"], 1)


# -----------------------------------------------------------------------
# 12. JSON output file validation
# -----------------------------------------------------------------------

class TestJSONOutputFiles(_DBTestBase):
    def test_proof_summary_json_is_valid(self):
        self._seed_company(1, "Airbus", canonical_name="airbus")
        conn = self._conn()
        try:
            build_proof_pack(conn, self.output_dir)
        finally:
            conn.close()
        with open(os.path.join(self.output_dir, "proof_summary.json"),
                  encoding="utf-8") as f:
            summary = json.load(f)
        self.assertIsInstance(summary, dict)
        self.assertIn("generated_at", summary)

    def test_master_tracker_json_is_list(self):
        self._seed_company(1, "Airbus", canonical_name="airbus")
        conn = self._conn()
        try:
            build_proof_pack(conn, self.output_dir)
        finally:
            conn.close()
        with open(os.path.join(self.output_dir, "master_tracker.json"),
                  encoding="utf-8") as f:
            records = json.load(f)
        self.assertIsInstance(records, list)
        if records:
            self.assertIn("proof_strength", records[0])


class TestProofPackRedaction(_DBTestBase):
    def test_redacts_private_contact_content(self):
        self._seed_company(1, "Airbus", canonical_name="airbus")
        self._seed_opening(1, 1, "ML Engineer", posting_url="https://airbus.com/jobs/1")
        self._seed_application(
            1,
            1,
            opening_id=1,
            status="sent",
            notes="contact alice@example.test at +33 6 12 34 56 78",
        )
        conn = self._conn()
        try:
            build_proof_pack(conn, self.output_dir)
        finally:
            conn.close()
        with open(os.path.join(self.output_dir, "master_tracker.json"), encoding="utf-8") as f:
            records = json.load(f)
        self.assertIn("[REDACTED]", records[0]["application_notes"])


if __name__ == "__main__":
    unittest.main()
