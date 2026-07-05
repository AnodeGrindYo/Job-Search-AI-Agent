"""API tests for adaptive form template and analysis routes."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from fastapi.testclient import TestClient

from app.cv_profile import upsert_cv_profile
from app.db import connect_database
from app.db.persistence import (
    create_company,
    create_cv_document,
    create_form_template,
    create_job_opening,
    get_form_template_by_signature,
)
from app.db.persistence.users import create_session
from app.qualification.profile import upsert_profile
from app.server import create_app


class ServerFormsTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmpdir = tempfile.TemporaryDirectory()
        self.app = create_app(root_dir=Path(self.tmpdir.name))
        self.client = TestClient(self.app)
        self.conn = connect_database(self.app.state.sqlite_path)
        token, _session = create_session(self.conn, 1, label="forms-api-test")
        self.conn.commit()
        self.client.headers.update({"Authorization": f"Bearer {token}"})

    def tearDown(self) -> None:
        self.conn.close()
        self.client.close()
        self.tmpdir.cleanup()

    def test_forms_require_authentication(self) -> None:
        with TestClient(self.app) as client:
            response = client.get("/api/v1/forms/known")

        self.assertEqual(response.status_code, 401)

    def test_get_known_forms_returns_only_learned_templates(self) -> None:
        learned = create_form_template(
            self.conn,
            platform="greenhouse",
            source_url="https://jobs.example.test/known",
            form_signature="greenhouse:known",
            form_name="Known application",
            learned=True,
            confidence_score=0.9,
            fields=[{"name": "resume", "input_type": "file"}],
            mapping={
                "resume": {
                    "target_source": "cv_document",
                    "target_path": "pdf",
                    "confidence_score": 0.95,
                }
            },
        )
        create_form_template(
            self.conn,
            platform="greenhouse",
            source_url="https://jobs.example.test/draft",
            form_signature="greenhouse:draft",
            learned=False,
            confidence_score=0.5,
            fields=[{"name": "email", "input_type": "email"}],
        )
        self.conn.commit()

        response = self.client.get(
            "/api/v1/forms/known",
            params={"platform": "greenhouse"},
        )

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["total"], 1)
        self.assertEqual(
            payload["pagination"],
            {"limit": 50, "offset": 0, "total": 1, "has_more": False},
        )
        self.assertEqual(payload["items"], payload["data"])
        self.assertEqual(payload["data"][0]["id"], learned.id)
        self.assertTrue(payload["data"][0]["learned"])
        self.assertEqual(payload["data"][0]["mapping"]["resume"]["target_path"], "pdf")

    def test_post_analyze_form_returns_analysis_and_persists_draft_template(self) -> None:
        html = """
        <form id="apply">
          <label for="email">Email</label>
          <input id="email" name="email" type="email" required>
          <label for="resume">Resume</label>
          <input id="resume" name="resume_upload" type="file" required>
          <label for="portfolio">Portfolio URL</label>
          <input id="portfolio" name="portfolio_url" type="url">
        </form>
        """

        response = self.client.post(
            "/api/v1/forms/analyze",
            json={
                "html": html,
                "source_url": "https://jobs.example.test/apply",
                "platform": "lever",
            },
        )

        self.assertEqual(response.status_code, 200)
        data = response.json()["data"]
        self.assertEqual(data["platform"], "lever")
        self.assertTrue(data["form_signature"].startswith("lever:"))
        self.assertTrue(data["persisted"])
        self.assertFalse(data["existing_template"])
        self.assertIsNotNone(data["template_id"])
        self.assertFalse(data["network_access"])
        self.assertFalse(data["browser_execution"])

        mapping = data["mapping"]
        self.assertEqual(mapping["resume_upload"]["target_source"], "cv_document")
        self.assertEqual(mapping["resume_upload"]["target_path"], "pdf")
        self.assertEqual(mapping["portfolio_url"]["target_source"], "user_profile")
        self.assertEqual(mapping["email"]["target_source"], "user_profile")
        self.assertEqual(mapping["email"]["target_path"], "email")

        stored = get_form_template_by_signature(self.conn, data["form_signature"])
        self.assertIsNotNone(stored)
        self.assertFalse(stored.learned)
        self.assertEqual(stored.fields[0]["name"], data["fields"][0]["name"])

    def test_post_analyze_form_is_idempotent_for_same_signature(self) -> None:
        html = """
        <form name="apply">
          <label for="cv">CV</label>
          <input id="cv" name="cv" type="file">
        </form>
        """

        first = self.client.post(
            "/api/v1/forms/analyze",
            json={
                "html": html,
                "source_url": "https://jobs.example.test/apply",
                "platform": "custom",
            },
        )
        second = self.client.post(
            "/api/v1/forms/analyze",
            json={
                "html": html,
                "source_url": "https://jobs.example.test/apply",
                "platform": "custom",
            },
        )

        self.assertEqual(first.status_code, 200)
        self.assertEqual(second.status_code, 200)
        first_data = first.json()["data"]
        second_data = second.json()["data"]
        self.assertEqual(first_data["template_id"], second_data["template_id"])
        self.assertTrue(first_data["persisted"])
        self.assertFalse(first_data["existing_template"])
        self.assertFalse(second_data["persisted"])
        self.assertTrue(second_data["existing_template"])

    def test_post_analyze_form_can_run_without_persistence(self) -> None:
        html = """
        <form>
          <label for="skills">Skills</label>
          <textarea id="skills" name="skills"></textarea>
        </form>
        """

        response = self.client.post(
            "/api/v1/forms/analyze",
            json={
                "html": html,
                "source_url": "https://jobs.example.test/apply",
                "platform": "custom",
                "persist": False,
            },
        )

        self.assertEqual(response.status_code, 200)
        data = response.json()["data"]
        self.assertFalse(data["persisted"])
        self.assertIsNone(data["template_id"])
        self.assertEqual(data["mapping"]["skills"]["target_path"], "core_skills")
        self.assertIsNone(get_form_template_by_signature(self.conn, data["form_signature"]))

    def test_post_analyze_form_url_requires_network_confirmation(self) -> None:
        response = self.client.post(
            "/api/v1/forms/analyze-url",
            json={
                "source_url": "https://jobs.example.test/apply",
                "platform": "custom",
            },
        )

        self.assertEqual(response.status_code, 403)
        self.assertEqual(
            response.json()["error"]["code"],
            "FORM_ANALYSIS_NETWORK_CONFIRMATION_REQUIRED",
        )

    @patch("app.server.routes.forms.urllib.request.urlopen")
    def test_post_analyze_form_url_fetches_and_analyzes_html(self, mock_urlopen) -> None:
        html = """
        <form>
          <label for="email">Email</label>
          <input id="email" name="email" type="email" required>
          <label for="resume">Resume</label>
          <input id="resume" name="resume" type="file">
        </form>
        """
        response_context = Mock()
        response_context.headers = {"content-type": "text/html; charset=utf-8"}
        response_context.read.return_value = html.encode("utf-8")
        mock_urlopen.return_value.__enter__.return_value = response_context

        response = self.client.post(
            "/api/v1/forms/analyze-url",
            json={
                "source_url": "https://jobs.example.test/apply",
                "platform": "custom",
                "confirm_network_access": True,
            },
        )

        self.assertEqual(response.status_code, 200)
        data = response.json()["data"]
        self.assertEqual(data["source"], "fetched_url")
        self.assertTrue(data["network_access"])
        self.assertFalse(data["browser_execution"])
        self.assertTrue(data["persisted"])
        self.assertIn("email", data["mapping"])
        self.assertIn("resume", data["mapping"])

    def test_post_analyze_form_maps_invalid_evidence_to_stable_error(self) -> None:
        response = self.client.post(
            "/api/v1/forms/analyze",
            json={
                "html": "<form><input type='hidden' name='csrf'></form>",
                "source_url": "https://jobs.example.test/apply",
                "platform": "custom",
            },
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(
            response.json()["error"]["code"],
            "FORM_ANALYSIS_INVALID_EVIDENCE",
        )

        empty_response = self.client.post(
            "/api/v1/forms/analyze",
            json={
                "html": "",
                "source_url": "https://jobs.example.test/apply",
                "platform": "custom",
            },
        )
        self.assertEqual(empty_response.status_code, 400)
        self.assertEqual(
            empty_response.json()["error"]["code"],
            "FORM_ANALYSIS_INVALID_EVIDENCE",
        )

    def test_post_fill_plan_from_template_resolves_local_data_without_execution(self) -> None:
        template = create_form_template(
            self.conn,
            platform="lever",
            source_url="https://jobs.example.test/apply",
            form_signature="lever:fill-plan",
            form_name="Application form",
            learned=True,
            confidence_score=0.9,
            fields=[
                {"name": "resume", "label": "Resume", "input_type": "file"},
                {"name": "skills", "label": "Skills", "input_type": "textarea"},
                {"name": "portfolio_url", "label": "Portfolio", "input_type": "url"},
                {"name": "email", "label": "Email", "input_type": "email"},
            ],
            mapping={
                "resume": {
                    "target_source": "cv_document",
                    "target_path": "pdf",
                    "confidence_score": 0.95,
                    "reason": "resume_upload_field",
                },
                "skills": {
                    "target_source": "cv_profile",
                    "target_path": "core_skills",
                    "confidence_score": 0.86,
                    "reason": "skills_field",
                },
                "portfolio_url": {
                    "target_source": "user_profile",
                    "target_path": "portfolio_url",
                    "confidence_score": 0.78,
                    "reason": "portfolio_url_field",
                },
                "email": {
                    "target_source": "manual",
                    "target_path": None,
                    "confidence_score": 0.0,
                    "reason": "profile_identity_field_not_available",
                    "requires_manual_input": True,
                },
            },
        )
        company = create_company(
            self.conn,
            name="Example Tech",
            canonical_name="example-tech",
            company_type="software_company",
        )
        opening = create_job_opening(
            self.conn,
            company_id=company.id,
            raw_title="Backend Engineer",
            normalized_title="backend engineer",
            posting_url="https://jobs.example.test/backend",
        )
        cv_document = create_cv_document(
            self.conn,
            opening_id=opening.id,
            template="modern",
            language="fr",
            profile_snapshot={"headline": "Engineer"},
            opening_snapshot={"raw_title": opening.raw_title},
            content={"headline": "Engineer"},
            ats_score=90.0,
            ats_keywords=["python"],
            ats_missing_keywords=[],
        )
        upsert_cv_profile(self.conn, core_skills=["Python", "FastAPI"])
        upsert_profile(self.conn, portfolio_url="https://portfolio.example.test")
        self.conn.commit()

        response = self.client.post(
            "/api/v1/forms/fill-plan",
            json={"template_id": template.id, "cv_document_id": cv_document.id},
        )

        self.assertEqual(response.status_code, 200)
        data = response.json()["data"]
        by_name = {field["field_name"]: field for field in data["fields"]}
        self.assertEqual(data["template_id"], template.id)
        self.assertTrue(data["template_learned"])
        self.assertEqual(data["ready_count"], 3)
        self.assertEqual(data["manual_count"], 1)
        self.assertFalse(data["network_access"])
        self.assertFalse(data["browser_execution"])
        self.assertFalse(data["submission"])
        self.assertEqual(by_name["resume"]["value_preview"], f"cv_document:{cv_document.id}:pdf")
        self.assertEqual(by_name["skills"]["value_preview"], "Python, FastAPI")
        self.assertEqual(
            by_name["portfolio_url"]["value_preview"],
            "https://portfolio.example.test",
        )
        self.assertEqual(by_name["email"]["status"], "manual_required")

    def test_post_fill_plan_from_html_marks_missing_cv_document(self) -> None:
        upsert_cv_profile(self.conn, summary="Builds local-first automation platforms.")
        html = """
        <form>
          <label for="summary">Profile summary</label>
          <textarea id="summary" name="summary"></textarea>
          <label for="resume">Resume</label>
          <input id="resume" name="resume" type="file">
        </form>
        """

        response = self.client.post(
            "/api/v1/forms/fill-plan",
            json={
                "html": html,
                "source_url": "https://jobs.example.test/apply",
                "platform": "custom",
            },
        )

        self.assertEqual(response.status_code, 200)
        data = response.json()["data"]
        by_name = {field["field_name"]: field for field in data["fields"]}
        self.assertIsNone(data["template_id"])
        self.assertEqual(data["ready_count"], 1)
        self.assertEqual(data["missing_count"], 1)
        self.assertEqual(by_name["summary"]["status"], "ready")
        self.assertEqual(by_name["resume"]["status"], "missing_cv_document")

    def test_post_fill_plan_returns_stable_errors(self) -> None:
        missing_source = self.client.post("/api/v1/forms/fill-plan", json={})
        self.assertEqual(missing_source.status_code, 400)
        self.assertEqual(
            missing_source.json()["error"]["code"],
            "FORM_FILL_PLAN_SOURCE_INVALID",
        )

        missing_template = self.client.post(
            "/api/v1/forms/fill-plan",
            json={"template_id": 999},
        )
        self.assertEqual(missing_template.status_code, 404)
        self.assertEqual(
            missing_template.json()["error"]["code"],
            "FORM_TEMPLATE_NOT_FOUND",
        )

        missing_url = self.client.post(
            "/api/v1/forms/fill-plan",
            json={"html": "<form><input name='summary'></form>"},
        )
        self.assertEqual(missing_url.status_code, 400)
        self.assertEqual(
            missing_url.json()["error"]["code"],
            "FORM_FILL_PLAN_SOURCE_URL_REQUIRED",
        )

        missing_cv = self.client.post(
            "/api/v1/forms/fill-plan",
            json={
                "html": "<form><input name='resume' type='file'></form>",
                "source_url": "https://jobs.example.test/apply",
                "cv_document_id": 999,
            },
        )
        self.assertEqual(missing_cv.status_code, 404)
        self.assertEqual(missing_cv.json()["error"]["code"], "CV_DOCUMENT_NOT_FOUND")


if __name__ == "__main__":
    unittest.main()
