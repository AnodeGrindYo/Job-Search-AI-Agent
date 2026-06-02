"""Unit tests for github_skills persistence module (EVO-0066)."""

from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path

from app.config import load_config
from app.db import bootstrap_from_config, connect_database
from app.db.persistence.users import create_user
from app.github_skills.persistence import (
    get_github_extraction_status,
    get_github_repos,
    get_github_skills,
    upsert_github_repos,
    upsert_github_skills,
)


class TestGithubSkillsPersistence(unittest.TestCase):
    def setUp(self):
        self._saved_db_path = os.environ.pop("FASTJOBCRAWLER_DB_PATH", None)
        self.root_dir = Path(
            tempfile.mkdtemp(prefix="fjc_test_github_skills_")
        ).resolve()
        config = load_config(self.root_dir)
        self.sqlite_path = config.database.sqlite_path
        bootstrap_from_config(config)
        self.conn = connect_database(self.sqlite_path)
        create_user(self.conn, "github-owner-two@example.test", "GitHub Owner Two")
        self.conn.commit()

    def tearDown(self):
        self.conn.close()
        if self._saved_db_path is not None:
            os.environ["FASTJOBCRAWLER_DB_PATH"] = self._saved_db_path
        elif "FASTJOBCRAWLER_DB_PATH" in os.environ:
            del os.environ["FASTJOBCRAWLER_DB_PATH"]

    # --- github_skills ---

    def test_get_github_skills_empty(self):
        result = get_github_skills(self.conn)
        self.assertEqual(result, [])

    def test_upsert_github_skills_inserts(self):
        upsert_github_skills(
            self.conn,
            [
                {"skill": "Python", "score": 0.95, "repo_count": 5, "category": "backend"},
                {"skill": "Docker", "score": 0.80, "repo_count": 3},
            ],
        )
        rows = get_github_skills(self.conn)
        self.assertEqual(len(rows), 2)
        # Ordered by score descending
        self.assertEqual(rows[0]["skill"], "Python")
        self.assertEqual(rows[0]["user_id"], 1)
        self.assertAlmostEqual(rows[0]["score"], 0.95)
        self.assertEqual(rows[0]["repo_count"], 5)
        self.assertEqual(rows[0]["category"], "backend")
        self.assertIsNone(rows[0]["evidence_json"])
        self.assertEqual(rows[1]["skill"], "Docker")

    def test_upsert_github_skills_updates_existing(self):
        upsert_github_skills(self.conn, [{"skill": "Python", "score": 0.70}])
        upsert_github_skills(
            self.conn,
            [{"skill": "Python", "score": 0.95, "repo_count": 7, "category": "backend"}],
        )
        rows = get_github_skills(self.conn)
        self.assertEqual(len(rows), 1)
        self.assertAlmostEqual(rows[0]["score"], 0.95)
        self.assertEqual(rows[0]["repo_count"], 7)
        self.assertEqual(rows[0]["category"], "backend")

    def test_upsert_github_skills_evidence_json(self):
        upsert_github_skills(
            self.conn,
            [{"skill": "Rust", "score": 0.60, "evidence_json": '["repo1","repo2"]'}],
        )
        rows = get_github_skills(self.conn)
        self.assertEqual(rows[0]["evidence_json"], '["repo1","repo2"]')

    def test_github_skills_are_scoped_by_user(self):
        upsert_github_skills(self.conn, [{"skill": "Python", "score": 0.95}], user_id=1)
        upsert_github_skills(self.conn, [{"skill": "Python", "score": 0.40}], user_id=2)

        user_one_rows = get_github_skills(self.conn, user_id=1)
        user_two_rows = get_github_skills(self.conn, user_id=2)

        self.assertEqual(len(user_one_rows), 1)
        self.assertEqual(len(user_two_rows), 1)
        self.assertEqual(user_one_rows[0]["user_id"], 1)
        self.assertEqual(user_two_rows[0]["user_id"], 2)
        self.assertAlmostEqual(user_one_rows[0]["score"], 0.95)
        self.assertAlmostEqual(user_two_rows[0]["score"], 0.40)

    # --- github_repos ---

    def test_get_github_repos_empty(self):
        result = get_github_repos(self.conn)
        self.assertEqual(result, [])

    def test_upsert_github_repos_inserts(self):
        upsert_github_repos(
            self.conn,
            [
                {
                    "repo_name": "my-app",
                    "full_name": "user/my-app",
                    "description": "A cool app",
                    "stars": 42,
                    "forks": 3,
                    "is_fork": 0,
                },
                {
                    "repo_name": "fork-of-thing",
                    "is_fork": 1,
                    "stars": 0,
                },
            ],
        )
        rows = get_github_repos(self.conn)
        self.assertEqual(len(rows), 2)
        # Ordered by stars descending
        self.assertEqual(rows[0]["repo_name"], "my-app")
        self.assertEqual(rows[0]["user_id"], 1)
        self.assertEqual(rows[0]["stars"], 42)
        self.assertEqual(rows[0]["full_name"], "user/my-app")
        self.assertFalse(rows[0]["is_fork"])
        self.assertTrue(rows[1]["is_fork"])

    def test_upsert_github_repos_updates_existing(self):
        upsert_github_repos(self.conn, [{"repo_name": "my-app", "stars": 10}])
        upsert_github_repos(
            self.conn,
            [{"repo_name": "my-app", "stars": 55, "description": "Updated desc"}],
        )
        rows = get_github_repos(self.conn)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["stars"], 55)
        self.assertEqual(rows[0]["description"], "Updated desc")

    def test_upsert_github_repos_optional_json_fields(self):
        upsert_github_repos(
            self.conn,
            [
                {
                    "repo_name": "ml-tools",
                    "languages_json": '{"Python": 8000, "Shell": 400}',
                    "topics_json": '["machine-learning","python"]',
                    "skills_json": '["Python","pandas"]',
                }
            ],
        )
        rows = get_github_repos(self.conn)
        self.assertEqual(rows[0]["languages_json"], '{"Python": 8000, "Shell": 400}')
        self.assertEqual(rows[0]["topics_json"], '["machine-learning","python"]')

    def test_github_repos_are_scoped_by_user(self):
        upsert_github_repos(self.conn, [{"repo_name": "shared", "stars": 10}], user_id=1)
        upsert_github_repos(self.conn, [{"repo_name": "shared", "stars": 3}], user_id=2)

        user_one_rows = get_github_repos(self.conn, user_id=1)
        user_two_rows = get_github_repos(self.conn, user_id=2)

        self.assertEqual(len(user_one_rows), 1)
        self.assertEqual(len(user_two_rows), 1)
        self.assertEqual(user_one_rows[0]["user_id"], 1)
        self.assertEqual(user_two_rows[0]["user_id"], 2)
        self.assertEqual(user_one_rows[0]["stars"], 10)
        self.assertEqual(user_two_rows[0]["stars"], 3)

    # --- extraction status ---

    def test_get_github_extraction_status_empty(self):
        status = get_github_extraction_status(self.conn)
        self.assertEqual(status["skill_count"], 0)
        self.assertEqual(status["repo_count"], 0)
        self.assertIsNone(status["last_run"])

    def test_get_github_extraction_status_with_data(self):
        upsert_github_skills(
            self.conn,
            [
                {"skill": "Python", "score": 0.9},
                {"skill": "SQL", "score": 0.7},
            ],
        )
        upsert_github_repos(
            self.conn,
            [
                {"repo_name": "repo-a"},
                {"repo_name": "repo-b"},
                {"repo_name": "repo-c"},
            ],
        )
        status = get_github_extraction_status(self.conn)
        self.assertEqual(status["skill_count"], 2)
        self.assertEqual(status["repo_count"], 3)
        self.assertIsNotNone(status["last_run"])

    def test_get_github_extraction_status_is_scoped_by_user(self):
        upsert_github_skills(self.conn, [{"skill": "Python", "score": 0.9}], user_id=1)
        upsert_github_skills(self.conn, [{"skill": "Rust", "score": 0.8}], user_id=2)
        upsert_github_repos(self.conn, [{"repo_name": "repo-a"}], user_id=1)
        upsert_github_repos(
            self.conn,
            [{"repo_name": "repo-b"}, {"repo_name": "repo-c"}],
            user_id=2,
        )

        user_one_status = get_github_extraction_status(self.conn, user_id=1)
        user_two_status = get_github_extraction_status(self.conn, user_id=2)

        self.assertEqual(user_one_status["skill_count"], 1)
        self.assertEqual(user_one_status["repo_count"], 1)
        self.assertEqual(user_two_status["skill_count"], 1)
        self.assertEqual(user_two_status["repo_count"], 2)


if __name__ == "__main__":
    unittest.main()
