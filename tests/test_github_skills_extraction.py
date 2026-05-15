"""Unit tests for GitHub skills extraction modules (EVO-0067)."""
from __future__ import annotations

import base64
import json
import os
import tempfile
import unittest
import urllib.error
from pathlib import Path
from unittest.mock import patch

from app.config import load_config
from app.db import bootstrap_from_config, connect_database
from app.github_skills.analyzer import RepoAnalyzer
from app.github_skills.evidence import SkillIndex
from app.github_skills.github_http import GitHubHTTP, GitHubHTTPError
from app.github_skills.miner import PortfolioMiner
from app.github_skills.persistence import get_github_repos, get_github_skills
from app.github_skills.rules import SkillRules


class FakeGithubClient:
    def __init__(self):
        self.repos = [
            {
                "name": "fastapi-ml-platform",
                "full_name": "alice/fastapi-ml-platform",
                "owner": {"login": "alice"},
                "description": "FastAPI machine learning service with Docker",
                "stargazers_count": 10,
                "forks_count": 2,
                "topics": ["fastapi", "machine-learning"],
                "default_branch": "main",
                "pushed_at": "2026-05-01T00:00:00Z",
                "fork": False,
                "archived": False,
            }
        ]
        self.files = {
            "requirements.txt": "fastapi\npandas\nscikit-learn\n",
            "package.json": json.dumps({"dependencies": {"react": "^18.0.0"}}),
            "notebooks/demo.ipynb": json.dumps(
                {"cells": [{"source": ["import pandas as pd\nfrom sklearn import svm\n"]}]}
            ),
            "README.md": "This FastAPI project uses Docker and Kubernetes for ML workflows.",
        }

    def get_repos(self, *, max_repos=50, include_private=True):
        return self.repos[:max_repos]

    def get_repo_languages(self, owner, repo):
        return {"Python": 9000, "JavaScript": 1000}

    def get_repo_tree(self, owner, repo, ref="HEAD"):
        return [
            "requirements.txt",
            "package.json",
            "Dockerfile",
            "notebooks/demo.ipynb",
            "README.md",
        ]

    def get_file(self, owner, repo, path, ref="HEAD"):
        return self.files.get(path)

    def get_repo_readme(self, owner, repo, ref="HEAD"):
        return self.files["README.md"]


class TestSkillEvidence(unittest.TestCase):
    def test_skill_index_deduplicates_and_caps_per_repo(self):
        index = SkillIndex()
        index.add("Python", "repo-a", 3.0, "same source", "languages")
        index.add("Python", "repo-a", 3.0, "same source", "languages")
        index.add("Python", "repo-a", 3.0, "other source", "readme")

        rows = index.aggregate()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["skill"], "Python")
        self.assertEqual(rows[0]["repo_count"], 1)
        self.assertAlmostEqual(rows[0]["score"], 5.0)
        self.assertEqual(len(rows[0]["evidence"]), 2)


class TestSkillRules(unittest.TestCase):
    def test_rules_include_expected_taxonomy_spots(self):
        self.assertEqual(SkillRules.PY_DEP_TO_SKILL["fastapi"], "FastAPI")
        self.assertEqual(SkillRules.JS_DEP_TO_SKILL["react"], "React")
        self.assertEqual(SkillRules.TOPIC_TO_SKILL["machine-learning"], "Machine Learning")
        self.assertEqual(SkillRules.map_language("Jupyter Notebook"), "Jupyter")
        taxonomy_size = (
            sum(len(skills) for skills in SkillRules.CATEGORIES.values())
            + len(SkillRules.PY_DEP_TO_SKILL)
            + len(SkillRules.JS_DEP_TO_SKILL)
            + len(SkillRules.TOPIC_TO_SKILL)
            + len(SkillRules.FILE_HINTS)
            + len(SkillRules.README_SKILL_PATTERNS)
        )
        self.assertGreaterEqual(taxonomy_size, 400)


class _FakeResponse:
    def __init__(self, payload, headers=None):
        self.payload = payload
        self.headers = headers or {}

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False

    def read(self):
        return json.dumps(self.payload).encode("utf-8")


