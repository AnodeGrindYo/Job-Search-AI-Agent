"""API tests for onboarding endpoints."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.db import connect_database
from app.db.persistence.users import create_session, create_user
from app.server import create_app


def _auth_headers(app) -> dict[str, str]:
    connection = connect_database(app.state.sqlite_path)
    try:
        token, _session = create_session(connection, 1, label="onboarding-api-test")
        connection.commit()
        return {"Authorization": f"Bearer {token}"}
    finally:
        connection.close()


def _auth_headers_for_new_user(app, email: str, display_name: str) -> tuple[int, dict[str, str]]:
    connection = connect_database(app.state.sqlite_path)
    try:
        user = create_user(connection, email, display_name)
        token, _session = create_session(
            connection,
            user.id,
            label=f"onboarding-api-test-{user.id}",
        )
        connection.commit()
        return user.id, {"Authorization": f"Bearer {token}"}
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

    def test_guided_cv_answers_merge_and_make_mission_ready(self):
        structured_steps = [
            {
                "headline": "Assistante administrative junior",
                "target_roles": ["Assistant administratif"],
            },
            {
                "experiences": [{"title": "Vendeuse caisse", "company": "MarketPlus"}],
                "core_skills": ["Accueil", "Relation client"],
            },
            {"core_skills": ["Word", "Excel", "Gmail"]},
            {"target_roles": ["Assistante administrative", "Secretaire polyvalente"]},
            {"onsite_zones": ["Lyon", "Villeurbanne"], "remote_level": "partial"},
            {"blacklisted_keywords": ["porte a porte", "nuit"]},
            {"summary": "Profil administratif junior fiable avec experience client."},
        ]

        with patch(
            "app.server.routes.onboarding.reformulate_step",
            side_effect=structured_steps,
        ):
            first = self.client.post(
                "/api/v1/onboarding/step/1",
                json={
                    "language": "fr",
                    "answers": {
                        "target_context": "Je vise assistant administratif."
                    },
                    "complete": False,
                },
            )
            second = self.client.post(
                "/api/v1/onboarding/step/1",
                json={
                    "language": "fr",
                    "answers": {
                        "recent_experience": "Vendeuse caisse chez MarketPlus."
                    },
                    "complete": True,
                },
            )
            response = self.client.post(
                "/api/v1/onboarding/step/2",
                json={
                    "language": "fr",
                    "answers": {"q2": "reponse 2"},
                    "complete": True,
                },
            )
            self.assertEqual(response.status_code, 200)
            role_response = self.client.post(
                "/api/v1/onboarding/step/3",
                json={
                    "language": "fr",
                    "answers": {
                        "target_roles": "Assistante administrative, secretaire polyvalente"
                    },
                    "complete": False,
                },
            )
            location_response = self.client.post(
                "/api/v1/onboarding/step/3",
                json={
                    "language": "fr",
                    "answers": {"location_constraints": "Lyon, Villeurbanne"},
                    "complete": True,
                },
            )
            self.assertEqual(role_response.status_code, 200)
            self.assertEqual(location_response.status_code, 200)
            for step in range(4, 6):
                response = self.client.post(
                    f"/api/v1/onboarding/step/{step}",
                    json={
                        "language": "fr",
                        "answers": {f"q{step}": f"reponse {step}"},
                        "complete": True,
                    },
                )
                self.assertEqual(response.status_code, 200)

        self.assertEqual(first.status_code, 200)
        self.assertEqual(second.status_code, 200)
        cv_profile = self.client.get("/api/v1/cv/profile").json()
        step_one = cv_profile["guided_answers"]["onboarding"]["step_results"]["1"]
        step_three = cv_profile["guided_answers"]["onboarding"]["step_results"]["3"]
        self.assertEqual(step_one["target_roles"], ["Assistant administratif"])
        self.assertEqual(step_one["core_skills"], ["Accueil", "Relation client"])
        self.assertEqual(
            step_three["target_roles"],
            ["Assistante administrative", "Secretaire polyvalente"],
        )
        self.assertEqual(step_three["onsite_zones"], ["Lyon", "Villeurbanne"])
        self.assertEqual(
            cv_profile["guided_answers"]["onboarding"]["raw_answers"]["1"],
            {
                "target_context": "Je vise assistant administratif.",
                "recent_experience": "Vendeuse caisse chez MarketPlus.",
            },
        )

        profile = self.client.get("/api/v1/profile").json()
        self.assertEqual(profile["target_title"], "Assistante administrative")
        self.assertIn("Assistante administrative", profile["target_roles"])
        self.assertIn("Word", profile["core_skills"])
        self.assertEqual(profile["onsite_zones"], ["Lyon", "Villeurbanne"])

        me = self.client.get("/api/v1/auth/me").json()
        self.assertTrue(me["onboarding_complete"])
        self.assertFalse(me["automation_allowed"])
        self.assertEqual(me["next_wizard_step"], "consent")
        self.assertNotEqual(me["profile_display_name"], "Assistante administrative junior")

    def test_onboarding_profile_and_cv_state_are_scoped_to_authenticated_user(self):
        user_b_id, user_b_headers = _auth_headers_for_new_user(
            self.app,
            "onboarding-owner-b@example.test",
            "Onboarding Owner B",
        )
        user_a_structured = [
            {"headline": "User A Backend Engineer"},
            {"skills_required": ["Python"], "core_skills": ["Python", "FastAPI"]},
            {"remote_level": "full", "onsite_zones": ["Toulouse"]},
            {"target_roles": ["Backend Engineer"], "summary": "User A builds APIs."},
            {"portfolio_url": "https://a.example.test"},
        ]
        user_b_structured = [
            {"headline": "User B Data Analyst"},
            {"skills_required": ["SQL"], "core_skills": ["SQL", "Power BI"]},
            {"remote_level": "partial", "onsite_zones": ["Lyon"]},
            {"target_roles": ["Data Analyst"], "summary": "User B analyzes data."},
            {"portfolio_url": "https://b.example.test"},
        ]

        with patch(
            "app.server.routes.onboarding.reformulate_step",
            side_effect=[*user_a_structured, *user_b_structured],
        ):
            for step in range(1, 6):
                response = self.client.post(
                    f"/api/v1/onboarding/step/{step}",
                    json={
                        "language": "fr",
                        "answers": {f"a{step}": f"user-a-answer-{step}"},
                        "complete": True,
                    },
                )
                self.assertEqual(response.status_code, 200)
            for step in range(1, 6):
                response = self.client.post(
                    f"/api/v1/onboarding/step/{step}",
                    json={
                        "language": "en",
                        "answers": {f"b{step}": f"user-b-answer-{step}"},
                        "complete": True,
                    },
                    headers=user_b_headers,
                )
                self.assertEqual(response.status_code, 200)

        progress_a = self.client.get("/api/v1/onboarding/progress")
        progress_b = self.client.get(
            "/api/v1/onboarding/progress",
            headers=user_b_headers,
        )
        self.assertEqual(progress_a.status_code, 200)
        self.assertEqual(progress_b.status_code, 200)
        payload_a = progress_a.json()
        payload_b = progress_b.json()
        self.assertEqual(payload_a["completed_steps"], [1, 2, 3, 4, 5])
        self.assertEqual(payload_b["completed_steps"], [1, 2, 3, 4, 5])
        self.assertEqual(payload_a["language"], "fr")
        self.assertEqual(payload_b["language"], "en")
        self.assertEqual(payload_a["profile"]["user_id"], 1)
        self.assertEqual(payload_b["profile"]["user_id"], user_b_id)
        self.assertEqual(payload_a["profile"]["cv"]["user_id"], 1)
        self.assertEqual(payload_b["profile"]["cv"]["user_id"], user_b_id)
        self.assertEqual(payload_a["profile"]["remote_level"], "full")
        self.assertEqual(payload_b["profile"]["remote_level"], "partial")
        self.assertEqual(payload_a["profile"]["cv"]["target_roles"], ["Backend Engineer"])
        self.assertEqual(payload_b["profile"]["cv"]["target_roles"], ["Data Analyst"])

        complete_a = self.client.put("/api/v1/onboarding/complete", json={"language": "fr"})
        complete_b = self.client.put(
            "/api/v1/onboarding/complete",
            json={"language": "en"},
            headers=user_b_headers,
        )
        self.assertEqual(complete_a.status_code, 200)
        self.assertEqual(complete_b.status_code, 200)

        profile_a = self.client.get("/api/v1/profile").json()
        profile_b = self.client.get("/api/v1/profile", headers=user_b_headers).json()
        cv_profile_a = self.client.get("/api/v1/cv/profile").json()
        cv_profile_b = self.client.get(
            "/api/v1/cv/profile",
            headers=user_b_headers,
        ).json()
        self.assertEqual(profile_a["portfolio_url"], "https://a.example.test")
        self.assertEqual(profile_b["portfolio_url"], "https://b.example.test")
        self.assertEqual(cv_profile_a["user_id"], 1)
        self.assertEqual(cv_profile_b["user_id"], user_b_id)
        self.assertEqual(cv_profile_a["headline"], "User A Backend Engineer")
        self.assertEqual(cv_profile_b["headline"], "User B Data Analyst")
        self.assertEqual(
            cv_profile_a["guided_answers"]["onboarding"]["raw_answers"]["1"],
            {"a1": "user-a-answer-1"},
        )
        self.assertEqual(
            cv_profile_b["guided_answers"]["onboarding"]["raw_answers"]["1"],
            {"b1": "user-b-answer-1"},
        )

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
