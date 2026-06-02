"""Owner-scope tests for interview profile and CV context consumers."""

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


class ServerInterviewOwnerScopeTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmpdir = tempfile.TemporaryDirectory()
        self.app = create_app(root_dir=Path(self.tmpdir.name))
        self.client = TestClient(self.app)
        self.conn = connect_database(self.app.state.sqlite_path)

        token_a, _session_a = create_session(self.conn, 1, label="interview-owner-a")
        self.user_b = create_user(
            self.conn,
            "interview-owner-b@example.test",
            "Interview Owner B",
        )
        token_b, _session_b = create_session(
            self.conn,
            self.user_b.id,
            label="interview-owner-b",
        )
        self.headers_a = {"Authorization": f"Bearer {token_a}"}
        self.headers_b = {"Authorization": f"Bearer {token_b}"}

        company = create_company(
            self.conn,
            name="Interview Owner Co",
            canonical_name="interview-owner-co",
            domain="interview-owner.example.test",
            company_type="software_company",
            sector="automation",
        )
        opening = create_job_opening(
            self.conn,
            company_id=company.id,
            raw_title="Backend Engineer",
            normalized_title="backend engineer",
            raw_location="Remote",
            normalized_location="Remote",
            remote_type="full",
            contract_type="CDI",
            salary_raw="60000-80000 EUR",
            salary_min=60000.0,
            salary_max=80000.0,
            posting_url="https://interview-owner.example.test/jobs/backend",
            description_text=(
                "Backend automation with Python, AlphaSkill, BetaSkill, and "
                "product systems."
            ),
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
            headline="Alpha Interview Engineer",
            summary="Alpha-only interview profile summary.",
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
            headline="Beta Interview Engineer",
            summary="Beta-only interview profile summary.",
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

    def _schedule_session(self, headers: dict[str, str]) -> int:
        response = self.client.post(
            "/api/v1/interview/schedule",
            headers=headers,
            json={"application_id": self.application.id},
        )
        self.assertEqual(response.status_code, 200)
        return int(response.json()["data"]["id"])

    def test_company_brief_and_salary_prep_use_authenticated_profile_context(self) -> None:
        session_a = self._schedule_session(self.headers_a)
        session_b = self._schedule_session(self.headers_b)

        brief_a = self.client.get(
            f"/api/v1/interview/{session_a}/company-brief",
            headers=self.headers_a,
        ).json()["data"]
        self.assertIn("AlphaSkill", brief_a["positioning"]["matched_skills"])
        self.assertNotIn("BetaSkill", brief_a["positioning"]["matched_skills"])

        brief_b = self.client.get(
            f"/api/v1/interview/{session_b}/company-brief",
            headers=self.headers_b,
        ).json()["data"]
        self.assertIn("BetaSkill", brief_b["positioning"]["matched_skills"])
        self.assertNotIn("AlphaSkill", brief_b["positioning"]["matched_skills"])

        salary_a_response = self.client.post(
            f"/api/v1/interview/{session_a}/salary-prep",
            headers=self.headers_a,
        )
        self.assertEqual(salary_a_response.status_code, 200)
        salary_a = salary_a_response.json()["data"]
        self.assertEqual(salary_a["constraints"]["profile_range"]["min"], 65000.0)
        self.assertIn("AlphaSkill", " ".join(salary_a["talking_points"]))
        self.assertNotIn("BetaSkill", " ".join(salary_a["talking_points"]))

        salary_b_response = self.client.post(
            f"/api/v1/interview/{session_b}/salary-prep",
            headers=self.headers_b,
        )
        self.assertEqual(salary_b_response.status_code, 200)
        salary_b = salary_b_response.json()["data"]
        self.assertEqual(salary_b["constraints"]["profile_range"]["min"], 72000.0)
        self.assertIn("BetaSkill", " ".join(salary_b["talking_points"]))
        self.assertNotIn("AlphaSkill", " ".join(salary_b["talking_points"]))

    def test_simulation_context_snapshot_uses_authenticated_cv_profile(self) -> None:
        session_a = self._schedule_session(self.headers_a)
        session_b = self._schedule_session(self.headers_b)

        simulation_a_response = self.client.post(
            f"/api/v1/interview/{session_a}/simulate",
            headers=self.headers_a,
        )
        self.assertEqual(simulation_a_response.status_code, 200)
        simulation_a = simulation_a_response.json()["data"]
        self.assertEqual(
            simulation_a["context_snapshot"]["cv_profile"]["headline"],
            "Alpha Interview Engineer",
        )
        self.assertNotIn("Beta Interview Engineer", str(simulation_a["context_snapshot"]))

        simulation_b_response = self.client.post(
            f"/api/v1/interview/{session_b}/simulate",
            headers=self.headers_b,
        )
        self.assertEqual(simulation_b_response.status_code, 200)
        simulation_b = simulation_b_response.json()["data"]
        self.assertEqual(
            simulation_b["context_snapshot"]["cv_profile"]["headline"],
            "Beta Interview Engineer",
        )
        self.assertNotIn("Alpha Interview Engineer", str(simulation_b["context_snapshot"]))


if __name__ == "__main__":
    unittest.main()
