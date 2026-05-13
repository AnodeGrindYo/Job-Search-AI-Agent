"""Opt-in live integration tests for GitHub skills extraction.

These tests intentionally hit the public GitHub API. They are skipped by
default so the normal validation workflow stays deterministic and does not
depend on network availability or GitHub rate limits.
"""
from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path

from app.config import load_config
from app.db import bootstrap_from_config, connect_database
from app.github_skills.github_http import GitHubHTTP
from app.github_skills.miner import PortfolioMiner
from app.github_skills.persistence import get_github_repos, get_github_skills


RUN_LIVE = os.environ.get("FASTJOBCRAWLER_RUN_LIVE_GITHUB_TESTS") == "1"


class FixedFastapiGithubClient(GitHubHTTP):
    """Use real GitHub calls while keeping miner input deterministic."""

    def get_repos(self, *, max_repos=50, include_private=True):
        return [
            {
                "name": "fastapi",
                "full_name": "fastapi/fastapi",
                "owner": {"login": "fastapi"},
                "description": "FastAPI framework, high performance, easy to learn, fast to code",
                "stargazers_count": 0,
                "forks_count": 0,
                "topics": ["python", "fastapi"],
                "default_branch": "master",
                "pushed_at": None,
                "fork": False,
                "archived": False,
            }
        ][:max_repos]


@unittest.skipUnless(
    RUN_LIVE,
    "set FASTJOBCRAWLER_RUN_LIVE_GITHUB_TESTS=1 to run live GitHub API tests",
)
class TestGithubSkillsLiveIntegration(unittest.TestCase):
    def setUp(self):
        self._saved_db_path = os.environ.pop("FASTJOBCRAWLER_DB_PATH", None)
        self.root_dir = Path(tempfile.mkdtemp(prefix="fjc_test_github_live_")).resolve()
        config = load_config(self.root_dir)
        bootstrap_from_config(config)
        self.conn = connect_database(config.database.sqlite_path)

    def tearDown(self):
        self.conn.close()
        if self._saved_db_path is not None:
            os.environ["FASTJOBCRAWLER_DB_PATH"] = self._saved_db_path
        elif "FASTJOBCRAWLER_DB_PATH" in os.environ:
            del os.environ["FASTJOBCRAWLER_DB_PATH"]

    def test_public_github_http_smoke(self):
        gh = GitHubHTTP("fastapi")

        repos = gh.get_repos(max_repos=5, include_private=False)
        repo_names = {repo.get("name") for repo in repos}
        self.assertIn("fastapi", repo_names)

        languages = gh.get_repo_languages("fastapi", "fastapi")
        self.assertIn("Python", languages)
        self.assertGreater(languages["Python"], 0)

        readme = gh.get_repo_readme("fastapi", "fastapi", "master")
        self.assertIsNotNone(readme)
        self.assertIn("FastAPI", readme)

    def test_live_miner_extracts_and_persists_public_repo(self):
        miner = PortfolioMiner(
            "fastapi",
            "",
            max_repos=1,
            github_client=FixedFastapiGithubClient("fastapi"),
            concurrency=1,
        )

        result = miner.run_sync(self.conn)

        self.assertEqual(result["repo_count"], 1)
        self.assertGreater(result["skill_count"], 0)
        self.assertTrue(
            any(skill["skill"] in {"Python", "FastAPI"} for skill in result["skills"])
        )

        persisted_skills = get_github_skills(self.conn)
        persisted_repos = get_github_repos(self.conn)
        self.assertTrue(persisted_skills)
        self.assertEqual(persisted_repos[0]["repo_name"], "fastapi")


if __name__ == "__main__":
    unittest.main()

