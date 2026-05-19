"""Tests for source quality tracking (INIT-0061g)."""

from __future__ import annotations

import sqlite3
import unittest

from app.sources.quality_tracking import (
    SourceYield,
    build_yield_feedback,
    compute_source_yield,
    update_all_source_yields,
)
from app.db.persistence.sources_registry import (
    get_source_by_id,
    update_source_yield,
)


def _create_test_db() -> sqlite3.Connection:
    """Create an in-memory DB with sources_registry and job_openings tables."""
    conn = sqlite3.connect(":memory:")
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.execute("""
        CREATE TABLE sources_registry (
            id INTEGER PRIMARY KEY,
            source_name TEXT NOT NULL,
            root_url TEXT,
            source_type TEXT NOT NULL,
            access_mode TEXT,
            query_template TEXT,
            parser_name TEXT,
            status TEXT NOT NULL DEFAULT 'pending',
            success_rate REAL,
            last_checked_at TEXT,
            next_check_at TEXT,
            notes TEXT,
            openings_extracted_count INTEGER DEFAULT 0,
            openings_relevant_count INTEGER DEFAULT 0,
            yield_score REAL,
            consecutive_empty_crawls INTEGER NOT NULL DEFAULT 0,
            last_yield_computed_at TEXT
        );
    """)
    conn.execute("""
        CREATE TABLE job_openings (
            id INTEGER PRIMARY KEY,
            company_id INTEGER,
            source_id INTEGER,
            raw_title TEXT,
            normalized_title TEXT,
            raw_location TEXT,
            normalized_location TEXT,
            remote_type TEXT,
            contract_type TEXT,
            salary_raw TEXT,
            salary_min REAL,
            salary_max REAL,
            posting_url TEXT,
            canonical_url TEXT,
            published_at TEXT,
            last_seen_at TEXT,
            relevance_score REAL,
            seniority_hint TEXT,
            relevance_reasons TEXT,
            rejection_reasons TEXT,
            status TEXT DEFAULT 'active',
            FOREIGN KEY(source_id) REFERENCES sources_registry(id) ON DELETE SET NULL
        );
    """)
    return conn


def _insert_source(conn, name="TestSource", source_type="job_board", root_url=None):
    conn.execute(
        "INSERT INTO sources_registry (source_name, source_type, status, root_url) VALUES (?, ?, 'active', ?);",
        (name, source_type, root_url),
    )
    row = conn.execute("SELECT last_insert_rowid();").fetchone()
    return row[0]


def _insert_opening(conn, source_id, relevance_score=0.8):
    conn.execute(
        "INSERT INTO job_openings (source_id, raw_title, relevance_score) VALUES (?, 'Test Job', ?);",
        (source_id, relevance_score),
    )


# ---------------------------------------------------------------------------
# compute_source_yield
# ---------------------------------------------------------------------------

