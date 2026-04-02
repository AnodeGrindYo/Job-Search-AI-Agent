"""Tests for the master application tracker projection (INIT-0049)."""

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

from app.reporting.master_tracker import (
    MASTER_TRACKER_COLUMNS,
    TrackerRow,
    build_master_tracker_projection,
    count_row_types,
    derive_actionable_now,
    derive_follow_up_recommended,
    derive_needs_manual_review,
    derive_preferred_application_mode,
    derive_preferred_application_url,
    derive_priority_rank_hint,
    derive_proof_bucket,
    filter_tracker_rows,
)


class _DBTestBase(unittest.TestCase):
    """Shared setup/teardown for tests needing a temp database."""

    def setUp(self):
        self.root_dir = Path(tempfile.mkdtemp(prefix="fjc_test_master_tracker_")).resolve()
        config = load_config(self.root_dir)
        self.sqlite_path = config.database.sqlite_path
        bootstrap_from_config(config)
        self.env = os.environ.copy()
        self.env["PYTHONPATH"] = str(Path(__file__).parent.parent / "src")
        self.env["FASTJOBCRAWLER_SKIP_BOOTSTRAP"] = "1"

    def tearDown(self):
        shutil.rmtree(self.root_dir)

    def _conn(self):
        return sqlite3.connect(self.sqlite_path)

    def _output_path(self, filename):
        return os.path.join(str(self.root_dir), filename)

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
# 1. Empty DB
# -----------------------------------------------------------------------


class TestEmptyDB(_DBTestBase):
    def test_empty_db_produces_no_rows(self):
        conn = self._conn()
        try:
            rows = build_master_tracker_projection(conn)
        finally:
            conn.close()
        self.assertEqual(rows, [])


# -----------------------------------------------------------------------
# 2. application_opening row projection
# -----------------------------------------------------------------------


class TestApplicationOpeningRow(_DBTestBase):
    def test_application_with_opening_produces_application_opening_row(self):
        self._seed_company(1, "Airbus", canonical_name="airbus")
        self._seed_opening(1, 1, "ML Engineer", posting_url="https://airbus.com/jobs/1")
        self._seed_application(1, 1, opening_id=1, status="sent", applied_at="2026-03-01")

        conn = self._conn()
        try:
            rows = build_master_tracker_projection(conn)
        finally:
            conn.close()

        self.assertEqual(len(rows), 1)
        r = rows[0]
        self.assertEqual(r.row_type, "application_opening")
        self.assertEqual(r.company_id, 1)
        self.assertEqual(r.company_name, "Airbus")
        self.assertEqual(r.company_canonical_name, "airbus")
        self.assertEqual(r.application_id, 1)
        self.assertEqual(r.opening_id, 1)
        self.assertEqual(r.application_status, "sent")
        self.assertEqual(r.opening_title, "ML Engineer")
        self.assertEqual(r.opening_url, "https://airbus.com/jobs/1")


# -----------------------------------------------------------------------
# 3. opening_only row projection
# -----------------------------------------------------------------------


class TestOpeningOnlyRow(_DBTestBase):
    def test_opening_without_application(self):
        self._seed_company(1, "Capgemini", canonical_name="capgemini")
        self._seed_opening(1, 1, "Data Engineer")

        conn = self._conn()
        try:
            rows = build_master_tracker_projection(conn)
        finally:
            conn.close()

        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0].row_type, "opening_only")
        self.assertEqual(rows[0].opening_title, "Data Engineer")
        self.assertIsNone(rows[0].application_id)


# -----------------------------------------------------------------------
# 4. company_only row projection
# -----------------------------------------------------------------------


class TestCompanyOnlyRow(_DBTestBase):
    def test_company_with_no_openings_no_applications(self):
        self._seed_company(1, "Startup AI", canonical_name="startup_ai",
                           careers_url="https://startup.ai/careers",
                           spontaneous_application_possible=1)

        conn = self._conn()
        try:
            rows = build_master_tracker_projection(conn)
        finally:
            conn.close()

        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0].row_type, "company_only")
        self.assertIsNone(rows[0].opening_id)
        self.assertIsNone(rows[0].application_id)
        self.assertEqual(rows[0].company_name, "Startup AI")

    def test_company_only_excluded_when_company_has_openings(self):
        self._seed_company(1, "BigCo", canonical_name="bigco")
        self._seed_opening(1, 1, "Dev Job")

        conn = self._conn()
        try:
            rows = build_master_tracker_projection(conn)
        finally:
            conn.close()

        # Should only have the opening_only row, not a company_only row
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0].row_type, "opening_only")


