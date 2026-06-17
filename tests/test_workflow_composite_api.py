"""Tests for composite workflow and artifact API routes — EVO-0100.

Covers:
  POST /api/v1/workflow/composite/company-to-sheet
  POST /api/v1/workflow/composite/opening-to-sheet
  POST /api/v1/workflow/composite/refresh-to-sheets
  POST /api/v1/workflow/artifacts/generate-letters
  POST /api/v1/workflow/artifacts/convert-letters-pdf
"""

from __future__ import annotations

import shutil
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

from fastapi.testclient import TestClient

from app.config import load_config
from app.db import bootstrap_from_config, connect_database
from app.db.persistence.applications import create_application
from app.db.persistence.users import create_session, create_user
from app.server.app import create_app


class WorkflowCompositeAPIBase(unittest.TestCase):
    def setUp(self) -> None:
        self.root_dir = Path(tempfile.mkdtemp(prefix="fjc_test_wf_composite_")).resolve()
        config = load_config(self.root_dir)
        bootstrap_from_config(config)
        self.connection = connect_database(config.database.sqlite_path)
        app = create_app(root_dir=self.root_dir)
        self.client = TestClient(app, raise_server_exceptions=True)
        token, _session = create_session(
            self.connection,
            1,
            label="workflow-composite-api-test",
        )
        self.connection.commit()
        self.client.headers.update({"Authorization": f"Bearer {token}"})

    def tearDown(self) -> None:
        self.connection.close()
        shutil.rmtree(self.root_dir, ignore_errors=True)

    def _create_auth_headers(self, email: str) -> tuple[dict[str, str], int]:
        user = create_user(
            self.connection,
            email=email,
            display_name=email.split("@", 1)[0],
        )
        token, _session = create_session(
            self.connection,
            user.id,
            label="workflow-composite-api-secondary-test",
        )
        self.connection.commit()
        return {"Authorization": f"Bearer {token}"}, user.id

    def _seed_company(self, name: str = "TestCo") -> int:
        self.connection.execute(
            "INSERT INTO companies (name, canonical_name) VALUES (?, ?);",
            (name, name.lower()),
        )
        self.connection.commit()
        row = self.connection.execute(
            "SELECT id FROM companies WHERE canonical_name = ?;",
            (name.lower(),),
        ).fetchone()
        return row[0]

    def test_composite_workflow_requires_authentication(self) -> None:
        with TestClient(self.client.app, raise_server_exceptions=True) as client:
            response = client.post(
                "/api/v1/workflow/composite/refresh-to-sheets",
                json={
                    "spreadsheet_id": "sheet123",
                    "confirm_sheets_write": False,
                    "confirm_sqlite_source_of_truth": True,
                },
            )

        self.assertEqual(response.status_code, 401)

    def _seed_opening(self, company_id: int, posting_url: str = "https://testco.com/jobs/1") -> int:
        self.connection.execute(
            "INSERT INTO job_openings (company_id, raw_title, posting_url) VALUES (?, ?, ?);",
            (company_id, "Software Engineer", posting_url),
        )
        self.connection.commit()
        row = self.connection.execute(
            "SELECT id FROM job_openings WHERE company_id = ?;",
            (company_id,),
        ).fetchone()
        return row[0]

    def _seed_application(
        self,
        *,
        user_id: int,
        company_id: int,
        opening_id: int | None = None,
        status: str = "draft",
    ) -> int:
        application = create_application(
            self.connection,
            user_id=user_id,
            company_id=company_id,
            job_opening_id=opening_id,
            application_type="opening" if opening_id is not None else "spontaneous",
            status=status,
        )
        self.connection.commit()
        return application.id


# ---------------------------------------------------------------------------
# POST /workflow/composite/company-to-sheet — consent gate
# ---------------------------------------------------------------------------


