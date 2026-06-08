"""Owner-scope tests for interview sessions and simulation responses."""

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
from app.db.persistence.users import create_session, create_user
from app.qualification.profile import upsert_profile
from app.server import create_app


class ServerInterviewSessionOwnerScopeTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmpdir = tempfile.TemporaryDirectory()
        self.app = create_app(root_dir=Path(self.tmpdir.name))
        self.client = TestClient(self.app)
        self.conn = connect_database(self.app.state.sqlite_path)

        token_a, _session_a = create_session(self.conn, 1, label="interview-session-a")
        self.user_b = create_user(
            self.conn,
            "interview-session-b@example.test",
            "Interview Session B",
        )
        token_b, _session_b = create_session(
            self.conn,
            self.user_b.id,
            label="interview-session-b",
        )
        self.headers_a = {"Authorization": f"Bearer {token_a}"}
        self.headers_b = {"Authorization": f"Bearer {token_b}"}

        company = create_company(
            self.conn,
            name="Interview Session Co",
            canonical_name="interview-session-co",
            domain="interview-session.example.test",
            company_type="software_company",
            sector="automation",
        )
        opening = create_job_opening(
            self.conn,
            company_id=company.id,
            raw_title="Python Backend Engineer",
            normalized_title="python backend engineer",
            raw_location="Remote",
            normalized_location="Remote",
            remote_type="full",
            contract_type="CDI",
            salary_raw="60000-80000 EUR",
            salary_min=60000.0,
            salary_max=80000.0,
            posting_url="https://interview-session.example.test/jobs/backend",
            description_text="Python FastAPI SQLite backend automation.",
            description_source="test",
            relevance_score=90.0,
            status="qualified",
        )
        self.application = create_application(
            self.conn,
            company_id=company.id,
            job_opening_id=opening.id,
            application_type="opening_application",
            status="interview",
        )
        create_company_intelligence(
            self.conn,
            company_id=company.id,
            summary_short="Automation company with stored local evidence.",
            products_or_services="Developer workflow products.",
            why_relevant_for_user="Stored role evidence overlaps with backend systems.",
            investigation_status="completed",
            investigation_confidence=0.8,
        )
        upsert_cv_profile(
            self.conn,
            user_id=1,
            headline="Alpha Interview Session Engineer",
            summary="Alpha-only session profile summary.",
            target_roles=["AlphaRole"],
            core_skills=["AlphaSkill", "Python"],
        )
        upsert_profile(
            self.conn,
            user_id=1,
            min_salary=65000.0,
            max_salary=85000.0,
            salary_currency="EUR",
        )
        upsert_cv_profile(
            self.conn,
            user_id=self.user_b.id,
            headline="Beta Interview Session Engineer",
            summary="Beta-only session profile summary.",
            target_roles=["BetaRole"],
            core_skills=["BetaSkill", "Product"],
        )
        upsert_profile(
            self.conn,
            user_id=self.user_b.id,
            min_salary=72000.0,
            max_salary=93000.0,
            salary_currency="EUR",
        )
        self.conn.commit()

    def tearDown(self) -> None:
        self.conn.close()
        self.client.close()
        self.tmpdir.cleanup()

    def _schedule_session(self, headers: dict[str, str], scheduled_at: str) -> int:
        response = self.client.post(
            "/api/v1/interview/schedule",
            headers=headers,
            json={
                "application_id": self.application.id,
                "scheduled_at": scheduled_at,
            },
        )
        self.assertEqual(response.status_code, 200)
        return int(response.json()["data"]["id"])

    def test_upcoming_and_detail_are_scoped_to_authenticated_owner(self) -> None:
        session_a = self._schedule_session(self.headers_a, "2099-01-01T10:00:00Z")
        session_b = self._schedule_session(self.headers_b, "2099-01-02T10:00:00Z")

        upcoming_a = self.client.get("/api/v1/interview/upcoming", headers=self.headers_a)
        self.assertEqual(upcoming_a.status_code, 200)
        self.assertEqual(upcoming_a.json()["total"], 1)
        self.assertEqual(upcoming_a.json()["data"][0]["id"], session_a)
        self.assertEqual(upcoming_a.json()["data"][0]["user_id"], 1)

        upcoming_b = self.client.get("/api/v1/interview/upcoming", headers=self.headers_b)
        self.assertEqual(upcoming_b.status_code, 200)
        self.assertEqual(upcoming_b.json()["total"], 1)
        self.assertEqual(upcoming_b.json()["data"][0]["id"], session_b)
        self.assertEqual(upcoming_b.json()["data"][0]["user_id"], self.user_b.id)

        own_detail = self.client.get(
            f"/api/v1/interview/{session_a}",
            headers=self.headers_a,
        )
        self.assertEqual(own_detail.status_code, 200)
        self.assertEqual(own_detail.json()["data"]["id"], session_a)

        cross_detail = self.client.get(
            f"/api/v1/interview/{session_a}",
            headers=self.headers_b,
        )
        self.assertEqual(cross_detail.status_code, 404)
        self.assertEqual(
            cross_detail.json()["error"]["code"],
            "INTERVIEW_SESSION_NOT_FOUND",
        )

    def test_cross_user_session_actions_return_not_found(self) -> None:
        session_a = self._schedule_session(self.headers_a, "2099-01-01T10:00:00Z")

        for method, path, kwargs in (
            ("get", f"/api/v1/interview/{session_a}/company-brief", {}),
            ("post", f"/api/v1/interview/{session_a}/salary-prep", {}),
            ("post", f"/api/v1/interview/{session_a}/simulate", {}),
            (
                "post",
                f"/api/v1/interview/{session_a}/simulate/respond",
                {"json": {"answer_text": "This should not reach another user's session."}},
            ),
            ("get", f"/api/v1/interview/{session_a}/simulate/feedback", {}),
        ):
            with self.subTest(method=method, path=path):
                response = getattr(self.client, method)(
                    path,
                    headers=self.headers_b,
                    **kwargs,
                )
                self.assertEqual(response.status_code, 404)
                self.assertEqual(
                    response.json()["error"]["code"],
                    "INTERVIEW_SESSION_NOT_FOUND",
                )

    def test_owner_can_complete_simulation_flow_and_read_responses(self) -> None:
        session_a = self._schedule_session(self.headers_a, "2099-01-01T10:00:00Z")

        start_response = self.client.post(
            f"/api/v1/interview/{session_a}/simulate",
            headers=self.headers_a,
        )
        self.assertEqual(start_response.status_code, 200)
        self.assertEqual(
            start_response.json()["data"]["context_snapshot"]["cv_profile"]["headline"],
            "Alpha Interview Session Engineer",
        )

        cross_feedback = self.client.get(
            f"/api/v1/interview/{session_a}/simulate/feedback",
            headers=self.headers_b,
        )
        self.assertEqual(cross_feedback.status_code, 404)

        for index in range(5):
            response = self.client.post(
                f"/api/v1/interview/{session_a}/simulate/respond",
                headers=self.headers_a,
                json={
                    "answer_text": (
                        "Interview Session Co fits my Python FastAPI SQLite experience. "
                        "I can explain the context, action, result and impact "
                        f"for question {index}."
                    )
                },
            )
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.json()["data"]["answered"], index + 1)

        feedback_response = self.client.get(
            f"/api/v1/interview/{session_a}/simulate/feedback",
            headers=self.headers_a,
        )
        self.assertEqual(feedback_response.status_code, 200)
        self.assertEqual(feedback_response.json()["data"]["answered"], 5)

        detail_response = self.client.get(
            f"/api/v1/interview/{session_a}",
            headers=self.headers_a,
        )
        self.assertEqual(detail_response.status_code, 200)
        self.assertEqual(len(detail_response.json()["data"]["responses"]), 5)

    def test_generic_interview_techniques_remain_shared_for_authenticated_users(self) -> None:
        response_a = self.client.get("/api/v1/interview/techniques", headers=self.headers_a)
        response_b = self.client.get("/api/v1/interview/techniques", headers=self.headers_b)

        self.assertEqual(response_a.status_code, 200)
        self.assertEqual(response_b.status_code, 200)
        self.assertEqual(response_a.json()["data"], response_b.json()["data"])


if __name__ == "__main__":
    unittest.main()