# -----------------------------------------------------------------------
# 5. Application preferred over duplicate opening-only row
# -----------------------------------------------------------------------


class TestApplicationPreferredOverDuplicate(_DBTestBase):
    def test_no_duplicate_when_application_exists_for_opening(self):
        self._seed_company(1, "TechCo", canonical_name="techco")
        self._seed_opening(1, 1, "Python Dev")
        self._seed_application(1, 1, opening_id=1, status="sent")

        conn = self._conn()
        try:
            rows = build_master_tracker_projection(conn)
        finally:
            conn.close()

        # Should produce exactly one application_opening row, no opening_only duplicate
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0].row_type, "application_opening")
        self.assertEqual(rows[0].application_id, 1)
        self.assertEqual(rows[0].opening_id, 1)


# -----------------------------------------------------------------------
# 6. preferred_application_url derivation priority
# -----------------------------------------------------------------------


class TestPreferredApplicationUrlDerivation(unittest.TestCase):
    def test_opening_url_takes_priority(self):
        result = derive_preferred_application_url(
            "https://jobs.com/1", "https://co.com/careers", "https://co.com/apply"
        )
        self.assertEqual(result, "https://jobs.com/1")

    def test_careers_url_when_no_opening(self):
        result = derive_preferred_application_url(
            None, "https://co.com/careers", "https://co.com/apply"
        )
        self.assertEqual(result, "https://co.com/careers")

    def test_spontaneous_url_when_nothing_else(self):
        result = derive_preferred_application_url(None, None, "https://co.com/apply")
        self.assertEqual(result, "https://co.com/apply")

    def test_none_when_all_null(self):
        result = derive_preferred_application_url(None, None, None)
        self.assertIsNone(result)


# -----------------------------------------------------------------------
# 7. preferred_application_mode derivation
# -----------------------------------------------------------------------


class TestPreferredApplicationModeDerivation(unittest.TestCase):
    def test_direct_opening_with_url(self):
        self.assertEqual(
            derive_preferred_application_mode("application_opening", "https://x.com/1", None, False),
            "direct_opening",
        )

    def test_company_careers_fallback(self):
        self.assertEqual(
            derive_preferred_application_mode("company_only", None, "https://x.com/careers", False),
            "company_careers",
        )

    def test_spontaneous_fallback(self):
        self.assertEqual(
            derive_preferred_application_mode("company_only", None, None, True),
            "spontaneous",
        )

    def test_unknown_when_nothing(self):
        self.assertEqual(
            derive_preferred_application_mode("company_only", None, None, False),
            "unknown",
        )


# -----------------------------------------------------------------------
# 8. actionable_now derivation
# -----------------------------------------------------------------------


class TestActionableNowDerivation(unittest.TestCase):
    def test_actionable_with_opening_url(self):
        self.assertTrue(derive_actionable_now("https://x.com/1", None, False))

    def test_actionable_with_careers_url(self):
        self.assertTrue(derive_actionable_now(None, "https://x.com/careers", False))

    def test_actionable_with_spontaneous(self):
        self.assertTrue(derive_actionable_now(None, None, True))

    def test_not_actionable_when_nothing(self):
        self.assertFalse(derive_actionable_now(None, None, False))


# -----------------------------------------------------------------------
# 9. needs_manual_review derivation
# -----------------------------------------------------------------------


class TestNeedsManualReviewDerivation(unittest.TestCase):
    def test_needs_review_when_unknown_mode(self):
        self.assertTrue(
            derive_needs_manual_review("company_only", None, None, False, "unknown")
        )

    def test_no_review_needed_with_direct_opening(self):
        self.assertFalse(
            derive_needs_manual_review("application_opening", "https://x.com/1", None, False, "direct_opening")
        )

    def test_review_for_opening_only_without_url(self):
        self.assertTrue(
            derive_needs_manual_review("opening_only", None, None, False, "unknown")
        )


