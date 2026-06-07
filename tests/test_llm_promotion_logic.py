"""Tests for INIT-0061c: LLM-Enhanced Promotion Logic.

Covers:
- compute_combined_score blending
- is_promotable with optional llm_score
- list_source_candidates min_llm_score filter
- bulk_promote_candidates with min_llm_score
"""

from __future__ import annotations

import sqlite3
import unittest

from app.sources.discovery import (
    compute_combined_score,
    is_promotable,
    bulk_promote_candidates,
)


# ---------------------------------------------------------------------------
# compute_combined_score tests
# ---------------------------------------------------------------------------


class TestComputeCombinedScore(unittest.TestCase):
    def test_no_llm_score_returns_heuristic(self) -> None:
        self.assertEqual(compute_combined_score(0.5), 0.5)

    def test_no_llm_score_explicit_none(self) -> None:
        self.assertEqual(compute_combined_score(0.7, llm_score=None), 0.7)

    def test_combined_default_weights(self) -> None:
        # Default: 0.4 * heuristic + 0.6 * llm
        result = compute_combined_score(0.5, llm_score=1.0)
        expected = 0.4 * 0.5 + 0.6 * 1.0  # 0.2 + 0.6 = 0.8
        self.assertAlmostEqual(result, expected, places=4)

    def test_combined_custom_weights(self) -> None:
        result = compute_combined_score(0.5, llm_score=1.0, heuristic_weight=0.7)
        expected = 0.7 * 0.5 + 0.3 * 1.0  # 0.35 + 0.3 = 0.65
        self.assertAlmostEqual(result, expected, places=4)

    def test_both_zero(self) -> None:
        self.assertEqual(compute_combined_score(0.0, llm_score=0.0), 0.0)

    def test_both_one(self) -> None:
        self.assertAlmostEqual(
            compute_combined_score(1.0, llm_score=1.0), 1.0, places=4
        )

    def test_llm_boosts_low_heuristic(self) -> None:
        # Heuristic alone: 0.2 (below 0.3 threshold)
        # LLM: 0.9 → combined = 0.4*0.2 + 0.6*0.9 = 0.08 + 0.54 = 0.62
        result = compute_combined_score(0.2, llm_score=0.9)
        self.assertGreater(result, 0.3)

    def test_llm_lowers_high_heuristic(self) -> None:
        # Heuristic alone: 0.8 → combined = 0.4*0.8 + 0.6*0.1 = 0.32+0.06 = 0.38
        result = compute_combined_score(0.8, llm_score=0.1)
        self.assertLess(result, 0.8)


# ---------------------------------------------------------------------------
# is_promotable with llm_score tests
# ---------------------------------------------------------------------------


class TestIsPromotableWithLLM(unittest.TestCase):
    def test_backward_compat_no_llm(self) -> None:
        self.assertTrue(is_promotable(0.5, "job_board"))
        self.assertFalse(is_promotable(0.1, "job_board"))
        self.assertFalse(is_promotable(0.5, "unknown"))

    def test_llm_boosts_below_threshold(self) -> None:
        # Heuristic 0.2 alone → not promotable
        self.assertFalse(is_promotable(0.2, "job_board"))
        # With LLM 0.9 → combined 0.62 → promotable
        self.assertTrue(is_promotable(0.2, "job_board", llm_score=0.9))

    def test_llm_drags_down_above_threshold(self) -> None:
        # Heuristic 0.35 alone → promotable
        self.assertTrue(is_promotable(0.35, "job_board"))
        # With LLM 0.0 → combined 0.4*0.35 + 0.6*0 = 0.14 → not promotable
        self.assertFalse(is_promotable(0.35, "job_board", llm_score=0.0))

    def test_unknown_type_always_rejected(self) -> None:
        self.assertFalse(is_promotable(0.9, "unknown", llm_score=0.9))

    def test_explicit_none_same_as_omitted(self) -> None:
        self.assertEqual(
            is_promotable(0.5, "job_board"),
            is_promotable(0.5, "job_board", llm_score=None),
        )


# ---------------------------------------------------------------------------
# list_source_candidates min_llm_score filter tests
# ---------------------------------------------------------------------------


