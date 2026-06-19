"""CLI smoke tests for the github-skills command group (EVO-0069)."""

from __future__ import annotations

import io
import json
import shutil
import sqlite3
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

from app.cli.main import main
from app.config import load_config
from app.db import bootstrap_from_config, connect_database
from app.github_skills.config import DEFAULT_MAX_REPOS
from app.github_skills.persistence import upsert_github_skills


def _run_cli(*argv, root_dir: Path) -> tuple[int, str, str]:
    """Run the CLI with the given args and capture stdout/stderr."""
    out = io.StringIO()
    err = io.StringIO()
    with redirect_stdout(out), redirect_stderr(err):
        rc = main(["--root-dir", str(root_dir), *argv])
    return rc, out.getvalue(), err.getvalue()


class GithubSkillsCLISmokeTests(unittest.TestCase):
    def setUp(self) -> None:
        self.root_dir = Path(tempfile.mkdtemp(prefix="fjc_test_gs_cli_")).resolve()
        config = load_config(self.root_dir)
        bootstrap_from_config(config)
        self.connection = connect_database(config.database.sqlite_path)

    def tearDown(self) -> None:
        self.connection.close()
        shutil.rmtree(self.root_dir, ignore_errors=True)

    # ---------- show (empty DB) ----------

    def test_show_empty_db_returns_zero(self) -> None:
        rc, out, _err = _run_cli("github-skills", "show", root_dir=self.root_dir)
        self.assertEqual(rc, 0)
        payload = json.loads(out)
        self.assertEqual(payload["count"], 0)
        self.assertEqual(payload["skills"], [])

    def test_show_json_format_empty(self) -> None:
        rc, out, _err = _run_cli(
            "github-skills", "show", "--format", "json", root_dir=self.root_dir
        )
        self.assertEqual(rc, 0)
        payload = json.loads(out)
        self.assertIn("skills", payload)

    # ---------- show (with data) ----------

    def test_show_table_with_skills(self) -> None:
        upsert_github_skills(
            self.connection,
            [
                {"skill": "Python", "score": 0.9, "repo_count": 5, "category": "languages"},
                {"skill": "Docker", "score": 0.7, "repo_count": 3, "category": "infra"},
            ],
        )
        rc, out, _err = _run_cli("github-skills", "show", root_dir=self.root_dir)
        self.assertEqual(rc, 0)
        self.assertIn("Python", out)
        self.assertIn("Docker", out)

    def test_show_json_format_with_skills(self) -> None:
        upsert_github_skills(
            self.connection,
            [{"skill": "TypeScript", "score": 0.8, "repo_count": 2, "category": "languages"}],
        )
        rc, out, _err = _run_cli(
            "github-skills", "show", "--format", "json", root_dir=self.root_dir
        )
        self.assertEqual(rc, 0)
        payload = json.loads(out)
        self.assertEqual(payload["count"], 1)
        self.assertEqual(payload["skills"][0]["skill"], "TypeScript")

    # ---------- sync-profile ----------

    def test_sync_profile_with_explicit_username(self) -> None:
        rc, out, _err = _run_cli(
            "github-skills", "sync-profile", "--username", "octocat",
            root_dir=self.root_dir,
        )
        self.assertEqual(rc, 0)
        payload = json.loads(out)
        self.assertEqual(payload["github_username"], "octocat")
        self.assertTrue(payload["synced"])

    def test_sync_profile_no_username_returns_error(self) -> None:
        rc, _out, err = _run_cli("github-skills", "sync-profile", root_dir=self.root_dir)
        self.assertEqual(rc, 2)
        error_payload = json.loads(err)
        self.assertIn("error", error_payload)

    def test_sync_profile_idempotent(self) -> None:
        _run_cli(
            "github-skills", "sync-profile", "--username", "octocat",
            root_dir=self.root_dir,
        )
        rc, out, _err = _run_cli(
            "github-skills", "sync-profile", "--username", "octocat",
            root_dir=self.root_dir,
        )
        self.assertEqual(rc, 0)
        payload = json.loads(out)
        self.assertEqual(payload["github_username"], "octocat")

    # ---------- extract (mocked miner) ----------

    def test_extract_with_mocked_miner(self) -> None:
        mock_result = {
            "username": "octocat",
            "repo_count": 2,
            "skill_count": 3,
            "skills": [
                {"skill": "Python", "score": 0.9, "repo_count": 2,
                 "evidence_json": None, "category": "languages"},
            ],
            "repos": [],
        }

        def fake_run_sync(_self, connection=None):
            self.assertEqual(_self.max_repos, DEFAULT_MAX_REPOS)
            return mock_result

        with patch("app.github_skills.miner.PortfolioMiner.run_sync", fake_run_sync):
            rc, out, _err = _run_cli(
                "github-skills", "extract", "--username", "octocat",
                root_dir=self.root_dir,
            )
        self.assertEqual(rc, 0)
        payload = json.loads(out)
        self.assertEqual(payload["username"], "octocat")
        self.assertEqual(payload["repo_count"], 2)
        self.assertEqual(payload["skill_count"], 3)

    def test_extract_forwards_explicit_max_repos_to_miner(self) -> None:
        mock_result = {
            "username": "octocat",
            "repo_count": 125,
            "skill_count": 3,
            "skills": [],
            "repos": [],
        }

        def fake_run_sync(_self, connection=None):
            self.assertEqual(_self.max_repos, 125)
            return mock_result

        with patch("app.github_skills.miner.PortfolioMiner.run_sync", fake_run_sync):
            rc, out, _err = _run_cli(
                "github-skills",
                "extract",
                "--username",
                "octocat",
                "--max-repos",
                "125",
                root_dir=self.root_dir,
            )

        self.assertEqual(rc, 0)
        self.assertEqual(json.loads(out)["repo_count"], 125)

    def test_extract_no_username_no_profile_returns_error(self) -> None:
        rc, _out, err = _run_cli("github-skills", "extract", root_dir=self.root_dir)
        self.assertEqual(rc, 2)
        error_payload = json.loads(err)
        self.assertIn("error", error_payload)

    def test_extract_uses_profile_username_when_no_flag(self) -> None:
        # First sync a username into profile
        _run_cli(
            "github-skills", "sync-profile", "--username", "octocat",
            root_dir=self.root_dir,
        )

        mock_result = {
            "username": "octocat",
            "repo_count": 1,
            "skill_count": 1,
            "skills": [],
            "repos": [],
        }

        def fake_run_sync(_self, connection=None):
            return mock_result

        with patch("app.github_skills.miner.PortfolioMiner.run_sync", fake_run_sync):
            rc, out, _err = _run_cli(
                "github-skills", "extract",
                root_dir=self.root_dir,
            )
        self.assertEqual(rc, 0)
        payload = json.loads(out)
        self.assertEqual(payload["username"], "octocat")


if __name__ == "__main__":
    unittest.main()
