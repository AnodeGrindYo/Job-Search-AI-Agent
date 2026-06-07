"""Tests for source-promotion quality filter and domain→parser mapping.

Covers:
- _is_individual_job_page_url: rejects individual postings, keeps listing roots
- _assign_parser_by_domain: known ATS domains and unknown-domain fallback
- bulk_promote_candidates: quality filter integration with in-memory SQLite DB
"""
from __future__ import annotations

import sqlite3
import unittest

from app.sources.discovery import (
    _assign_parser_by_domain,
    _is_individual_job_page_url,
)


class TestIsIndividualJobPageUrl(unittest.TestCase):

    # --- URLs that should be REJECTED (individual job pages) ---

    def test_rejects_job_id_numeric_path(self):
        reject, reason = _is_individual_job_page_url(
            "https://acme.com/jobs/senior-dev-12345"
        )
        self.assertTrue(reject, reason)

    def test_rejects_job_id_slug_path(self):
        reject, reason = _is_individual_job_page_url(
            "https://acme.com/job/fullstack-engineer-toulouse"
        )
        self.assertTrue(reject, reason)

    def test_rejects_offer_id_path(self):
        reject, reason = _is_individual_job_page_url(
            "https://acme.com/offres/poste-data-engineer-456"
        )
        self.assertTrue(reject, reason)

    def test_rejects_apply_path(self):
        reject, reason = _is_individual_job_page_url(
            "https://acme.com/apply-now/submit"
        )
        self.assertTrue(reject, reason)

    def test_rejects_application_path(self):
        reject, reason = _is_individual_job_page_url(
            "https://acme.com/application/form"
        )
        self.assertTrue(reject, reason)

    def test_rejects_jobid_querystring(self):
        reject, reason = _is_individual_job_page_url(
            "https://greenhouse.io/board/acme?gh_jid=4567890"
        )
        self.assertTrue(reject, reason)

    # --- URLs that should be KEPT (listing roots) ---

    def test_keeps_careers_subdomain(self):
        reject, _ = _is_individual_job_page_url("https://careers.company.com")
        self.assertFalse(reject)

    def test_keeps_jobs_subdomain(self):
        reject, _ = _is_individual_job_page_url(
            "https://jobs.acme.fr/all-positions"
        )
        self.assertFalse(reject)

    def test_keeps_careers_path(self):
        reject, _ = _is_individual_job_page_url("https://company.com/careers")
        self.assertFalse(reject)

    def test_keeps_jobs_path(self):
        reject, _ = _is_individual_job_page_url("https://company.com/jobs")
        self.assertFalse(reject)

    def test_keeps_jobs_trailing_slash(self):
        reject, _ = _is_individual_job_page_url("https://company.com/jobs/")
        self.assertFalse(reject)

    def test_keeps_greenhouse_board_root(self):
        # Root board URL without a job ID should be kept
        reject, _ = _is_individual_job_page_url(
            "https://boards.greenhouse.io/acmecorp"
        )
        self.assertFalse(reject)

    def test_keeps_empty_url(self):
        reject, _ = _is_individual_job_page_url("")
        self.assertFalse(reject)

    def test_keeps_lever_jobs_root(self):
        reject, _ = _is_individual_job_page_url("https://jobs.lever.co/acme")
        self.assertFalse(reject)


