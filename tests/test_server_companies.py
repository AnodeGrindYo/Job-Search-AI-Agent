from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.db import connect_database
from app.db.persistence import (
    create_application,
    create_company,
    create_company_intelligence,
    create_job_opening,
)
from app.db.persistence.users import create_session, create_user
from app.server import create_app


def _auth_headers(app) -> dict[str, str]:
    connection = connect_database(app.state.sqlite_path)
    try:
        token, _session = create_session(connection, 1, label="companies-api-test")
        connection.commit()
        return {"Authorization": f"Bearer {token}"}
    finally:
        connection.close()


class ServerCompaniesTests(unittest.TestCase):
    def setUp(self) -> None:
        self._temp_dir = tempfile.TemporaryDirectory()
        self.root_dir = Path(self._temp_dir.name)
        self.app = create_app(root_dir=self.root_dir)
        self.connection = connect_database(self.app.state.sqlite_path)
        self.client = TestClient(self.app)
        self.client.headers.update(_auth_headers(self.app))

    def tearDown(self) -> None:
        self.client.close()
        self.connection.close()
        self._temp_dir.cleanup()

    def _seed_company(
        self,
        *,
        name: str,
        canonical_name: str,
        fit_score: float | None = None,
        priority_score: float | None = None,
        sector: str | None = None,
        domain: str | None = None,
    ) -> int:
        company = create_company(
            self.connection,
            name=name,
            canonical_name=canonical_name,
            fit_score=fit_score,
            priority_score=priority_score,
            sector=sector,
            domain=domain,
        )
        self.connection.commit()
        return company.id

    def test_list_companies_returns_paginated_filtered_records(self) -> None:
        acme_id = self._seed_company(
            name="Acme AI",
            canonical_name="acme-ai",
            fit_score=0.8,
            priority_score=0.9,
            sector="AI",
            domain="acme.ai",
        )
        beta_id = self._seed_company(
            name="Beta Data",
            canonical_name="beta-data",
            fit_score=0.4,
            priority_score=0.5,
            sector="Data",
            domain="beta.dev",
        )
        self._seed_company(
            name="Gamma Legacy",
            canonical_name="gamma-legacy",
            fit_score=0.1,
            priority_score=0.2,
            sector="Legacy",
            domain="gamma.example",
        )
        create_company_intelligence(
            self.connection,
            company_id=acme_id,
            summary_short="Strong AI company",
            investigation_status="completed",
            investigation_confidence=0.8,
        )
        opening = create_job_opening(
            self.connection,
            company_id=acme_id,
            raw_title="Senior Python Engineer",
            posting_url="https://acme.ai/jobs/1",
            canonical_url="https://acme.ai/jobs/1",
            relevance_score=0.95,
        )
        create_application(
            self.connection,
            company_id=acme_id,
            job_opening_id=opening.id,
            application_type="company_only_application",
            status="draft",
        )
        create_job_opening(
            self.connection,
            company_id=beta_id,
            raw_title="Data Engineer",
            posting_url="https://beta.dev/jobs/1",
            canonical_url="https://beta.dev/jobs/1",
            relevance_score=0.55,
        )
        self.connection.commit()

        response = self.client.get(
            "/api/v1/companies",
            params={
                "search": "a",
                "min_score": 0.45,
                "has_intelligence": "true",
                "sort": "score",
                "order": "desc",
                "limit": 1,
                "offset": 0,
            },
        )

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["total"], 1)
        self.assertEqual(payload["limit"], 1)
        self.assertEqual(payload["offset"], 0)
        self.assertEqual(
            payload["pagination"],
            {"limit": 1, "offset": 0, "total": 1, "has_more": False},
        )
        self.assertEqual(payload["items"], payload["data"])
        self.assertEqual(len(payload["data"]), 1)
        self.assertEqual(payload["data"][0]["id"], acme_id)
        self.assertTrue(payload["data"][0]["has_intelligence"])
        self.assertEqual(payload["data"][0]["openings_count"], 1)
        self.assertEqual(payload["data"][0]["applications_count"], 1)

    def test_list_companies_requires_authentication(self) -> None:
        with TestClient(self.app) as client:
            response = client.get("/api/v1/companies")

        self.assertEqual(response.status_code, 401)
        self.assertEqual(
            response.json(),
            {"detail": "Authentication required. Provide a Bearer token."},
        )

    def test_list_companies_offset_paginates(self) -> None:
        first_id = self._seed_company(
            name="Alpha",
            canonical_name="alpha",
            fit_score=0.2,
            priority_score=0.4,
        )
        second_id = self._seed_company(
            name="Beta",
            canonical_name="beta",
            fit_score=0.3,
            priority_score=0.5,
        )
        third_id = self._seed_company(
            name="Gamma",
            canonical_name="gamma",
            fit_score=0.4,
            priority_score=0.6,
        )
        self.connection.commit()

        response = self.client.get(
            "/api/v1/companies",
            params={"sort": "name", "order": "asc", "limit": 1, "offset": 1},
        )

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["total"], 3)
        self.assertEqual(len(payload["data"]), 1)
        self.assertEqual(payload["data"][0]["id"], second_id)
        self.assertNotEqual(payload["data"][0]["id"], first_id)
        self.assertNotEqual(payload["data"][0]["id"], third_id)

    def test_get_company_returns_detail_with_counts(self) -> None:
        company_id = self._seed_company(
            name="Delta",
            canonical_name="delta",
            fit_score=0.7,
            priority_score=0.8,
        )
        opening = create_job_opening(
            self.connection,
            company_id=company_id,
            raw_title="Backend Engineer",
            posting_url="https://delta/jobs/1",
            canonical_url="https://delta/jobs/1",
            relevance_score=0.7,
        )
        create_application(
            self.connection,
            company_id=company_id,
            job_opening_id=opening.id,
            application_type="company_only_application",
            status="draft",
        )
        create_company_intelligence(
            self.connection,
            company_id=company_id,
            summary_short="Relevant company",
            investigation_status="completed",
            investigation_confidence=0.9,
        )
        self.connection.commit()

        response = self.client.get(f"/api/v1/companies/{company_id}")

        self.assertEqual(response.status_code, 200)
        payload = response.json()["data"]
        self.assertEqual(payload["id"], company_id)
        self.assertEqual(payload["openings_count"], 1)
        self.assertEqual(payload["applications_count"], 1)
        self.assertTrue(payload["has_intelligence"])

    def test_put_company_updates_partial_fields_and_preserves_rest(self) -> None:
        company_id = self._seed_company(
            name="MutableCo",
            canonical_name="mutableco",
            fit_score=0.6,
            priority_score=0.7,
            sector="AI",
            domain="mutable.example",
        )
        self.connection.execute(
            """
            UPDATE companies
            SET headquarters_city = ?, has_toulouse_presence = ?, careers_url = ?, notes = ?
            WHERE id = ?;
            """,
            ("Toulouse", 1, "https://mutable.example/jobs", "Original note", company_id),
        )
        self.connection.commit()

        response = self.client.put(
            f"/api/v1/companies/{company_id}",
            json={
                "name": "MutableCo Labs",
                "priority_score": 0.95,
                "notes": "Updated note",
            },
        )

        self.assertEqual(response.status_code, 200)
        payload = response.json()["data"]
        self.assertEqual(payload["id"], company_id)
        self.assertEqual(payload["name"], "MutableCo Labs")
        self.assertEqual(payload["priority_score"], 0.95)
        self.assertEqual(payload["notes"], "Updated note")
        self.assertEqual(payload["canonical_name"], "mutableco")
        self.assertEqual(payload["domain"], "mutable.example")
        self.assertEqual(payload["headquarters_city"], "Toulouse")
        self.assertTrue(payload["has_toulouse_presence"])
        self.assertEqual(payload["careers_url"], "https://mutable.example/jobs")

    def test_put_company_rejects_empty_or_invalid_payload(self) -> None:
        company_id = self._seed_company(name="ValidateCo", canonical_name="validateco")

        empty_response = self.client.put(f"/api/v1/companies/{company_id}", json={})
        self.assertEqual(empty_response.status_code, 400)
        self.assertEqual(
            empty_response.json(),
            {
                "error": {
                    "code": "INVALID_COMPANY_UPDATE",
                    "message": "Empty update payload",
                }
            },
        )

        blank_name_response = self.client.put(
            f"/api/v1/companies/{company_id}",
            json={"name": "   "},
        )
        self.assertEqual(blank_name_response.status_code, 400)
        self.assertEqual(
            blank_name_response.json(),
            {
                "error": {
                    "code": "INVALID_COMPANY_UPDATE",
                    "message": "name cannot be empty",
                }
            },
        )

    def test_put_company_rejects_canonical_name_conflict(self) -> None:
        first_id = self._seed_company(name="FirstCo", canonical_name="firstco")
        self._seed_company(name="SecondCo", canonical_name="secondco")

        response = self.client.put(
            f"/api/v1/companies/{first_id}",
            json={"canonical_name": "secondco"},
        )

        self.assertEqual(response.status_code, 409)
        self.assertEqual(
            response.json(),
            {
                "error": {
                    "code": "COMPANY_CANONICAL_NAME_CONFLICT",
                    "message": "Canonical name already exists: secondco",
                }
            },
        )

    @patch("app.server.routes.companies._run_company_recrawl")
    def test_post_company_recrawl_returns_structured_summary(self, mock_recrawl) -> None:
        company_id = self._seed_company(name="RecrawlCo", canonical_name="recrawlco")
        mock_recrawl.return_value = {
            "company_id": company_id,
            "company": {"id": company_id, "name": "RecrawlCo"},
            "harvest": {"status": "ok", "total_harvested": 1},
            "intelligence": {"status": "ok", "total_built": 1},
            "skip_llm": True,
            "dry_run": False,
        }

        response = self.client.post(
            f"/api/v1/companies/{company_id}/recrawl",
            json={
                "max_pages_per_company": 5,
                "include_opening_urls": True,
                "include_source_urls": True,
                "skip_llm": True,
                "dry_run": False,
            },
        )

        self.assertEqual(response.status_code, 200)
        payload = response.json()["data"]
        self.assertEqual(payload["company_id"], company_id)
        self.assertEqual(payload["harvest"]["total_harvested"], 1)
        self.assertEqual(payload["intelligence"]["total_built"], 1)
        called_payload = mock_recrawl.call_args.kwargs["payload"]
        self.assertEqual(mock_recrawl.call_args.kwargs["company_id"], company_id)
        self.assertEqual(called_payload.max_pages_per_company, 5)
        self.assertTrue(called_payload.include_source_urls)

    @patch("app.enrichment.company_intelligence.run_intelligence_pipeline")
    @patch("app.enrichment.company_evidence_harvest.run_evidence_harvest_pipeline")
    def test_post_company_recrawl_orchestrates_existing_pipelines(
        self,
        mock_harvest,
        mock_intelligence,
    ) -> None:
        company_id = self._seed_company(name="OrchestrateCo", canonical_name="orchestrateco")
        mock_harvest.return_value = {"status": "ok", "total_harvested": 1}
        mock_intelligence.return_value = {"status": "ok", "total_built": 1}

        response = self.client.post(
            f"/api/v1/companies/{company_id}/recrawl",
            json={
                "max_pages_per_company": 7,
                "include_opening_urls": False,
                "include_source_urls": True,
                "skip_llm": True,
                "dry_run": True,
            },
        )

        self.assertEqual(response.status_code, 200)
        payload = response.json()["data"]
        self.assertEqual(payload["company_id"], company_id)
        self.assertEqual(payload["company"]["id"], company_id)
        self.assertEqual(payload["harvest"]["total_harvested"], 1)
        self.assertEqual(payload["intelligence"]["total_built"], 1)
        self.assertTrue(payload["skip_llm"])
        self.assertTrue(payload["dry_run"])

        self.assertEqual(mock_harvest.call_args.kwargs["company_id"], company_id)
        self.assertEqual(mock_harvest.call_args.kwargs["max_pages_per_company"], 7)
        self.assertFalse(mock_harvest.call_args.kwargs["include_opening_urls"])
        self.assertTrue(mock_harvest.call_args.kwargs["include_source_urls"])
        self.assertTrue(mock_harvest.call_args.kwargs["dry_run"])
        self.assertEqual(mock_intelligence.call_args.kwargs["company_id"], company_id)
        self.assertTrue(mock_intelligence.call_args.kwargs["skip_llm"])

    def test_mutation_routes_return_not_found_shape(self) -> None:
        put_response = self.client.put("/api/v1/companies/999", json={"notes": "x"})
        self.assertEqual(put_response.status_code, 404)
        self.assertEqual(
            put_response.json(),
            {
                "error": {
                    "code": "COMPANY_NOT_FOUND",
                    "message": "Company not found: 999",
                }
            },
        )

        recrawl_response = self.client.post("/api/v1/companies/999/recrawl", json={})
        self.assertEqual(recrawl_response.status_code, 404)
        self.assertEqual(
            recrawl_response.json(),
            {
                "error": {
                    "code": "COMPANY_NOT_FOUND",
                    "message": "Company not found: 999",
                }
            },
        )

    def test_get_company_intelligence_returns_snapshot(self) -> None:
        company_id = self._seed_company(name="IntelCo", canonical_name="intelco")
        create_company_intelligence(
            self.connection,
            company_id=company_id,
            summary_short="Short summary",
            summary_long="Long summary",
            investigation_status="completed",
            investigation_confidence=0.75,
        )
        self.connection.commit()

        response = self.client.get(f"/api/v1/companies/{company_id}/intelligence")

        self.assertEqual(response.status_code, 200)
        payload = response.json()["data"]
        self.assertEqual(payload["company_id"], company_id)
        self.assertEqual(payload["summary_short"], "Short summary")

    def test_get_company_openings_returns_company_openings(self) -> None:
        company_id = self._seed_company(name="OpenCo", canonical_name="openco")
        other_company_id = self._seed_company(name="OtherCo", canonical_name="otherco")
        create_job_opening(
            self.connection,
            company_id=company_id,
            raw_title="Platform Engineer",
            posting_url="https://openco/jobs/1",
            canonical_url="https://openco/jobs/1",
            relevance_score=0.88,
        )
        create_job_opening(
            self.connection,
            company_id=other_company_id,
            raw_title="Irrelevant",
            posting_url="https://otherco/jobs/1",
            canonical_url="https://otherco/jobs/1",
            relevance_score=0.12,
        )
        self.connection.commit()

        response = self.client.get(f"/api/v1/companies/{company_id}/openings")

        self.assertEqual(response.status_code, 200)
        payload = response.json()["data"]
        self.assertEqual(len(payload), 1)
        self.assertEqual(payload[0]["company_id"], company_id)
        self.assertEqual(payload[0]["raw_title"], "Platform Engineer")

    def test_get_company_applications_returns_company_applications(self) -> None:
        company_id = self._seed_company(name="ApplyCo", canonical_name="applyco")
        other_company_id = self._seed_company(name="Elsewhere", canonical_name="elsewhere")
        opening = create_job_opening(
            self.connection,
            company_id=company_id,
            raw_title="ML Engineer",
            posting_url="https://applyco/jobs/1",
            canonical_url="https://applyco/jobs/1",
            relevance_score=0.91,
        )
        create_application(
            self.connection,
            company_id=company_id,
            job_opening_id=opening.id,
            application_type="company_only_application",
            status="applied",
        )
        create_application(
            self.connection,
            company_id=other_company_id,
            application_type="company_only_application",
            status="draft",
        )
        self.connection.commit()

        response = self.client.get(f"/api/v1/companies/{company_id}/applications")

        self.assertEqual(response.status_code, 200)
        payload = response.json()["data"]
        self.assertEqual(len(payload), 1)
        self.assertEqual(payload[0]["company_id"], company_id)
        self.assertEqual(payload[0]["status"], "applied")

    def test_not_found_routes_return_api_error_shape(self) -> None:
        response = self.client.get("/api/v1/companies/999")
        self.assertEqual(response.status_code, 404)
        self.assertEqual(
            response.json(),
            {
                "error": {
                    "code": "COMPANY_NOT_FOUND",
                    "message": "Company not found: 999",
                }
            },
        )

        intelligence_response = self.client.get("/api/v1/companies/999/intelligence")
        self.assertEqual(intelligence_response.status_code, 404)
        self.assertEqual(
            intelligence_response.json(),
            {
                "error": {
                    "code": "COMPANY_NOT_FOUND",
                    "message": "Company not found: 999",
                }
            },
        )

    def test_invalid_sort_returns_400(self) -> None:
        response = self.client.get("/api/v1/companies", params={"sort": "bad-field"})

        self.assertEqual(response.status_code, 400)
        self.assertEqual(
            response.json(),
            {
                "error": {
                    "code": "INVALID_SORT",
                    "message": "Unsupported sort field: bad-field",
                }
            },
        )


