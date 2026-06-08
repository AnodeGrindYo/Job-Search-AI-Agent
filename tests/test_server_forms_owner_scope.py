"""Owner-scope tests for form fill-plan profile and CV consumers."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from app.cv_profile import upsert_cv_profile
from app.db import connect_database
from app.db.persistence import (
    create_company,
    create_cv_document,
    create_form_template,
    create_job_opening,
)
from app.db.persistence.users import create_session, create_user
from app.qualification.profile import upsert_profile
from app.server import create_app


class ServerFormsOwnerScopeTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmpdir = tempfile.TemporaryDirectory()
        self.app = create_app(root_dir=Path(self.tmpdir.name))
        self.client = TestClient(self.app)
        self.conn = connect_database(self.app.state.sqlite_path)

        token_a, _session_a = create_session(self.conn, 1, label="forms-owner-a")
        self.user_b = create_user(
            self.conn,
            "forms-owner-b@example.test",
            "Forms Owner B",
        )
        token_b, _session_b = create_session(
            self.conn,
            self.user_b.id,
            label="forms-owner-b",
        )
        self.headers_a = {"Authorization": f"Bearer {token_a}"}
        self.headers_b = {"Authorization": f"Bearer {token_b}"}

        self.template = create_form_template(
            self.conn,
            platform="lever",
            source_url="https://jobs.example.test/apply-owner-scope",
            form_signature="lever:owner-scope",
            form_name="Owner scoped form",
            learned=True,
            confidence_score=0.9,
            fields=[
                {"name": "resume", "label": "Resume", "input_type": "file"},
                {"name": "skills", "label": "Skills", "input_type": "textarea"},
                {"name": "portfolio_url", "label": "Portfolio", "input_type": "url"},
            ],
            mapping={
                "resume": {
                    "target_source": "cv_document",
                    "target_path": "pdf",
                    "confidence_score": 0.95,
                },
                "skills": {
                    "target_source": "cv_profile",
                    "target_path": "core_skills",
                    "confidence_score": 0.9,
                },
                "portfolio_url": {
                    "target_source": "user_profile",
                    "target_path": "portfolio_url",
                    "confidence_score": 0.9,
                },
            },
        )
        company = create_company(
            self.conn,
            name="Forms Owner Co",
            canonical_name="forms-owner-co",
            company_type="software_company",
        )
        self.opening = create_job_opening(
            self.conn,
            company_id=company.id,
            raw_title="Backend Engineer",
            normalized_title="backend engineer",
            posting_url="https://jobs.example.test/backend-owner-scope",
        )
        self.doc_a = create_cv_document(
            self.conn,
            user_id=1,
            opening_id=self.opening.id,
            template="modern",
            language="fr",
            profile_snapshot={"headline": "Alpha Owner"},
            opening_snapshot={"raw_title": self.opening.raw_title},
            content={"headline": "Alpha Owner"},
            ats_score=91.0,
            ats_keywords=["alpha-skill"],
            ats_missing_keywords=[],
        )
        self.doc_b = create_cv_document(
            self.conn,
            user_id=self.user_b.id,
            opening_id=self.opening.id,
            template="modern",
            language="fr",
            profile_snapshot={"headline": "Beta Owner"},
            opening_snapshot={"raw_title": self.opening.raw_title},
            content={"headline": "Beta Owner"},
            ats_score=92.0,
            ats_keywords=["beta-skill"],
            ats_missing_keywords=[],
        )
        upsert_cv_profile(
            self.conn,
            user_id=1,
            core_skills=["AlphaSkill", "AlphaAPI"],
        )
        upsert_profile(
            self.conn,
            user_id=1,
            portfolio_url="https://alpha.example.test",
        )
        upsert_cv_profile(
            self.conn,
            user_id=self.user_b.id,
            core_skills=["BetaSkill", "BetaAPI"],
        )
        upsert_profile(
            self.conn,
            user_id=self.user_b.id,
            portfolio_url="https://beta.example.test",
        )
        self.conn.commit()

    def tearDown(self) -> None:
        self.conn.close()
        self.client.close()
        self.tmpdir.cleanup()

    def _fill_plan(self, headers: dict[str, str], cv_document_id: int) -> dict:
        response = self.client.post(
            "/api/v1/forms/fill-plan",
            headers=headers,
            json={
                "template_id": self.template.id,
                "cv_document_id": cv_document_id,
            },
        )
        self.assertEqual(response.status_code, 200)
        return response.json()["data"]

    def test_fill_plan_uses_authenticated_users_profile_and_cv_document(self) -> None:
        data_a = self._fill_plan(self.headers_a, self.doc_a.id)
        fields_a = {field["field_name"]: field for field in data_a["fields"]}
        self.assertEqual(
            fields_a["resume"]["value_preview"],
            f"cv_document:{self.doc_a.id}:pdf",
        )
        self.assertEqual(fields_a["skills"]["value_preview"], "AlphaSkill, AlphaAPI")
        self.assertEqual(
            fields_a["portfolio_url"]["value_preview"],
            "https://alpha.example.test",
        )
        self.assertNotIn("BetaSkill", str(data_a))
        self.assertNotIn("https://beta.example.test", str(data_a))

        data_b = self._fill_plan(self.headers_b, self.doc_b.id)
        fields_b = {field["field_name"]: field for field in data_b["fields"]}
        self.assertEqual(
            fields_b["resume"]["value_preview"],
            f"cv_document:{self.doc_b.id}:pdf",
        )
        self.assertEqual(fields_b["skills"]["value_preview"], "BetaSkill, BetaAPI")
        self.assertEqual(
            fields_b["portfolio_url"]["value_preview"],
            "https://beta.example.test",
        )
        self.assertNotIn("AlphaSkill", str(data_b))
        self.assertNotIn("https://alpha.example.test", str(data_b))

    def test_fill_plan_hides_cross_user_cv_document_as_not_found(self) -> None:
        response = self.client.post(
            "/api/v1/forms/fill-plan",
            headers=self.headers_b,
            json={
                "template_id": self.template.id,
                "cv_document_id": self.doc_a.id,
            },
        )

        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.json()["error"]["code"], "CV_DOCUMENT_NOT_FOUND")


if __name__ == "__main__":
    unittest.main()
