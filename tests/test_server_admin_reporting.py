from __future__ import annotations

import shutil
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

from fastapi.testclient import TestClient

from app.config import load_config
from app.db import bootstrap_from_config, connect_database
from app.db.persistence.users import create_session, create_user
from app.reporting.master_tracker import MASTER_TRACKER_COLUMNS
from app.server.app import create_app


def _make_env() -> tuple[Path, Path, TestClient]:
    root_dir = Path(tempfile.mkdtemp(prefix="fjc_test_admin_reporting_")).resolve()
    config = load_config(root_dir)
    sqlite_path = config.database.sqlite_path
    bootstrap_from_config(config)
    app = create_app(root_dir=root_dir)
    client = TestClient(app, raise_server_exceptions=True)
    return root_dir, sqlite_path, client


def _connect(sqlite_path: Path):
    return sqlite3.connect(sqlite_path)


def _auth_headers(sqlite_path: Path, *, is_admin: bool = True) -> dict[str, str]:
    conn = connect_database(sqlite_path)
    try:
        user_id = 1
        if not is_admin:
            user = create_user(
                conn,
                "admin-reporting-user@example.test",
                "Reporting User",
                is_admin=False,
            )
            user_id = user.id
        token, _session = create_session(
            conn,
            user_id,
            label="admin-reporting-api-test",
        )
        conn.commit()
        return {"Authorization": f"Bearer {token}"}
    finally:
        conn.close()


def _seed_company(sqlite_path: Path, company_id: int = 1) -> None:
    conn = _connect(sqlite_path)
    now = "2026-01-01 00:00:00"
    conn.execute(
        """
        INSERT INTO companies
        (id, name, canonical_name, domain, headquarters_city, company_type,
         sector, careers_url, has_toulouse_presence, fit_score, priority_score,
         notes, created_at, updated_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, 1, 0.9, 0.8, ?, ?, ?)
        """,
        (
            company_id,
            "AdminCo",
            "adminco",
            "adminco.example",
            "Toulouse",
            "esn",
            "data",
            "https://adminco.example/careers",
            "private note",
            now,
            now,
        ),
    )
    conn.commit()
    conn.close()


def _seed_opening(sqlite_path: Path, opening_id: int = 10, company_id: int = 1) -> None:
    conn = _connect(sqlite_path)
    now = "2026-01-01 00:00:00"
    conn.execute(
        """
        INSERT INTO job_openings
        (id, company_id, raw_title, posting_url, raw_location, remote_type,
         relevance_score, status, created_at, updated_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, 'active', ?, ?)
        """,
        (
            opening_id,
            company_id,
            "Data Engineer",
            "https://adminco.example/jobs/10",
            "Toulouse",
            "hybrid",
            0.92,
            now,
            now,
        ),
    )
    conn.commit()
    conn.close()


def _seed_application(
    sqlite_path: Path,
    application_id: int = 100,
    company_id: int = 1,
    opening_id: int = 10,
) -> None:
    conn = _connect(sqlite_path)
    conn.execute(
        """
        INSERT INTO applications
        (id, company_id, job_opening_id, applied_at, application_type, status, notes)
        VALUES (?, ?, ?, '2026-05-20', 'opening_application', 'sent', 'contains personal follow-up')
        """,
        (application_id, company_id, opening_id),
    )
    conn.commit()
    conn.close()