class TestComputeSourceYield(unittest.TestCase):
    """Test compute_source_yield with various opening scenarios."""

    def test_no_openings_returns_zero(self):
        conn = _create_test_db()
        sid = _insert_source(conn)
        sy = compute_source_yield(conn, sid)
        self.assertEqual(sy.openings_extracted, 0)
        self.assertEqual(sy.openings_relevant, 0)
        self.assertEqual(sy.yield_score, 0.0)
        self.assertEqual(sy.source_id, sid)

    def test_all_relevant_openings(self):
        conn = _create_test_db()
        sid = _insert_source(conn)
        for _ in range(5):
            _insert_opening(conn, sid, relevance_score=0.9)
        sy = compute_source_yield(conn, sid)
        self.assertEqual(sy.openings_extracted, 5)
        self.assertEqual(sy.openings_relevant, 5)
        self.assertAlmostEqual(sy.yield_score, 1.0)

    def test_mixed_relevance(self):
        conn = _create_test_db()
        sid = _insert_source(conn)
        _insert_opening(conn, sid, relevance_score=0.8)
        _insert_opening(conn, sid, relevance_score=0.3)
        _insert_opening(conn, sid, relevance_score=0.6)
        _insert_opening(conn, sid, relevance_score=0.1)
        sy = compute_source_yield(conn, sid)
        self.assertEqual(sy.openings_extracted, 4)
        self.assertEqual(sy.openings_relevant, 2)  # 0.8 and 0.6 >= 0.5
        self.assertAlmostEqual(sy.yield_score, 0.5)

    def test_custom_threshold(self):
        conn = _create_test_db()
        sid = _insert_source(conn)
        _insert_opening(conn, sid, relevance_score=0.8)
        _insert_opening(conn, sid, relevance_score=0.3)
        sy = compute_source_yield(conn, sid, relevance_threshold=0.2)
        self.assertEqual(sy.openings_relevant, 2)  # both >= 0.2
        self.assertAlmostEqual(sy.yield_score, 1.0)

    def test_no_relevant_openings(self):
        conn = _create_test_db()
        sid = _insert_source(conn)
        _insert_opening(conn, sid, relevance_score=0.1)
        _insert_opening(conn, sid, relevance_score=0.2)
        sy = compute_source_yield(conn, sid)
        self.assertEqual(sy.openings_extracted, 2)
        self.assertEqual(sy.openings_relevant, 0)
        self.assertAlmostEqual(sy.yield_score, 0.0)

    def test_multiple_sources_isolated(self):
        conn = _create_test_db()
        sid1 = _insert_source(conn, name="Source1")
        sid2 = _insert_source(conn, name="Source2")
        _insert_opening(conn, sid1, relevance_score=0.9)
        _insert_opening(conn, sid2, relevance_score=0.1)
        sy1 = compute_source_yield(conn, sid1)
        sy2 = compute_source_yield(conn, sid2)
        self.assertEqual(sy1.openings_relevant, 1)
        self.assertEqual(sy2.openings_relevant, 0)


# ---------------------------------------------------------------------------
# update_source_yield (persistence)
# ---------------------------------------------------------------------------

class TestUpdateSourceYield(unittest.TestCase):
    """Test the persistence of yield data."""

    def test_update_yield_persists_values(self):
        conn = _create_test_db()
        sid = _insert_source(conn)
        update_source_yield(
            conn, sid,
            openings_extracted_count=10,
            openings_relevant_count=7,
            yield_score=0.7,
            last_yield_computed_at="2025-01-01T00:00:00Z",
        )
        src = get_source_by_id(conn, sid)
        self.assertEqual(src.openings_extracted_count, 10)
        self.assertEqual(src.openings_relevant_count, 7)
        self.assertAlmostEqual(src.yield_score, 0.7)
        self.assertEqual(src.last_yield_computed_at, "2025-01-01T00:00:00Z")


# ---------------------------------------------------------------------------
# update_all_source_yields
# ---------------------------------------------------------------------------

class TestUpdateAllSourceYields(unittest.TestCase):
    """Test the batch yield computation."""

    def test_updates_all_sources(self):
        conn = _create_test_db()
        sid1 = _insert_source(conn, name="Source1")
        sid2 = _insert_source(conn, name="Source2")
        _insert_opening(conn, sid1, relevance_score=0.9)
        _insert_opening(conn, sid1, relevance_score=0.8)
        _insert_opening(conn, sid2, relevance_score=0.1)

        results = update_all_source_yields(conn)

        self.assertEqual(len(results), 2)
        # Check persistence
        s1 = get_source_by_id(conn, sid1)
        s2 = get_source_by_id(conn, sid2)
        self.assertEqual(s1.openings_extracted_count, 2)
        self.assertEqual(s1.openings_relevant_count, 2)
        self.assertAlmostEqual(s1.yield_score, 1.0)
        self.assertIsNotNone(s1.last_yield_computed_at)
        self.assertEqual(s2.openings_extracted_count, 1)
        self.assertEqual(s2.openings_relevant_count, 0)
        self.assertAlmostEqual(s2.yield_score, 0.0)

    def test_empty_registry_returns_empty(self):
        conn = _create_test_db()
        results = update_all_source_yields(conn)
        self.assertEqual(len(results), 0)


# ---------------------------------------------------------------------------
# SourceYield dataclass
# ---------------------------------------------------------------------------

