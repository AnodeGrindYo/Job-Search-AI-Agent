"""API tests for CV profile endpoints."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from app.db import connect_database
from app.db.persistence.users import create_session, create_user
from app.server import create_app


def _auth_headers(app) -> dict[str, str]:
    connection = connect_database(app.state.sqlite_path)
    try:
        token, _session = create_session(connection, 1, label="cv-profile-api-test")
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
            label=f"cv-profile-api-test-{user.id}",
        )
        connection.commit()
        return user.id, {"Authorization": f"Bearer {token}"}
    finally:
        connection.close()


class TestCVProfileEndpoints(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        self.app = create_app(root_dir=Path(self.tmpdir.name))
        self.client = TestClient(self.app)
        self.auth_headers = _auth_headers(self.app)
        self.client.headers.update(self.auth_headers)

    def tearDown(self):
        self.tmpdir.cleanup()

    def test_get_cv_profile_requires_authentication(self):
        with TestClient(self.app) as client:
            response = client.get("/api/v1/cv/profile")

        self.assertEqual(response.status_code, 401)

    def test_get_cv_profile_returns_defaults_when_absent(self):
        response = self.client.get("/api/v1/cv/profile")

        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["id"], 1)
        self.assertEqual(data["user_id"], 1)
        self.assertIsNone(data["headline"])
        self.assertEqual(data["target_roles"], [])
        self.assertEqual(data["guided_answers"], {})

    def test_put_cv_profile_stores_and_returns_payload(self):
        payload = {
            "headline": "Lead AI Engineer",
            "summary": "Designs production-grade AI systems.",
            "target_roles": ["Principal Engineer"],
            "core_skills": ["Python", "AI"],
            "experiences": [
                {
                    "title": "Lead Engineer",
                    "company": "Acme",
                    "raw_notes": "Led the data platform",
                }
            ],
            "guided_answers": {
                "latest_role_question": "What was your latest role?",
                "latest_role_answer": "I led the platform team.",
            },
        }

        response = self.client.put("/api/v1/cv/profile", json=payload)

        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["headline"], "Lead AI Engineer")
        self.assertEqual(data["target_roles"], ["Principal Engineer"])
        self.assertEqual(data["experiences"][0]["company"], "Acme")
        self.assertEqual(
            data["guided_answers"]["latest_role_answer"],
            "I led the platform team.",
        )

    def test_put_cv_profile_then_get_returns_stored_state(self):
        self.client.put(
            "/api/v1/cv/profile",
            json={
                "summary": "API and platform specialist.",
                "languages": [{"language": "French", "level": "native"}],
                "certifications": [{"name": "CKA"}],
            },
        )

        response = self.client.get("/api/v1/cv/profile")

        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["summary"], "API and platform specialist.")
        self.assertEqual(data["languages"][0]["level"], "native")
        self.assertEqual(data["certifications"][0]["name"], "CKA")

    def test_put_cv_profile_partial_update_preserves_existing(self):
        self.client.put(
            "/api/v1/cv/profile",
            json={
                "headline": "Backend Engineer",
                "guided_answers": {"skills_answer": "Python, SQL, APIs"},
                "projects": [{"name": "FastJobCrawler"}],
            },
        )

        response = self.client.put(
            "/api/v1/cv/profile",
            json={"core_skills": ["Python", "SQL"]},
        )

        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["headline"], "Backend Engineer")
        self.assertEqual(data["core_skills"], ["Python", "SQL"])
        self.assertEqual(data["projects"][0]["name"], "FastJobCrawler")
        self.assertEqual(data["guided_answers"]["skills_answer"], "Python, SQL, APIs")

    def test_cv_profile_updates_do_not_widen_qualification_profile_contract(self):
        self.client.put(
            "/api/v1/cv/profile",
            json={"headline": "Lead Engineer", "target_roles": ["Architect"]},
        )

        response = self.client.get("/api/v1/profile", headers=self.auth_headers)

        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["onsite_zones"], [])
        self.assertEqual(data["remote_level"], "any")

    def test_cv_profile_rows_are_scoped_to_authenticated_user(self):
        user_a_id, user_a_headers = _auth_headers_for_new_user(
            self.app,
            "alice-cv@example.test",
            "Alice CV",
        )
        user_b_id, user_b_headers = _auth_headers_for_new_user(
            self.app,
            "bob-cv@example.test",
            "Bob CV",
        )

        self.client.put(
            "/api/v1/cv/profile",
            json={
                "headline": "Alice Engineer",
                "summary": "Alice builds APIs.",
                "target_roles": ["Backend Engineer"],
            },
            headers=user_a_headers,
        )
        self.client.put(
            "/api/v1/cv/profile",
            json={
                "headline": "Bob Engineer",
                "summary": "Bob builds data tools.",
                "target_roles": ["Data Engineer"],
            },
            headers=user_b_headers,
        )
        self.client.put(
            "/api/v1/cv/profile",
            json={"headline": "Bob Updated"},
            headers=user_b_headers,
        )

        response_a = self.client.get("/api/v1/cv/profile", headers=user_a_headers)
        response_b = self.client.get("/api/v1/cv/profile", headers=user_b_headers)

        self.assertEqual(response_a.status_code, 200)
        self.assertEqual(response_b.status_code, 200)
        payload_a = response_a.json()
        payload_b = response_b.json()
        self.assertEqual(payload_a["headline"], "Alice Engineer")
        self.assertEqual(payload_a["summary"], "Alice builds APIs.")
        self.assertEqual(payload_a["target_roles"], ["Backend Engineer"])
        self.assertEqual(payload_a["user_id"], user_a_id)
        self.assertEqual(payload_b["headline"], "Bob Updated")
        self.assertEqual(payload_b["summary"], "Bob builds data tools.")
        self.assertEqual(payload_b["target_roles"], ["Data Engineer"])
        self.assertEqual(payload_b["user_id"], user_b_id)
        self.assertNotEqual(payload_a["id"], payload_b["id"])


if __name__ == "__main__":
    unittest.main()
