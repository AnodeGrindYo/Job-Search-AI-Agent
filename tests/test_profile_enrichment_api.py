"""Tests for profile enrichment admin API routes — EVO-0099.

Covers:
  GET  /api/v1/profile/skill-gaps
  POST /api/v1/profile/import-cv
  POST /api/v1/profile/research-diplomas
"""

from __future__ import annotations

import shutil
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.config import load_config
from app.db import bootstrap_from_config, connect_database
from app.server.app import create_app


class ProfileEnrichmentAPIBase(unittest.TestCase):
    def setUp(self) -> None:
        self.root_dir = Path(
            tempfile.mkdtemp(prefix="fjc_test_profile_enrich_api_")
        ).resolve()
        config = load_config(self.root_dir)
        bootstrap_from_config(config)
        self.connection = connect_database(config.database.sqlite_path)
        app = create_app(root_dir=self.root_dir)
        self.client = TestClient(app, raise_server_exceptions=True)

    def tearDown(self) -> None:
        self.connection.close()
        shutil.rmtree(self.root_dir, ignore_errors=True)


# ---------------------------------------------------------------------------
# GET /profile/skill-gaps
# ---------------------------------------------------------------------------

class TestProfileSkillGaps(ProfileEnrichmentAPIBase):
    def test_returns_list_with_count(self) -> None:
        response = self.client.get("/api/v1/profile/skill-gaps")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIn("skill_gaps", data)
        self.assertIn("count", data)
        self.assertIsInstance(data["skill_gaps"], list)
        self.assertEqual(data["count"], len(data["skill_gaps"]))

    def test_returns_200_with_empty_profile(self) -> None:
        response = self.client.get("/api/v1/profile/skill-gaps")
        self.assertEqual(response.status_code, 200)


# ---------------------------------------------------------------------------
# POST /profile/import-cv
# ---------------------------------------------------------------------------