class TestCompanyToSheetConsentGates(WorkflowCompositeAPIBase):
    def test_missing_confirm_sheets_write_returns_403(self) -> None:
        company_id = self._seed_company()
        response = self.client.post(
            "/api/v1/workflow/composite/company-to-sheet",
            json={
                "company_id": company_id,
                "spreadsheet_id": "sheet123",
                "confirm_sheets_write": False,
                "confirm_sqlite_source_of_truth": True,
            },
        )
        self.assertEqual(response.status_code, 403)
        data = response.json()
        self.assertEqual(data["code"], "SHEETS_WRITE_CONSENT_REQUIRED")

    def test_missing_confirm_sqlite_source_of_truth_returns_403(self) -> None:
        company_id = self._seed_company()
        response = self.client.post(
            "/api/v1/workflow/composite/company-to-sheet",
            json={
                "company_id": company_id,
                "spreadsheet_id": "sheet123",
                "confirm_sheets_write": True,
                "confirm_sqlite_source_of_truth": False,
            },
        )
        self.assertEqual(response.status_code, 403)
        data = response.json()
        self.assertEqual(data["code"], "SQLITE_SOURCE_OF_TRUTH_CONFIRMATION_REQUIRED")

    def test_company_not_found_returns_404(self) -> None:
        response = self.client.post(
            "/api/v1/workflow/composite/company-to-sheet",
            json={
                "company_id": 99999,
                "spreadsheet_id": "sheet123",
                "confirm_sheets_write": True,
                "confirm_sqlite_source_of_truth": True,
            },
        )
        self.assertEqual(response.status_code, 404)
        data = response.json()
        self.assertEqual(data["code"], "COMPANY_NOT_FOUND")

    @patch("app.server.routes.workflow_composite.build_sheets_client")
    @patch("app.server.routes.workflow_composite.write_applications_sheet")
    def test_success_creates_application_and_syncs(
        self, mock_write_apps: MagicMock, mock_build_client: MagicMock
    ) -> None:
        company_id = self._seed_company()
        mock_client = MagicMock()
        mock_build_client.return_value = mock_client

        response = self.client.post(
            "/api/v1/workflow/composite/company-to-sheet",
            json={
                "company_id": company_id,
                "spreadsheet_id": "sheet123",
                "status": "draft",
                "confirm_sheets_write": True,
                "confirm_sqlite_source_of_truth": True,
            },
        )
        self.assertEqual(response.status_code, 200)
        data = response.json()["data"]
        self.assertEqual(data["status"], "ok")
        self.assertEqual(data["company_id"], company_id)
        self.assertIn("application_id", data)
        self.assertEqual(data["spreadsheet_id"], "sheet123")
        self.assertTrue(data["sqlite_is_source_of_truth"])
        mock_write_apps.assert_called_once()

    @patch("app.server.routes.workflow_composite.build_sheets_client")
    @patch("app.server.routes.workflow_composite.write_applications_sheet")
    def test_company_to_sheet_syncs_only_authenticated_users_applications(
        self, mock_write_apps: MagicMock, mock_build_client: MagicMock
    ) -> None:
        company_id = self._seed_company()
        other_application_id = self._seed_application(user_id=1, company_id=company_id)
        headers, user_id = self._create_auth_headers("sheet-company-b@example.test")
        mock_build_client.return_value = MagicMock()

        response = self.client.post(
            "/api/v1/workflow/composite/company-to-sheet",
            headers=headers,
            json={
                "company_id": company_id,
                "spreadsheet_id": "sheet-owner-company",
                "status": "draft",
                "confirm_sheets_write": True,
                "confirm_sqlite_source_of_truth": True,
            },
        )

        self.assertEqual(response.status_code, 200)
        created_application_id = response.json()["data"]["application_id"]
        row = self.connection.execute(
            "SELECT user_id FROM applications WHERE id = ?;",
            (created_application_id,),
        ).fetchone()
        self.assertEqual(row[0], user_id)
        synced_records = mock_write_apps.call_args.args[3]
        self.assertEqual([record["application_id"] for record in synced_records], [created_application_id])
        self.assertNotIn(other_application_id, [record["application_id"] for record in synced_records])


# ---------------------------------------------------------------------------
# POST /workflow/composite/opening-to-sheet — consent gate
# ---------------------------------------------------------------------------


