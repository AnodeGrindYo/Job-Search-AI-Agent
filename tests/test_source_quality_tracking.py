"""Tests for source quality tracking (INIT-0061g)."""

from __future__ import annotations

import sqlite3
import unittest

from app.sources.quality_tracking import (
    SourceYield,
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


def _insert_source(conn, name="TestSource", source_type="job_board"):
    conn.execute(
        "INSERT INTO sources_registry (source_name, source_type, status) VALUES (?, ?, 'active');",
        (name, source_type),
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


if __name__ == "__main__":
    unittest.main()