# -----------------------------------------------------------------------
# 10. priority_rank_hint determinism
# -----------------------------------------------------------------------


class TestPriorityRankHintDeterminism(unittest.TestCase):
    def test_sent_application_ranks_higher_than_draft(self):
        sent_rank = derive_priority_rank_hint(
            "application_opening", "sent", "high_priority", 0.8, True,
        )
        draft_rank = derive_priority_rank_hint(
            "application_opening", "draft", "high_priority", 0.8, True,
        )
        self.assertLess(sent_rank, draft_rank)

    def test_high_priority_ranks_higher_than_watchlist(self):
        high_rank = derive_priority_rank_hint(
            "opening_only", None, "high_priority", 0.5, True,
        )
        watch_rank = derive_priority_rank_hint(
            "opening_only", None, "watchlist", 0.5, True,
        )
        self.assertLess(high_rank, watch_rank)

    def test_deterministic_same_inputs(self):
        r1 = derive_priority_rank_hint("opening_only", None, "medium_priority", 0.5, True)
        r2 = derive_priority_rank_hint("opening_only", None, "medium_priority", 0.5, True)
        self.assertEqual(r1, r2)


# -----------------------------------------------------------------------
# 11. proof_bucket derivation
# -----------------------------------------------------------------------


class TestProofBucketDerivation(unittest.TestCase):
    def test_applied_for_sent(self):
        self.assertEqual(derive_proof_bucket("application_opening", "sent", True), "applied")

    def test_applied_for_interview(self):
        self.assertEqual(derive_proof_bucket("application_opening", "interview", True), "applied")

    def test_ready_to_apply_for_draft(self):
        self.assertEqual(derive_proof_bucket("application_opening", "draft", True), "ready_to_apply")

    def test_ready_to_apply_for_actionable_opening(self):
        self.assertEqual(derive_proof_bucket("opening_only", None, True), "ready_to_apply")

    def test_company_research_target(self):
        self.assertEqual(derive_proof_bucket("company_only", None, False), "company_research_target")

    def test_watchlist_default(self):
        self.assertEqual(derive_proof_bucket("opening_only", None, False), "company_research_target")


# -----------------------------------------------------------------------
# 12-17. Filter tests
# -----------------------------------------------------------------------


class TestFilterByCompanyId(_DBTestBase):
    def test_filter_by_company_id(self):
        self._seed_company(1, "CoA", canonical_name="coa")
        self._seed_company(2, "CoB", canonical_name="cob")
        self._seed_opening(1, 1, "Job A")
        self._seed_opening(2, 2, "Job B")

        conn = self._conn()
        try:
            rows = build_master_tracker_projection(conn)
        finally:
            conn.close()

        filtered = filter_tracker_rows(rows, company_id=1)
        self.assertEqual(len(filtered), 1)
        self.assertEqual(filtered[0].company_id, 1)


class TestFilterByCanonicalName(_DBTestBase):
    def test_filter_by_canonical_name(self):
        self._seed_company(1, "CoA", canonical_name="coa")
        self._seed_company(2, "CoB", canonical_name="cob")
        self._seed_opening(1, 1, "Job A")
        self._seed_opening(2, 2, "Job B")

        conn = self._conn()
        try:
            rows = build_master_tracker_projection(conn)
        finally:
            conn.close()

        filtered = filter_tracker_rows(rows, canonical_name="cob")
        self.assertEqual(len(filtered), 1)
        self.assertEqual(filtered[0].company_canonical_name, "cob")


class TestFilterByStatus(_DBTestBase):
    def test_filter_by_application_status(self):
        self._seed_company(1, "TechCo", canonical_name="techco")
        self._seed_opening(1, 1, "Job 1")
        self._seed_opening(2, 1, "Job 2")
        self._seed_application(1, 1, opening_id=1, status="sent")
        self._seed_application(2, 1, opening_id=2, status="draft")

        conn = self._conn()
        try:
            rows = build_master_tracker_projection(conn)
        finally:
            conn.close()

        filtered = filter_tracker_rows(rows, status="sent")
        self.assertEqual(len(filtered), 1)
        self.assertEqual(filtered[0].application_status, "sent")