class TestGitHubHTTP(unittest.TestCase):
    def test_get_repos_uses_bearer_token_and_public_fallback(self):
        calls = []

        def fake_urlopen(request, timeout):
            calls.append((request.full_url, request.headers))
            if len(calls) == 1:
                raise urllib.error.HTTPError(
                    request.full_url,
                    403,
                    "Forbidden",
                    {},
                    None,
                )
            return _FakeResponse([{"name": "public-repo"}])

        with patch("urllib.request.urlopen", fake_urlopen):
            repos = GitHubHTTP("alice", "secret").get_repos(max_repos=10)

        self.assertEqual(repos, [{"name": "public-repo"}])
        self.assertIn("/user/repos", calls[0][0])
        self.assertEqual(calls[0][1]["Authorization"], "Bearer secret")
        self.assertIn("/users/alice/repos", calls[1][0])

    def test_get_repo_readme_decodes_base64_content(self):
        content = base64.b64encode(b"# Hello").decode("ascii")

        def fake_urlopen(request, timeout):
            return _FakeResponse({"encoding": "base64", "content": content})

        with patch("urllib.request.urlopen", fake_urlopen):
            readme = GitHubHTTP("alice").get_repo_readme("alice", "repo")

        self.assertEqual(readme, "# Hello")

    def test_http_error_preserves_status_code(self):
        def fake_urlopen(request, timeout):
            raise urllib.error.HTTPError(request.full_url, 500, "Server Error", {}, None)

        with patch("urllib.request.urlopen", fake_urlopen):
            with self.assertRaises(GitHubHTTPError) as raised:
                GitHubHTTP("alice").get_repo_languages("alice", "repo")

        self.assertEqual(raised.exception.status_code, 500)


class TestRepoAnalyzer(unittest.IsolatedAsyncioTestCase):
    async def test_analyzer_populates_all_core_channels(self):
        gh = FakeGithubClient()
        analyzer = RepoAnalyzer(gh, "alice", gh.repos[0])

        index = await analyzer.analyze()
        skills = {row["skill"]: row for row in index.aggregate()}

        self.assertIn("Python", skills)
        self.assertIn("FastAPI", skills)
        self.assertIn("Docker", skills)
        self.assertIn("React", skills)
        self.assertIn("Pandas", skills)
        self.assertIn("Machine Learning", skills)
        channels = {
            evidence["channel"]
            for row in skills.values()
            for evidence in row["evidence"]
        }
        self.assertTrue(
            {
                "languages",
                "file_hints",
                "py_deps",
                "js_deps",
                "topics",
                "name_desc",
                "notebooks",
                "readme",
            }.issubset(channels)
        )

    async def test_llm_summary_channel_disabled_by_default(self):
        gh = FakeGithubClient()
        calls = []

        def fake_generate(**kwargs):
            calls.append(kwargs)
            return json.dumps({"summary": "Should not be called.", "skills": ["LLM"]})

        analyzer = RepoAnalyzer(
            gh,
            "alice",
            gh.repos[0],
            llm_generate_fn=fake_generate,
        )

        index = await analyzer.analyze()
        channels = {
            evidence["channel"]
            for row in index.aggregate()
            for evidence in row["evidence"]
        }

        self.assertEqual(calls, [])
        self.assertIsNone(analyzer.llm_summary)
        self.assertNotIn("llm_summary", channels)

    async def test_llm_summary_channel_adds_known_skills_and_summary(self):
        gh = FakeGithubClient()
        captured = {}

        def fake_generate(**kwargs):
            captured.update(kwargs)
            return json.dumps(
                {
                    "summary": "Backend API that exposes ML workflows with LLM features.",
                    "skills": ["LLM", "FastAPI", "Imaginary Skill"],
                }
            )

        analyzer = RepoAnalyzer(
            gh,
            "alice",
            gh.repos[0],
            use_llm=True,
            llm_generate_fn=fake_generate,
            llm_model="qwen3:test",
            llm_base_url="http://ollama.test",
            llm_timeout=4,
        )

        index = await analyzer.analyze()
        skills = {row["skill"]: row for row in index.aggregate()}
        channels = {
            evidence["channel"]
            for row in skills.values()
            for evidence in row["evidence"]
        }

        self.assertIn("Return only valid JSON", captured["prompt"])
        self.assertEqual(captured["model"], "qwen3:test")
        self.assertEqual(captured["base_url"], "http://ollama.test")
        self.assertEqual(captured["timeout"], 4)
        self.assertEqual(
            analyzer.llm_summary,
            "Backend API that exposes ML workflows with LLM features.",
        )
        self.assertIn("LLM", skills)
        self.assertIn("llm_summary", channels)
        self.assertNotIn("Imaginary Skill", skills)

    async def test_llm_summary_failure_degrades_gracefully(self):
        gh = FakeGithubClient()

        def fake_generate(**kwargs):
            raise TimeoutError("Ollama timeout")

        analyzer = RepoAnalyzer(
            gh,
            "alice",
            gh.repos[0],
            use_llm=True,
            llm_generate_fn=fake_generate,
        )

        index = await analyzer.analyze()
        channels = {
            evidence["channel"]
            for row in index.aggregate()
            for evidence in row["evidence"]
        }

        self.assertIsNone(analyzer.llm_summary)
        self.assertNotIn("llm_summary", channels)


