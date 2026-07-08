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
from app.db.persistence.users import create_session, create_user
from app.qualification.profile import get_profile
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
        token, _session = create_session(
            self.connection,
            1,
            label="profile-enrichment-api-test",
        )
        self.connection.commit()
        self.auth_headers = {"Authorization": f"Bearer {token}"}

    def tearDown(self) -> None:
        self.connection.close()
        shutil.rmtree(self.root_dir, ignore_errors=True)


# ---------------------------------------------------------------------------
# GET /profile/skill-gaps
# ---------------------------------------------------------------------------

class TestProfileSkillGaps(ProfileEnrichmentAPIBase):
    def test_returns_list_with_count(self) -> None:
        response = self.client.get(
            "/api/v1/profile/skill-gaps",
            headers=self.auth_headers,
        )
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIn("skill_gaps", data)
        self.assertIn("count", data)
        self.assertIsInstance(data["skill_gaps"], list)
        self.assertEqual(data["count"], len(data["skill_gaps"]))

    def test_returns_200_with_empty_profile(self) -> None:
        response = self.client.get(
            "/api/v1/profile/skill-gaps",
            headers=self.auth_headers,
        )
        self.assertEqual(response.status_code, 200)


# ---------------------------------------------------------------------------
# POST /profile/import-cv
# ---------------------------------------------------------------------------

class TestProfileImportCV(ProfileEnrichmentAPIBase):
    def test_skip_llm_true_returns_dry_preview(self) -> None:
        response = self.client.post(
            "/api/v1/profile/import-cv",
            json={"cv_text": "# Mon CV\nPython, Django, FastAPI", "skip_llm": True},
            headers=self.auth_headers,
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
            headers=self.auth_headers,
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
                headers=self.auth_headers,
            )
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIn("fields_updated", data)
        self.assertEqual(data["skills_found"], 2)
        mock_extract.assert_called_once()
        mock_apply.assert_called_once()

    def test_missing_cv_text_returns_422(self) -> None:
        response = self.client.post(
            "/api/v1/profile/import-cv",
            json={},
            headers=self.auth_headers,
        )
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
                headers=self.auth_headers,
            )

        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data["dry_run"])
        self.assertEqual(data["filename"], "cv.pdf")
        self.assertEqual(data["cv_text"], "# CV\nPython engineer")
        mock_convert.assert_called_once()

    def test_import_cv_file_empty_conversion_returns_upload_diagnostics(self) -> None:
        with patch(
            "app.server.routes.profile.convert_cv_to_markdown",
            return_value="",
        ):
            response = self.client.post(
                "/api/v1/profile/import-cv-file",
                files={"file": ("cv.pdf", b"%PDF-1.4 fake", "application/pdf")},
                data={"skip_llm": "true"},
                headers=self.auth_headers,
            )

        self.assertEqual(response.status_code, 422)
        data = response.json()
        self.assertEqual(data["code"], "CV_FILE_NO_TEXT_LAYER")
        self.assertIn("PDF", data["error"])
        self.assertEqual(data["filename"], "cv.pdf")
        self.assertEqual(data["content_type"], "application/pdf")
        self.assertEqual(data["suffix"], ".pdf")
        self.assertGreater(data["bytes_received"], 0)

    def test_import_cv_file_requires_confirm_for_llm(self) -> None:
        response = self.client.post(
            "/api/v1/profile/import-cv-file",
            files={"file": ("cv.pdf", b"%PDF-1.4 fake", "application/pdf")},
            data={"skip_llm": "false", "confirm": "false"},
            headers=self.auth_headers,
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
                headers=self.auth_headers,
            )

        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertFalse(data["dry_run"])
        self.assertEqual(data["skills_found"], 1)
        mock_apply.assert_called_once()

    def test_import_cv_file_falls_back_when_llm_extraction_fails(self) -> None:
        cv_text = "Alice Martin\nalice@example.com\nCompetences: Python, SQL"
        with patch(
            "app.server.routes.profile.convert_cv_to_markdown",
            return_value=cv_text,
        ), patch(
            "app.server.routes.profile.extract_profile_fields",
            side_effect=ValueError("bad model output"),
        ):
            response = self.client.post(
                "/api/v1/profile/import-cv-file",
                files={"file": ("cv.pdf", b"%PDF-1.4 fake", "application/pdf")},
                data={"skip_llm": "false", "confirm": "true"},
                headers=self.auth_headers,
            )

        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertFalse(data["dry_run"])
        self.assertTrue(data["degraded"])
        self.assertEqual(data["degraded_reason_code"], "CV_EXTRACTION_FAILED")
        self.assertEqual(data["preview"]["identity"]["email"], "alice@example.com")
        self.assertIn("Python", data["preview"]["skills"])

    def test_degraded_import_cv_is_scoped_to_authenticated_user(self) -> None:
        user = create_user(
            self.connection,
            "second-profile@example.com",
            "Second Profile",
        )
        second_token, _session = create_session(
            self.connection,
            user.id,
            label="second-profile-token",
        )
        self.connection.commit()

        first_response = self.client.post(
            "/api/v1/profile/import-cv",
            json={
                "cv_text": "Alice Martin\nalice@example.com\nCompétences: Python",
                "degraded": True,
            },
            headers=self.auth_headers,
        )
        second_response = self.client.post(
            "/api/v1/profile/import-cv",
            json={
                "cv_text": "Bruno Leroy\nbruno@example.com\nCompétences: Java",
                "degraded": True,
            },
            headers={"Authorization": f"Bearer {second_token}"},
        )

        self.assertEqual(first_response.status_code, 200)
        self.assertEqual(second_response.status_code, 200)
        first_profile = get_profile(self.connection, user_id=1)
        second_profile = get_profile(self.connection, user_id=user.id)
        self.assertIsNotNone(first_profile)
        self.assertIsNotNone(second_profile)
        assert first_profile is not None
        assert second_profile is not None
        self.assertEqual(first_profile.email, "alice@example.com")
        self.assertEqual(second_profile.email, "bruno@example.com")


# ---------------------------------------------------------------------------
# POST /profile/research-diplomas
# ---------------------------------------------------------------------------

class TestProfileResearchDiplomas(ProfileEnrichmentAPIBase):
    def test_dry_run_true_returns_empty_result(self) -> None:
        response = self.client.post(
            "/api/v1/profile/research-diplomas",
            json={"dry_run": True},
            headers=self.auth_headers,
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
            headers=self.auth_headers,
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
                headers=self.auth_headers,
            )
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["diplomas_processed"], 1)
        self.assertEqual(data["skills_added"], 3)
        mock_research.assert_called_once()
        # Owner key must be passed — user_id must be present in kwargs
        _call_kwargs = mock_research.call_args.kwargs
        self.assertIn("user_id", _call_kwargs, "Route must pass user_id= to research_all_diplomas")
        self.assertEqual(_call_kwargs["user_id"], 1)

    def test_default_is_dry_run(self) -> None:
        response = self.client.post(
            "/api/v1/profile/research-diplomas",
            json={},
            headers=self.auth_headers,
        )
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data["dry_run"])


if __name__ == "__main__":
    unittest.main()
