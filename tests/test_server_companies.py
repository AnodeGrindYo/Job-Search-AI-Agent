from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from app.db import connect_database
from app.db.persistence import (
    create_application,
    create_company,
    create_company_intelligence,
    create_job_opening,
)
from app.server import create_app


class ServerCompaniesTests(unittest.TestCase):
    def setUp(self) -> None:
        self._temp_dir = tempfile.TemporaryDirectory()
        self.root_dir = Path(self._temp_dir.name)
        self.app = create_app(root_dir=self.root_dir)
        self.connection = connect_database(self.app.state.sqlite_path)
        self.client = TestClient(self.app)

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
        self.assertEqual(len(payload["data"]), 1)
        self.assertEqual(payload["data"][0]["id"], acme_id)
        self.assertTrue(payload["data"][0]["has_intelligence"])
        self.assertEqual(payload["data"][0]["openings_count"], 1)
        self.assertEqual(payload["data"][0]["applications_count"], 1)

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
            {"error": "Company not found: 999", "code": "COMPANY_NOT_FOUND"},
        )

        intelligence_response = self.client.get("/api/v1/companies/999/intelligence")
        self.assertEqual(intelligence_response.status_code, 404)
        self.assertEqual(
            intelligence_response.json(),
            {"error": "Company not found: 999", "code": "COMPANY_NOT_FOUND"},
        )

    def test_invalid_sort_returns_400(self) -> None:
        response = self.client.get("/api/v1/companies", params={"sort": "bad-field"})

        self.assertEqual(response.status_code, 400)
        self.assertEqual(
            response.json(),
            {
                "error": "Unsupported sort field: bad-field",
                "code": "INVALID_SORT",
            },
        )


if __name__ == "__main__":
    unittest.main()