class TestFilterByRowType(_DBTestBase):
    def test_filter_by_row_type(self):
        self._seed_company(1, "CoA", canonical_name="coa")
        self._seed_company(2, "CoB", canonical_name="cob",
                           careers_url="https://cob.com/careers",
                           spontaneous_application_possible=1)
        self._seed_opening(1, 1, "Job A")

        conn = self._conn()
        try:
            rows = build_master_tracker_projection(conn)
        finally:
            conn.close()

        opening_rows = filter_tracker_rows(rows, row_type="opening_only")
        company_rows = filter_tracker_rows(rows, row_type="company_only")

        self.assertTrue(all(r.row_type == "opening_only" for r in opening_rows))
        self.assertTrue(all(r.row_type == "company_only" for r in company_rows))


class TestOnlyActionableFilter(_DBTestBase):
    def test_only_actionable(self):
        self._seed_company(1, "ActionCo", canonical_name="actionco",
                           careers_url="https://action.com/careers")
        self._seed_company(2, "InertCo", canonical_name="inertco")

        conn = self._conn()
        try:
            rows = build_master_tracker_projection(conn)
        finally:
            conn.close()

        filtered = filter_tracker_rows(rows, only_actionable=True)
        self.assertTrue(all(r.actionable_now for r in filtered))
        # ActionCo should be actionable (has careers_url)
        self.assertTrue(any(r.company_id == 1 for r in filtered))


class TestOnlyNeedsReviewFilter(_DBTestBase):
    def test_only_needs_review(self):
        self._seed_company(1, "NeedReview", canonical_name="needreview")
        self._seed_company(2, "AllGood", canonical_name="allgood",
                           careers_url="https://good.com/careers")
        self._seed_opening(2, 2, "Complete Job", posting_url="https://good.com/job/1")

        conn = self._conn()
        try:
            rows = build_master_tracker_projection(conn)
        finally:
            conn.close()

        filtered = filter_tracker_rows(rows, only_needs_review=True)
        self.assertTrue(all(r.needs_manual_review for r in filtered))


# -----------------------------------------------------------------------
# 18. Limit after deterministic sorting
# -----------------------------------------------------------------------


class TestLimit(_DBTestBase):
    def test_limit_preserves_sort_order(self):
        self._seed_company(1, "CoA", canonical_name="coa")
        self._seed_company(2, "CoB", canonical_name="cob")
        self._seed_company(3, "CoC", canonical_name="coc")
        self._seed_opening(1, 1, "Job A")
        self._seed_opening(2, 2, "Job B")
        self._seed_opening(3, 3, "Job C")

        conn = self._conn()
        try:
            rows = build_master_tracker_projection(conn)
        finally:
            conn.close()

        filtered = filter_tracker_rows(rows, limit=2)
        self.assertEqual(len(filtered), 2)
        # Should be first two in priority order
        full_ids = [r.company_id for r in rows]
        limited_ids = [r.company_id for r in filtered]
        self.assertEqual(limited_ids, full_ids[:2])


# -----------------------------------------------------------------------
# 19. CSV output shape and headers
# -----------------------------------------------------------------------