class TestOpeningToSheetConsentGates(WorkflowCompositeAPIBase):
    def test_missing_confirm_sheets_write_returns_403(self) -> None:
        company_id = self._seed_company()
        opening_id = self._seed_opening(company_id)
        response = self.client.post(
            "/api/v1/workflow/composite/opening-to-sheet",
            json={
                "opening_id": opening_id,
                "spreadsheet_id": "sheet123",
                "confirm_sheets_write": False,
                "confirm_sqlite_source_of_truth": True,
            },
        )
        self.assertEqual(response.status_code, 403)
        data = response.json()
        self.assertEqual(data["code"], "SHEETS_WRITE_CONSENT_REQUIRED")

    def test_missing_confirm_sqlite_source_of_truth_returns_403(self) -> None:
        company_id = self._seed_company()
        opening_id = self._seed_opening(company_id)
        response = self.client.post(
            "/api/v1/workflow/composite/opening-to-sheet",
            json={
                "opening_id": opening_id,
                "spreadsheet_id": "sheet123",
                "confirm_sheets_write": True,
                "confirm_sqlite_source_of_truth": False,
            },
        )
        self.assertEqual(response.status_code, 403)
        data = response.json()
        self.assertEqual(data["code"], "SQLITE_SOURCE_OF_TRUTH_CONFIRMATION_REQUIRED")

    def test_opening_not_found_returns_404(self) -> None:
        response = self.client.post(
            "/api/v1/workflow/composite/opening-to-sheet",
            json={
                "opening_id": 99999,
                "spreadsheet_id": "sheet123",
                "confirm_sheets_write": True,
                "confirm_sqlite_source_of_truth": True,
            },
        )
        self.assertEqual(response.status_code, 404)
        data = response.json()
        self.assertEqual(data["code"], "OPENING_NOT_FOUND")

    @patch("app.server.routes.workflow_composite.build_sheets_client")
    @patch("app.server.routes.workflow_composite.write_applications_sheet")
    def test_success_creates_application_and_syncs(
        self, mock_write_apps: MagicMock, mock_build_client: MagicMock
    ) -> None:
        company_id = self._seed_company()
        opening_id = self._seed_opening(company_id)
        mock_client = MagicMock()
        mock_build_client.return_value = mock_client

        response = self.client.post(
            "/api/v1/workflow/composite/opening-to-sheet",
            json={
                "opening_id": opening_id,
                "spreadsheet_id": "sheet456",
                "status": "draft",
                "confirm_sheets_write": True,
                "confirm_sqlite_source_of_truth": True,
            },
        )
        self.assertEqual(response.status_code, 200)
        data = response.json()["data"]
        self.assertEqual(data["status"], "ok")
        self.assertEqual(data["opening_id"], opening_id)
        self.assertEqual(data["company_id"], company_id)
        self.assertIn("application_id", data)
        self.assertEqual(data["spreadsheet_id"], "sheet456")
        self.assertTrue(data["sqlite_is_source_of_truth"])
        mock_write_apps.assert_called_once()

    @patch("app.server.routes.workflow_composite.build_sheets_client")
    @patch("app.server.routes.workflow_composite.write_applications_sheet")
    def test_opening_to_sheet_syncs_only_authenticated_users_applications(
        self, mock_write_apps: MagicMock, mock_build_client: MagicMock
    ) -> None:
        company_id = self._seed_company()
        opening_id = self._seed_opening(company_id)
        other_application_id = self._seed_application(user_id=1, company_id=company_id, opening_id=opening_id)
        headers, user_id = self._create_auth_headers("sheet-opening-b@example.test")
        mock_build_client.return_value = MagicMock()

        response = self.client.post(
            "/api/v1/workflow/composite/opening-to-sheet",
            headers=headers,
            json={
                "opening_id": opening_id,
                "spreadsheet_id": "sheet-owner-opening",
                "status": "draft",
                "confirm_sheets_write": True,
                "confirm_sqlite_source_of_truth": True,
            },
        )

        self.assertEqual(response.status_code, 200)
        created_application_id = response.json()["data"]["application_id"]
        row = self.connection.execute(
            "SELECT user_id FROM applications WHERE id = ?;",
            (created_application_id,),
        ).fetchone()
        self.assertEqual(row[0], user_id)
        synced_records = mock_write_apps.call_args.args[3]
        self.assertEqual([record["application_id"] for record in synced_records], [created_application_id])
        self.assertNotIn(other_application_id, [record["application_id"] for record in synced_records])