class TestSourceYieldDataclass(unittest.TestCase):

    def test_frozen(self):
        sy = SourceYield(source_id=1, openings_extracted=5, openings_relevant=3, yield_score=0.6)
        with self.assertRaises(AttributeError):
            sy.yield_score = 0.9


# ---------------------------------------------------------------------------
# build_yield_feedback
# ---------------------------------------------------------------------------

def _set_yield(conn, source_id, yield_score):
    """Helper: set yield_score directly in DB for testing feedback builder."""
    conn.execute(
        "UPDATE sources_registry SET yield_score = ? WHERE id = ?;",
        (yield_score, source_id),
    )


class TestBuildYieldFeedback(unittest.TestCase):
    """Tests for build_yield_feedback()."""

    def test_empty_db_returns_empty_feedback(self):
        conn = _create_test_db()
        fb = build_yield_feedback(conn)
        self.assertEqual(fb.top_sources, ())
        self.assertEqual(fb.low_sources, ())
        self.assertEqual(fb.gaps, ())

    def test_no_yield_scores_returns_empty(self):
        conn = _create_test_db()
        _insert_source(conn, name="S1")
        _insert_source(conn, name="S2")
        fb = build_yield_feedback(conn)
        self.assertEqual(fb.top_sources, ())
        self.assertEqual(fb.low_sources, ())

    def test_top_sources_ordered_by_yield(self):
        conn = _create_test_db()
        s1 = _insert_source(conn, name="High", root_url="https://high.example.com/jobs")
        s2 = _insert_source(conn, name="Medium", root_url="https://medium.example.com/jobs")
        s3 = _insert_source(conn, name="Low", root_url="https://low.example.com/jobs")
        _set_yield(conn, s1, 0.9)
        _set_yield(conn, s2, 0.5)
        _set_yield(conn, s3, 0.1)

        fb = build_yield_feedback(conn)
        self.assertEqual(len(fb.top_sources), 3)
        self.assertEqual(fb.top_sources[0][0], "high.example.com")
        self.assertAlmostEqual(fb.top_sources[0][1], 0.9)

    def test_low_sources_below_threshold(self):
        conn = _create_test_db()
        s1 = _insert_source(conn, name="Good", root_url="https://good.com/jobs")
        s2 = _insert_source(conn, name="Bad", root_url="https://bad.com/jobs")
        _set_yield(conn, s1, 0.8)
        _set_yield(conn, s2, 0.1)

        fb = build_yield_feedback(conn)
        low_domains = [d for d, _ in fb.low_sources]
        self.assertIn("bad.com", low_domains)
        # 0.8 >= 0.5, should NOT be in low
        self.assertNotIn("good.com", low_domains)

    def test_gaps_detected_for_missing_types(self):
        conn = _create_test_db()
        # Only one job_board with yield, no company_careers or aggregator
        s1 = _insert_source(conn, name="JB", source_type="job_board", root_url="https://jb.com")
        _set_yield(conn, s1, 0.5)

        fb = build_yield_feedback(conn)
        gap_text = " ".join(fb.gaps)
        self.assertIn("company_careers", gap_text)
        self.assertIn("aggregator", gap_text)

    def test_gap_no_high_yield(self):
        conn = _create_test_db()
        s1 = _insert_source(conn, name="Weak", root_url="https://weak.com")
        _set_yield(conn, s1, 0.1)

        fb = build_yield_feedback(conn)
        self.assertTrue(any("no high-yield" in g for g in fb.gaps))

    def test_uses_name_when_no_url(self):
        conn = _create_test_db()
        s1 = _insert_source(conn, name="NameOnly")
        _set_yield(conn, s1, 0.7)

        fb = build_yield_feedback(conn)
        self.assertEqual(fb.top_sources[0][0], "NameOnly")

    def test_top_n_limits(self):
        conn = _create_test_db()
        for i in range(10):
            sid = _insert_source(conn, name=f"S{i}", root_url=f"https://s{i}.com")
            _set_yield(conn, sid, 0.9 - i * 0.05)

        fb = build_yield_feedback(conn, top_n=3)
        self.assertEqual(len(fb.top_sources), 3)


if __name__ == "__main__":
    unittest.main()
