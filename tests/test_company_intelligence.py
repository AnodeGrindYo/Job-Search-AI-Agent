"""Comprehensive tests for the company intelligence snapshot pipeline."""

from __future__ import annotations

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
from app.db import bootstrap_from_config, connect_database
from app.db.persistence.companies import CompanyRecord, get_company_by_id
from app.db.persistence.company_intelligence import (
    get_company_intelligence_by_company_id,
    upsert_company_intelligence,
)
from app.enrichment.company_intelligence import (
    CompanyIntelligenceSnapshot,
    build_company_intelligence_snapshot,
    compute_ai_data_relevance,
    compute_france_relevance,
    compute_international_friendliness,
    compute_remote_friendly_score,
    compute_toulouse_relevance,
    derive_careers_url,
    derive_domain,
    infer_application_mode,
    infer_next_action,
    infer_targeting_bucket,
    build_inclusion_reason,
    persist_snapshot,
    run_intelligence_pipeline,
    _OpeningEvidence,
)


class _IntelligenceTestBase(unittest.TestCase):
    """Shared setup for intelligence tests with an in-memory-like temp DB."""

    def setUp(self):
        self._saved_db_path = os.environ.pop("FASTJOBCRAWLER_DB_PATH", None)
        self.root_dir = Path(
            tempfile.mkdtemp(prefix="fjc_test_intel_")
        ).resolve()
        config = load_config(self.root_dir)
        self.sqlite_path = config.database.sqlite_path
        bootstrap_from_config(config)
        self.connection = connect_database(self.sqlite_path)
        self.env = os.environ.copy()
        self.env["PYTHONPATH"] = str(Path(__file__).parent.parent / "src")
        self.env["FASTJOBCRAWLER_SKIP_BOOTSTRAP"] = "1"
        self.env["FASTJOBCRAWLER_DB_PATH"] = str(self.sqlite_path)

    def tearDown(self):
        self.connection.close()
        shutil.rmtree(self.root_dir)
        if self._saved_db_path is not None:
            os.environ["FASTJOBCRAWLER_DB_PATH"] = self._saved_db_path
        else:
            os.environ.pop("FASTJOBCRAWLER_DB_PATH", None)

    def _insert_company(
        self,
        name="Test Co",
        canonical_name="test-co",
        domain=None,
        careers_url=None,
        spontaneous_application_possible=False,
        spontaneous_application_url=None,
        has_toulouse_presence=False,
        headquarters_city=None,
        toulouse_relevance_score=None,
        sector=None,
        notes=None,
        inclusion_reason=None,
    ):
        cursor = self.connection.execute(
            """
            INSERT INTO companies (
                name, canonical_name, domain, careers_url,
                spontaneous_application_possible, spontaneous_application_url,
                has_toulouse_presence, headquarters_city,
                toulouse_relevance_score, sector, notes, inclusion_reason
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
            """,
            (
                name, canonical_name, domain, careers_url,
                1 if spontaneous_application_possible else 0,
                spontaneous_application_url,
                1 if has_toulouse_presence else 0,
                headquarters_city,
                toulouse_relevance_score, sector, notes, inclusion_reason,
            ),
        )
        self.connection.commit()
        return cursor.lastrowid

    def _insert_opening(
        self,
        company_id,
        raw_title="Software Engineer",
        raw_location=None,
        remote_type=None,
        posting_url=None,
        canonical_url=None,
        relevance_score=None,
        status="discovered",
        source_id=None,
    ):
        cursor = self.connection.execute(
            """
            INSERT INTO job_openings (
                company_id, raw_title, raw_location, remote_type,
                posting_url, canonical_url, relevance_score, status, source_id
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?);
            """,
            (
                company_id, raw_title, raw_location, remote_type,
                posting_url, canonical_url, relevance_score, status, source_id,
            ),
        )
        self.connection.commit()
        return cursor.lastrowid

    def _insert_application(self, company_id, opening_id=None, status="draft"):
        cursor = self.connection.execute(
            """
            INSERT INTO applications (
                company_id, job_opening_id, application_type, status
            ) VALUES (?, ?, 'specific', ?);
            """,
            (company_id, opening_id, status),
        )
        self.connection.commit()
        return cursor.lastrowid

    def _insert_source(self, source_name="TestSource", source_type="job_board"):
        cursor = self.connection.execute(
            """
            INSERT INTO sources_registry (source_name, source_type)
            VALUES (?, ?);
            """,
            (source_name, source_type),
        )
        self.connection.commit()
        return cursor.lastrowid

    def _insert_intelligence_signals(self, company_id, *, technical_signals="Python, FastAPI"):
        """Insert a company_intelligence row with minimal crawled evidence."""
        upsert_company_intelligence(
            self.connection,
            company_id=company_id,
            technical_signals=technical_signals,
        )
        self.connection.commit()

    def _build_snapshot(self, company_id):
        company = get_company_by_id(self.connection, company_id)
        return build_company_intelligence_snapshot(
            self.connection,
            company_id=company.id,
            canonical_name=company.canonical_name,
            domain=company.domain,
            careers_url=company.careers_url,
            spontaneous_application_possible=company.spontaneous_application_possible,
            spontaneous_application_url=company.spontaneous_application_url,
            has_toulouse_presence=company.has_toulouse_presence,
            headquarters_city=company.headquarters_city,
            toulouse_relevance_score=company.toulouse_relevance_score,
            sector=company.sector,
            notes=company.notes,
            inclusion_reason=company.inclusion_reason,
        )


# ---------------------------------------------------------------------------
# 1. Empty DB
# ---------------------------------------------------------------------------

class TestEmptyDB(_IntelligenceTestBase):

    def test_pipeline_empty_db_returns_zero(self):
        result = run_intelligence_pipeline(self.connection)
        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["total_selected"], 0)
        self.assertEqual(result["total_built"], 0)
        self.assertEqual(result["total_skipped"], 0)
        self.assertEqual(result["company_ids_built"], [])