# ---------------------------------------------------------------------------
# POST /workflow/composite/refresh-to-sheets — consent gate
# ---------------------------------------------------------------------------


class TestRefreshToSheetsConsentGates(WorkflowCompositeAPIBase):
    def test_missing_confirm_sheets_write_returns_403(self) -> None:
        response = self.client.post(
            "/api/v1/workflow/composite/refresh-to-sheets",
            json={
                "spreadsheet_id": "sheet123",
                "confirm_sheets_write": False,
                "confirm_sqlite_source_of_truth": True,
            },
        )
        self.assertEqual(response.status_code, 403)
        data = response.json()
        self.assertEqual(data["code"], "SHEETS_WRITE_CONSENT_REQUIRED")

    def test_missing_confirm_sqlite_source_of_truth_returns_403(self) -> None:
        response = self.client.post(
            "/api/v1/workflow/composite/refresh-to-sheets",
            json={
                "spreadsheet_id": "sheet123",
                "confirm_sheets_write": True,
                "confirm_sqlite_source_of_truth": False,
            },
        )
        self.assertEqual(response.status_code, 403)
        data = response.json()
        self.assertEqual(data["code"], "SQLITE_SOURCE_OF_TRUTH_CONFIRMATION_REQUIRED")

    @patch("app.server.routes.workflow_composite.build_sheets_client")
    @patch("app.server.routes.workflow_composite.write_applications_sheet")
    @patch("app.server.routes.workflow_composite.write_openings_sheet")
    def test_success_syncs_openings_and_applications(
        self,
        mock_write_openings: MagicMock,
        mock_write_apps: MagicMock,
        mock_build_client: MagicMock,
    ) -> None:
        mock_client = MagicMock()
        mock_build_client.return_value = mock_client

        response = self.client.post(
            "/api/v1/workflow/composite/refresh-to-sheets",
            json={
                "spreadsheet_id": "sheet789",
                "confirm_sheets_write": True,
                "confirm_sqlite_source_of_truth": True,
            },
        )
        self.assertEqual(response.status_code, 200)
        data = response.json()["data"]
        self.assertEqual(data["status"], "ok")
        self.assertEqual(data["spreadsheet_id"], "sheet789")
        self.assertIn("openings_synced", data)
        self.assertIn("applications_synced", data)
        self.assertTrue(data["sqlite_is_source_of_truth"])
        mock_write_openings.assert_called_once()
        mock_write_apps.assert_called_once()

    @patch("app.server.routes.workflow_composite.build_sheets_client")
    @patch("app.server.routes.workflow_composite.write_applications_sheet")
    @patch("app.server.routes.workflow_composite.write_openings_sheet")
    def test_refresh_to_sheets_keeps_openings_global_but_applications_owner_scoped(
        self,
        mock_write_openings: MagicMock,
        mock_write_apps: MagicMock,
        mock_build_client: MagicMock,
    ) -> None:
        company_id = self._seed_company()
        opening_id = self._seed_opening(company_id)
        other_application_id = self._seed_application(user_id=1, company_id=company_id, opening_id=opening_id)
        headers, user_id = self._create_auth_headers("sheet-refresh-b@example.test")
        own_application_id = self._seed_application(
            user_id=user_id,
            company_id=company_id,
            opening_id=opening_id,
        )
        mock_build_client.return_value = MagicMock()

        response = self.client.post(
            "/api/v1/workflow/composite/refresh-to-sheets",
            headers=headers,
            json={
                "spreadsheet_id": "sheet-owner-refresh",
                "confirm_sheets_write": True,
                "confirm_sqlite_source_of_truth": True,
            },
        )

        self.assertEqual(response.status_code, 200)
        synced_openings = mock_write_openings.call_args.args[3]
        synced_applications = mock_write_apps.call_args.args[3]
        self.assertEqual([record["opening_id"] for record in synced_openings], [opening_id])
        self.assertEqual([record["application_id"] for record in synced_applications], [own_application_id])
        self.assertNotIn(other_application_id, [record["application_id"] for record in synced_applications])