class TestCSVOutputShape(_DBTestBase):
    def test_csv_has_correct_headers(self):
        self._seed_company(1, "TestCo", canonical_name="testco")
        self._seed_opening(1, 1, "DevJob")

        out = self._output_path("tracker.csv")
        result = subprocess.run(
            [
                sys.executable, "-m", "app.cli.main",
                "--root-dir", str(self.root_dir),
                "reporting", "master-tracker-export",
                "--format", "csv",
                "--output", out,
            ],
            capture_output=True, text=True, env=self.env,
        )
        self.assertEqual(result.returncode, 0, result.stderr)

        with open(out, "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            headers = reader.fieldnames
            self.assertEqual(list(headers), list(MASTER_TRACKER_COLUMNS))
            rows = list(reader)
            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0]["row_type"], "opening_only")

    def test_csv_summary_on_stdout(self):
        self._seed_company(1, "TestCo", canonical_name="testco")
        out = self._output_path("tracker.csv")
        result = subprocess.run(
            [
                sys.executable, "-m", "app.cli.main",
                "--root-dir", str(self.root_dir),
                "reporting", "master-tracker-export",
                "--format", "csv",
                "--output", out,
            ],
            capture_output=True, text=True, env=self.env,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        summary = json.loads(result.stdout)
        self.assertEqual(summary["status"], "ok")
        self.assertEqual(summary["format"], "csv")
        self.assertIn("exported_count", summary)
        self.assertIn("row_type_counts", summary)
        self.assertIn("output_path", summary)
        self.assertIn("filters_applied", summary)


# -----------------------------------------------------------------------
# 20. JSON output shape
# -----------------------------------------------------------------------


class TestJSONOutputShape(_DBTestBase):
    def test_json_output_structure(self):
        self._seed_company(1, "TestCo", canonical_name="testco")
        self._seed_opening(1, 1, "DevJob")

        out = self._output_path("tracker.json")
        result = subprocess.run(
            [
                sys.executable, "-m", "app.cli.main",
                "--root-dir", str(self.root_dir),
                "reporting", "master-tracker-export",
                "--format", "json",
                "--output", out,
            ],
            capture_output=True, text=True, env=self.env,
        )
        self.assertEqual(result.returncode, 0, result.stderr)

        with open(out, "r", encoding="utf-8") as f:
            data = json.load(f)
        self.assertIsInstance(data, list)
        self.assertEqual(len(data), 1)
        self.assertEqual(list(data[0].keys()), list(MASTER_TRACKER_COLUMNS))


# -----------------------------------------------------------------------
# 21. Directory auto-creation
# -----------------------------------------------------------------------


class TestDirectoryAutoCreation(_DBTestBase):
    def test_creates_parent_directories(self):
        self._seed_company(1, "TestCo", canonical_name="testco")
        nested = os.path.join(str(self.root_dir), "deep", "nested", "dir", "out.csv")
        result = subprocess.run(
            [
                sys.executable, "-m", "app.cli.main",
                "--root-dir", str(self.root_dir),
                "reporting", "master-tracker-export",
                "--format", "csv",
                "--output", nested,
            ],
            capture_output=True, text=True, env=self.env,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(os.path.isfile(nested))


# -----------------------------------------------------------------------
# 22. Deterministic rerun / idempotent file content
# -----------------------------------------------------------------------


class TestDeterministicRerun(_DBTestBase):
    def test_idempotent_csv_output(self):
        self._seed_company(1, "TestCo", canonical_name="testco")
        self._seed_opening(1, 1, "DevJob")

        out1 = self._output_path("run1.csv")
        out2 = self._output_path("run2.csv")

        for out in (out1, out2):
            result = subprocess.run(
                [
                    sys.executable, "-m", "app.cli.main",
                    "--root-dir", str(self.root_dir),
                    "reporting", "master-tracker-export",
                    "--format", "csv",
                    "--output", out,
                ],
                capture_output=True, text=True, env=self.env,
            )
            self.assertEqual(result.returncode, 0, result.stderr)

        with open(out1, "r") as f1, open(out2, "r") as f2:
            self.assertEqual(f1.read(), f2.read())


# -----------------------------------------------------------------------
# 23. Integration with company intelligence
# -----------------------------------------------------------------------


class TestCompanyIntelligenceIntegration(_DBTestBase):
    def test_intelligence_signals_in_projection(self):
        self._seed_company(1, "AIStartup", canonical_name="aistartup",
                           domain="aistartup.com")
        self._seed_opening(1, 1, "ML Engineer")
        self._seed_intelligence(
            company_id=1,
            summary_short="AI-first company",
            technical_signals="ai_data_relevance=0.8; remote_friendly=0.5; international=0.3",
            local_presence_details="toulouse_relevance=0.9; france_relevance=0.7",
            investigation_confidence=0.85,
            why_relevant_for_user="Strong AI/data focus with Toulouse presence",
        )

        conn = self._conn()
        try:
            rows = build_master_tracker_projection(conn)
        finally:
            conn.close()

        self.assertEqual(len(rows), 1)
        r = rows[0]
        self.assertAlmostEqual(r.intelligence_ai_data_relevance_score, 0.8)
        self.assertAlmostEqual(r.intelligence_remote_friendly_score, 0.5)
        self.assertAlmostEqual(r.intelligence_toulouse_relevance_score, 0.9)
        self.assertAlmostEqual(r.intelligence_france_relevance_score, 0.7)
        self.assertAlmostEqual(r.intelligence_international_friendliness_score, 0.3)
        self.assertAlmostEqual(r.intelligence_confidence_score_or_evidence_count, 0.85)
        self.assertEqual(r.intelligence_inclusion_reason, "Strong AI/data focus with Toulouse presence")


# -----------------------------------------------------------------------
# 24. Multiple openings for one company produce multiple opening_only rows
# -----------------------------------------------------------------------


class TestMultipleOpeningsOneCompany(_DBTestBase):
    def test_multiple_opening_only_rows(self):
        self._seed_company(1, "BigTech", canonical_name="bigtech")
        self._seed_opening(1, 1, "Backend Dev")
        self._seed_opening(2, 1, "Frontend Dev")
        self._seed_opening(3, 1, "ML Engineer")

        conn = self._conn()
        try:
            rows = build_master_tracker_projection(conn)
        finally:
            conn.close()

        self.assertEqual(len(rows), 3)
        self.assertTrue(all(r.row_type == "opening_only" for r in rows))
        opening_ids = {r.opening_id for r in rows}
        self.assertEqual(opening_ids, {1, 2, 3})


# -----------------------------------------------------------------------
# Source metadata integration
# -----------------------------------------------------------------------


class TestSourceMetadata(_DBTestBase):
    def test_source_name_populated(self):
        self._seed_source(1, "Indeed France", "job_board")
        self._seed_company(1, "TestCo", canonical_name="testco")
        self._seed_opening(1, 1, "DevJob", source_id=1)

        conn = self._conn()
        try:
            rows = build_master_tracker_projection(conn)
        finally:
            conn.close()

        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0].source_id, 1)
        self.assertEqual(rows[0].source_name, "Indeed France")


