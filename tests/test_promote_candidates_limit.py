"""Tests for EVO-0084 Bug 1: --limit 0 must promote zero candidates."""

from __future__ import annotations

import sqlite3
import unittest

from app.sources.discovery import bulk_promote_candidates


def _make_db_with_candidates(n: int) -> sqlite3.Connection:
    """In-memory DB with n promotable source candidates and an empty sources_registry."""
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
    for i in range(n):
        url = f"https://candidate-{i}.example.com"
        conn.execute(
            """
            INSERT INTO source_candidates
            (discovered_url, dedupe_key, domain, source_name,
             source_type_candidate, confidence_score, is_promotable)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (url, f"candidate-{i}.example.com", f"candidate-{i}.example.com",
             f"Candidate {i}", "job_board", 0.7, 1),
        )
    conn.commit()
    return conn


class TestPromoteCandidatesLimitZero(unittest.TestCase):
    def test_limit_zero_dry_run_promotes_nothing(self) -> None:
        """limit=0 must result in zero would_promote entries in dry_run."""
        conn = _make_db_with_candidates(50)
        report = bulk_promote_candidates(conn, limit=0, dry_run=True)
        would_promote = [d for d in report.details if d["action"] == "would_promote"]
        self.assertEqual(
            len(would_promote),
            0,
            "limit=0 should produce zero would_promote entries",
        )
        conn.close()

    def test_limit_zero_creates_no_sources(self) -> None:
        """limit=0 must create zero rows in sources_registry on a real promotion run."""
        conn = _make_db_with_candidates(50)
        report = bulk_promote_candidates(conn, limit=0)
        conn.commit()
        self.assertEqual(report.candidates_promoted, 0)
        self.assertEqual(len(report.promoted_source_ids), 0)
        count = conn.execute("SELECT COUNT(*) FROM sources_registry").fetchone()[0]
        self.assertEqual(count, 0, "sources_registry must remain empty with limit=0")
        conn.close()

    def test_limit_none_promotes_all_eligible(self) -> None:
        """limit=None (no limit) promotes all promotable candidates."""
        conn = _make_db_with_candidates(5)
        report = bulk_promote_candidates(conn, dry_run=True)
        would_promote = [d for d in report.details if d["action"] == "would_promote"]
        self.assertEqual(len(would_promote), 5)
        conn.close()

    def test_limit_positive_promotes_at_most_n(self) -> None:
        """limit=3 must produce at most 3 would_promote entries from 20 candidates."""
        conn = _make_db_with_candidates(20)
        report = bulk_promote_candidates(conn, limit=3, dry_run=True)
        would_promote = [d for d in report.details if d["action"] == "would_promote"]
        self.assertLessEqual(
            len(would_promote),
            3,
            "limit=3 must produce at most 3 would_promote entries",
        )
        conn.close()


if __name__ == "__main__":
    unittest.main()