# ---------------------------------------------------------------------------
# POST /workflow/artifacts/generate-letters — consent gate
# ---------------------------------------------------------------------------


class TestGenerateLettersConsentGates(WorkflowCompositeAPIBase):
    def test_generate_letters_requires_authentication(self) -> None:
        with TestClient(self.client.app, raise_server_exceptions=True) as client:
            response = client.post(
                "/api/v1/workflow/artifacts/generate-letters",
                json={"confirm_llm_usage": True, "dry_run": True},
            )

        self.assertEqual(response.status_code, 401)

    def test_missing_confirm_llm_usage_returns_403(self) -> None:
        response = self.client.post(
            "/api/v1/workflow/artifacts/generate-letters",
            json={"confirm_llm_usage": False},
        )
        self.assertEqual(response.status_code, 403)
        data = response.json()
        self.assertEqual(data["code"], "LLM_USAGE_CONSENT_REQUIRED")

    @patch("app.server.routes.workflow_composite.run_motivation_pipeline")
    def test_success_calls_pipeline(self, mock_pipeline: MagicMock) -> None:
        mock_pipeline.return_value = {"generated": 2, "skipped": 0, "errors": 0}

        response = self.client.post(
            "/api/v1/workflow/artifacts/generate-letters",
            json={"confirm_llm_usage": True, "dry_run": True, "limit": 5},
        )
        self.assertEqual(response.status_code, 200)
        data = response.json()["data"]
        self.assertEqual(data["status"], "ok")
        mock_pipeline.assert_called_once()
        _connection, _user_data_dir, output_dir = mock_pipeline.call_args.args[:3]
        self.assertEqual(output_dir, self.root_dir / "var" / "letters" / "user_1")
        _, kwargs = mock_pipeline.call_args
        self.assertTrue(kwargs.get("dry_run"))
        self.assertEqual(kwargs.get("limit"), 5)
        self.assertEqual(kwargs.get("user_id"), 1)

    @patch("app.server.routes.workflow_composite.run_motivation_pipeline")
    def test_generate_letters_uses_authenticated_user_artifact_dir(self, mock_pipeline: MagicMock) -> None:
        mock_pipeline.return_value = {"generated": 1, "skipped": 0, "errors": 0}
        headers, user_id = self._create_auth_headers("letters-b@example.test")

        response = self.client.post(
            "/api/v1/workflow/artifacts/generate-letters",
            headers=headers,
            json={"confirm_llm_usage": True, "dry_run": True},
        )

        self.assertEqual(response.status_code, 200)
        _connection, _user_data_dir, output_dir = mock_pipeline.call_args.args[:3]
        _, kwargs = mock_pipeline.call_args
        self.assertEqual(output_dir, self.root_dir / "var" / "letters" / f"user_{user_id}")
        self.assertNotEqual(output_dir, self.root_dir / "var" / "letters" / "user_1")
        self.assertEqual(kwargs.get("user_id"), user_id)

    @patch("app.server.routes.workflow_composite.run_motivation_pipeline")
    def test_custom_model_is_passed_through(self, mock_pipeline: MagicMock) -> None:
        mock_pipeline.return_value = {"generated": 0, "skipped": 0, "errors": 0}

        response = self.client.post(
            "/api/v1/workflow/artifacts/generate-letters",
            json={"confirm_llm_usage": True, "model": "my-custom-model"},
        )
        self.assertEqual(response.status_code, 200)
        mock_pipeline.assert_called_once()
        _, kwargs = mock_pipeline.call_args
        self.assertEqual(kwargs.get("model"), "my-custom-model")


# ---------------------------------------------------------------------------
# POST /workflow/artifacts/convert-letters-pdf
# ---------------------------------------------------------------------------