# ---------------------------------------------------------------------------
# 2. Company with no openings and no applications
# ---------------------------------------------------------------------------

class TestCompanyNoOpeningsNoApps(_IntelligenceTestBase):

    def test_bare_company(self):
        cid = self._insert_company(canonical_name="bare-co")
        snap = self._build_snapshot(cid)

        self.assertEqual(snap.company_id, cid)
        self.assertEqual(snap.canonical_name, "bare-co")
        self.assertEqual(snap.openings_count, 0)
        self.assertEqual(snap.applications_count, 0)
        self.assertFalse(snap.has_live_openings)
        self.assertEqual(snap.likely_primary_application_mode, "unknown")
        self.assertEqual(snap.recommended_targeting_bucket, "watchlist")
        self.assertEqual(snap.recommended_next_action, "monitor_only")
        self.assertIsNone(snap.latest_opening_title)
        self.assertIsNone(snap.latest_opening_url)
        self.assertIsNone(snap.latest_source_name)
        self.assertEqual(snap.ai_data_relevance_score, 0.0)
        self.assertEqual(snap.remote_friendly_score, 0.0)

    def test_bare_company_with_domain(self):
        cid = self._insert_company(
            canonical_name="domain-co", domain="example.com",
        )
        snap = self._build_snapshot(cid)
        self.assertEqual(snap.normalized_domain, "example.com")

    def test_bare_company_with_careers_url(self):
        cid = self._insert_company(
            canonical_name="careers-co",
            careers_url="https://example.com/careers",
        )
        snap = self._build_snapshot(cid)
        self.assertEqual(snap.preferred_careers_url, "https://example.com/careers")
        self.assertEqual(snap.normalized_domain, "example.com")

    def test_spontaneous_possible(self):
        cid = self._insert_company(
            canonical_name="spon-co",
            spontaneous_application_possible=True,
            spontaneous_application_url="https://spon.com/apply",
        )
        snap = self._build_snapshot(cid)
        self.assertTrue(snap.spontaneous_application_possible)
        self.assertTrue(snap.actionable_without_opening)
        self.assertEqual(snap.likely_primary_application_mode, "spontaneous")


# ---------------------------------------------------------------------------
# 3. Company with one opening
# ---------------------------------------------------------------------------

class TestCompanyOneOpening(_IntelligenceTestBase):

    def test_single_opening(self):
        cid = self._insert_company(canonical_name="one-opening-co")
        self._insert_opening(
            cid,
            raw_title="Python Developer",
            raw_location="Toulouse",
            posting_url="https://example.com/jobs/1",
            status="discovered",
        )
        snap = self._build_snapshot(cid)

        self.assertEqual(snap.openings_count, 1)
        self.assertTrue(snap.has_live_openings)
        self.assertEqual(snap.latest_opening_title, "Python Developer")
        self.assertEqual(snap.latest_opening_url, "https://example.com/jobs/1")
        self.assertEqual(snap.likely_primary_application_mode, "direct_opening")
        self.assertGreater(snap.ai_data_relevance_score, 0.0)
        self.assertGreater(snap.toulouse_relevance_score, 0.0)


# ---------------------------------------------------------------------------
# 4. Company with multiple openings
# ---------------------------------------------------------------------------

class TestCompanyMultipleOpenings(_IntelligenceTestBase):

    def test_multiple_openings(self):
        cid = self._insert_company(canonical_name="multi-co")
        self._insert_opening(cid, raw_title="Data Engineer", raw_location="Toulouse")
        self._insert_opening(cid, raw_title="ML Engineer", raw_location="Remote")
        self._insert_opening(cid, raw_title="Backend Developer", raw_location="Paris")

        snap = self._build_snapshot(cid)

        self.assertEqual(snap.openings_count, 3)
        self.assertTrue(snap.has_live_openings)
        self.assertGreater(snap.ai_data_relevance_score, 0.0)

    def test_latest_opening_is_most_recent_by_id(self):
        cid = self._insert_company(canonical_name="latest-co")
        self._insert_opening(cid, raw_title="First Role", posting_url="https://ex.com/1")
        self._insert_opening(cid, raw_title="Second Role", posting_url="https://ex.com/2")

        snap = self._build_snapshot(cid)
        # Latest = highest id = second insertion (ORDER BY id DESC)
        self.assertEqual(snap.latest_opening_title, "Second Role")
        self.assertEqual(snap.latest_opening_url, "https://ex.com/2")


# ---------------------------------------------------------------------------
# 5. Company with applications but no live opening
# ---------------------------------------------------------------------------

class TestCompanyWithAppsNoLiveOpening(_IntelligenceTestBase):

    def test_apps_no_live_openings(self):
        cid = self._insert_company(canonical_name="app-co")
        oid = self._insert_opening(cid, raw_title="Old Role", status="closed")
        self._insert_application(cid, opening_id=oid)

        snap = self._build_snapshot(cid)

        self.assertEqual(snap.openings_count, 1)
        self.assertEqual(snap.applications_count, 1)
        self.assertFalse(snap.has_live_openings)
        self.assertEqual(snap.recommended_next_action, "monitor_only")


# ---------------------------------------------------------------------------
# 6. Domain / careers derivation
# ---------------------------------------------------------------------------