class TestAssignParserByDomain(unittest.TestCase):

    def test_greenhouse_returns_native_api_parser(self):
        result = _assign_parser_by_domain(
            "https://boards.greenhouse.io/mycompany"
        )
        self.assertEqual(result, "greenhouse_api")

    def test_lever_returns_native_api_parser(self):
        result = _assign_parser_by_domain("https://jobs.lever.co/acme")
        self.assertEqual(result, "lever_api")

    def test_ashby_returns_native_api_parser(self):
        result = _assign_parser_by_domain("https://jobs.ashbyhq.com/acme")
        self.assertEqual(result, "ashby_api")

    def test_workday_returns_generic_ats(self):
        result = _assign_parser_by_domain(
            "https://mycompany.wd1.myworkdayjobs.com/careers"
        )
        self.assertEqual(result, "generic_ats_parser")

    def test_smartrecruiters_returns_generic_ats(self):
        result = _assign_parser_by_domain(
            "https://careers.smartrecruiters.com/BigCo"
        )
        self.assertEqual(result, "generic_ats_parser")

    def test_welcometothejungle_returns_generic_ats(self):
        result = _assign_parser_by_domain("https://www.welcometothejungle.com/fr/companies/acme")
        self.assertEqual(result, "generic_ats_parser")

    def test_bamboohr_returns_generic_ats(self):
        result = _assign_parser_by_domain("https://acme.bamboohr.com/careers")
        self.assertEqual(result, "generic_ats_parser")

    def test_unknown_domain_fallback_generic_ats(self):
        result = _assign_parser_by_domain("https://careers.acme-startup.io/jobs")
        self.assertEqual(result, "generic_ats_parser")

    def test_empty_url_fallback(self):
        result = _assign_parser_by_domain("")
        self.assertEqual(result, "generic_ats_parser")