class TestConvertLettersPdf(WorkflowCompositeAPIBase):
    def test_convert_letters_requires_authentication(self) -> None:
        with TestClient(self.client.app, raise_server_exceptions=True) as client:
            response = client.post("/api/v1/workflow/artifacts/convert-letters-pdf", json={})

        self.assertEqual(response.status_code, 401)

    def test_letters_dir_not_found_returns_404(self) -> None:
        response = self.client.post("/api/v1/workflow/artifacts/convert-letters-pdf", json={})
        self.assertEqual(response.status_code, 404)
        data = response.json()
        self.assertEqual(data["code"], "LETTERS_DIR_NOT_FOUND")

    @patch("app.server.routes.workflow_composite.convert_letters_dir")
    def test_success_calls_convert(self, mock_convert: MagicMock) -> None:
        mock_convert.return_value = {"converted": 1, "skipped": 0, "errors": 0}
        letters_dir = self.root_dir / "var" / "letters" / "user_1"
        letters_dir.mkdir(parents=True, exist_ok=True)

        response = self.client.post("/api/v1/workflow/artifacts/convert-letters-pdf", json={})
        self.assertEqual(response.status_code, 200)
        data = response.json()["data"]
        self.assertEqual(data["status"], "ok")
        mock_convert.assert_called_once_with(letters_dir)

    @patch("app.server.routes.workflow_composite.convert_letters_dir")
    def test_user_cannot_convert_another_users_letters(self, mock_convert: MagicMock) -> None:
        (self.root_dir / "var" / "letters" / "user_1").mkdir(parents=True, exist_ok=True)
        headers, _user_id = self._create_auth_headers("letters-b@example.test")

        response = self.client.post(
            "/api/v1/workflow/artifacts/convert-letters-pdf",
            headers=headers,
            json={},
        )

        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.json()["code"], "LETTERS_DIR_NOT_FOUND")
        mock_convert.assert_not_called()


# ---------------------------------------------------------------------------
# dry_run semantics for composite Sheets routes (INIT-0153-J)
# ---------------------------------------------------------------------------


class TestCompanyToSheetDryRun(WorkflowCompositeAPIBase):
    """dry_run=True returns preview without creating application or writing Sheets."""

    def test_dry_run_returns_dry_run_status(self) -> None:
        company_id = self._seed_company("DryRunCo")
        resp = self.client.post(
            "/api/v1/workflow/composite/company-to-sheet",
            json={"company_id": company_id, "spreadsheet_id": "s1", "dry_run": True},
        )
        self.assertEqual(resp.status_code, 200)
        data = resp.json()["data"]
        self.assertEqual(data["status"], "dry_run")
        self.assertTrue(data["dry_run"])

    def test_dry_run_does_not_create_application(self) -> None:
        company_id = self._seed_company("DryRunCo2")
        before = self.connection.execute("SELECT COUNT(*) FROM applications;").fetchone()[0]
        self.client.post(
            "/api/v1/workflow/composite/company-to-sheet",
            json={"company_id": company_id, "spreadsheet_id": "s1", "dry_run": True},
        )
        after = self.connection.execute("SELECT COUNT(*) FROM applications;").fetchone()[0]
        self.assertEqual(before, after)

    @patch("app.server.routes.workflow_composite.build_sheets_client")
    def test_dry_run_does_not_call_sheets(self, mock_sheets: MagicMock) -> None:
        company_id = self._seed_company("DryRunCo3")
        self.client.post(
            "/api/v1/workflow/composite/company-to-sheet",
            json={"company_id": company_id, "spreadsheet_id": "s1", "dry_run": True},
        )
        mock_sheets.assert_not_called()

    def test_dry_run_company_not_found_still_returns_404(self) -> None:
        resp = self.client.post(
            "/api/v1/workflow/composite/company-to-sheet",
            json={"company_id": 99999, "spreadsheet_id": "s1", "dry_run": True},
        )
        self.assertEqual(resp.status_code, 404)

    def test_live_mode_still_requires_consent(self) -> None:
        company_id = self._seed_company("LiveCo")
        resp = self.client.post(
            "/api/v1/workflow/composite/company-to-sheet",
            json={"company_id": company_id, "spreadsheet_id": "s1", "dry_run": False},
        )
        self.assertEqual(resp.status_code, 403)
        self.assertEqual(resp.json()["code"], "SHEETS_WRITE_CONSENT_REQUIRED")