class TestDomainDerivation(unittest.TestCase):

    def test_domain_from_company_field(self):
        self.assertEqual(derive_domain("example.com", None, []), "example.com")

    def test_domain_strips_www(self):
        self.assertEqual(derive_domain("www.example.com", None, []), "example.com")

    def test_domain_from_careers_url(self):
        self.assertEqual(
            derive_domain(None, "https://www.bigco.com/careers", []),
            "bigco.com",
        )

    def test_domain_from_opening_url(self):
        self.assertEqual(
            derive_domain(None, None, ["https://jobs.corp.io/opening/123"]),
            "jobs.corp.io",
        )

    def test_domain_none_when_no_evidence(self):
        self.assertIsNone(derive_domain(None, None, []))

    def test_careers_url_from_company(self):
        self.assertEqual(
            derive_careers_url("https://co.com/careers", None, []),
            "https://co.com/careers",
        )

    def test_careers_url_from_spontaneous(self):
        self.assertEqual(
            derive_careers_url(None, "https://co.com/apply", []),
            "https://co.com/apply",
        )

    def test_careers_url_from_opening_with_careers_path(self):
        self.assertEqual(
            derive_careers_url(None, None, ["https://co.com/careers/python"]),
            "https://co.com/careers/python",
        )

    def test_careers_url_fallback_first_opening(self):
        self.assertEqual(
            derive_careers_url(None, None, ["https://co.com/xyz"]),
            "https://co.com/xyz",
        )

    def test_careers_url_none_when_empty(self):
        self.assertIsNone(derive_careers_url(None, None, []))


# ---------------------------------------------------------------------------
# 7. AI/data relevance scoring
# ---------------------------------------------------------------------------

class TestAIDataRelevanceScoring(unittest.TestCase):

    def test_no_signals_returns_zero(self):
        self.assertEqual(compute_ai_data_relevance([], [], None, None), 0.0)

    def test_python_title_detected(self):
        score = compute_ai_data_relevance(["Python Developer"], [], None, None)
        self.assertGreater(score, 0.0)

    def test_ml_and_data_titles(self):
        titles = ["Machine Learning Engineer", "Data Scientist"]
        score = compute_ai_data_relevance(titles, [], None, None)
        self.assertGreaterEqual(score, 0.35)

    def test_sector_contributes(self):
        score = compute_ai_data_relevance([], [], "AI and Machine Learning", None)
        self.assertGreater(score, 0.0)

    def test_notes_contribute(self):
        score = compute_ai_data_relevance(
            [], [], None, "Uses TensorFlow and deep learning",
        )
        self.assertGreater(score, 0.0)

    def test_many_signals_high_score(self):
        titles = [
            "Data Engineer",
            "Machine Learning Engineer",
            "NLP Researcher",
            "Data Scientist with Python",
        ]
        score = compute_ai_data_relevance(titles, [], "AI company", "Uses PyTorch")
        self.assertGreaterEqual(score, 0.65)


# ---------------------------------------------------------------------------
# 8. Remote-friendliness scoring
# ---------------------------------------------------------------------------

class TestRemoteFriendlinessScoring(unittest.TestCase):

    def test_no_openings_returns_zero(self):
        self.assertEqual(compute_remote_friendly_score([], [], []), 0.0)

    def test_full_remote_opening(self):
        opening = _OpeningEvidence(
            opening_id=1, raw_title="Dev", raw_location="Remote",
            remote_type="full", posting_url=None, canonical_url=None,
            relevance_score=None, status="discovered", source_id=None,
            last_seen_at=None,
        )
        score = compute_remote_friendly_score([opening], ["Dev"], ["Remote"])
        self.assertGreaterEqual(score, 0.8)

    def test_hybrid_opening(self):
        opening = _OpeningEvidence(
            opening_id=1, raw_title="Dev", raw_location="Paris",
            remote_type="hybrid", posting_url=None, canonical_url=None,
            relevance_score=None, status="discovered", source_id=None,
            last_seen_at=None,
        )
        score = compute_remote_friendly_score([opening], ["Dev"], ["Paris"])
        self.assertGreaterEqual(score, 0.3)
        self.assertLessEqual(score, 0.7)

    def test_mixed_openings(self):
        full = _OpeningEvidence(
            opening_id=1, raw_title="Dev", raw_location=None,
            remote_type="full", posting_url=None, canonical_url=None,
            relevance_score=None, status="discovered", source_id=None,
            last_seen_at=None,
        )
        onsite = _OpeningEvidence(
            opening_id=2, raw_title="Dev", raw_location=None,
            remote_type="onsite", posting_url=None, canonical_url=None,
            relevance_score=None, status="discovered", source_id=None,
            last_seen_at=None,
        )
        score = compute_remote_friendly_score([full, onsite], [], [])
        self.assertGreater(score, 0.0)
        self.assertLess(score, 1.0)

    def test_text_fallback_full_remote(self):
        score = compute_remote_friendly_score(
            [], ["Full Remote Python Developer"], ["full remote"],
        )
        self.assertGreaterEqual(score, 0.8)

    def test_text_fallback_remote_mention(self):
        score = compute_remote_friendly_score(
            [], ["Dev with télétravail"], ["télétravail"],
        )
        self.assertGreater(score, 0.0)


# ---------------------------------------------------------------------------
# 9. Toulouse relevance scoring
# ---------------------------------------------------------------------------

class TestToulouseRelevanceScoring(unittest.TestCase):

    def test_no_signals_returns_zero(self):
        self.assertEqual(
            compute_toulouse_relevance(False, None, None, []),
            0.0,
        )

    def test_has_toulouse_presence(self):
        score = compute_toulouse_relevance(True, None, None, [])
        self.assertGreaterEqual(score, 0.8)

    def test_headquarters_toulouse(self):
        score = compute_toulouse_relevance(False, "Toulouse", None, [])
        self.assertEqual(score, 1.0)

    def test_existing_score_used(self):
        score = compute_toulouse_relevance(False, None, 0.75, [])
        self.assertEqual(score, 0.75)

    def test_opening_in_toulouse(self):
        score = compute_toulouse_relevance(False, None, None, ["Toulouse, France"])
        self.assertGreaterEqual(score, 0.6)

    def test_opening_in_labege(self):
        score = compute_toulouse_relevance(False, None, None, ["Labège"])
        self.assertGreaterEqual(score, 0.6)


