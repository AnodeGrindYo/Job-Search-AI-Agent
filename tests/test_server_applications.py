from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from app.db import connect_database
from app.db.persistence import create_application, create_company, create_job_opening
from app.server import create_app


class ServerApplicationsTests(unittest.TestCase):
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

    def _seed_company(self, *, name: str, canonical_name: str) -> int:
        company = create_company(
            self.connection,
            name=name,
            canonical_name=canonical_name,
        )
        self.connection.commit()
        return company.id

    def test_list_applications_returns_paginated_filtered_records(self) -> None:
        target_company_id = self._seed_company(name="ApplyCo", canonical_name="applyco")
        other_company_id = self._seed_company(name="Elsewhere", canonical_name="elsewhere")
        target_opening = create_job_opening(
            self.connection,
            company_id=target_company_id,
            raw_title="ML Engineer",
            posting_url="https://applyco/jobs/1",
            canonical_url="https://applyco/jobs/1",
        )
        other_opening = create_job_opening(
            self.connection,
            company_id=other_company_id,
            raw_title="Backend Engineer",
            posting_url="https://elsewhere/jobs/1",
            canonical_url="https://elsewhere/jobs/1",
        )
        create_application(
            self.connection,
            company_id=target_company_id,
            job_opening_id=target_opening.id,
            application_type="company_only_application",
            applied_at="2026-04-08T09:00:00",
            status="applied",
            notes="Sent via ATS",
        )
        create_application(
            self.connection,
            company_id=target_company_id,
            job_opening_id=target_opening.id,
            application_type="company_only_application",
            applied_at="2026-04-07T09:00:00",
            status="draft",
        )
        create_application(
            self.connection,
            company_id=other_company_id,
            job_opening_id=other_opening.id,
            application_type="email",
            applied_at="2026-04-06T09:00:00",
            status="applied",
        )
        self.connection.commit()

        response = self.client.get(
            "/api/v1/applications",
            params={
                "status": "applied",
                "company_id": target_company_id,
                "opening_id": target_opening.id,
                "sort": "applied_at",
                "order": "desc",
                "limit": 10,
                "offset": 0,
            },
        )

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["total"], 1)
        self.assertEqual(payload["limit"], 10)
        self.assertEqual(payload["offset"], 0)
        self.assertEqual(len(payload["data"]), 1)
        record = payload["data"][0]
        self.assertEqual(record["company_id"], target_company_id)
        self.assertEqual(record["job_opening_id"], target_opening.id)
        self.assertEqual(record["status"], "applied")
        self.assertEqual(record["company_name"], "ApplyCo")
        self.assertEqual(record["opening_title"], "ML Engineer")
        self.assertEqual(record["opening_url"], "https://applyco/jobs/1")

    def test_list_applications_offset_paginates(self) -> None:
        company_id = self._seed_company(name="OffsetCo", canonical_name="offsetco")
        first = create_application(
            self.connection,
            company_id=company_id,
            application_type="email",
            applied_at="2026-04-01T09:00:00",
            status="draft",
        )
        second = create_application(
            self.connection,
            company_id=company_id,
            application_type="email",
            applied_at="2026-04-02T09:00:00",
            status="applied",
        )
        third = create_application(
            self.connection,
            company_id=company_id,
            application_type="email",
            applied_at="2026-04-03T09:00:00",
            status="rejected",
        )
        self.connection.commit()

        response = self.client.get(
            "/api/v1/applications",
            params={"sort": "id", "order": "asc", "limit": 1, "offset": 1},
        )

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["total"], 3)
        self.assertEqual(len(payload["data"]), 1)
        self.assertEqual(payload["data"][0]["id"], second.id)
        self.assertNotEqual(payload["data"][0]["id"], first.id)
        self.assertNotEqual(payload["data"][0]["id"], third.id)

    def test_get_application_returns_detail(self) -> None:
        company_id = self._seed_company(name="DetailCo", canonical_name="detailco")
        opening = create_job_opening(
            self.connection,
            company_id=company_id,
            raw_title="Platform Engineer",
            posting_url="https://detailco/jobs/42",
            canonical_url="https://detailco/jobs/42",
        )
        application = create_application(
            self.connection,
            company_id=company_id,
            job_opening_id=opening.id,
            application_type="email",
            applied_at="2026-04-08T10:00:00",
            status="applied",
            contact_used="hr@detailco.example",
            notes="Custom note",
        )
        self.connection.commit()

        response = self.client.get(f"/api/v1/applications/{application.id}")

        self.assertEqual(response.status_code, 200)
        payload = response.json()["data"]
        self.assertEqual(payload["id"], application.id)
        self.assertEqual(payload["company_id"], company_id)
        self.assertEqual(payload["company_name"], "DetailCo")
        self.assertEqual(payload["company_canonical_name"], "detailco")
        self.assertEqual(payload["opening_title"], "Platform Engineer")
        self.assertEqual(payload["opening_url"], "https://detailco/jobs/42")
        self.assertEqual(payload["contact_used"], "hr@detailco.example")
        self.assertEqual(payload["notes"], "Custom note")

    def test_not_found_route_returns_api_error_shape(self) -> None:
        response = self.client.get("/api/v1/applications/999")

        self.assertEqual(response.status_code, 404)
        self.assertEqual(
            response.json(),
            {"error": "Application not found: 999", "code": "APPLICATION_NOT_FOUND"},
        )

    def test_invalid_sort_returns_400(self) -> None:
        response = self.client.get("/api/v1/applications", params={"sort": "bad-field"})

        self.assertEqual(response.status_code, 400)
        self.assertEqual(
            response.json(),
            {
                "error": "Unsupported sort field: bad-field",
                "code": "INVALID_SORT",
            },
        )

    def test_invalid_order_returns_400(self) -> None:
        response = self.client.get("/api/v1/applications", params={"order": "sideways"})

        self.assertEqual(response.status_code, 400)
        self.assertEqual(
            response.json(),
            {
                "error": "Unsupported order value: sideways",
                "code": "INVALID_ORDER",
            },
        )


if __name__ == "__main__":
    unittest.main()