class TestBulkPromotionQualityFilter(unittest.TestCase):
    """Integration test: quality filter rejects individual job pages in bulk promotion."""

    def _make_db(self) -> sqlite3.Connection:
        """Create an in-memory DB with the minimum schema needed for promotion."""
        conn = sqlite3.connect(":memory:")
        conn.execute("""
            CREATE TABLE source_candidates (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                discovered_url TEXT NOT NULL,
                dedupe_key TEXT NOT NULL UNIQUE,
                root_url TEXT,
                source_name TEXT,
                source_type_candidate TEXT,
                access_mode_candidate TEXT,
                discovery_method TEXT,
                discovery_query TEXT,
                discovered_from_url TEXT,
                domain TEXT,
                title_hint TEXT,
                description_hint TEXT,
                country_hint TEXT,
                language_hint TEXT,
                remote_friendly_hint INTEGER,
                confidence_score REAL,
                is_promotable INTEGER NOT NULL DEFAULT 0,
                promotion_reason TEXT,
                rejection_reason TEXT,
                promoted_source_id INTEGER,
                first_seen_at TEXT NOT NULL DEFAULT (datetime('now')),
                last_seen_at TEXT NOT NULL DEFAULT (datetime('now')),
                duplicate_of_candidate_id INTEGER,
                duplicate_of_source_id INTEGER,
                duplicate_match_method TEXT,
                duplicate_match_score REAL,
                discovery_session_id TEXT,
                review_status TEXT NOT NULL DEFAULT 'pending',
                review_notes TEXT,
                reviewed_at TEXT,
                created_at TEXT NOT NULL DEFAULT (datetime('now')),
                updated_at TEXT NOT NULL DEFAULT (datetime('now')),
                llm_score REAL,
                llm_reasoning TEXT,
                llm_site_type TEXT,
                llm_geography TEXT,
                llm_job_domain TEXT,
                llm_geographic_scope TEXT,
                llm_geographic_focus TEXT,
                llm_resource_focus TEXT,
                llm_assessed_at TEXT
            )
        """)
        conn.execute("""
            CREATE TABLE sources_registry (
                id INTEGER PRIMARY KEY,
                source_name TEXT NOT NULL,
                root_url TEXT,
                source_type TEXT NOT NULL DEFAULT 'job_board',
                access_mode TEXT,
                query_template TEXT,
                parser_name TEXT,
                status TEXT NOT NULL DEFAULT 'pending',
                success_rate REAL,
                last_checked_at TEXT,
                next_check_at TEXT,
                notes TEXT,
                openings_extracted_count INTEGER,
                openings_relevant_count INTEGER,
                yield_score REAL,
                consecutive_empty_crawls INTEGER NOT NULL DEFAULT 0,
                last_yield_computed_at TEXT
            )
        """)
        conn.commit()
        return conn

    def _insert_promotable_candidate(
        self, conn: sqlite3.Connection, url: str, *, source_name: str = "test-source"
    ) -> int:
        """Insert a minimal promotable candidate and return its id."""
        cursor = conn.execute(
            """
            INSERT INTO source_candidates (
                discovered_url, dedupe_key, domain, source_name,
                source_type_candidate, confidence_score, is_promotable
            ) VALUES (?, ?, ?, ?, 'job_board', 0.9, 1)
            """,
            (url, url, "acme.com", source_name),
        )
        conn.commit()
        return cursor.lastrowid

    def test_individual_job_page_is_rejected_in_bulk_promotion(self):
        from app.sources.discovery import bulk_promote_candidates
        conn = self._make_db()
        try:
            self._insert_promotable_candidate(conn, "https://acme.com/jobs/senior-dev-99999")
            result = bulk_promote_candidates(conn, promotable_only=True)
            self.assertEqual(result.candidates_promoted, 0)
            self.assertEqual(result.candidates_rejected, 1)
            self.assertTrue(
                any("individual job page" in d.get("reason", "") for d in result.details),
                f"Expected rejection reason not found in details: {result.details}",
            )
        finally:
            conn.close()

    def test_listing_root_is_promoted_with_active_status(self):
        """A careers listing root should be promoted with status=active and parser_name set."""
        from app.db.persistence.sources_registry import list_sources
        from app.sources.discovery import bulk_promote_candidates

        conn = self._make_db()
        try:
            self._insert_promotable_candidate(
                conn,
                "https://careers.acme.com",
                source_name="acme careers",
            )
            result = bulk_promote_candidates(conn, promotable_only=True)
            self.assertGreaterEqual(result.candidates_promoted, 1)

            sources = list_sources(conn)
            promoted = [s for s in sources if s.root_url == "https://careers.acme.com"]
            self.assertEqual(len(promoted), 1)
            self.assertEqual(promoted[0].status, "active")
            self.assertEqual(promoted[0].parser_name, "generic_ats_parser")
        finally:
            conn.close()

    def test_dry_run_includes_assigned_parser(self):
        """dry_run=True should include assigned_parser in would_promote details."""
        from app.sources.discovery import bulk_promote_candidates

        conn = self._make_db()
        try:
            self._insert_promotable_candidate(
                conn,
                "https://boards.greenhouse.io/techcorp",
                source_name="techcorp greenhouse",
            )
            result = bulk_promote_candidates(conn, promotable_only=True, dry_run=True)
            would_promote = [d for d in result.details if d.get("action") == "would_promote"]
            self.assertEqual(len(would_promote), 1)
            self.assertEqual(would_promote[0].get("assigned_parser"), "greenhouse_api")
            self.assertEqual(
                would_promote[0].get("root_url"),
                "https://boards-api.greenhouse.io/v1/boards/techcorp/jobs?content=true",
            )
        finally:
            conn.close()

    def test_native_ats_source_is_promoted_with_api_root_and_access_mode(self):
        from app.db.persistence.sources_registry import list_sources
        from app.sources.discovery import bulk_promote_candidates

        conn = self._make_db()
        try:
            self._insert_promotable_candidate(
                conn,
                "https://jobs.lever.co/acme",
                source_name="acme lever",
            )
            result = bulk_promote_candidates(conn, promotable_only=True)
            self.assertEqual(result.candidates_promoted, 1)

            sources = list_sources(conn)
            self.assertEqual(len(sources), 1)
            self.assertEqual(sources[0].parser_name, "lever_api")
            self.assertEqual(sources[0].access_mode, "api")
            self.assertEqual(
                sources[0].root_url,
                "https://api.lever.co/v0/postings/acme?mode=json",
            )
        finally:
            conn.close()


if __name__ == "__main__":
    unittest.main()