# -----------------------------------------------------------------------
# CLI filter integration tests
# -----------------------------------------------------------------------


class TestCLIFilters(_DBTestBase):
    def _run_export(self, extra_args):
        out = self._output_path("filtered.json")
        cmd = [
            sys.executable, "-m", "app.cli.main",
            "--root-dir", str(self.root_dir),
            "reporting", "master-tracker-export",
            "--format", "json",
            "--output", out,
            *extra_args,
        ]
        result = subprocess.run(cmd, capture_output=True, text=True, env=self.env)
        return result, out

    def test_cli_filter_by_company_id(self):
        self._seed_company(1, "CoA", canonical_name="coa")
        self._seed_company(2, "CoB", canonical_name="cob")
        self._seed_opening(1, 1, "Job A")
        self._seed_opening(2, 2, "Job B")

        result, out = self._run_export(["--company-id", "1"])
        self.assertEqual(result.returncode, 0, result.stderr)
        with open(out) as f:
            data = json.load(f)
        self.assertEqual(len(data), 1)
        self.assertEqual(data[0]["company_id"], 1)

    def test_cli_filter_by_row_type(self):
        self._seed_company(1, "CoA", canonical_name="coa",
                           careers_url="https://coa.com/careers",
                           spontaneous_application_possible=1)
        self._seed_company(2, "CoB", canonical_name="cob")
        self._seed_opening(2, 2, "Job B")

        result, out = self._run_export(["--row-type", "company_only"])
        self.assertEqual(result.returncode, 0, result.stderr)
        with open(out) as f:
            data = json.load(f)
        self.assertTrue(all(d["row_type"] == "company_only" for d in data))

    def test_cli_only_actionable(self):
        self._seed_company(1, "ActionCo", canonical_name="actionco",
                           careers_url="https://action.com/careers")
        self._seed_company(2, "InertCo", canonical_name="inertco")

        result, out = self._run_export(["--only-actionable"])
        self.assertEqual(result.returncode, 0, result.stderr)
        with open(out) as f:
            data = json.load(f)
        self.assertTrue(all(d["actionable_now"] for d in data))

    def test_cli_limit(self):
        for i in range(1, 6):
            self._seed_company(i, f"Co{i}", canonical_name=f"co{i}")
            self._seed_opening(i, i, f"Job {i}")

        result, out = self._run_export(["--limit", "2"])
        self.assertEqual(result.returncode, 0, result.stderr)
        with open(out) as f:
            data = json.load(f)
        self.assertEqual(len(data), 2)


