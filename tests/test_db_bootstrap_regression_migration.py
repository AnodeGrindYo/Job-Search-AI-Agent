from __future__ import annotations

import os
import shutil
import sqlite3
import unittest
from pathlib import Path

from app.db import bootstrap_database, connect_database

# Simulate an old schema missing the 3 new columns in job_openings
def create_old_schema(sqlite_path: Path):
    connection = sqlite3.connect(sqlite_path)
    try:
        connection.execute(
            '''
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
                status TEXT
            );
            '''
        )
        connection.commit()
    finally:
        connection.close()

class RegressionMigrationTests(unittest.TestCase):
    def setUp(self):
        self.root_dir = Path(".test-work") / "db-bootstrap-regression"
        if self.root_dir.exists():
            shutil.rmtree(self.root_dir, ignore_errors=True)
        self.root_dir.mkdir(parents=True, exist_ok=True)
        self.sqlite_path = self.root_dir / "old.sqlite3"
        create_old_schema(self.sqlite_path)

    def tearDown(self):
        shutil.rmtree(self.root_dir, ignore_errors=True)

    def test_bootstrap_upgrades_old_schema(self):
        # Should not raise, should add missing columns
        bootstrap_database(self.sqlite_path)
        connection = sqlite3.connect(self.sqlite_path)
        try:
            columns = {row[1] for row in connection.execute("PRAGMA table_info(job_openings);").fetchall()}
            for col in ("seniority_hint", "relevance_reasons", "rejection_reasons"):
                self.assertIn(col, columns)
        finally:
            connection.close()

    def test_bootstrap_idempotent_on_upgraded_schema(self):
        # Run twice, should not fail
        bootstrap_database(self.sqlite_path)
        bootstrap_database(self.sqlite_path)
        connection = sqlite3.connect(self.sqlite_path)
        try:
            columns = {row[1] for row in connection.execute("PRAGMA table_info(job_openings);").fetchall()}
            for col in ("seniority_hint", "relevance_reasons", "rejection_reasons"):
                self.assertIn(col, columns)
        finally:
            connection.close()

    def test_read_write_with_new_columns(self):
        bootstrap_database(self.sqlite_path)
        connection = connect_database(self.sqlite_path)
        try:
            # Insert with new columns
            connection.execute(
                """
                INSERT INTO job_openings (
                    company_id, source_id, raw_title, normalized_title, raw_location, normalized_location, remote_type, contract_type, salary_raw, salary_min, salary_max, posting_url, canonical_url, published_at, last_seen_at, relevance_score, status, seniority_hint, relevance_reasons, rejection_reasons
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    1, 1, "title", "ntitle", "loc", "nloc", "remote", "cdi", "100k", 100000, 120000, "url", "curl", "2026-03-30", "2026-03-30", 0.9, "open", "senior", "reason1", "reason2"
                ),
            )
            connection.commit()
            row = connection.execute("SELECT seniority_hint, relevance_reasons, rejection_reasons FROM job_openings;").fetchone()
            self.assertEqual(row, ("senior", "reason1", "reason2"))
        finally:
            connection.close()

if __name__ == "__main__":
    unittest.main()
