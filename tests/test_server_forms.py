"""API tests for adaptive form template and analysis routes."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from app.db import connect_database
from app.db.persistence import create_form_template, get_form_template_by_signature
from app.server import create_app


class ServerFormsTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmpdir = tempfile.TemporaryDirectory()
        self.app = create_app(root_dir=Path(self.tmpdir.name))
        self.client = TestClient(self.app)
        self.conn = connect_database(self.app.state.sqlite_path)

    def tearDown(self) -> None:
        self.conn.close()
        self.client.close()
        self.tmpdir.cleanup()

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
        self.assertEqual(mapping["email"]["target_source"], "manual")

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
        self.assertEqual(response.json()["code"], "FORM_ANALYSIS_INVALID_EVIDENCE")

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
            empty_response.json()["code"],
            "FORM_ANALYSIS_INVALID_EVIDENCE",
        )


if __name__ == "__main__":
    unittest.main()