class CompaniesAdminOnlyTests(unittest.TestCase):
    """INIT-0152-S: verify non-admin authenticated users get 403 on all mutation routes."""

    def setUp(self) -> None:
        self._temp_dir = tempfile.TemporaryDirectory()
        self.root_dir = Path(self._temp_dir.name)
        self.app = create_app(root_dir=self.root_dir)
        self.connection = connect_database(self.app.state.sqlite_path)
        self.client = TestClient(self.app)
        non_admin = create_user(
            self.connection,
            email="non-admin@test.example",
            display_name="Non Admin",
            is_admin=False,
        )
        self.connection.commit()
        token, _session = create_session(
            self.connection,
            non_admin.id,
            label="non-admin-companies-test",
        )
        self.connection.commit()
        self.client.headers.update({"Authorization": f"Bearer {token}"})
        company = create_company(
            self.connection,
            name="Admin Gate Corp",
            canonical_name="admin-gate-corp",
        )
        self.connection.commit()
        self.company_id = company.id

    def tearDown(self) -> None:
        self.client.close()
        self.connection.close()
        self._temp_dir.cleanup()

    def _assert_admin_required(self, response) -> None:
        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.json().get("detail"), "Admin access required.")

    # --- mutation routes: must return 403 for non-admin ---

    def test_put_company_requires_admin(self) -> None:
        response = self.client.put(
            f"/api/v1/companies/{self.company_id}",
            json={"notes": "should be forbidden"},
        )
        self._assert_admin_required(response)

    def test_post_company_recrawl_requires_admin(self) -> None:
        response = self.client.post(
            f"/api/v1/companies/{self.company_id}/recrawl",
            json={},
        )
        self._assert_admin_required(response)

    def test_post_companies_import_requires_admin(self) -> None:
        response = self.client.post(
            "/api/v1/companies/import",
            json={"rows": [{"Entreprise": "Forbidden Co"}]},
        )
        self._assert_admin_required(response)

    def test_post_companies_sync_from_openings_requires_admin(self) -> None:
        response = self.client.post("/api/v1/companies/sync-from-openings")
        self._assert_admin_required(response)

    def test_post_companies_batch_build_intelligence_requires_admin(self) -> None:
        response = self.client.post(
            "/api/v1/companies/batch/build-intelligence",
            json={"skip_llm": True},
        )
        self._assert_admin_required(response)

    def test_post_companies_batch_harvest_intelligence_requires_admin(self) -> None:
        response = self.client.post(
            "/api/v1/companies/batch/harvest-intelligence",
            json={"dry_run": True},
        )
        self._assert_admin_required(response)

    # --- read routes: non-admin must be allowed ---

    def test_get_companies_allowed_for_non_admin(self) -> None:
        response = self.client.get("/api/v1/companies")
        self.assertEqual(response.status_code, 200)

    def test_get_company_allowed_for_non_admin(self) -> None:
        response = self.client.get(f"/api/v1/companies/{self.company_id}")
        self.assertEqual(response.status_code, 200)

    def test_get_company_openings_allowed_for_non_admin(self) -> None:
        response = self.client.get(f"/api/v1/companies/{self.company_id}/openings")
        self.assertEqual(response.status_code, 200)

    def test_get_company_applications_allowed_for_non_admin(self) -> None:
        response = self.client.get(f"/api/v1/companies/{self.company_id}/applications")
        self.assertEqual(response.status_code, 200)


if __name__ == "__main__":
    unittest.main()
