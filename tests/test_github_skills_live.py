"""Opt-in live integration test for GitHub skills extraction.

This test intentionally hits the public GitHub API. It is skipped by
default so the normal validation workflow stays deterministic and does not
depend on network availability or GitHub rate limits.

The miner end-to-end flow (persistence, skill extraction, run_sync) is
covered without network by TestPortfolioMiner in test_github_skills_extraction.py.
"""
from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path

from app.config import load_config
from app.db import bootstrap_from_config, connect_database
from app.github_skills.github_http import GitHubHTTP


RUN_LIVE = os.environ.get("FASTJOBCRAWLER_RUN_LIVE_GITHUB_TESTS") == "1"


@unittest.skipUnless(
    RUN_LIVE,
    "set FASTJOBCRAWLER_RUN_LIVE_GITHUB_TESTS=1 to run live GitHub API tests",
)
class TestGithubSkillsLiveHTTP(unittest.TestCase):
    """Verify the real GitHub HTTP client reaches the public API correctly.
    Requires network access — legitimately opt-in."""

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


if __name__ == "__main__":
    unittest.main()