class TestPortfolioMiner(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self._saved_db_path = os.environ.pop("FASTJOBCRAWLER_DB_PATH", None)
        self.root_dir = Path(tempfile.mkdtemp(prefix="fjc_test_github_miner_")).resolve()
        config = load_config(self.root_dir)
        bootstrap_from_config(config)
        self.conn = connect_database(config.database.sqlite_path)

    def tearDown(self):
        self.conn.close()
        if self._saved_db_path is not None:
            os.environ["FASTJOBCRAWLER_DB_PATH"] = self._saved_db_path
        elif "FASTJOBCRAWLER_DB_PATH" in os.environ:
            del os.environ["FASTJOBCRAWLER_DB_PATH"]

    async def test_miner_returns_structured_data_and_persists(self):
        miner = PortfolioMiner(
            "alice",
            "token",
            max_repos=5,
            github_client=FakeGithubClient(),
        )

        result = await miner.run(self.conn)

        self.assertEqual(result["username"], "alice")
        self.assertEqual(result["repo_count"], 1)
        self.assertGreaterEqual(result["skill_count"], 5)
        persisted_skills = get_github_skills(self.conn)
        persisted_repos = get_github_repos(self.conn)
        self.assertTrue(any(row["skill"] == "FastAPI" for row in persisted_skills))
        self.assertEqual(persisted_repos[0]["repo_name"], "fastapi-ml-platform")
        self.assertIn("Python", persisted_repos[0]["languages_json"])

    async def test_miner_can_persist_llm_repo_summary(self):
        def fake_generate(**kwargs):
            return json.dumps(
                {
                    "summary": "FastAPI portfolio repo with LLM orchestration.",
                    "skills": ["LLM"],
                }
            )

        miner = PortfolioMiner(
            "alice",
            "token",
            max_repos=5,
            github_client=FakeGithubClient(),
            use_llm=True,
            llm_generate_fn=fake_generate,
        )

        result = await miner.run(self.conn)
        persisted_repos = get_github_repos(self.conn)
        persisted_skills = get_github_skills(self.conn)

        self.assertEqual(
            result["repos"][0]["summary"],
            "FastAPI portfolio repo with LLM orchestration.",
        )
        self.assertEqual(
            persisted_repos[0]["summary"],
            "FastAPI portfolio repo with LLM orchestration.",
        )
        self.assertTrue(any(row["skill"] == "LLM" for row in persisted_skills))

    def test_run_sync_wrapper_persists_skills_and_repos(self):
        """run_sync() is a thin asyncio.run wrapper — verify it produces the same
        structured output and persists to the DB without any network calls."""
        miner = PortfolioMiner(
            "alice",
            "token",
            max_repos=5,
            github_client=FakeGithubClient(),
        )

        result = miner.run_sync(self.conn)

        self.assertEqual(result["username"], "alice")
        self.assertEqual(result["repo_count"], 1)
        self.assertGreaterEqual(result["skill_count"], 5)
        persisted_skills = get_github_skills(self.conn)
        persisted_repos = get_github_repos(self.conn)
        self.assertTrue(any(row["skill"] == "FastAPI" for row in persisted_skills))
        self.assertEqual(persisted_repos[0]["repo_name"], "fastapi-ml-platform")
        self.assertIn("Python", persisted_repos[0]["languages_json"])


if __name__ == "__main__":
    unittest.main()