def _create_test_db() -> sqlite3.Connection:
    """Create an in-memory DB with source_candidates table and test rows."""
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
    # Insert test rows with varying llm_score values
    rows = [
        ("https://a.example.com", "a.example.com", "a.example.com", "Site A",
         "job_board", 0.5, 1, 0.9),
        ("https://b.example.com", "b.example.com", "b.example.com", "Site B",
         "job_board", 0.4, 1, 0.3),
        ("https://c.example.com", "c.example.com", "c.example.com", "Site C",
         "job_board", 0.6, 1, None),  # No LLM score
        ("https://d.example.com", "d.example.com", "d.example.com", "Site D",
         "job_board", 0.3, 1, 0.1),
    ]
    for url, dedupe, domain, name, stype, conf, promo, llm in rows:
        conn.execute("""
            INSERT INTO source_candidates
            (discovered_url, dedupe_key, domain, source_name,
             source_type_candidate, confidence_score, is_promotable, llm_score)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (url, dedupe, domain, name, stype, conf, promo, llm))
    conn.commit()
    return conn


class TestListSourceCandidatesMinLLMScore(unittest.TestCase):
    def setUp(self) -> None:
        self.conn = _create_test_db()

    def tearDown(self) -> None:
        self.conn.close()

    def test_no_filter_returns_all(self) -> None:
        from app.db.persistence.source_candidates import list_source_candidates
        results = list_source_candidates(self.conn)
        self.assertEqual(len(results), 4)

    def test_min_llm_score_filters(self) -> None:
        from app.db.persistence.source_candidates import list_source_candidates
        results = list_source_candidates(self.conn, min_llm_score=0.5)
        # Only Site A has llm_score=0.9 >= 0.5
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0].source_name, "Site A")

    def test_min_llm_score_excludes_null(self) -> None:
        from app.db.persistence.source_candidates import list_source_candidates
        # Site C has llm_score=None, should be excluded by any threshold
        results = list_source_candidates(self.conn, min_llm_score=0.0)
        names = {r.source_name for r in results}
        self.assertNotIn("Site C", names)

    def test_min_llm_score_zero_includes_assessed(self) -> None:
        from app.db.persistence.source_candidates import list_source_candidates
        results = list_source_candidates(self.conn, min_llm_score=0.0)
        # A(0.9), B(0.3), D(0.1) — all >= 0.0
        self.assertEqual(len(results), 3)

    def test_combined_filters(self) -> None:
        from app.db.persistence.source_candidates import list_source_candidates
        results = list_source_candidates(
            self.conn, min_confidence=0.4, min_llm_score=0.3,
        )
        # A: conf=0.5 llm=0.9 ✓, B: conf=0.4 llm=0.3 ✓, C: llm=None ✗, D: conf=0.3 ✗
        names = {r.source_name for r in results}
        self.assertEqual(names, {"Site A", "Site B"})


# ---------------------------------------------------------------------------
# bulk_promote_candidates with min_llm_score
# ---------------------------------------------------------------------------


def _create_promotion_db() -> sqlite3.Connection:
    """Database with source_candidates + sources_registry for promotion tests."""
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
    # Two promotable candidates: one with high LLM score, one with low
    conn.execute("""
        INSERT INTO source_candidates
        (discovered_url, dedupe_key, domain, source_name,
         source_type_candidate, confidence_score, is_promotable, llm_score)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, ("https://high-llm.example.com", "high-llm.example.com",
          "high-llm.example.com", "High LLM",
          "job_board", 0.5, 1, 0.85))
    conn.execute("""
        INSERT INTO source_candidates
        (discovered_url, dedupe_key, domain, source_name,
         source_type_candidate, confidence_score, is_promotable, llm_score)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, ("https://low-llm.example.com", "low-llm.example.com",
          "low-llm.example.com", "Low LLM",
          "job_board", 0.4, 1, 0.1))
    conn.commit()
    return conn


class TestBulkPromotionWithLLMScore(unittest.TestCase):
    def test_no_llm_filter_promotes_all(self) -> None:
        conn = _create_promotion_db()
        report = bulk_promote_candidates(conn, dry_run=True)
        would_promote = [d for d in report.details if d["action"] == "would_promote"]
        self.assertEqual(len(would_promote), 2)
        conn.close()

    def test_min_llm_score_filters_candidates(self) -> None:
        conn = _create_promotion_db()
        report = bulk_promote_candidates(conn, min_llm_score=0.5, dry_run=True)
        would_promote = [d for d in report.details if d["action"] == "would_promote"]
        self.assertEqual(len(would_promote), 1)
        self.assertEqual(would_promote[0]["source_name"], "High LLM")
        conn.close()

    def test_actual_promotion_with_llm_filter(self) -> None:
        conn = _create_promotion_db()
        report = bulk_promote_candidates(conn, min_llm_score=0.5)
        conn.commit()
        self.assertEqual(report.candidates_promoted, 1)
        self.assertEqual(len(report.promoted_source_ids), 1)
        # Verify the source was created
        row = conn.execute(
            "SELECT source_name FROM sources_registry WHERE id = ?",
            (report.promoted_source_ids[0],),
        ).fetchone()
        self.assertEqual(row[0], "High LLM")
        conn.close()


if __name__ == "__main__":
    unittest.main()