# ---------------------------------------------------------------------------
# 10. France relevance scoring
# ---------------------------------------------------------------------------

class TestFranceRelevanceScoring(unittest.TestCase):

    def test_no_signals_returns_zero(self):
        self.assertEqual(compute_france_relevance(0.0, None, []), 0.0)

    def test_toulouse_implies_france(self):
        score = compute_france_relevance(0.8, None, [])
        self.assertGreaterEqual(score, 0.6)

    def test_paris_location(self):
        score = compute_france_relevance(0.0, None, ["Paris"])
        self.assertGreaterEqual(score, 0.5)

    def test_headquarters_france(self):
        score = compute_france_relevance(0.0, "Lyon", [])
        self.assertGreaterEqual(score, 0.5)


# ---------------------------------------------------------------------------
# 10b. International friendliness scoring
# ---------------------------------------------------------------------------

class TestInternationalFriendlinessScoring(unittest.TestCase):

    def test_no_signals_returns_zero(self):
        self.assertEqual(
            compute_international_friendliness([], [], None), 0.0,
        )

    def test_international_keyword(self):
        score = compute_international_friendliness(
            ["International Software Engineer"], [], None,
        )
        self.assertGreater(score, 0.0)

    def test_eu_remote(self):
        score = compute_international_friendliness(
            [], ["EU Remote"], None,
        )
        self.assertGreater(score, 0.0)

    def test_com_domain_weak_signal(self):
        score = compute_international_friendliness([], [], "company.com")
        self.assertGreater(score, 0.0)

    def test_multiple_signals(self):
        score = compute_international_friendliness(
            ["Global Engineering"], ["Anywhere, worldwide"], "corp.com",
        )
        self.assertGreaterEqual(score, 0.5)


# ---------------------------------------------------------------------------
# 11. Recommended next action inference
# ---------------------------------------------------------------------------

class TestNextActionInference(unittest.TestCase):

    def test_already_applied(self):
        self.assertEqual(
            infer_next_action("high_priority", True, 1, False, None),
            "monitor_only",
        )

    def test_high_priority_live_openings(self):
        self.assertEqual(
            infer_next_action("high_priority", True, 0, False, None),
            "apply_now",
        )

    def test_high_priority_with_careers(self):
        self.assertEqual(
            infer_next_action("high_priority", False, 0, False, "https://co.com/careers"),
            "inspect_company_careers",
        )

    def test_high_priority_spontaneous(self):
        self.assertEqual(
            infer_next_action("high_priority", False, 0, True, None),
            "spontaneous_outreach",
        )

    def test_medium_live_openings(self):
        self.assertEqual(
            infer_next_action("medium_priority", True, 0, False, None),
            "apply_now",
        )

    def test_low_priority_defaults_monitor(self):
        self.assertEqual(
            infer_next_action("low_priority", False, 0, False, None),
            "monitor_only",
        )


# ---------------------------------------------------------------------------
# 12. Targeting bucket inference
# ---------------------------------------------------------------------------

class TestTargetingBucketInference(unittest.TestCase):

    def test_no_evidence_is_watchlist(self):
        self.assertEqual(
            infer_targeting_bucket(0, 0, 0.0, 0.0, 0.0, False),
            "watchlist",
        )

    def test_live_openings_with_ai_relevance(self):
        self.assertEqual(
            infer_targeting_bucket(2, 0, 0.5, 0.0, 0.0, True),
            "high_priority",
        )

    def test_live_openings_with_toulouse(self):
        self.assertEqual(
            infer_targeting_bucket(1, 0, 0.0, 0.0, 0.8, True),
            "high_priority",
        )

    def test_openings_weak_signals(self):
        self.assertEqual(
            infer_targeting_bucket(3, 0, 0.1, 0.0, 0.1, False),
            "low_priority",
        )

    def test_openings_medium_ai(self):
        self.assertEqual(
            infer_targeting_bucket(2, 0, 0.25, 0.0, 0.0, False),
            "medium_priority",
        )


# ---------------------------------------------------------------------------
# 13. Only-missing filter
# ---------------------------------------------------------------------------

class TestOnlyMissingFilter(_IntelligenceTestBase):

    def test_only_missing_skips_existing(self):
        cid = self._insert_company(canonical_name="already-done-co")
        # First build
        result1 = run_intelligence_pipeline(
            self.connection, company_id=cid,
        )
        self.assertEqual(result1["total_built"], 1)

        # Second build with only_missing -> should skip
        result2 = run_intelligence_pipeline(
            self.connection, company_id=cid, only_missing=True,
        )
        self.assertEqual(result2["total_built"], 0)
        self.assertEqual(result2["total_skipped"], 1)

    def test_only_missing_builds_missing(self):
        cid = self._insert_company(canonical_name="missing-co")
        result = run_intelligence_pipeline(
            self.connection, company_id=cid, only_missing=True,
        )
        self.assertEqual(result["total_built"], 1)
        self.assertEqual(result["total_skipped"], 0)


# ---------------------------------------------------------------------------
# 14. Limit behavior
# ---------------------------------------------------------------------------

class TestLimitBehavior(_IntelligenceTestBase):

    def test_limit_restricts_count(self):
        self._insert_company(canonical_name="co-a")
        self._insert_company(canonical_name="co-b")
        self._insert_company(canonical_name="co-c")

        result = run_intelligence_pipeline(self.connection, limit=2)
        self.assertEqual(result["total_selected"], 2)
        self.assertEqual(result["total_built"], 2)

    def test_limit_none_processes_all(self):
        self._insert_company(canonical_name="co-x")
        self._insert_company(canonical_name="co-y")

        result = run_intelligence_pipeline(self.connection)
        self.assertEqual(result["total_selected"], 2)


