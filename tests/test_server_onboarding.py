"""API tests for onboarding endpoints."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.db import connect_database
from app.db.persistence.users import create_session
from app.server import create_app


def _auth_headers(app) -> dict[str, str]:
    connection = connect_database(app.state.sqlite_path)
    try:
        token, _session = create_session(connection, 1, label="onboarding-api-test")
        connection.commit()
        return {"Authorization": f"Bearer {token}"}
    finally:
        connection.close()


class TestOnboardingEndpoints(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        self.app = create_app(root_dir=Path(self.tmpdir.name))
        self.client = TestClient(self.app)
        self.auth_headers = _auth_headers(self.app)
        self.client.headers.update(self.auth_headers)

    def tearDown(self):
        self.tmpdir.cleanup()

    def test_onboarding_progress_requires_authentication(self):
        with TestClient(self.app) as client:
            response = client.get("/api/v1/onboarding/progress")

        self.assertEqual(response.status_code, 401)
        self.assertEqual(
            response.json(),
            {"detail": "Authentication required. Provide a Bearer token."},
        )

    def test_onboarding_step_requires_authentication(self):
        with TestClient(self.app) as client:
            response = client.post(
                "/api/v1/onboarding/step/1",
                json={"language": "fr", "answers": {"background": "Dev"}},
            )

        self.assertEqual(response.status_code, 401)
        self.assertEqual(
            response.json(),
            {"detail": "Authentication required. Provide a Bearer token."},
        )

    def test_step_route_uses_api_prefix_once_and_persists_profile_fields(self):
        structured = {
            "remote_level": "full",
            "min_salary": 55000,
            "salary_currency": "EUR",
            "onsite_zones": ["Toulouse"],
            "target_roles": ["Backend Engineer"],
        }

        with patch("app.server.routes.onboarding.reformulate_step", return_value=structured) as reformulate_mock:
            response = self.client.post(
                "/api/v1/onboarding/step/3",
                json={
                    "language": "fr",
                    "answers": {"preferences": "Full remote, Toulouse, 55k EUR"},
                    "complete": True,
                },
            )

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["completed_steps"], [3])
        self.assertEqual(payload["current_step"], 1)

        profile = self.client.get("/api/v1/profile", headers=self.auth_headers).json()
        self.assertEqual(profile["remote_level"], "full")
        self.assertEqual(profile["min_salary"], 55000)
        self.assertEqual(profile["onsite_zones"], ["Toulouse"])
        self.assertEqual(
            reformulate_mock.call_args.kwargs["model"],
            self.app.state.runtime_config.llm.primary_model,
        )

        cv_profile = self.client.get("/api/v1/cv/profile", headers=self.auth_headers).json()
        self.assertEqual(cv_profile["target_roles"], ["Backend Engineer"])
        self.assertIn("onboarding", cv_profile["guided_answers"])
        self.assertEqual(
            cv_profile["guided_answers"]["onboarding"]["raw_answers"]["3"],
            {"preferences": "Full remote, Toulouse, 55k EUR"},
        )

    def test_onboarding_does_not_use_blacklisted_keywords_for_progress(self):
        self.client.put(
            "/api/v1/profile",
            json={"blacklisted_keywords": ["Stage", "CDD"]},
            headers=self.auth_headers,
        )

        with patch(
            "app.server.routes.onboarding.reformulate_step",
            return_value={"skills_required": ["Python"]},
        ):
            response = self.client.post(
                "/api/v1/onboarding/step/2",
                json={
                    "language": "en",
                    "answers": {"skills": "Python"},
                    "complete": True,
                },
            )

        self.assertEqual(response.status_code, 200)
        profile = self.client.get("/api/v1/profile", headers=self.auth_headers).json()
        self.assertEqual(profile["blacklisted_keywords"], ["Stage", "CDD"])

    def test_progress_reports_language_and_completion_from_guided_answers(self):
        with patch(
            "app.server.routes.onboarding.reformulate_step",
            side_effect=[
                {"headline": "Developer"},
                {"skills_required": ["Python"]},
                {"remote_level": "any"},
                {"portfolio_url": "https://example.com"},
                {"summary": "Developer profile"},
            ],
        ):
            for step in range(1, 6):
                response = self.client.post(
                    f"/api/v1/onboarding/step/{step}",
                    json={
                        "language": "es",
                        "answers": {f"q{step}": "respuesta"},
                        "complete": True,
                    },
                )
                self.assertEqual(response.status_code, 200)

        progress = self.client.get("/api/v1/onboarding/progress")

        self.assertEqual(progress.status_code, 200)
        payload = progress.json()
        self.assertEqual(payload["completed_steps"], [1, 2, 3, 4, 5])
        self.assertEqual(payload["current_step"], 6)
        self.assertTrue(payload["profile_complete"])
        self.assertEqual(payload["language"], "es")

        complete = self.client.put("/api/v1/onboarding/complete", json={"language": "es"})
        self.assertEqual(complete.status_code, 200)
        self.assertEqual(complete.json()["message"], "Onboarding complete.")

    def test_reformulation_failure_returns_bad_gateway(self):
        with patch("app.server.routes.onboarding.reformulate_step", return_value=None):
            response = self.client.post(
                "/api/v1/onboarding/step/1",
                json={"language": "fr", "answers": {"background": "Dev"}},
            )

        self.assertEqual(response.status_code, 502)

    def test_invalid_step_returns_bad_request(self):
        response = self.client.post(
            "/api/v1/onboarding/step/6",
            json={"language": "fr", "answers": {"background": "Dev"}},
        )

        self.assertEqual(response.status_code, 400)


if __name__ == "__main__":
    unittest.main()
