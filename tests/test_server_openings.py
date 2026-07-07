from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from app.db import connect_database
from app.db.persistence import create_application, create_company, create_job_opening, create_source
from app.db.persistence.users import create_session, create_user
from app.server import create_app


def _auth_headers(app) -> dict[str, str]:
    connection = connect_database(app.state.sqlite_path)
    try:
        token, _session = create_session(connection, 1, label="openings-api-test")
        connection.commit()
        return {"Authorization": f"Bearer {token}"}
    finally:
        connection.close()


class ServerOpeningsTests(unittest.TestCase):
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

    def _seed_company(self, *, name: str, canonical_name: str) -> int:
        company = create_company(
            self.connection,
            name=name,
            canonical_name=canonical_name,
        )
        self.connection.commit()
        return company.id

    def test_list_openings_returns_paginated_filtered_records(self) -> None:
        target_company_id = self._seed_company(name="Acme AI", canonical_name="acme-ai")
        other_company_id = self._seed_company(name="Beta Data", canonical_name="beta-data")
        source = create_source(
            self.connection,
            source_name="Acme Careers",
            source_type="company_site",
            root_url="https://acme.ai/jobs",
            status="active",
        )
        create_job_opening(
            self.connection,
            company_id=target_company_id,
            source_id=source.id,
            raw_title="Senior Python Engineer",
            normalized_title="Python Engineer",
            raw_location="Toulouse",
            normalized_location="Toulouse",
            remote_type="full_remote",
            contract_type="cdi",
            posting_url="https://acme.ai/jobs/1",
            canonical_url="https://acme.ai/jobs/1",
            relevance_score=0.95,
            status="qualified",
        )
        create_job_opening(
            self.connection,
            company_id=target_company_id,
            raw_title="Onsite QA Engineer",
            raw_location="Paris",
            remote_type="onsite",
            contract_type="cdi",
            posting_url="https://acme.ai/jobs/2",
            canonical_url="https://acme.ai/jobs/2",
            relevance_score=0.7,
            status="qualified",
        )
        create_job_opening(
            self.connection,
            company_id=other_company_id,
            raw_title="Remote Data Analyst",
            raw_location="Lyon",
            remote_type="full_remote",
            contract_type="freelance",
            posting_url="https://beta.dev/jobs/1",
            canonical_url="https://beta.dev/jobs/1",
            relevance_score=0.4,
            status="discovered",
        )
        self.connection.commit()

        response = self.client.get(
            "/api/v1/openings",
            params={
                "company_id": target_company_id,
                "remote_type": "full_remote",
                "contract_type": "cdi",
                "min_relevance": 0.9,
                "status": "qualified",
                "search": "Python",
                "sort": "relevance_score",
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
        self.assertEqual(payload["pagination"]["total"], 1)
        self.assertEqual(payload["pagination"]["limit"], 10)
        self.assertEqual(payload["pagination"]["offset"], 0)
        self.assertFalse(payload["pagination"]["has_more"])
        self.assertEqual(payload["items"], payload["data"])
        self.assertEqual(len(payload["data"]), 1)
        record = payload["data"][0]
        self.assertEqual(record["company_id"], target_company_id)
        self.assertEqual(record["company_name"], "Acme AI")
        self.assertEqual(record["source_name"], "Acme Careers")
        self.assertEqual(record["remote_type"], "full_remote")
        self.assertEqual(record["contract_type"], "cdi")
        self.assertEqual(record["status"], "qualified")
        self.assertEqual(record["opening_url"], "https://acme.ai/jobs/1")

    def test_list_openings_requires_authentication(self) -> None:
        with TestClient(self.app) as client:
            response = client.get("/api/v1/openings")

        self.assertEqual(response.status_code, 401)
        self.assertEqual(
            response.json(),
            {"detail": "Authentication required. Provide a Bearer token."},
        )

    def test_list_openings_offset_paginates(self) -> None:
        company_id = self._seed_company(name="Delta", canonical_name="delta")
        first = create_job_opening(
            self.connection,
            company_id=company_id,
            raw_title="A role",
            posting_url="https://delta/jobs/1",
            canonical_url="https://delta/jobs/1",
            relevance_score=0.9,
        )
        second = create_job_opening(
            self.connection,
            company_id=company_id,
            raw_title="B role",
            posting_url="https://delta/jobs/2",
            canonical_url="https://delta/jobs/2",
            relevance_score=0.8,
        )
        third = create_job_opening(
            self.connection,
            company_id=company_id,
            raw_title="C role",
            posting_url="https://delta/jobs/3",
            canonical_url="https://delta/jobs/3",
            relevance_score=0.7,
        )
        self.connection.commit()

        response = self.client.get(
            "/api/v1/openings",
            params={"sort": "created_at", "order": "asc", "limit": 1, "offset": 1},
        )

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["total"], 3)
        self.assertEqual(len(payload["data"]), 1)
        self.assertEqual(payload["data"][0]["id"], second.id)
        self.assertNotEqual(payload["data"][0]["id"], first.id)
        self.assertNotEqual(payload["data"][0]["id"], third.id)

    def test_get_opening_returns_detail(self) -> None:
        company_id = self._seed_company(name="OpenCo", canonical_name="openco")
        source = create_source(
            self.connection,
            source_name="OpenCo ATS",
            source_type="ats",
            root_url="https://openco.example/jobs",
            status="active",
        )
        opening = create_job_opening(
            self.connection,
            company_id=company_id,
            source_id=source.id,
            raw_title="Platform Engineer",
            normalized_title="Platform Engineer",
            raw_location="Remote Europe",
            remote_type="full_remote",
            contract_type="cdi",
            posting_url="https://openco.example/jobs/42",
            canonical_url="https://openco.example/jobs/42",
            relevance_score=0.88,
            status="qualified",
        )
        self.connection.commit()

        response = self.client.get(f"/api/v1/openings/{opening.id}")

        self.assertEqual(response.status_code, 200)
        payload = response.json()["data"]
        self.assertEqual(payload["id"], opening.id)
        self.assertEqual(payload["company_id"], company_id)
        self.assertEqual(payload["company_name"], "OpenCo")
        self.assertEqual(payload["company_canonical_name"], "openco")
        self.assertEqual(payload["source_name"], "OpenCo ATS")
        self.assertEqual(payload["applications_count"], 0)
        self.assertEqual(payload["opening_url"], "https://openco.example/jobs/42")

    def test_get_opening_counts_only_current_users_applications(self) -> None:
        company_id = self._seed_company(name="ScopedCo", canonical_name="scopedco")
        opening = create_job_opening(
            self.connection,
            company_id=company_id,
            raw_title="Office Assistant",
            posting_url="https://scopedco.example/jobs/42",
            canonical_url="https://scopedco.example/jobs/42",
        )
        create_application(
            self.connection,
            user_id=1,
            company_id=company_id,
            job_opening_id=opening.id,
            application_type="opening_application",
            status="draft",
        )
        other_user = create_user(
            self.connection,
            "opening-other@example.test",
            "Other User",
        )
        create_application(
            self.connection,
            user_id=other_user.id,
            company_id=company_id,
            job_opening_id=opening.id,
            application_type="opening_application",
            status="draft",
        )
        self.connection.commit()

        response = self.client.get(f"/api/v1/openings/{opening.id}")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["data"]["applications_count"], 1)

    def test_not_found_route_returns_api_error_shape(self) -> None:
        response = self.client.get("/api/v1/openings/999")

        self.assertEqual(response.status_code, 404)
        self.assertEqual(
            response.json(),
            {"error": {"code": "OPENING_NOT_FOUND", "message": "Opening not found: 999"}},
        )

    def test_invalid_sort_returns_400(self) -> None:
        response = self.client.get("/api/v1/openings", params={"sort": "bad-field"})

        self.assertEqual(response.status_code, 400)
        self.assertEqual(
            response.json(),
            {
                "error": {
                    "code": "INVALID_SORT",
                    "message": "Unsupported sort field: bad-field",
                },
            },
        )

    def test_invalid_order_returns_400(self) -> None:
        response = self.client.get("/api/v1/openings", params={"order": "sideways"})

        self.assertEqual(response.status_code, 400)
        self.assertEqual(
            response.json(),
            {
                "error": {
                    "code": "INVALID_ORDER",
                    "message": "Unsupported order value: sideways",
                },
            },
        )


if __name__ == "__main__":
    unittest.main()