# ---------------------------------------------------------------------------
# 15. Deterministic rerun / idempotence
# ---------------------------------------------------------------------------

class TestIdempotence(_IntelligenceTestBase):

    def test_rerun_produces_same_result(self):
        cid = self._insert_company(
            canonical_name="idem-co", domain="idem.com",
        )
        self._insert_opening(cid, raw_title="Python Developer", raw_location="Toulouse")

        result1 = run_intelligence_pipeline(self.connection, company_id=cid, skip_llm=True)
        intel1 = get_company_intelligence_by_company_id(self.connection, cid)

        result2 = run_intelligence_pipeline(self.connection, company_id=cid, skip_llm=True)
        intel2 = get_company_intelligence_by_company_id(self.connection, cid)

        self.assertEqual(result1["total_built"], 1)
        self.assertEqual(result2["total_built"], 1)
        # Same company_intelligence row (upsert, same id)
        self.assertEqual(intel1.id, intel2.id)
        self.assertEqual(intel1.investigation_status, intel2.investigation_status)
        self.assertEqual(intel1.investigation_confidence, intel2.investigation_confidence)

    def test_snapshot_dict_deterministic(self):
        cid = self._insert_company(canonical_name="det-co")
        snap1 = self._build_snapshot(cid)
        snap2 = self._build_snapshot(cid)
        self.assertEqual(snap1.to_dict(), snap2.to_dict())


# ---------------------------------------------------------------------------
# 16. CLI integration
# ---------------------------------------------------------------------------

class TestBuildIntelligenceCLI(_IntelligenceTestBase):

    def _run_cli(self, extra_args=None):
        args = [
            sys.executable, "-m", "app.cli.main",
            "companies", "build-intelligence",
            "--root-dir", str(self.root_dir),
        ]
        if extra_args:
            args.extend(extra_args)
        return subprocess.run(args, capture_output=True, text=True, env=self.env)

    def test_empty_db(self):
        result = self._run_cli()
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads(result.stdout)
        self.assertEqual(data["status"], "ok")
        self.assertEqual(data["total_selected"], 0)

    def test_single_company(self):
        cid = self._insert_company(canonical_name="cli-co", domain="cli.com")
        self._insert_opening(cid, raw_title="Python Developer")

        result = self._run_cli(["--company-id", str(cid)])
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads(result.stdout)
        self.assertEqual(data["total_built"], 1)
        self.assertIn("snapshot", data)
        snap = data["snapshot"]
        self.assertEqual(snap["company_id"], cid)
        self.assertEqual(snap["canonical_name"], "cli-co")
        self.assertGreater(snap["ai_data_relevance_score"], 0.0)

    def test_by_canonical_name(self):
        self._insert_company(canonical_name="named-co")
        result = self._run_cli(["--canonical-name", "named-co"])
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads(result.stdout)
        self.assertEqual(data["total_built"], 1)

    def test_only_missing_flag(self):
        cid = self._insert_company(canonical_name="flag-co")
        # First build
        r1 = self._run_cli(["--company-id", str(cid)])
        self.assertEqual(r1.returncode, 0, r1.stderr)

        # Second with --only-missing
        r2 = self._run_cli(["--company-id", str(cid), "--only-missing"])
        self.assertEqual(r2.returncode, 0, r2.stderr)
        data = json.loads(r2.stdout)
        self.assertEqual(data["total_skipped"], 1)
        self.assertEqual(data["total_built"], 0)

    def test_limit_flag(self):
        self._insert_company(canonical_name="lim-a")
        self._insert_company(canonical_name="lim-b")
        self._insert_company(canonical_name="lim-c")

        result = self._run_cli(["--limit", "2"])
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads(result.stdout)
        self.assertEqual(data["total_selected"], 2)

    def test_summary_json_shape(self):
        self._insert_company(canonical_name="shape-co")
        result = self._run_cli()
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads(result.stdout)

        required_keys = {
            "status", "total_selected", "total_built",
            "total_skipped", "company_ids_built", "filters_applied",
        }
        self.assertTrue(required_keys.issubset(data.keys()))


# ---------------------------------------------------------------------------
# 17. Persistence integration
# ---------------------------------------------------------------------------

class TestPersistenceIntegration(_IntelligenceTestBase):

    def test_persist_creates_row(self):
        cid = self._insert_company(canonical_name="persist-co")
        snap = self._build_snapshot(cid)
        persist_snapshot(self.connection, snap)
        self.connection.commit()

        intel = get_company_intelligence_by_company_id(self.connection, cid)
        self.assertIsNotNone(intel)
        self.assertEqual(intel.company_id, cid)
        self.assertEqual(intel.investigation_status, "completed")

    def test_persist_upserts(self):
        cid = self._insert_company(canonical_name="upsert-co")
        snap = self._build_snapshot(cid)
        persist_snapshot(self.connection, snap)
        self.connection.commit()

        intel1 = get_company_intelligence_by_company_id(self.connection, cid)

        # Add an opening, rebuild, persist
        self._insert_opening(cid, raw_title="ML Engineer")
        snap2 = self._build_snapshot(cid)
        persist_snapshot(self.connection, snap2)
        self.connection.commit()

        intel2 = get_company_intelligence_by_company_id(self.connection, cid)
        # Same row (upsert)
        self.assertEqual(intel1.id, intel2.id)
        # Data changed (data_signals packs openings_count=N)
        self.assertIn("openings_count=1", intel2.data_signals)


# ---------------------------------------------------------------------------
# Additional: inclusion reason
# ---------------------------------------------------------------------------

