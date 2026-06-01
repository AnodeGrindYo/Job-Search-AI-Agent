"""Tests for company enrichment admin API routes — EVO-0099.

Covers:
  POST /api/v1/companies/import
  POST /api/v1/companies/sync-from-openings
  POST /api/v1/companies/batch/build-intelligence
  POST /api/v1/companies/batch/harvest-intelligence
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
from app.db.persistence.users import create_session
from app.server.app import create_app


def _auth_headers(sqlite_path: Path) -> dict[str, str]:
    connection = connect_database(sqlite_path)
    try:
        token, _session = create_session(connection, 1, label="companies-enrichment-api-test")
        connection.commit()
        return {"Authorization": f"Bearer {token}"}
    finally:
        connection.close()


class CompanyEnrichmentAPIBase(unittest.TestCase):
    def setUp(self) -> None:
        self.root_dir = Path(
            tempfile.mkdtemp(prefix="fjc_test_company_enrich_api_")
        ).resolve()
        config = load_config(self.root_dir)
        bootstrap_from_config(config)
        self.connection = connect_database(config.database.sqlite_path)
        app = create_app(root_dir=self.root_dir)
        self.client = TestClient(app, raise_server_exceptions=True)
        self.client.headers.update(_auth_headers(config.database.sqlite_path))

    def tearDown(self) -> None:
        self.connection.close()
        shutil.rmtree(self.root_dir, ignore_errors=True)

    def _seed_company(self, name: str = "TestCo", domain: str | None = None) -> int:
        self.connection.execute(
            "INSERT INTO companies (name, canonical_name, domain) VALUES (?, ?, ?);",
            (name, name.lower(), domain),
        )
        self.connection.commit()
        row = self.connection.execute(
            "SELECT id FROM companies WHERE canonical_name = ?;",
            (name.lower(),),
        ).fetchone()
        return row[0]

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


# ---------------------------------------------------------------------------
# POST /companies/import
# ---------------------------------------------------------------------------

class TestCompaniesImport(CompanyEnrichmentAPIBase):
    def test_import_creates_companies(self) -> None:
        payload = {
            "rows": [
                {"Entreprise": "Sopra Steria", "Commune (à préciser)": "Toulouse"},
                {"Entreprise": "Capgemini", "Commune (à préciser)": "Paris"},
            ],
            "name_col": "Entreprise",
            "city_col": "Commune (à préciser)",
        }
        response = self.client.post("/api/v1/companies/import", json=payload)
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIn("companies_created", data)
        self.assertGreaterEqual(data["companies_created"], 0)
        self.assertIn("total_rows", data)
        self.assertEqual(data["total_rows"], 2)

    def test_import_empty_rows_returns_zero_counts(self) -> None:
        payload = {"rows": []}
        response = self.client.post("/api/v1/companies/import", json=payload)
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["total_rows"], 0)

    def test_import_rows_with_empty_name_are_skipped(self) -> None:
        payload = {
            "rows": [
                {"Entreprise": "", "Commune (à préciser)": "Toulouse"},
            ]
        }
        response = self.client.post("/api/v1/companies/import", json=payload)
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["skipped"], 1)

    def test_import_missing_rows_field_returns_422(self) -> None:
        response = self.client.post("/api/v1/companies/import", json={})
        self.assertEqual(response.status_code, 422)


# ---------------------------------------------------------------------------
# POST /companies/sync-from-openings
# ---------------------------------------------------------------------------

class TestCompaniesSyncFromOpenings(CompanyEnrichmentAPIBase):
    def test_sync_backfills_domain(self) -> None:
        company_id = self._seed_company("NoDomainCo")
        self._seed_opening(company_id, "https://www.nodomaincorp.fr/jobs/1")

        response = self.client.post("/api/v1/companies/sync-from-openings")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["status"], "ok")
        self.assertIn("companies_created", data)
        self.assertGreaterEqual(data["companies_created"], 1)
        self.assertIn(company_id, data["created_ids"])

    def test_sync_skips_company_already_having_domain(self) -> None:
        company_id = self._seed_company("HasDomainCo", domain="hasdomain.com")
        self._seed_opening(company_id, "https://hasdomain.com/jobs/1")

        response = self.client.post("/api/v1/companies/sync-from-openings")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertNotIn(company_id, data.get("created_ids", []))

    def test_sync_no_openings_returns_zero_updates(self) -> None:
        response = self.client.post("/api/v1/companies/sync-from-openings")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["companies_created"], 0)


# ---------------------------------------------------------------------------
# POST /companies/batch/build-intelligence
# ---------------------------------------------------------------------------

class TestCompanyBatchBuildIntelligence(CompanyEnrichmentAPIBase):
    def test_requires_confirm_when_llm_enabled(self) -> None:
        response = self.client.post(
            "/api/v1/companies/batch/build-intelligence",
            json={"skip_llm": False, "confirm": False},
        )
        self.assertEqual(response.status_code, 400)
        data = response.json()
        self.assertEqual(data["code"], "LLM_CONSENT_REQUIRED")

    def test_skip_llm_true_proceeds_without_consent(self) -> None:
        with patch(
            "app.enrichment.company_intelligence.run_intelligence_pipeline",
            return_value={"built_ids": [], "skipped_ids": [], "status": "ok"},
        ):
            response = self.client.post(
                "/api/v1/companies/batch/build-intelligence",
                json={"skip_llm": True},
            )
        self.assertEqual(response.status_code, 200)

    def test_skip_llm_true_with_empty_db_returns_ok(self) -> None:
        response = self.client.post(
            "/api/v1/companies/batch/build-intelligence",
            json={"skip_llm": True},
        )
        self.assertEqual(response.status_code, 200)

    def test_confirm_true_with_llm_enabled_proceeds(self) -> None:
        with patch(
            "app.enrichment.company_intelligence.run_intelligence_pipeline",
            return_value={"built_ids": [], "skipped_ids": [], "status": "ok"},
        ):
            response = self.client.post(
                "/api/v1/companies/batch/build-intelligence",
                json={"skip_llm": False, "confirm": True},
            )
        self.assertEqual(response.status_code, 200)


# ---------------------------------------------------------------------------
# POST /companies/batch/harvest-intelligence
# ---------------------------------------------------------------------------

class TestCompanyBatchHarvestIntelligence(CompanyEnrichmentAPIBase):
    def test_requires_confirm_when_not_dry_run(self) -> None:
        response = self.client.post(
            "/api/v1/companies/batch/harvest-intelligence",
            json={"dry_run": False, "confirm": False},
        )
        self.assertEqual(response.status_code, 400)
        data = response.json()
        self.assertEqual(data["code"], "NETWORK_CONSENT_REQUIRED")

    def test_dry_run_true_proceeds_without_consent(self) -> None:
        with patch(
            "app.enrichment.company_evidence_harvest.run_evidence_harvest_pipeline",
            return_value={"harvested_ids": [], "skipped_ids": [], "status": "ok"},
        ):
            response = self.client.post(
                "/api/v1/companies/batch/harvest-intelligence",
                json={"dry_run": True},
            )
        self.assertEqual(response.status_code, 200)

    def test_dry_run_true_with_empty_db_returns_ok(self) -> None:
        response = self.client.post(
            "/api/v1/companies/batch/harvest-intelligence",
            json={"dry_run": True},
        )
        self.assertEqual(response.status_code, 200)

    def test_confirm_true_not_dry_run_proceeds(self) -> None:
        with patch(
            "app.enrichment.company_evidence_harvest.run_evidence_harvest_pipeline",
            return_value={"harvested_ids": [], "skipped_ids": [], "status": "ok"},
        ):
            response = self.client.post(
                "/api/v1/companies/batch/harvest-intelligence",
                json={"dry_run": False, "confirm": True},
            )
        self.assertEqual(response.status_code, 200)


if __name__ == "__main__":
    unittest.main()