class TestOpeningToSheetDryRun(WorkflowCompositeAPIBase):
    """dry_run=True returns preview without creating application or writing Sheets."""

    def test_dry_run_returns_dry_run_status(self) -> None:
        company_id = self._seed_company("DryRunOpeningCo")
        opening_id = self._seed_opening(company_id)
        resp = self.client.post(
            "/api/v1/workflow/composite/opening-to-sheet",
            json={"opening_id": opening_id, "spreadsheet_id": "s1", "dry_run": True},
        )
        self.assertEqual(resp.status_code, 200)
        data = resp.json()["data"]
        self.assertEqual(data["status"], "dry_run")
        self.assertTrue(data["dry_run"])

    def test_dry_run_does_not_create_application(self) -> None:
        company_id = self._seed_company("DryRunOpeningCo2")
        opening_id = self._seed_opening(company_id)
        before = self.connection.execute("SELECT COUNT(*) FROM applications;").fetchone()[0]
        self.client.post(
            "/api/v1/workflow/composite/opening-to-sheet",
            json={"opening_id": opening_id, "spreadsheet_id": "s1", "dry_run": True},
        )
        after = self.connection.execute("SELECT COUNT(*) FROM applications;").fetchone()[0]
        self.assertEqual(before, after)

    @patch("app.server.routes.workflow_composite.build_sheets_client")
    def test_dry_run_does_not_call_sheets(self, mock_sheets: MagicMock) -> None:
        company_id = self._seed_company("DryRunOpeningCo3")
        opening_id = self._seed_opening(company_id)
        self.client.post(
            "/api/v1/workflow/composite/opening-to-sheet",
            json={"opening_id": opening_id, "spreadsheet_id": "s1", "dry_run": True},
        )
        mock_sheets.assert_not_called()

    def test_live_mode_still_requires_consent(self) -> None:
        company_id = self._seed_company("LiveOpeningCo")
        opening_id = self._seed_opening(company_id)
        resp = self.client.post(
            "/api/v1/workflow/composite/opening-to-sheet",
            json={"opening_id": opening_id, "spreadsheet_id": "s1", "dry_run": False},
        )
        self.assertEqual(resp.status_code, 403)
        self.assertEqual(resp.json()["code"], "SHEETS_WRITE_CONSENT_REQUIRED")


class TestRefreshToSheetsDryRun(WorkflowCompositeAPIBase):
    """dry_run=True returns row counts without writing to Sheets."""

    def test_dry_run_returns_dry_run_status(self) -> None:
        resp = self.client.post(
            "/api/v1/workflow/composite/refresh-to-sheets",
            json={"spreadsheet_id": "s1", "dry_run": True},
        )
        self.assertEqual(resp.status_code, 200)
        data = resp.json()["data"]
        self.assertEqual(data["status"], "dry_run")
        self.assertTrue(data["dry_run"])
        self.assertIn("would_sync_openings", data)
        self.assertIn("would_sync_applications", data)

    @patch("app.server.routes.workflow_composite.build_sheets_client")
    def test_dry_run_does_not_call_sheets(self, mock_sheets: MagicMock) -> None:
        self.client.post(
            "/api/v1/workflow/composite/refresh-to-sheets",
            json={"spreadsheet_id": "s1", "dry_run": True},
        )
        mock_sheets.assert_not_called()

    def test_live_mode_still_requires_consent(self) -> None:
        resp = self.client.post(
            "/api/v1/workflow/composite/refresh-to-sheets",
            json={"spreadsheet_id": "s1", "dry_run": False},
        )
        self.assertEqual(resp.status_code, 403)
        self.assertEqual(resp.json()["code"], "SHEETS_WRITE_CONSENT_REQUIRED")


if __name__ == "__main__":
    unittest.main()