class AdminReportingExportTests(unittest.TestCase):
    def setUp(self) -> None:
        self.root_dir, self.sqlite_path, self.client = _make_env()
        self.client.headers.update(_auth_headers(self.sqlite_path))
        _seed_company(self.sqlite_path)
        _seed_opening(self.sqlite_path)
        _seed_application(self.sqlite_path)

    def tearDown(self) -> None:
        self.client.close()
        shutil.rmtree(self.root_dir, ignore_errors=True)

    def test_admin_reporting_requires_authentication(self) -> None:
        with TestClient(self.client.app, raise_server_exceptions=True) as client:
            response = client.get("/api/v1/admin/reporting/master-tracker")

        self.assertEqual(response.status_code, 401)

    def test_admin_reporting_rejects_non_admin_user(self) -> None:
        with TestClient(self.client.app, raise_server_exceptions=True) as client:
            response = client.get(
                "/api/v1/admin/reporting/master-tracker",
                headers=_auth_headers(self.sqlite_path, is_admin=False),
            )

        self.assertEqual(response.status_code, 403)

    def test_master_tracker_export_requires_personal_data_consent(self) -> None:
        response = self.client.get("/api/v1/admin/reporting/master-tracker")
        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.json()["code"], "PERSONAL_DATA_EXPORT_CONSENT_REQUIRED")

    def test_master_tracker_json_export_returns_projection_rows(self) -> None:
        response = self.client.get(
            "/api/v1/admin/reporting/master-tracker",
            params={"confirm_personal_data_export": "true"},
        )
        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["status"], "ok")
        self.assertEqual(payload["format"], "json")
        self.assertEqual(payload["exported_count"], 1)
        self.assertEqual(payload["columns"], list(MASTER_TRACKER_COLUMNS))
        self.assertEqual(payload["data"][0]["company_canonical_name"], "adminco")

    def test_openings_export_does_not_require_personal_data_consent(self) -> None:
        response = self.client.get("/api/v1/admin/exports/openings")
        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["exported_count"], 1)
        self.assertEqual(payload["data"][0]["title"], "Data Engineer")

    def test_applications_csv_export_requires_and_uses_consent(self) -> None:
        denied = self.client.get("/api/v1/admin/exports/applications", params={"format": "csv"})
        self.assertEqual(denied.status_code, 403)

        response = self.client.get(
            "/api/v1/admin/exports/applications",
            params={"format": "csv", "confirm_personal_data_export": "true"},
        )
        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["format"], "csv")
        self.assertIn("application_id,status,application_date", payload["content"])
        self.assertIn("contains personal follow-up", payload["content"])

    def test_proof_pack_writes_under_local_exports_dir_with_consent(self) -> None:
        response = self.client.post(
            "/api/v1/admin/reporting/proof-pack",
            json={
                "output_dir": "api-proof-pack",
                "include_json": True,
                "include_csv": False,
                "confirm_personal_data_export": True,
            },
        )
        self.assertEqual(response.status_code, 200)
        data = response.json()["data"]
        self.assertEqual(data["status"], "ok")
        self.assertIn("proof_summary.json", data["files_written"])
        self.assertTrue((self.root_dir / "var" / "exports" / "api-proof-pack" / "proof_summary.json").is_file())


class AdminReportingSheetsTests(unittest.TestCase):
    def setUp(self) -> None:
        self.root_dir, self.sqlite_path, self.client = _make_env()
        self.client.headers.update(_auth_headers(self.sqlite_path))
        _seed_company(self.sqlite_path)
        _seed_opening(self.sqlite_path)
        self.captured_rows: list[list[object]] = []

    def tearDown(self) -> None:
        self.client.close()
        shutil.rmtree(self.root_dir, ignore_errors=True)

    def _mock_client(self):
        worksheet = MagicMock()

        def capture_update(rows, **kwargs):
            self.captured_rows = rows

        worksheet.clear = MagicMock()
        worksheet.update = MagicMock(side_effect=capture_update)
        spreadsheet = MagicMock()
        spreadsheet.worksheet = MagicMock(return_value=worksheet)
        client = MagicMock()
        client.open_by_key = MagicMock(return_value=spreadsheet)
        return client

    def test_sheet_sync_requires_projection_consent(self) -> None:
        response = self.client.post(
            "/api/v1/admin/sheets/openings/sync",
            json={"spreadsheet_id": "sheet_123"},
        )
        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.json()["code"], "SHEETS_WRITE_CONSENT_REQUIRED")

    def test_openings_sheet_sync_writes_projection_when_confirmed(self) -> None:
        with patch(
            "app.server.routes.admin_reporting.build_sheets_client",
            return_value=self._mock_client(),
        ):
            response = self.client.post(
                "/api/v1/admin/sheets/openings/sync",
                json={
                    "spreadsheet_id": "sheet_123",
                    "confirm_sheets_write": True,
                    "confirm_sqlite_source_of_truth": True,
                },
            )
        self.assertEqual(response.status_code, 200)
        data = response.json()["data"]
        self.assertEqual(data["status"], "ok")
        self.assertTrue(data["sqlite_is_source_of_truth"])
        self.assertEqual(data["synced_count"], 1)
        self.assertEqual(self.captured_rows[0][0], "opening_id")


if __name__ == "__main__":
    unittest.main()
