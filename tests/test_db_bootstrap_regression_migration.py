from __future__ import annotations

import os
import shutil
import sqlite3
import unittest
from pathlib import Path

from app.db import bootstrap_database, connect_database
from app.db.bootstrap import load_schema_sql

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

    def test_bootstrap_creates_api_idempotency_records_table(self):
        bootstrap_database(self.sqlite_path)
        connection = sqlite3.connect(self.sqlite_path)
        try:
            tables = {
                row[0]
                for row in connection.execute(
                    """
                    SELECT name
                    FROM sqlite_master
                    WHERE type = 'table';
                    """
                ).fetchall()
            }
            self.assertIn("api_idempotency_records", tables)
            columns = {
                row[1]
                for row in connection.execute(
                    "PRAGMA table_info(api_idempotency_records);"
                ).fetchall()
            }
            self.assertIn("payload_hash", columns)
            self.assertIn("response_json", columns)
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

    def test_bootstrap_migrates_legacy_source_candidate_classification_vocabulary(self):
        """Old llm_geography/llm_job_domain values must migrate onto the new
        neutral llm_geographic_scope/llm_geographic_focus/llm_resource_focus
        columns (INIT-0154-E), and the migration must be idempotent."""
        sqlite_path = self.root_dir / "legacy_source_candidates.sqlite3"
        connection = sqlite3.connect(sqlite_path)
        try:
            # Mirrors the real source_candidates table at schema version 32:
            # has the deprecated llm_geography/llm_job_domain columns and every
            # other previously-additive column, but lacks the new neutral
            # llm_geographic_scope/llm_geographic_focus/llm_resource_focus
            # columns introduced by INIT-0154-E.
            connection.execute(
                """
                CREATE TABLE source_candidates (
                    id INTEGER PRIMARY KEY,
                    discovered_url TEXT NOT NULL,
                    dedupe_key TEXT NOT NULL,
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
                    remote_friendly_hint INTEGER CHECK(remote_friendly_hint IS NULL OR remote_friendly_hint IN (0, 1)),
                    confidence_score REAL,
                    is_promotable INTEGER NOT NULL DEFAULT 0 CHECK(is_promotable IN (0, 1)),
                    promotion_reason TEXT,
                    rejection_reason TEXT,
                    promoted_source_id INTEGER,
                    first_seen_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    last_seen_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    duplicate_of_candidate_id INTEGER,
                    duplicate_of_source_id INTEGER,
                    duplicate_match_method TEXT,
                    duplicate_match_score REAL,
                    discovery_session_id TEXT,
                    review_status TEXT NOT NULL DEFAULT 'pending',
                    review_notes TEXT,
                    reviewed_at TEXT,
                    llm_score REAL,
                    llm_reasoning TEXT,
                    llm_site_type TEXT,
                    llm_geography TEXT,
                    llm_job_domain TEXT,
                    llm_assessed_at TEXT,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                );
                """
            )
            connection.execute(
                """
                INSERT INTO source_candidates (id, discovered_url, dedupe_key, llm_geography, llm_job_domain)
                VALUES (1, 'https://jobs.toulouse.example/dev', 'jobs.toulouse.example/dev', 'toulouse', 'tech');
                """
            )
            connection.execute(
                """
                INSERT INTO source_candidates (id, discovered_url, dedupe_key, llm_geography, llm_job_domain)
                VALUES (2, 'https://jobs.example.com/all', 'jobs.example.com/all', 'france', 'general');
                """
            )
            connection.execute(
                """
                INSERT INTO source_candidates (id, discovered_url, dedupe_key, llm_geography, llm_job_domain)
                VALUES (3, 'https://example.com/unclassified', 'example.com/unclassified', NULL, NULL);
                """
            )
            connection.commit()
        finally:
            connection.close()

        bootstrap_database(sqlite_path)
        connection = connect_database(sqlite_path)
        try:
            columns = {
                row[1]
                for row in connection.execute("PRAGMA table_info(source_candidates);").fetchall()
            }
            for col in ("llm_geographic_scope", "llm_geographic_focus", "llm_resource_focus"):
                self.assertIn(col, columns)

            rows = {
                row[0]: row[1:]
                for row in connection.execute(
                    """
                    SELECT id, llm_geographic_scope, llm_geographic_focus, llm_resource_focus,
                           llm_geography, llm_job_domain
                    FROM source_candidates ORDER BY id;
                    """
                ).fetchall()
            }
            # old geography=toulouse / job_domain=tech -> city/Toulouse + profession_specific
            self.assertEqual(rows[1], ("city", "Toulouse", "profession_specific", "toulouse", "tech"))
            # old geography=france / job_domain=general -> country/France + general_job_board
            self.assertEqual(rows[2], ("country", "France", "general_job_board", "france", "general"))
            # rows with no legacy classification stay unclassified, not defaulted to a privileged value
            self.assertIsNone(rows[3][3])
            self.assertIsNone(rows[3][4])
            # deprecated columns are preserved for compatibility, not dropped
            self.assertEqual(rows[3][3], None)
        finally:
            connection.close()

        # Idempotency: running bootstrap again must not change already-migrated values
        bootstrap_database(sqlite_path)
        connection = connect_database(sqlite_path)
        try:
            row = connection.execute(
                "SELECT llm_geographic_scope, llm_geographic_focus, llm_resource_focus "
                "FROM source_candidates WHERE id = 1;"
            ).fetchone()
            self.assertEqual(row, ("city", "Toulouse", "profession_specific"))
        finally:
            connection.close()

    def test_bootstrap_scopes_legacy_github_extraction_tables_by_owner(self):
        connection = sqlite3.connect(self.sqlite_path)
        try:
            connection.execute(
                """
                CREATE TABLE github_skills (
                    id INTEGER PRIMARY KEY,
                    skill TEXT NOT NULL UNIQUE,
                    score REAL NOT NULL,
                    repo_count INTEGER NOT NULL DEFAULT 0,
                    evidence_json TEXT,
                    category TEXT,
                    extracted_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                );
                """
            )
            connection.execute(
                """
                CREATE TABLE github_repos (
                    id INTEGER PRIMARY KEY,
                    repo_name TEXT NOT NULL UNIQUE,
                    full_name TEXT,
                    description TEXT,
                    stars INTEGER DEFAULT 0,
                    forks INTEGER DEFAULT 0,
                    languages_json TEXT,
                    topics_json TEXT,
                    skills_json TEXT,
                    summary TEXT,
                    last_pushed_at TEXT,
                    is_fork INTEGER NOT NULL DEFAULT 0 CHECK (is_fork IN (0, 1)),
                    analyzed_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                );
                """
            )
            connection.execute(
                "INSERT INTO github_skills (skill, score) VALUES ('Python', 0.9);"
            )
            connection.execute(
                "INSERT INTO github_repos (repo_name, stars) VALUES ('shared', 3);"
            )
            connection.commit()
        finally:
            connection.close()

        bootstrap_database(self.sqlite_path)
        connection = connect_database(self.sqlite_path)
        try:
            skill_columns = {
                row[1]
                for row in connection.execute("PRAGMA table_info(github_skills);").fetchall()
            }
            repo_columns = {
                row[1]
                for row in connection.execute("PRAGMA table_info(github_repos);").fetchall()
            }
            self.assertIn("user_id", skill_columns)
            self.assertIn("user_id", repo_columns)
            self.assertEqual(
                connection.execute(
                    "SELECT user_id, skill FROM github_skills;"
                ).fetchone(),
                (1, "Python"),
            )
            self.assertEqual(
                connection.execute(
                    "SELECT user_id, repo_name FROM github_repos;"
                ).fetchone(),
                (1, "shared"),
            )
            connection.execute(
                """
                INSERT INTO users (id, email, display_name, status, is_admin)
                VALUES (2, 'github-owner@example.test', 'GitHub Owner', 'active', 0);
                """
            )
            connection.execute(
                "INSERT INTO github_skills (user_id, skill, score) VALUES (2, 'Python', 0.4);"
            )
            connection.execute(
                "INSERT INTO github_repos (user_id, repo_name) VALUES (2, 'shared');"
            )
            connection.commit()
        finally:
            connection.close()

    def test_bootstrap_scopes_legacy_interview_sessions_by_owner(self):
        sqlite_path = self.root_dir / "legacy_interview.sqlite3"
        connection = sqlite3.connect(sqlite_path)
        try:
            legacy_schema = load_schema_sql().replace(
                "    user_id INTEGER NOT NULL DEFAULT 1 REFERENCES users(id) ON DELETE CASCADE,\n"
                "    application_id INTEGER,\n"
                "    company_id INTEGER NOT NULL,\n",
                "    application_id INTEGER,\n"
                "    company_id INTEGER NOT NULL,\n",
                1,
            ).replace(
                "\nCREATE INDEX IF NOT EXISTS idx_interview_sessions_user_id\n"
                "ON interview_sessions(user_id);\n",
                "\n",
            )
            connection.executescript(legacy_schema)
            connection.execute(
                """
                INSERT INTO companies (
                    id, name, canonical_name, has_toulouse_presence,
                    spontaneous_application_possible
                ) VALUES (1, 'Interview Co', 'interview-co', 0, 0);
                """
            )
            connection.execute(
                "INSERT INTO interview_sessions (id, company_id) VALUES (1, 1);"
            )
            connection.commit()
        finally:
            connection.close()

        bootstrap_database(sqlite_path)
        connection = connect_database(sqlite_path)
        try:
            columns = {
                row[1]
                for row in connection.execute(
                    "PRAGMA table_info(interview_sessions);"
                ).fetchall()
            }
            self.assertIn("user_id", columns)
            self.assertEqual(
                connection.execute(
                    "SELECT user_id, company_id FROM interview_sessions;"
                ).fetchone(),
                (1, 1),
            )
            indexes = {
                row[1]
                for row in connection.execute(
                    "PRAGMA index_list(interview_sessions);"
                ).fetchall()
            }
            self.assertIn("idx_interview_sessions_user_id", indexes)
        finally:
            connection.close()

    def test_bootstrap_scopes_legacy_applications_by_owner(self):
        sqlite_path = self.root_dir / "legacy_applications.sqlite3"
        connection = sqlite3.connect(sqlite_path)
        try:
            legacy_schema = load_schema_sql().replace(
                "    user_id INTEGER NOT NULL DEFAULT 1 REFERENCES users(id) ON DELETE CASCADE,\n"
                "    company_id INTEGER NOT NULL,\n",
                "    company_id INTEGER NOT NULL,\n",
                1,
            ).replace(
                "\nCREATE INDEX IF NOT EXISTS idx_applications_user_id\n"
                "ON applications(user_id);\n",
                "\n",
            )
            connection.executescript(legacy_schema)
            connection.execute(
                """
                INSERT INTO companies (
                    id, name, canonical_name, has_toulouse_presence,
                    spontaneous_application_possible
                ) VALUES (1, 'Application Co', 'application-co', 0, 0);
                """
            )
            connection.execute(
                """
                INSERT INTO applications (
                    id, company_id, application_type, status
                ) VALUES (1, 1, 'spontaneous_application', 'draft');
                """
            )
            connection.commit()
        finally:
            connection.close()

        bootstrap_database(sqlite_path)
        connection = connect_database(sqlite_path)
        try:
            columns = {
                row[1]
                for row in connection.execute("PRAGMA table_info(applications);").fetchall()
            }
            self.assertIn("user_id", columns)
            self.assertEqual(
                connection.execute(
                    "SELECT user_id, company_id FROM applications;"
                ).fetchone(),
                (1, 1),
            )
            indexes = {
                row[1]
                for row in connection.execute(
                    "PRAGMA index_list(applications);"
                ).fetchall()
            }
            self.assertIn("idx_applications_user_id", indexes)
        finally:
            connection.close()

    def test_bootstrap_scopes_legacy_learning_feedback_by_owner(self):
        sqlite_path = self.root_dir / "legacy_learning_feedback.sqlite3"
        connection = sqlite3.connect(sqlite_path)
        try:
            legacy_schema = load_schema_sql().replace(
                "CREATE TABLE IF NOT EXISTS learning_feedback (\n"
                "    id INTEGER PRIMARY KEY,\n"
                "    user_id INTEGER NOT NULL DEFAULT 1 REFERENCES users(id) ON DELETE CASCADE,\n",
                "CREATE TABLE IF NOT EXISTS learning_feedback (\n"
                "    id INTEGER PRIMARY KEY,\n",
                1,
            ).replace(
                "\nCREATE INDEX IF NOT EXISTS idx_learning_feedback_user_id\n"
                "ON learning_feedback(user_id);\n",
                "\n",
                1,
            )
            connection.executescript(legacy_schema)
            connection.execute(
                """
                INSERT INTO companies (
                    id, name, canonical_name, has_toulouse_presence,
                    spontaneous_application_possible
                ) VALUES (1, 'Learning Co', 'learning-co', 0, 0);
                """
            )
            connection.execute(
                """
                INSERT INTO users (id, email, display_name, status, is_admin)
                VALUES (1, 'local@dev', 'Local Dev User', 'active', 1);
                """
            )
            connection.execute(
                """
                INSERT INTO applications (
                    id, user_id, company_id, application_type, status
                ) VALUES (1, 1, 1, 'spontaneous_application', 'draft');
                """
            )
            connection.execute(
                """
                INSERT INTO learning_feedback (
                    id, application_id, company_id, outcome
                ) VALUES (1, 1, 1, 'reply');
                """
            )
            connection.commit()
        finally:
            connection.close()

        bootstrap_database(sqlite_path)
        connection = connect_database(sqlite_path)
        try:
            columns = {
                row[1]
                for row in connection.execute(
                    "PRAGMA table_info(learning_feedback);"
                ).fetchall()
            }
            self.assertIn("user_id", columns)
            self.assertEqual(
                connection.execute(
                    "SELECT user_id, application_id, outcome FROM learning_feedback;"
                ).fetchone(),
                (1, 1, "reply"),
            )
            indexes = {
                row[1]
                for row in connection.execute(
                    "PRAGMA index_list(learning_feedback);"
                ).fetchall()
            }
            self.assertIn("idx_learning_feedback_user_id", indexes)
        finally:
            connection.close()

    def test_bootstrap_scopes_legacy_workflow_runs_by_owner(self):
        sqlite_path = self.root_dir / "legacy_workflow_runs.sqlite3"
        connection = sqlite3.connect(sqlite_path)
        try:
            legacy_schema = load_schema_sql().replace(
                "CREATE TABLE IF NOT EXISTS workflow_runs (\n"
                "    id INTEGER PRIMARY KEY,\n"
                "    user_id INTEGER NOT NULL DEFAULT 1 REFERENCES users(id) ON DELETE CASCADE,\n",
                "CREATE TABLE IF NOT EXISTS workflow_runs (\n"
                "    id INTEGER PRIMARY KEY,\n",
                1,
            )
            legacy_schema = legacy_schema.replace(
                "\nCREATE INDEX IF NOT EXISTS idx_workflow_runs_user_status\n"
                "ON workflow_runs(user_id, status);\n",
                "\n",
            ).replace(
                "\nCREATE INDEX IF NOT EXISTS idx_workflow_runs_workspace\n"
                "ON workflow_runs(user_id, workspace_id);\n",
                "\n",
            )
            connection.executescript(legacy_schema)
            connection.execute(
                """
                INSERT INTO workflow_runs (
                    id, workflow_name, status, triggered_by, dry_run
                ) VALUES (1, 'legacy-worker', 'ok', 'cli', 0);
                """
            )
            connection.execute(
                """
                INSERT INTO workflow_run_steps (
                    id, workflow_run_id, step_name, status
                ) VALUES (1, 1, 'legacy-step', 'ok');
                """
            )
            connection.commit()
        finally:
            connection.close()

        bootstrap_database(sqlite_path)
        connection = connect_database(sqlite_path)
        try:
            columns = {
                row[1]
                for row in connection.execute("PRAGMA table_info(workflow_runs);").fetchall()
            }
            self.assertIn("user_id", columns)
            self.assertEqual(
                connection.execute(
                    "SELECT user_id, workflow_name FROM workflow_runs;"
                ).fetchone(),
                (1, "legacy-worker"),
            )
            self.assertEqual(
                connection.execute(
                    """
                    SELECT s.step_name
                    FROM workflow_run_steps s
                    JOIN workflow_runs wr ON wr.id = s.workflow_run_id
                    WHERE wr.user_id = 1;
                    """
                ).fetchone(),
                ("legacy-step",),
            )
            indexes = {
                row[1]
                for row in connection.execute("PRAGMA index_list(workflow_runs);").fetchall()
            }
            self.assertIn("idx_workflow_runs_user_id", indexes)
        finally:
            connection.close()

    def test_bootstrap_scopes_legacy_clarification_tasks_by_owner(self):
        sqlite_path = self.root_dir / "legacy_clarification_tasks.sqlite3"
        connection = sqlite3.connect(sqlite_path)
        try:
            legacy_schema = load_schema_sql().replace(
                "CREATE TABLE IF NOT EXISTS application_clarification_tasks (\n"
                "    id INTEGER PRIMARY KEY,\n"
                "    user_id INTEGER NOT NULL DEFAULT 1,\n"
                "    clarification_key TEXT NOT NULL,\n",
                "CREATE TABLE IF NOT EXISTS application_clarification_tasks (\n"
                "    id INTEGER PRIMARY KEY,\n"
                "    clarification_key TEXT NOT NULL UNIQUE,\n",
                1,
            )
            connection.executescript(legacy_schema)
            connection.execute(
                """
                INSERT INTO application_clarification_tasks (
                    id, clarification_key, question, target_field, reason,
                    application_ids_json, blocker_count, reusable, sensitive, status
                ) VALUES (
                    1, 'missing_linkedin', 'LinkedIn?', 'profile.linkedin_url',
                    'missing_linkedin', '[1]', 1, 1, 0, 'open'
                );
                """
            )
            connection.commit()
        finally:
            connection.close()

        bootstrap_database(sqlite_path)
        connection = connect_database(sqlite_path)
        try:
            columns = {
                row[1]
                for row in connection.execute(
                    "PRAGMA table_info(application_clarification_tasks);"
                ).fetchall()
            }
            self.assertIn("user_id", columns)
            self.assertEqual(
                connection.execute(
                    """
                    SELECT user_id, clarification_key, application_ids_json
                    FROM application_clarification_tasks;
                    """
                ).fetchone(),
                (1, "missing_linkedin", "[1]"),
            )
            indexes = {
                row[1]
                for row in connection.execute(
                    "PRAGMA index_list(application_clarification_tasks);"
                ).fetchall()
            }
            self.assertIn("idx_application_clarification_tasks_user_key", indexes)
            self.assertIn("idx_application_clarification_tasks_user_id", indexes)
            connection.execute(
                """
                INSERT INTO users (id, email, display_name, status, is_admin)
                VALUES (2, 'clarification-owner@example.test', 'Clarification Owner', 'active', 0);
                """
            )
            connection.execute(
                """
                INSERT INTO application_clarification_tasks (
                    user_id, clarification_key, question, target_field, reason,
                    application_ids_json
                ) VALUES (
                    2, 'missing_linkedin', 'LinkedIn?', 'profile.linkedin_url',
                    'missing_linkedin', '[]'
                );
                """
            )
            connection.commit()
        finally:
            connection.close()

if __name__ == "__main__":
    unittest.main()
