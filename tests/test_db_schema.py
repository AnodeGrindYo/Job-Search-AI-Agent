from __future__ import annotations

import shutil
import sqlite3
import unittest
from pathlib import Path

from app.db import bootstrap_database, connect_database
from app.db.bootstrap import REQUIRED_TABLE_COLUMNS, SCHEMA_VERSION


def make_root(name: str) -> Path:
    root_dir = Path(".test-work") / name
    if root_dir.exists():
        shutil.rmtree(root_dir, ignore_errors=True)
    root_dir.mkdir(parents=True, exist_ok=True)
    return root_dir.resolve()


def read_table_columns(connection: sqlite3.Connection, table_name: str) -> set[str]:
    rows = connection.execute(f"PRAGMA table_info({table_name});").fetchall()
    return {row[1] for row in rows}


class DatabaseSchemaTests(unittest.TestCase):
    def test_bootstrap_creates_project_aligned_schema_and_is_idempotent(self) -> None:
        root_dir = make_root("db-schema-foundation")

        try:
            sqlite_path = root_dir / "foundation.sqlite3"
            first_path = bootstrap_database(sqlite_path)
            second_path = bootstrap_database(sqlite_path)

            self.assertEqual(first_path, second_path)

            connection = sqlite3.connect(sqlite_path)
            try:
                user_version = connection.execute("PRAGMA user_version;").fetchone()[0]
                table_names = {
                    row[0]
                    for row in connection.execute(
                        "SELECT name FROM sqlite_master WHERE type = 'table';"
                    ).fetchall()
                }

                self.assertEqual(user_version, SCHEMA_VERSION)
                self.assertTrue(set(REQUIRED_TABLE_COLUMNS).issubset(table_names))

                for table_name, required_columns in REQUIRED_TABLE_COLUMNS.items():
                    self.assertTrue(
                        set(required_columns).issubset(
                            read_table_columns(connection, table_name)
                        ),
                        table_name,
                    )
            finally:
                connection.close()
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_bootstrap_supports_minimal_write_read_flow(self) -> None:
        root_dir = make_root("db-schema-write-read")

        try:
            sqlite_path = bootstrap_database(root_dir / "foundation.sqlite3")

            connection = connect_database(sqlite_path)
            try:
                source_id = connection.execute(
                    """
                    INSERT INTO sources_registry (source_name, root_url, source_type)
                    VALUES (?, ?, ?);
                    """,
                    ("France Travail", "https://example.test/jobs", "job_board"),
                ).lastrowid
                company_id = connection.execute(
                    """
                    INSERT INTO companies (
                        name,
                        canonical_name,
                        domain,
                        company_type,
                        headquarters_city,
                        has_toulouse_presence
                    )
                    VALUES (?, ?, ?, ?, ?, ?);
                    """,
                    (
                        "Example Software",
                        "example-software",
                        "example.test",
                        "software_company",
                        "Toulouse",
                        1,
                    ),
                ).lastrowid
                job_opening_id = connection.execute(
                    """
                    INSERT INTO job_openings (
                        company_id,
                        source_id,
                        raw_title,
                        normalized_title,
                        normalized_location,
                        remote_type,
                        posting_url
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?);
                    """,
                    (
                        company_id,
                        source_id,
                        "Python AI Engineer",
                        "python ai engineer",
                        "Toulouse",
                        "hybrid",
                        "https://example.test/jobs/1",
                    ),
                ).lastrowid
                connection.execute(
                    """
                    UPDATE job_openings
                    SET description_text = ?, description_source = ?
                    WHERE id = ?;
                    """,
                    (
                        "Python AI Engineer role focused on automation, APIs, and local-first workflows.",
                        "single_job_llm",
                        job_opening_id,
                    ),
                )
                application_target_id = connection.execute(
                    """
                    INSERT INTO application_targets (
                        company_id,
                        job_opening_id,
                        apply_type,
                        apply_url,
                        contact_email,
                        contact_name
                    )
                    VALUES (?, ?, ?, ?, ?, ?);
                    """,
                    (
                        company_id,
                        job_opening_id,
                        "ats",
                        "https://example.test/apply/1",
                        "jobs@example.test",
                        "Hiring Team",
                    ),
                ).lastrowid
                connection.execute(
                    """
                    INSERT INTO company_intelligence (
                        company_id,
                        summary_short,
                        technical_signals,
                        software_signals,
                        hiring_signals,
                        why_relevant_for_user
                    )
                    VALUES (?, ?, ?, ?, ?, ?);
                    """,
                    (
                        company_id,
                        "Software company with Python hiring signals.",
                        "Python, APIs, cloud",
                        "Backend platform team",
                        "Active careers page",
                        "Strong fit for Python and automation work.",
                    ),
                )
                application_id = connection.execute(
                    """
                    INSERT INTO applications (
                        company_id,
                        job_opening_id,
                        application_target_id,
                        applied_at,
                        application_type,
                        status,
                        contact_used
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?);
                    """,
                    (
                        company_id,
                        job_opening_id,
                        application_target_id,
                        "2026-03-29T12:00:00Z",
                        "job_opening",
                        "submitted",
                        "jobs@example.test",
                    ),
                ).lastrowid
                execution_log_id = connection.execute(
                    """
                    INSERT INTO execution_logs (
                        run_type,
                        finished_at,
                        sources_checked,
                        companies_added,
                        jobs_added,
                        companies_updated,
                        errors_count,
                        summary,
                        status
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?);
                    """,
                    (
                        "bootstrap-smoke",
                        "2026-03-29T12:01:00Z",
                        1,
                        1,
                        1,
                        0,
                        0,
                        "Inserted a minimal local-first persistence sample.",
                        "completed",
                    ),
                ).lastrowid
                connection.commit()

                summary_row = connection.execute(
                    """
                    SELECT
                        c.name,
                        jo.raw_title,
                        at.apply_type,
                        a.status,
                        el.summary
                    FROM applications AS a
                    JOIN companies AS c ON c.id = a.company_id
                    JOIN job_openings AS jo ON jo.id = a.job_opening_id
                    JOIN application_targets AS at ON at.id = a.application_target_id
                    JOIN execution_logs AS el ON el.id = ?
                    WHERE a.id = ?;
                    """,
                    (execution_log_id, application_id),
                ).fetchone()

                self.assertEqual(
                    summary_row,
                    (
                        "Example Software",
                        "Python AI Engineer",
                        "ats",
                        "submitted",
                        "Inserted a minimal local-first persistence sample.",
                    ),
                )
            finally:
                connection.close()
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_bootstrap_rejects_incompatible_existing_managed_tables(self) -> None:
        root_dir = make_root("db-schema-incompatible")

        try:
            sqlite_path = root_dir / "foundation.sqlite3"
            sqlite_path.parent.mkdir(parents=True, exist_ok=True)

            connection = sqlite3.connect(sqlite_path)
            try:
                connection.execute(
                    """
                    CREATE TABLE companies (
                        id INTEGER PRIMARY KEY,
                        name TEXT NOT NULL,
                        canonical_name TEXT NOT NULL
                    );
                    """
                )
                connection.commit()
            finally:
                connection.close()

            with self.assertRaisesRegex(RuntimeError, "companies"):
                bootstrap_database(sqlite_path)

            connection = sqlite3.connect(sqlite_path)
            try:
                table_names = {
                    row[0]
                    for row in connection.execute(
                        "SELECT name FROM sqlite_master WHERE type = 'table';"
                    ).fetchall()
                }
            finally:
                connection.close()

            self.assertEqual(table_names, {"companies"})
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_bootstrap_adds_missing_opening_description_columns_additively(self) -> None:
        root_dir = make_root("db-schema-opening-description-migration")

        try:
            sqlite_path = root_dir / "foundation.sqlite3"
            sqlite_path.parent.mkdir(parents=True, exist_ok=True)

            connection = sqlite3.connect(sqlite_path)
            try:
                connection.execute(
                    """
                    CREATE TABLE job_openings (
                        id INTEGER PRIMARY KEY,
                        company_id INTEGER NOT NULL,
                        source_id INTEGER,
                        raw_title TEXT NOT NULL,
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
                        status TEXT NOT NULL DEFAULT 'discovered',
                        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                        updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                    );
                    """
                )
                connection.commit()
            finally:
                connection.close()

            bootstrap_database(sqlite_path)

            connection = sqlite3.connect(sqlite_path)
            try:
                columns = read_table_columns(connection, "job_openings")
                self.assertIn("description_text", columns)
                self.assertIn("description_source", columns)
                user_version = connection.execute("PRAGMA user_version;").fetchone()[0]
                self.assertEqual(user_version, SCHEMA_VERSION)
            finally:
                connection.close()
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
