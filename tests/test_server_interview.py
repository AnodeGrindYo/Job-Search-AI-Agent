"""API tests for interview simulation endpoints."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from app.cv_profile import upsert_cv_profile
from app.db import connect_database
from app.db.persistence import (
    create_application,
    create_company,
    create_company_intelligence,
    create_job_opening,
)
from app.db.persistence.users import create_session
from app.qualification.profile import upsert_profile
from app.server import create_app


class ServerInterviewTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmpdir = tempfile.TemporaryDirectory()
        self.app = create_app(root_dir=Path(self.tmpdir.name))
        self.client = TestClient(self.app)
        self.conn = connect_database(self.app.state.sqlite_path)
        token, _session = create_session(self.conn, 1, label="interview-api-test")
        self.conn.commit()
        self.client.headers.update({"Authorization": f"Bearer {token}"})
        self.company = create_company(
            self.conn,
            name="Example Tech",
            canonical_name="example-tech",
            domain="example.test",
            company_type="software_company",
        )
        self.opening = create_job_opening(
            self.conn,
            company_id=self.company.id,
            raw_title="Python Backend Engineer",
            normalized_title="python backend engineer",
            raw_location="Toulouse",
            normalized_location="Toulouse",
            remote_type="hybrid",
            contract_type="CDI",
            salary_raw="60000-75000 EUR",
            salary_min=60000.0,
            salary_max=75000.0,
            posting_url="https://example.test/jobs/python",
            description_text="Python FastAPI SQLite backend automation.",
            description_source="test",
            relevance_score=95.0,
            status="qualified",
        )
        self.application = create_application(
            self.conn,
            company_id=self.company.id,
            job_opening_id=self.opening.id,
            application_type="opening_application",
            status="interview",
        )
        create_company_intelligence(
            self.conn,
            company_id=self.company.id,
            summary_short="AI-first software company building automation tooling.",
            products_or_services="Developer automation and AI workflow platforms.",
            why_relevant_for_user="Strong overlap with local-first AI automation.",
            investigation_status="completed",
            investigation_confidence=0.8,
        )
        upsert_cv_profile(
            self.conn,
            headline="Senior Python Engineer",
            summary="Builds local-first automation platforms.",
            target_roles=["Backend Engineer"],
            core_skills=["Python", "FastAPI", "SQLite"],
        )
        upsert_profile(
            self.conn,
            min_salary=65000.0,
            max_salary=85000.0,
            salary_currency="EUR",
            remote_level="partial",
        )
        self.conn.commit()

    def tearDown(self) -> None:
        self.conn.close()
        self.client.close()
        self.tmpdir.cleanup()

    def test_interview_requires_authentication(self) -> None:
        with TestClient(self.app) as client:
            response = client.get("/api/v1/interview/upcoming")

        self.assertEqual(response.status_code, 401)

    def test_schedule_detail_start_respond_feedback_flow(self) -> None:
        schedule_response = self.client.post(
            "/api/v1/interview/schedule",
            json={
                "application_id": self.application.id,
                "scheduled_at": "2099-01-01T10:00:00Z",
                "interview_type": "technical",
            },
        )

        self.assertEqual(schedule_response.status_code, 200)
        session = schedule_response.json()["data"]
        self.assertEqual(session["application_id"], self.application.id)
        self.assertEqual(session["opening_id"], self.opening.id)
        session_id = session["id"]

        upcoming_response = self.client.get("/api/v1/interview/upcoming")
        self.assertEqual(upcoming_response.status_code, 200)
        upcoming_payload = upcoming_response.json()
        self.assertEqual(upcoming_payload["total"], 1)
        self.assertEqual(upcoming_payload["items"], upcoming_payload["data"])
        self.assertEqual(
            upcoming_payload["pagination"],
            {"limit": 50, "offset": 0, "total": 1, "has_more": False},
        )

        detail_response = self.client.get(f"/api/v1/interview/{session_id}")
        self.assertEqual(detail_response.status_code, 200)
        self.assertEqual(detail_response.json()["data"]["id"], session_id)

        start_response = self.client.post(f"/api/v1/interview/{session_id}/simulate")
        self.assertEqual(start_response.status_code, 200)
        started = start_response.json()["data"]
        self.assertEqual(started["question_count"], 5)
        self.assertIn("first_question", started)

        for index in range(5):
            response = self.client.post(
                f"/api/v1/interview/{session_id}/simulate/respond",
                json={
                    "answer_text": (
                        "Example Tech fits my Python FastAPI SQLite experience. "
                        "I can explain the context, action, result and impact "
                        f"for question {index}."
                    )
                },
            )
            self.assertEqual(response.status_code, 200)
            payload = response.json()["data"]
            self.assertEqual(payload["answered"], index + 1)

        feedback_response = self.client.get(
            f"/api/v1/interview/{session_id}/simulate/feedback"
        )
        self.assertEqual(feedback_response.status_code, 200)
        feedback = feedback_response.json()["data"]
        self.assertEqual(feedback["answered"], 5)
        self.assertEqual(feedback["total_questions"], 5)
        self.assertGreaterEqual(feedback["overall_score"], 70.0)
        self.assertFalse(feedback["llm_used"])

    def test_company_brief_endpoint_returns_local_evidence(self) -> None:
        schedule_response = self.client.post(
            "/api/v1/interview/schedule",
            json={"application_id": self.application.id},
        )
        session_id = schedule_response.json()["data"]["id"]

        response = self.client.get(f"/api/v1/interview/{session_id}/company-brief")

        self.assertEqual(response.status_code, 200)
        brief = response.json()["data"]
        self.assertEqual(brief["interview_session_id"], session_id)
        self.assertEqual(brief["company"]["name"], "Example Tech")
        self.assertEqual(brief["role"]["title"], "python backend engineer")
        self.assertEqual(
            brief["summary"],
            "AI-first software company building automation tooling.",
        )
        self.assertIn("company_intelligence", brief["evidence"]["sources"])
        self.assertFalse(brief["llm_used"])

    def test_company_brief_missing_session_returns_404(self) -> None:
        response = self.client.get("/api/v1/interview/9999/company-brief")

        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.json()["error"]["code"], "INTERVIEW_SESSION_NOT_FOUND")

    def test_salary_preparation_endpoint_returns_local_evidence(self) -> None:
        schedule_response = self.client.post(
            "/api/v1/interview/schedule",
            json={"application_id": self.application.id},
        )
        session_id = schedule_response.json()["data"]["id"]

        response = self.client.post(f"/api/v1/interview/{session_id}/salary-prep")

        self.assertEqual(response.status_code, 200)
        preparation = response.json()["data"]
        self.assertEqual(preparation["interview_session_id"], session_id)
        self.assertEqual(preparation["strategy"]["alignment"], "ranges_overlap")
        self.assertEqual(preparation["constraints"]["opening_range"]["min"], 60000.0)
        self.assertEqual(preparation["constraints"]["profile_range"]["min"], 65000.0)
        self.assertIn("recommended_first_response", preparation["scripts"])
        self.assertFalse(preparation["llm_used"])
        self.assertFalse(preparation["evidence"]["external_research_used"])
        self.assertFalse(preparation["evidence"]["market_benchmark_used"])

    def test_salary_preparation_missing_session_returns_404(self) -> None:
        response = self.client.post("/api/v1/interview/9999/salary-prep")

        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.json()["error"]["code"], "INTERVIEW_SESSION_NOT_FOUND")

    def test_techniques_endpoint_returns_deterministic_library(self) -> None:
        response = self.client.get("/api/v1/interview/techniques")

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        ids = [technique["id"] for technique in payload["data"]]
        self.assertEqual(
            ids,
            [
                "star",
                "storytelling",
                "mirroring",
                "stress_management",
                "trap_questions",
                "salary_negotiation",
            ],
        )
        self.assertEqual(payload["total"], 6)

    def test_techniques_endpoint_filters_by_category(self) -> None:
        response = self.client.get("/api/v1/interview/techniques?category=negotiation")

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["total"], 1)
        self.assertEqual(payload["data"][0]["id"], "salary_negotiation")

    def test_technique_detail_endpoint_returns_expected_item(self) -> None:
        response = self.client.get("/api/v1/interview/techniques/star")

        self.assertEqual(response.status_code, 200)
        technique = response.json()["data"]
        self.assertEqual(technique["id"], "star")
        self.assertEqual(technique["category"], "behavioral")
        self.assertGreaterEqual(len(technique["steps"]), 4)
        self.assertGreaterEqual(len(technique["example_prompts"]), 2)

    def test_technique_detail_missing_returns_404(self) -> None:
        response = self.client.get("/api/v1/interview/techniques/unknown")

        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.json()["error"]["code"], "INTERVIEW_TECHNIQUE_NOT_FOUND")

    def test_schedule_rejects_missing_context(self) -> None:
        response = self.client.post("/api/v1/interview/schedule", json={})

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()["error"]["code"], "INTERVIEW_CONTEXT_INVALID")

    def test_respond_before_start_returns_conflict(self) -> None:
        schedule_response = self.client.post(
            "/api/v1/interview/schedule",
            json={"opening_id": self.opening.id},
        )
        session_id = schedule_response.json()["data"]["id"]

        response = self.client.post(
            f"/api/v1/interview/{session_id}/simulate/respond",
            json={"answer_text": "Not started yet."},
        )

        self.assertEqual(response.status_code, 409)
        self.assertEqual(
            response.json()["error"]["code"],
            "INTERVIEW_SIMULATION_NOT_STARTED",
        )

    def test_start_missing_session_returns_404(self) -> None:
        response = self.client.post("/api/v1/interview/9999/simulate")

        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.json()["error"]["code"], "INTERVIEW_SESSION_NOT_FOUND")


if __name__ == "__main__":
    unittest.main()