class TestInclusionReason(unittest.TestCase):

    def test_no_evidence(self):
        reason = build_inclusion_reason(0, 0, 0.0, 0.0, 0.0, None)
        self.assertIn("no strong signals", reason)

    def test_with_openings(self):
        reason = build_inclusion_reason(3, 0, 0.0, 0.0, 0.0, None)
        self.assertIn("3 opening(s)", reason)

    def test_with_ai_and_toulouse(self):
        reason = build_inclusion_reason(1, 0, 0.5, 0.8, 0.0, None)
        self.assertIn("AI/data", reason)
        self.assertIn("Toulouse", reason)

    def test_existing_reason_preserved(self):
        reason = build_inclusion_reason(0, 0, 0.0, 0.0, 0.0, "ESN company")
        self.assertIn("ESN company", reason)


# ---------------------------------------------------------------------------
# Additional: application mode inference
# ---------------------------------------------------------------------------

class TestApplicationModeInference(unittest.TestCase):

    def test_direct_opening(self):
        self.assertEqual(
            infer_application_mode(True, False, None), "direct_opening",
        )

    def test_spontaneous(self):
        self.assertEqual(
            infer_application_mode(False, True, None), "spontaneous",
        )

    def test_company_careers(self):
        self.assertEqual(
            infer_application_mode(False, False, "https://co.com/careers"),
            "company_careers",
        )

    def test_unknown(self):
        self.assertEqual(
            infer_application_mode(False, False, None), "unknown",
        )


# ---------------------------------------------------------------------------
# Additional: full snapshot for rich company
# ---------------------------------------------------------------------------

class TestRichCompanySnapshot(_IntelligenceTestBase):

    def test_rich_company(self):
        cid = self._insert_company(
            name="AI Corp",
            canonical_name="ai-corp",
            domain="aicorp.com",
            careers_url="https://aicorp.com/careers",
            has_toulouse_presence=True,
            headquarters_city="Toulouse",
            sector="AI and Machine Learning",
            notes="Uses PyTorch and TensorFlow",
        )
        src_id = self._insert_source("AIJobs.com", "job_board")
        self._insert_opening(
            cid,
            raw_title="Senior ML Engineer",
            raw_location="Toulouse, full remote",
            remote_type="full",
            posting_url="https://aicorp.com/jobs/ml-senior",
            source_id=src_id,
        )
        self._insert_opening(
            cid,
            raw_title="Data Scientist Python",
            raw_location="Toulouse",
            posting_url="https://aicorp.com/jobs/ds",
        )
        self._insert_application(cid)

        snap = self._build_snapshot(cid)

        self.assertEqual(snap.openings_count, 2)
        self.assertEqual(snap.applications_count, 1)
        self.assertTrue(snap.has_live_openings)
        self.assertEqual(snap.normalized_domain, "aicorp.com")
        self.assertEqual(snap.preferred_careers_url, "https://aicorp.com/careers")
        self.assertGreaterEqual(snap.ai_data_relevance_score, 0.5)
        self.assertGreaterEqual(snap.toulouse_relevance_score, 0.8)
        self.assertGreaterEqual(snap.france_relevance_score, 0.6)
        self.assertGreater(snap.remote_friendly_score, 0.0)
        self.assertEqual(snap.latest_source_name, "AIJobs.com")
        # Already applied -> monitor
        self.assertEqual(snap.recommended_next_action, "monitor_only")

    def test_pipeline_persists_for_rich_company(self):
        cid = self._insert_company(
            canonical_name="rich-pipe-co",
            domain="rich.io",
            has_toulouse_presence=True,
        )
        self._insert_opening(cid, raw_title="Python Developer", raw_location="Toulouse")

        result = run_intelligence_pipeline(self.connection, company_id=cid, skip_llm=True)
        self.assertEqual(result["total_built"], 1)

        intel = get_company_intelligence_by_company_id(self.connection, cid)
        self.assertIsNotNone(intel)
        self.assertEqual(intel.investigation_status, "completed")
        self.assertIsNotNone(intel.summary_short)
        self.assertIn("rich-pipe-co", intel.summary_short)


# ---------------------------------------------------------------------------
# 0062f: LLM integration tests
# ---------------------------------------------------------------------------


class TestLlmColumnsExistAfterBootstrap(_IntelligenceTestBase):
    """Schema migration: LLM columns must exist in company_intelligence."""

    def test_llm_columns_present(self):
        info = self.connection.execute(
            "PRAGMA table_info(company_intelligence);"
        ).fetchall()
        col_names = {row[1] for row in info}
        for expected in (
            "llm_summary_activity",
            "llm_positioning_angle",
            "llm_fit_score",
            "llm_weak_signals",
            "llm_analysis_at",
        ):
            self.assertIn(expected, col_names, f"missing column {expected}")


class TestCompanyIntelligenceRecordFromRowBackwardCompat(unittest.TestCase):
    """from_row must handle both old (14-col) and new (19-col) rows."""

    def test_from_row_old_format(self):
        from app.db.persistence.company_intelligence import (
            CompanyIntelligenceRecord,
        )
        # 14-element tuple (pre-LLM schema)
        row = (1, 10, "short", "long", "prod", "tech", "ai",
               "data", "sw", "hire", "local", "why", "completed", 0.8)
        rec = CompanyIntelligenceRecord.from_row(row)
        self.assertEqual(rec.id, 1)
        self.assertEqual(rec.company_id, 10)
        self.assertEqual(rec.investigation_status, "completed")
        self.assertIsNone(rec.llm_summary_activity)
        self.assertIsNone(rec.llm_positioning_angle)
        self.assertIsNone(rec.llm_fit_score)
        self.assertIsNone(rec.llm_weak_signals)
        self.assertIsNone(rec.llm_analysis_at)

    def test_from_row_new_format(self):
        from app.db.persistence.company_intelligence import (
            CompanyIntelligenceRecord,
        )
        # 19-element tuple (with LLM columns)
        row = (1, 10, "short", "long", "prod", "tech", "ai",
               "data", "sw", "hire", "local", "why", "completed", 0.8,
               "summary act", "angle", 0.75, '["signal1"]', "2025-01-01T00:00:00")
        rec = CompanyIntelligenceRecord.from_row(row)
        self.assertEqual(rec.llm_summary_activity, "summary act")
        self.assertEqual(rec.llm_positioning_angle, "angle")
        self.assertEqual(rec.llm_fit_score, 0.75)
        self.assertEqual(rec.llm_weak_signals, '["signal1"]')
        self.assertEqual(rec.llm_analysis_at, "2025-01-01T00:00:00")


