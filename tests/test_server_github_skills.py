"""API tests for GitHub skills routes (EVO-0068)."""

from __future__ import annotations

import json
import shutil
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.config import load_config
from app.db import bootstrap_from_config, connect_database
from app.db.persistence.users import create_session, create_user
from app.github_skills.persistence import (
    get_github_repos,
    get_github_skills,
    upsert_github_repos,
    upsert_github_skills,
)
from app.github_skills.config import DEFAULT_MAX_REPOS
from app.qualification.profile import get_profile, upsert_profile
from app.security.secrets import (
    get_user_secret,
    get_user_secret_metadata,
    load_or_create_local_secret_key,
)
from app.server.app import create_app


class GithubSkillsAPITests(unittest.TestCase):
    def setUp(self) -> None:
        self.root_dir = Path(tempfile.mkdtemp(prefix="fjc_test_github_api_")).resolve()
        config = load_config(self.root_dir)
        bootstrap_from_config(config)
        self.connection = connect_database(config.database.sqlite_path)
        app = create_app(root_dir=self.root_dir)
        self.client = TestClient(app, raise_server_exceptions=True)
        token, _session = create_session(self.connection, 1, label="github-api-test")
        self.connection.commit()
        self.auth_headers = {"Authorization": f"Bearer {token}"}

    def tearDown(self) -> None:
        self.connection.close()
        shutil.rmtree(self.root_dir, ignore_errors=True)

    def _wait_until(self, predicate, timeout: float = 2.0) -> None:
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            if predicate():
                return
            time.sleep(0.02)
        self.fail("Timed out waiting for background extraction")

    def _auth_headers_for_user(self, user_id: int, label: str) -> dict[str, str]:
        token, _session = create_session(self.connection, user_id, label=label)
        self.connection.commit()
        return {"Authorization": f"Bearer {token}"}

    def test_github_token_requires_authentication(self) -> None:
        response = self.client.put(
            "/api/v1/github/token",
            json={"github_username": "octocat", "github_token": "ghp_secret"},
        )

        self.assertEqual(response.status_code, 401)
        self.assertEqual(
            response.json(),
            {"detail": "Authentication required. Provide a Bearer token."},
        )

    def test_put_token_stores_credentials_without_returning_token(self) -> None:
        response = self.client.put(
            "/api/v1/github/token",
            json={"github_username": " octocat ", "github_token": " ghp_secret "},
            headers=self.auth_headers,
        )

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["github_username"], "octocat")
        self.assertTrue(payload["token_configured"])
        self.assertNotIn("github_token", payload)
        self.assertNotIn("ghp_secret", response.text)
        self.assertEqual(payload["token"]["masked_value"], "ghp_...cret")

        profile = get_profile(self.connection)
        self.assertIsNotNone(profile)
        self.assertEqual(profile.github_username, "octocat")
        self.assertIsNone(profile.github_token)
        self.assertEqual(
            get_user_secret(
                self.connection,
                user_id=1,
                secret_name="github_token",
                key=load_or_create_local_secret_key(self.root_dir),
            ),
            "ghp_secret",
        )

    def test_github_token_is_scoped_to_authenticated_user(self) -> None:
        user_a = create_user(
            self.connection,
            "alice-github@example.test",
            "Alice GitHub",
        )
        user_b = create_user(
            self.connection,
            "bob-github@example.test",
            "Bob GitHub",
        )
        token_a, _ = create_session(self.connection, user_a.id, label="github-a")
        token_b, _ = create_session(self.connection, user_b.id, label="github-b")
        self.connection.commit()

        response_a = self.client.put(
            "/api/v1/github/token",
            json={"github_username": "alicehub", "github_token": "ghp_alice"},
            headers={"Authorization": f"Bearer {token_a}"},
        )
        response_b = self.client.put(
            "/api/v1/github/token",
            json={"github_username": "bobhub", "github_token": "ghp_bob"},
            headers={"Authorization": f"Bearer {token_b}"},
        )

        self.assertEqual(response_a.status_code, 200)
        self.assertEqual(response_b.status_code, 200)
        profile_a = get_profile(self.connection, user_id=user_a.id)
        profile_b = get_profile(self.connection, user_id=user_b.id)
        self.assertIsNotNone(profile_a)
        self.assertIsNotNone(profile_b)
        self.assertEqual(profile_a.github_username, "alicehub")
        self.assertIsNone(profile_a.github_token)
        self.assertEqual(profile_b.github_username, "bobhub")
        self.assertIsNone(profile_b.github_token)
        self.assertEqual(
            get_user_secret_metadata(
                self.connection, user_id=user_a.id, secret_name="github_token"
            ).masked_value,
            "ghp_...lice",
        )
        self.assertEqual(
            get_user_secret_metadata(
                self.connection, user_id=user_b.id, secret_name="github_token"
            ).masked_value,
            "****",
        )

    def test_put_token_rejects_empty_credentials(self) -> None:
        response = self.client.put(
            "/api/v1/github/token",
            json={"github_username": "", "github_token": "   "},
            headers=self.auth_headers,
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()["error"]["code"], "INVALID_GITHUB_CREDENTIALS")

    def test_github_data_routes_require_authentication(self) -> None:
        for path in (
            "/api/v1/github/skills",
            "/api/v1/github/repos",
            "/api/v1/github/status",
        ):
            with self.subTest(path=path):
                response = self.client.get(path)
                self.assertEqual(response.status_code, 401)

    def test_get_skills_returns_decoded_evidence_with_filter_and_limit(self) -> None:
        upsert_github_skills(
            self.connection,
            [
                {
                    "skill": "Python",
                    "score": 0.92,
                    "repo_count": 3,
                    "evidence_json": json.dumps(["api", "crawler"]),
                    "category": "backend",
                },
                {
                    "skill": "React",
                    "score": 0.71,
                    "repo_count": 1,
                    "category": "frontend",
                },
            ],
        )

        response = self.client.get(
            "/api/v1/github/skills?category=backend&limit=1",
            headers=self.auth_headers,
        )

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["total"], 1)
        self.assertEqual(payload["limit"], 1)
        self.assertEqual(
            payload["pagination"],
            {"limit": 1, "offset": 0, "total": 1, "has_more": False},
        )
        self.assertEqual(payload["items"], payload["data"])
        self.assertEqual(payload["data"][0]["skill"], "Python")
        self.assertEqual(payload["data"][0]["evidence"], ["api", "crawler"])

    def test_get_repos_returns_decoded_json_fields(self) -> None:
        upsert_github_repos(
            self.connection,
            [
                {
                    "repo_name": "fastjobcrawler",
                    "full_name": "me/fastjobcrawler",
                    "stars": 8,
                    "forks": 1,
                    "languages_json": json.dumps({"Python": 1200}),
                    "topics_json": json.dumps(["crawler"]),
                    "skills_json": json.dumps(["Python", "SQLite"]),
                }
            ],
        )

        response = self.client.get("/api/v1/github/repos", headers=self.auth_headers)

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["total"], 1)
        self.assertEqual(payload["items"], payload["data"])
        repo = payload["data"][0]
        self.assertEqual(repo["repo_name"], "fastjobcrawler")
        self.assertEqual(repo["languages"], {"Python": 1200})
        self.assertEqual(repo["topics"], ["crawler"])
        self.assertEqual(repo["skills"], ["Python", "SQLite"])

    def test_repos_are_deduplicated_by_full_name_not_short_name(self) -> None:
        upsert_github_repos(
            self.connection,
            [
                {"repo_name": "portfolio", "full_name": "alice/portfolio", "stars": 1},
                {"repo_name": "portfolio", "full_name": "org/portfolio", "stars": 2},
            ],
        )

        rows = get_github_repos(self.connection)

        self.assertEqual(
            {row["full_name"] for row in rows},
            {"alice/portfolio", "org/portfolio"},
        )

    def test_get_status_returns_extraction_summary(self) -> None:
        upsert_github_skills(self.connection, [{"skill": "SQL", "score": 0.8}])
        upsert_github_repos(
            self.connection,
            [{"repo_name": "repo-a"}, {"repo_name": "repo-b"}],
        )

        response = self.client.get("/api/v1/github/status", headers=self.auth_headers)

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["skill_count"], 1)
        self.assertEqual(payload["repo_count"], 2)
        self.assertIsNotNone(payload["last_run"])
        self.assertIn("latest_job", payload)
        self.assertIn("token", payload)

    def test_github_skills_repos_and_status_are_scoped_to_authenticated_user(self) -> None:
        user_b = create_user(
            self.connection,
            "github-scope-b@example.test",
            "GitHub Scope B",
        )
        headers_b = self._auth_headers_for_user(user_b.id, "github-scope-b")
        upsert_github_skills(
            self.connection,
            [{"skill": "Python", "score": 0.9, "category": "backend"}],
            user_id=1,
        )
        upsert_github_skills(
            self.connection,
            [{"skill": "Rust", "score": 0.8, "category": "systems"}],
            user_id=user_b.id,
        )
        upsert_github_repos(
            self.connection,
            [{"repo_name": "repo-a", "stars": 10}],
            user_id=1,
        )
        upsert_github_repos(
            self.connection,
            [{"repo_name": "repo-b", "stars": 4}],
            user_id=user_b.id,
        )

        skills_a = self.client.get(
            "/api/v1/github/skills",
            headers=self.auth_headers,
        )
        skills_b = self.client.get("/api/v1/github/skills", headers=headers_b)
        repos_a = self.client.get("/api/v1/github/repos", headers=self.auth_headers)
        repos_b = self.client.get("/api/v1/github/repos", headers=headers_b)
        status_a = self.client.get("/api/v1/github/status", headers=self.auth_headers)
        status_b = self.client.get("/api/v1/github/status", headers=headers_b)

        self.assertEqual(skills_a.status_code, 200)
        self.assertEqual(skills_b.status_code, 200)
        self.assertEqual([row["skill"] for row in skills_a.json()["data"]], ["Python"])
        self.assertEqual([row["skill"] for row in skills_b.json()["data"]], ["Rust"])
        self.assertEqual([row["repo_name"] for row in repos_a.json()["data"]], ["repo-a"])
        self.assertEqual([row["repo_name"] for row in repos_b.json()["data"]], ["repo-b"])
        self.assertEqual(status_a.json()["skill_count"], 1)
        self.assertEqual(status_a.json()["repo_count"], 1)
        self.assertEqual(status_b.json()["skill_count"], 1)
        self.assertEqual(status_b.json()["repo_count"], 1)

    def test_extract_requires_username(self) -> None:
        response = self.client.post(
            "/api/v1/github/extract",
            json={"max_repos": 5},
            headers=self.auth_headers,
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()["error"]["code"], "GITHUB_USERNAME_REQUIRED")

    def test_extract_starts_background_miner_from_profile(self) -> None:
        calls: list[dict[str, object]] = []
        upsert_profile(
            self.connection,
            github_username="octocat",
        )
        self.client.put(
            "/api/v1/github/token",
            json={"github_username": "octocat", "github_token": "ghp_secret"},
            headers=self.auth_headers,
        )

        class FakePortfolioMiner:
            def __init__(self, *, username: str, token: str, max_repos: int):
                calls.append(
                    {"username": username, "token": token, "max_repos": max_repos}
                )

            def run_sync(self, connection, *, user_id=1):
                calls[-1]["user_id"] = user_id
                upsert_github_skills(
                    connection,
                    [{"skill": "Python", "score": 0.9, "repo_count": 1}],
                    user_id=user_id,
                )
                upsert_github_repos(
                    connection,
                    [{"repo_name": "example", "stars": 4}],
                    user_id=user_id,
                )
                return {"repo_count": 1, "skill_count": 1}

        with patch(
            "app.server.routes.github_skills.PortfolioMiner",
            FakePortfolioMiner,
        ):
            response = self.client.post(
                "/api/v1/github/extract",
                json={"max_repos": 7},
                headers=self.auth_headers,
            )
            self.assertEqual(response.status_code, 202)
            payload = response.json()
            self.assertIn("job_id", payload)
            self.assertEqual(payload["status"], "queued")
            self.assertEqual(payload["username"], "octocat")
            self.assertNotIn("ghp_secret", response.text)
            self._wait_until(
                lambda: (
                    len(get_github_skills(self.connection)) == 1
                    and len(get_github_repos(self.connection)) == 1
                )
            )

        self.assertEqual(
            calls,
            [{"username": "octocat", "token": "ghp_secret", "max_repos": 7, "user_id": 1}],
        )
        self.assertEqual(get_github_repos(self.connection)[0]["repo_name"], "example")

    def test_extract_defaults_to_full_portfolio_limit(self) -> None:
        calls: list[dict[str, object]] = []
        upsert_profile(
            self.connection,
            github_username="octocat",
        )
        self.client.put(
            "/api/v1/github/token",
            json={"github_username": "octocat", "github_token": "ghp_secret"},
            headers=self.auth_headers,
        )

        class FakePortfolioMiner:
            def __init__(self, *, username: str, token: str, max_repos: int):
                calls.append(
                    {"username": username, "token": token, "max_repos": max_repos}
                )

            def run_sync(self, connection, *, user_id=1):
                calls[-1]["user_id"] = user_id
                upsert_github_repos(
                    connection,
                    [{"repo_name": "example", "stars": 4}],
                    user_id=user_id,
                )
                return {"repo_count": 1, "skill_count": 0}

        with patch(
            "app.server.routes.github_skills.PortfolioMiner",
            FakePortfolioMiner,
        ):
            response = self.client.post(
                "/api/v1/github/extract",
                json={},
                headers=self.auth_headers,
            )
            self.assertEqual(response.status_code, 202)
            self.assertEqual(response.json()["max_repos"], DEFAULT_MAX_REPOS)
            self._wait_until(lambda: len(get_github_repos(self.connection)) == 1)

        self.assertEqual(calls[0]["max_repos"], DEFAULT_MAX_REPOS)

    def test_extract_persists_results_for_authenticated_user(self) -> None:
        user_b = create_user(
            self.connection,
            "github-extract-b@example.test",
            "GitHub Extract B",
        )
        headers_b = self._auth_headers_for_user(user_b.id, "github-extract-b")
        upsert_profile(
            self.connection,
            user_id=user_b.id,
            github_username="bobhub",
        )
        self.client.put(
            "/api/v1/github/token",
            json={"github_username": "bobhub", "github_token": "ghp_bob"},
            headers=headers_b,
        )

        class FakePortfolioMiner:
            def __init__(self, *, username: str, token: str, max_repos: int):
                self.username = username
                self.token = token
                self.max_repos = max_repos

            def run_sync(self, connection, *, user_id=1):
                upsert_github_skills(
                    connection,
                    [{"skill": "Rust", "score": 0.8, "repo_count": 1}],
                    user_id=user_id,
                )
                upsert_github_repos(
                    connection,
                    [{"repo_name": "bob-repo", "stars": 2}],
                    user_id=user_id,
                )
                return {"repo_count": 1, "skill_count": 1}

        with patch(
            "app.server.routes.github_skills.PortfolioMiner",
            FakePortfolioMiner,
        ):
            response = self.client.post(
                "/api/v1/github/extract",
                json={"max_repos": 3},
                headers=headers_b,
            )
            self.assertEqual(response.status_code, 202)
            self._wait_until(
                lambda: (
                    len(get_github_skills(self.connection, user_id=user_b.id)) == 1
                    and len(get_github_repos(self.connection, user_id=user_b.id)) == 1
                )
            )

        self.assertEqual(get_github_skills(self.connection), [])
        self.assertEqual(get_github_repos(self.connection), [])
        self.assertEqual(
            get_github_skills(self.connection, user_id=user_b.id)[0]["skill"],
            "Rust",
        )
        status_b = self.client.get("/api/v1/github/status", headers=headers_b)
        self.assertEqual(status_b.status_code, 200)
        self.assertEqual(status_b.json()["latest_job"]["user_id"], user_b.id)


if __name__ == "__main__":
    unittest.main()
