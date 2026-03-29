from __future__ import annotations

import shutil
import sqlite3
import unittest
from pathlib import Path

from app.db import bootstrap_database


EXPECTED_TABLES = {
    "application_targets",
    "applications",
    "companies",
    "company_intelligence",
    "execution_logs",
    "job_openings",
    "sources_registry",
}


def make_root(name: str) -> Path:
    root_dir = Path(".test-work") / name
    if root_dir.exists():
        shutil.rmtree(root_dir, ignore_errors=True)
    root_dir.mkdir(parents=True, exist_ok=True)
    return root_dir.resolve()


class DatabaseBootstrapTests(unittest.TestCase):
    def test_bootstrap_database_creates_expected_tables(self) -> None:
        root_dir = make_root("db-bootstrap")

        try:
            sqlite_path = bootstrap_database(root_dir / "foundation.sqlite3")

            with sqlite3.connect(sqlite_path) as connection:
                rows = connection.execute(
                    "SELECT name FROM sqlite_master WHERE type = 'table';"
                ).fetchall()

            table_names = {row[0] for row in rows}
            self.assertTrue(EXPECTED_TABLES.issubset(table_names))
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