class TestPersistSnapshotLlmFields(_IntelligenceTestBase):
    """persist_snapshot should store LLM fields in the DB."""

    def test_llm_fields_persisted(self):
        cid = self._insert_company(canonical_name="llm-co", domain="llm.co")
        snap = self._build_snapshot(cid)

        persist_snapshot(
            self.connection, snap,
            llm_summary_activity="AI consulting firm",
            llm_positioning_angle="Apply as ML engineer",
            llm_fit_score=0.8,
            llm_weak_signals='["small team"]',
            llm_analysis_at="2025-07-01T12:00:00+00:00",
        )
        self.connection.commit()

        intel = get_company_intelligence_by_company_id(self.connection, cid)
        self.assertIsNotNone(intel)
        self.assertEqual(intel.llm_summary_activity, "AI consulting firm")
        self.assertEqual(intel.llm_positioning_angle, "Apply as ML engineer")
        self.assertAlmostEqual(intel.llm_fit_score, 0.8)
        self.assertEqual(intel.llm_weak_signals, '["small team"]')
        self.assertEqual(intel.llm_analysis_at, "2025-07-01T12:00:00+00:00")

    def test_llm_fields_default_none(self):
        cid = self._insert_company(canonical_name="no-llm-co")
        snap = self._build_snapshot(cid)

        persist_snapshot(self.connection, snap)
        self.connection.commit()

        intel = get_company_intelligence_by_company_id(self.connection, cid)
        self.assertIsNotNone(intel)
        self.assertIsNone(intel.llm_summary_activity)
        self.assertIsNone(intel.llm_fit_score)
        self.assertIsNone(intel.llm_analysis_at)


class TestRunLlmAnalysis(_IntelligenceTestBase):
    """Tests for _run_llm_analysis helper."""

    def test_skips_below_threshold(self):
        from app.enrichment.company_intelligence import _run_llm_analysis

        # Company with no signals at all → all scores 0 → threshold < 0.3
        cid = self._insert_company(canonical_name="boring-co")
        # Insert crawled evidence so the has_crawled_evidence check passes;
        # the heuristic score check (< 0.3) should still prevent LLM from running.
        self._insert_intelligence_signals(cid)
        company = get_company_by_id(self.connection, cid)
        snap = self._build_snapshot(cid)

        called = []
        def fake_gen(prompt, model="qwen3:8b"):
            called.append(True)
            return '{"summary_activity": "x"}'

        result = _run_llm_analysis(
            self.connection, company, snap, generate_fn=fake_gen,
        )
        self.assertEqual(len(called), 0, "generate_fn should not be called")
        self.assertNotIn("llm_summary_activity", result)

    def test_calls_llm_above_threshold(self):
        from app.enrichment.company_intelligence import _run_llm_analysis

        cid = self._insert_company(
            canonical_name="ai-co",
            has_toulouse_presence=True,
            toulouse_relevance_score=0.8,
            sector="AI",
        )
        self._insert_opening(
            cid, raw_title="ML Engineer", raw_location="Toulouse",
        )
        # Provide crawled evidence so the has_crawled_evidence guard passes
        self._insert_intelligence_signals(cid, technical_signals="Python, PyTorch")
        company = get_company_by_id(self.connection, cid)
        snap = self._build_snapshot(cid)
        # Verify threshold is met
        max_h = max(
            snap.ai_data_relevance_score,
            snap.remote_friendly_score,
            snap.toulouse_relevance_score,
            snap.france_relevance_score,
        )
        self.assertGreaterEqual(max_h, 0.3, "setup should exceed threshold")

        def fake_gen(prompt, model="qwen3:8b"):
            return json.dumps({
                "summary_activity": "AI startup doing NLP",
                "summary_tech_stack": "Python, PyTorch",
                "summary_culture": "Startup",
                "best_positioning_angle": "Apply as NLP specialist",
                "fit_score": 0.85,
                "fit_reasoning": "Strong match",
                "weak_signals": ["small team", "early stage"],
            })

        result = _run_llm_analysis(
            self.connection, company, snap, generate_fn=fake_gen,
        )
        self.assertIn("llm_summary_activity", result)
        self.assertEqual(result["llm_summary_activity"], "AI startup doing NLP")
        self.assertEqual(result["llm_positioning_angle"], "Apply as NLP specialist")
        self.assertAlmostEqual(result["llm_fit_score"], 0.85)
        self.assertIn("llm_weak_signals", result)
        self.assertIn("llm_analysis_at", result)

    def test_returns_empty_on_exception(self):
        import logging as _logging
        from app.enrichment.company_intelligence import _run_llm_analysis

        cid = self._insert_company(
            canonical_name="err-co",
            has_toulouse_presence=True,
            toulouse_relevance_score=0.8,
        )
        self._insert_opening(cid, raw_title="Dev", raw_location="Toulouse")
        # Provide crawled evidence so the has_crawled_evidence guard passes
        self._insert_intelligence_signals(cid)
        company = get_company_by_id(self.connection, cid)
        snap = self._build_snapshot(cid)

        def failing_gen(prompt, model="qwen3:8b"):
            raise ConnectionError("Ollama not running")

        _logging.disable(_logging.CRITICAL)
        try:
            result = _run_llm_analysis(
                self.connection, company, snap, generate_fn=failing_gen,
            )
        finally:
            _logging.disable(_logging.NOTSET)
        self.assertEqual(result, {})