class TestProfileImportCV(ProfileEnrichmentAPIBase):
    def test_skip_llm_true_returns_dry_preview(self) -> None:
        response = self.client.post(
            "/api/v1/profile/import-cv",
            json={"cv_text": "# Mon CV\nPython, Django, FastAPI", "skip_llm": True},
        )
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data["dry_run"])
        self.assertEqual(data["fields_updated"], [])
        self.assertEqual(data["skills_found"], 0)

    def test_skip_llm_false_without_confirm_returns_400(self) -> None:
        response = self.client.post(
            "/api/v1/profile/import-cv",
            json={
                "cv_text": "# Mon CV\nPython",
                "skip_llm": False,
                "confirm": False,
            },
        )
        self.assertEqual(response.status_code, 400)
        data = response.json()
        self.assertEqual(data["code"], "LLM_CONSENT_REQUIRED")

    def test_skip_llm_false_with_confirm_calls_extraction(self) -> None:
        fake_result_fields = {"skills": ["Python", "FastAPI"]}
        with patch(
            "app.server.routes.profile.extract_profile_fields",
            return_value=fake_result_fields,
        ) as mock_extract, patch(
            "app.server.routes.profile.apply_extracted_profile_fields"
        ) as mock_apply:
            from app.profile.cv_importer import ImportResult
            mock_apply.return_value = ImportResult(
                fields_updated=["skills_required"],
                skills_found=2,
                warnings=[],
            )
            response = self.client.post(
                "/api/v1/profile/import-cv",
                json={
                    "cv_text": "# Mon CV\nPython, FastAPI",
                    "skip_llm": False,
                    "confirm": True,
                },
            )
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIn("fields_updated", data)
        self.assertEqual(data["skills_found"], 2)
        mock_extract.assert_called_once()
        mock_apply.assert_called_once()

    def test_cv_import_llm_uses_strict_json_system_prompt(self) -> None:
        captured = {}

        def fake_generate(prompt, **kwargs):
            captured["prompt"] = prompt
            captured.update(kwargs)
            return '{"skills": ["Python"]}'

        with patch("app.llm.ollama_client.generate", fake_generate):
            response = self.client.post(
                "/api/v1/profile/import-cv",
                json={
                    "cv_text": "# Mon CV\nPython, FastAPI",
                    "skip_llm": False,
                    "confirm": True,
                },
            )

        self.assertEqual(response.status_code, 200)
        self.assertIn("CV Markdown:", captured["prompt"])
        self.assertIn("strict JSON API", captured["system"])
        self.assertEqual(captured["temperature"], 0.1)
        self.assertEqual(captured["response_format"]["type"], "object")
        self.assertEqual(captured["options"]["num_predict"], 1800)

    def test_cv_import_timeout_falls_back_to_basic_extraction(self) -> None:
        with patch("app.llm.ollama_client.generate", side_effect=TimeoutError("slow")):
            response = self.client.post(
                "/api/v1/profile/import-cv",
                json={
                    "cv_text": (
                        "Jean Dupont\njean.dupont@example.com\n"
                        "Compétences: Python, Docker"
                    ),
                    "skip_llm": False,
                    "confirm": True,
                },
            )

        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIn("cv_llm_timeout_fallback_to_basic", data["warnings"])
        self.assertIn("user_profile.email", data["fields_updated"])

    def test_missing_cv_text_returns_422(self) -> None:
        response = self.client.post("/api/v1/profile/import-cv", json={})
        self.assertEqual(response.status_code, 422)

    def test_import_cv_file_preview_converts_uploaded_file(self) -> None:
        with patch(
            "app.server.routes.profile.convert_cv_to_markdown",
            return_value="# CV\nPython engineer",
        ) as mock_convert:
            response = self.client.post(
                "/api/v1/profile/import-cv-file",
                files={"file": ("cv.pdf", b"%PDF-1.4 fake", "application/pdf")},
                data={"skip_llm": "true"},
            )

        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data["dry_run"])
        self.assertEqual(data["filename"], "cv.pdf")
        self.assertEqual(data["cv_text"], "# CV\nPython engineer")
        mock_convert.assert_called_once()

    def test_import_cv_file_requires_confirm_for_llm(self) -> None:
        response = self.client.post(
            "/api/v1/profile/import-cv-file",
            files={"file": ("cv.pdf", b"%PDF-1.4 fake", "application/pdf")},
            data={"skip_llm": "false", "confirm": "false"},
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()["code"], "LLM_CONSENT_REQUIRED")

    def test_import_cv_file_with_confirm_persists_extraction(self) -> None:
        with patch(
            "app.server.routes.profile.convert_cv_to_markdown",
            return_value="# CV\nPython engineer",
        ), patch(
            "app.server.routes.profile.extract_profile_fields",
            return_value={"skills": ["Python"]},
        ), patch(
            "app.server.routes.profile.apply_extracted_profile_fields"
        ) as mock_apply:
            from app.profile.cv_importer import ImportResult
            mock_apply.return_value = ImportResult(
                fields_updated=["user_profile.skills_required"],
                skills_found=1,
                warnings=[],
            )
            response = self.client.post(
                "/api/v1/profile/import-cv-file",
                files={"file": ("cv.pdf", b"%PDF-1.4 fake", "application/pdf")},
                data={"skip_llm": "false", "confirm": "true"},
            )

        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertFalse(data["dry_run"])
        self.assertEqual(data["skills_found"], 1)
        mock_apply.assert_called_once()


# ---------------------------------------------------------------------------
# POST /profile/research-diplomas
# ---------------------------------------------------------------------------

class TestProfileResearchDiplomas(ProfileEnrichmentAPIBase):
    def test_dry_run_true_returns_empty_result(self) -> None:
        response = self.client.post(
            "/api/v1/profile/research-diplomas",
            json={"dry_run": True},
        )
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data["dry_run"])
        self.assertEqual(data["diplomas_processed"], 0)
        self.assertEqual(data["skills_added"], 0)
        self.assertEqual(data["sources"], [])
        self.assertGreater(len(data["warnings"]), 0)

    def test_not_dry_run_without_confirm_returns_400(self) -> None:
        response = self.client.post(
            "/api/v1/profile/research-diplomas",
            json={"dry_run": False, "confirm": False},
        )
        self.assertEqual(response.status_code, 400)
        data = response.json()
        self.assertEqual(data["code"], "RESEARCH_CONSENT_REQUIRED")

    def test_not_dry_run_with_confirm_calls_research(self) -> None:
        with patch(
            "app.server.routes.profile.research_all_diplomas"
        ) as mock_research:
            from app.profile.diploma_researcher import ResearchReport
            mock_research.return_value = ResearchReport(
                diplomas_processed=1,
                skills_added=3,
                sources=[],
                warnings=[],
            )
            response = self.client.post(
                "/api/v1/profile/research-diplomas",
                json={"dry_run": False, "confirm": True},
            )
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["diplomas_processed"], 1)
        self.assertEqual(data["skills_added"], 3)
        mock_research.assert_called_once()

    def test_default_is_dry_run(self) -> None:
        response = self.client.post("/api/v1/profile/research-diplomas", json={})
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data["dry_run"])


if __name__ == "__main__":
    unittest.main()