# -----------------------------------------------------------------------
# Row-level to_dict shape matches columns
# -----------------------------------------------------------------------


class TestRowDictShape(unittest.TestCase):
    def test_to_dict_keys_match_columns(self):
        r = TrackerRow(row_type="opening_only")
        d = r.to_dict()
        self.assertEqual(list(d.keys()), list(MASTER_TRACKER_COLUMNS))


# -----------------------------------------------------------------------
# count_row_types
# -----------------------------------------------------------------------


class TestCountRowTypes(unittest.TestCase):
    def test_count_row_types(self):
        rows = [
            TrackerRow(row_type="application_opening"),
            TrackerRow(row_type="application_opening"),
            TrackerRow(row_type="opening_only"),
            TrackerRow(row_type="company_only"),
        ]
        counts = count_row_types(rows)
        self.assertEqual(counts, {
            "application_opening": 2,
            "opening_only": 1,
            "company_only": 1,
        })


# -----------------------------------------------------------------------
# follow_up_recommended derivation
# -----------------------------------------------------------------------


class TestFollowUpRecommended(unittest.TestCase):
    def test_follow_up_for_sent(self):
        self.assertTrue(derive_follow_up_recommended("application_opening", "sent", True))

    def test_follow_up_for_interview(self):
        self.assertTrue(derive_follow_up_recommended("application_opening", "interview", True))

    def test_follow_up_for_actionable_opening(self):
        self.assertTrue(derive_follow_up_recommended("opening_only", None, True))

    def test_no_follow_up_for_draft(self):
        self.assertFalse(derive_follow_up_recommended("application_opening", "draft", True))


# -----------------------------------------------------------------------
# Complex scenario: mixed rows
# -----------------------------------------------------------------------


class TestComplexScenario(_DBTestBase):
    def test_mixed_rows_complete_scenario(self):
        # Company 1: has opening + application -> application_opening
        self._seed_company(1, "CoApplied", canonical_name="co_applied",
                           careers_url="https://applied.com/careers")
        self._seed_opening(1, 1, "Backend", posting_url="https://applied.com/job/1")
        self._seed_application(1, 1, opening_id=1, status="sent", applied_at="2026-03-01")

        # Company 2: has openings, no applications -> opening_only rows
        self._seed_company(2, "CoOpenings", canonical_name="co_openings")
        self._seed_opening(2, 2, "Frontend")
        self._seed_opening(3, 2, "DevOps")

        # Company 3: no openings, no applications, has careers URL -> company_only
        self._seed_company(3, "CoSpontaneous", canonical_name="co_spontaneous",
                           careers_url="https://spontaneous.com/careers",
                           spontaneous_application_possible=1)

        conn = self._conn()
        try:
            rows = build_master_tracker_projection(conn)
        finally:
            conn.close()

        types = [r.row_type for r in rows]
        self.assertIn("application_opening", types)
        self.assertIn("opening_only", types)
        self.assertIn("company_only", types)

        # No duplicate: opening 1 should only appear as application_opening
        opening_only_ids = [r.opening_id for r in rows if r.row_type == "opening_only"]
        self.assertNotIn(1, opening_only_ids)

        # Company 1 should not have a company_only row
        company_only_ids = [r.company_id for r in rows if r.row_type == "company_only"]
        self.assertNotIn(1, company_only_ids)
        self.assertNotIn(2, company_only_ids)  # Has openings
        self.assertIn(3, company_only_ids)

        # Total rows: 1 (app_opening) + 2 (opening_only) + 1 (company_only)
        self.assertEqual(len(rows), 4)


if __name__ == "__main__":
    unittest.main()