class TestPipelineSkipLlm(_IntelligenceTestBase):
    """run_intelligence_pipeline with skip_llm flag."""

    def test_skip_llm_true_no_llm_fields(self):
        cid = self._insert_company(
            canonical_name="skip-co",
            has_toulouse_presence=True,
        )
        self._insert_opening(cid, raw_title="Dev", raw_location="Toulouse")

        result = run_intelligence_pipeline(
            self.connection, company_id=cid, skip_llm=True,
        )
        self.assertEqual(result["total_built"], 1)
        self.assertIn("skip_llm=true", result["filters_applied"])

        intel = get_company_intelligence_by_company_id(self.connection, cid)
        self.assertIsNotNone(intel)
        self.assertIsNone(intel.llm_summary_activity)
        self.assertIsNone(intel.llm_fit_score)
        self.assertIsNone(intel.llm_analysis_at)

    def test_skip_llm_false_with_generate_fn(self):
        cid = self._insert_company(
            canonical_name="llm-pipe-co",
            has_toulouse_presence=True,
            toulouse_relevance_score=0.9,
        )
        self._insert_opening(
            cid, raw_title="ML Engineer", raw_location="Toulouse",
        )
        # Provide crawled evidence so _run_llm_analysis has signals to pass to LLM
        self._insert_intelligence_signals(cid, technical_signals="ML, Python, PyTorch")

        calls = []
        def fake_gen(prompt, model="qwen3:8b"):
            calls.append(model)
            return json.dumps({
                "summary_activity": "ML consultancy",
                "summary_tech_stack": "Python",
                "summary_culture": "Fast",
                "best_positioning_angle": "ML expert role",
                "fit_score": 0.9,
                "fit_reasoning": "Great fit",
                "weak_signals": ["competitive"],
            })

        result = run_intelligence_pipeline(
            self.connection,
            company_id=cid,
            skip_llm=False,
            generate_fn=fake_gen,
        )
        self.assertEqual(result["total_built"], 1)
        self.assertNotIn("skip_llm=true", result.get("filters_applied", []))
        # Verify LLM was called
        self.assertGreater(len(calls), 0)

        intel = get_company_intelligence_by_company_id(self.connection, cid)
        self.assertIsNotNone(intel)
        self.assertEqual(intel.llm_summary_activity, "ML consultancy")
        self.assertEqual(intel.llm_positioning_angle, "ML expert role")
        self.assertAlmostEqual(intel.llm_fit_score, 0.9)
        self.assertIsNotNone(intel.llm_analysis_at)

    def test_pipeline_default_skip_llm_false_low_score_no_llm(self):
        """Default skip_llm=False but company scores below threshold → no LLM."""
        cid = self._insert_company(canonical_name="low-score-co")

        calls = []
        def fake_gen(prompt, model="qwen3:8b"):
            calls.append(True)
            return '{"summary_activity": "x"}'

        result = run_intelligence_pipeline(
            self.connection,
            company_id=cid,
            skip_llm=False,
            generate_fn=fake_gen,
        )
        self.assertEqual(result["total_built"], 1)
        # LLM should NOT have been called (threshold gating)
        self.assertEqual(len(calls), 0)

        intel = get_company_intelligence_by_company_id(self.connection, cid)
        self.assertIsNotNone(intel)
        self.assertIsNone(intel.llm_summary_activity)


class TestCrudLlmFields(_IntelligenceTestBase):
    """Direct CRUD tests for LLM columns in company_intelligence."""

    def test_create_with_llm_fields(self):
        from app.db.persistence.company_intelligence import (
            create_company_intelligence,
        )
        cid = self._insert_company(canonical_name="crud-co")

        rec = create_company_intelligence(
            self.connection,
            company_id=cid,
            summary_short="test",
            investigation_status="completed",
            investigation_confidence=0.7,
            llm_summary_activity="Does AI things",
            llm_positioning_angle="Apply as AI lead",
            llm_fit_score=0.65,
            llm_weak_signals='["risk1"]',
            llm_analysis_at="2025-07-01T00:00:00",
        )
        self.connection.commit()
        self.assertEqual(rec.llm_summary_activity, "Does AI things")
        self.assertEqual(rec.llm_positioning_angle, "Apply as AI lead")
        self.assertAlmostEqual(rec.llm_fit_score, 0.65)
        self.assertEqual(rec.llm_weak_signals, '["risk1"]')
        self.assertEqual(rec.llm_analysis_at, "2025-07-01T00:00:00")

    def test_upsert_updates_llm_fields(self):
        from app.db.persistence.company_intelligence import (
            upsert_company_intelligence,
        )
        cid = self._insert_company(canonical_name="upsert-co")

        # First upsert: no LLM fields
        rec1 = upsert_company_intelligence(
            self.connection,
            company_id=cid,
            summary_short="v1",
            investigation_status="completed",
        )
        self.connection.commit()
        self.assertIsNone(rec1.llm_fit_score)

        # Second upsert: add LLM fields
        rec2 = upsert_company_intelligence(
            self.connection,
            company_id=cid,
            summary_short="v2",
            investigation_status="completed",
            llm_summary_activity="Updated summary",
            llm_fit_score=0.77,
            llm_analysis_at="2025-07-02T00:00:00",
        )
        self.connection.commit()
        self.assertEqual(rec2.llm_summary_activity, "Updated summary")
        self.assertAlmostEqual(rec2.llm_fit_score, 0.77)
        self.assertEqual(rec2.llm_analysis_at, "2025-07-02T00:00:00")


if __name__ == "__main__":
    unittest.main()
