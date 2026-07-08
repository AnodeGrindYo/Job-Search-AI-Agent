from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from app.cv_profile import upsert_cv_profile
from app.db import connect_database
from app.db.persistence import create_application, create_company, create_job_opening, create_source
from app.db.persistence.users import create_session, create_user
from app.qualification.profile import upsert_profile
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

    def test_list_openings_uses_profile_terms_before_showing_catalog(self) -> None:
        admin_company_id = self._seed_company(
            name="Office Services Lyon",
            canonical_name="office-services-lyon",
        )
        tech_company_id = self._seed_company(
            name="Backend Remote Inc",
            canonical_name="backend-remote-inc",
        )
        upsert_cv_profile(
            self.connection,
            user_id=1,
            headline="Assistante administrative junior",
            target_roles=["Assistant administratif", "Agent accueil administratif"],
            core_skills=["Accueil", "Word", "Excel", "Relation client"],
        )
        expected = create_job_opening(
            self.connection,
            company_id=admin_company_id,
            raw_title="Assistant administratif polyvalent",
            normalized_title="assistant administratif",
            raw_location="Lyon",
            normalized_location="Lyon",
            description_text="Accueil, dossiers administratifs et relation client.",
            posting_url="https://office.example/jobs/admin",
            canonical_url="https://office.example/jobs/admin",
            relevance_score=0.8,
        )
        rejected = create_job_opening(
            self.connection,
            company_id=tech_company_id,
            raw_title="Senior AI Backend Engineer Python",
            normalized_title="backend python engineer",
            raw_location="USA Only",
            normalized_location="USA",
            remote_type="full_remote",
            description_text=(
                "Agentic AI assistant services for a remote engineering platform."
            ),
            posting_url="https://tech.example/jobs/backend",
            canonical_url="https://tech.example/jobs/backend",
            relevance_score=0.99,
        )
        self.connection.commit()

        response = self.client.get(
            "/api/v1/openings",
            params={"sort": "relevance_score", "order": "desc"},
        )

        self.assertEqual(response.status_code, 200)
        ids = [item["id"] for item in response.json()["data"]]
        self.assertIn(expected.id, ids)
        self.assertNotIn(rejected.id, ids)

    def test_list_openings_excludes_rejected_by_default(self) -> None:
        company_id = self._seed_company(
            name="Default Filter Co",
            canonical_name="default-filter-co",
        )
        rejected = create_job_opening(
            self.connection,
            company_id=company_id,
            raw_title="Office Assistant rejected",
            posting_url="https://default.example/jobs/rejected",
            canonical_url="https://default.example/jobs/rejected",
            relevance_score=0.99,
            status="rejected",
        )
        retained = create_job_opening(
            self.connection,
            company_id=company_id,
            raw_title="Office Assistant retained",
            posting_url="https://default.example/jobs/retained",
            canonical_url="https://default.example/jobs/retained",
            relevance_score=0.1,
            status="qualified",
        )
        self.connection.commit()

        default_response = self.client.get(
            "/api/v1/openings",
            params={"sort": "relevance_score", "order": "desc"},
        )
        rejected_response = self.client.get(
            "/api/v1/openings",
            params={"status": "rejected", "sort": "relevance_score", "order": "desc"},
        )

        self.assertEqual(default_response.status_code, 200)
        default_ids = [item["id"] for item in default_response.json()["data"]]
        self.assertIn(retained.id, default_ids)
        self.assertNotIn(rejected.id, default_ids)

        self.assertEqual(rejected_response.status_code, 200)
        rejected_ids = [item["id"] for item in rejected_response.json()["data"]]
        self.assertIn(rejected.id, rejected_ids)

    def test_list_openings_uses_profile_location_before_showing_onsite_roles(self) -> None:
        company_id = self._seed_company(
            name="Location Filter Co",
            canonical_name="location-filter-co",
        )
        upsert_cv_profile(
            self.connection,
            user_id=1,
            headline="Assistante administrative junior",
            target_roles=["Administrative Assistant"],
            core_skills=["Accueil", "Dossiers"],
        )
        upsert_profile(
            self.connection,
            user_id=1,
            onsite_zones=["Lyon", "Villeurbanne"],
            remote_level="partial",
        )
        lyon = create_job_opening(
            self.connection,
            company_id=company_id,
            raw_title="Administrative Assistant",
            raw_location="Lyon",
            normalized_location="Lyon",
            remote_type="onsite",
            posting_url="https://location.example/jobs/lyon",
            canonical_url="https://location.example/jobs/lyon",
            relevance_score=0.8,
            status="qualified",
        )
        remote = create_job_opening(
            self.connection,
            company_id=company_id,
            raw_title="Administrative Assistant remote",
            raw_location="Remote Europe",
            normalized_location="Remote Europe",
            remote_type="full_remote",
            posting_url="https://location.example/jobs/remote",
            canonical_url="https://location.example/jobs/remote",
            relevance_score=0.7,
            status="qualified",
        )
        chicago = create_job_opening(
            self.connection,
            company_id=company_id,
            raw_title="Administrative Assistant",
            raw_location="Chicago",
            normalized_location="Chicago",
            remote_type="onsite",
            posting_url="https://location.example/jobs/chicago",
            canonical_url="https://location.example/jobs/chicago",
            relevance_score=0.99,
            status="qualified",
        )
        self.connection.commit()

        response = self.client.get(
            "/api/v1/openings",
            params={"sort": "relevance_score", "order": "desc"},
        )

        self.assertEqual(response.status_code, 200)
        ids = [item["id"] for item in response.json()["data"]]
        self.assertIn(lyon.id, ids)
        self.assertIn(remote.id, ids)
        self.assertNotIn(chicago.id, ids)

    def test_list_openings_does_not_show_wrong_location_when_strict_profile_has_no_result(self) -> None:
        company_id = self._seed_company(
            name="Fallback Location Co",
            canonical_name="fallback-location-co",
        )
        upsert_cv_profile(
            self.connection,
            user_id=1,
            headline="Assistante administrative junior",
            target_roles=["Administrative Assistant"],
            core_skills=["Accueil"],
        )
        upsert_profile(
            self.connection,
            user_id=1,
            onsite_zones=["Lyon"],
            remote_level="partial",
        )
        fallback = create_job_opening(
            self.connection,
            company_id=company_id,
            raw_title="Administrative Assistant",
            raw_location="Chicago",
            normalized_location="Chicago",
            remote_type="onsite",
            posting_url="https://fallback.example/jobs/admin",
            canonical_url="https://fallback.example/jobs/admin",
            relevance_score=0.9,
            status="qualified",
        )
        self.connection.commit()

        response = self.client.get(
            "/api/v1/openings",
            params={"sort": "relevance_score", "order": "desc"},
        )

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        ids = [item["id"] for item in payload["data"]]
        self.assertNotIn(fallback.id, ids)
        self.assertEqual(payload["total"], 0)

    def test_list_openings_requires_role_phrase_not_single_noisy_token(self) -> None:
        company_id = self._seed_company(
            name="Role Phrase Co",
            canonical_name="role-phrase-co",
        )
        upsert_cv_profile(
            self.connection,
            user_id=1,
            headline="Assistante administrative debutante",
            target_roles=["Assistante administrative debutante", "Agent accueil"],
            core_skills=["Accueil", "Word"],
        )
        upsert_profile(
            self.connection,
            user_id=1,
            onsite_zones=["Lille", "Roubaix"],
            remote_level="partial",
        )
        expected = create_job_opening(
            self.connection,
            company_id=company_id,
            raw_title="Assistant administratif",
            normalized_title="assistant administratif",
            raw_location="Lille",
            normalized_location="Lille",
            posting_url="https://role.example/jobs/admin",
            canonical_url="https://role.example/jobs/admin",
            relevance_score=0.7,
            status="qualified",
        )
        wrong = create_job_opening(
            self.connection,
            company_id=company_id,
            raw_title="Data Scientist stage",
            normalized_title="data scientist",
            raw_location="Paris",
            normalized_location="Paris",
            description_text="Stage data science avec communication equipe.",
            posting_url="https://role.example/jobs/data",
            canonical_url="https://role.example/jobs/data",
            relevance_score=0.95,
            status="qualified",
        )
        self.connection.commit()

        response = self.client.get(
            "/api/v1/openings",
            params={"sort": "relevance_score", "order": "desc"},
        )

        self.assertEqual(response.status_code, 200)
        ids = [item["id"] for item in response.json()["data"]]
        self.assertIn(expected.id, ids)
        self.assertNotIn(wrong.id, ids)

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

    def test_get_opening_rewrites_legacy_toulouse_rejection_for_current_profile(self) -> None:
        company_id = self._seed_company(name="LegacyScoreCo", canonical_name="legacyscoreco")
        upsert_profile(
            self.connection,
            user_id=1,
            onsite_zones=["Lyon", "Villeurbanne"],
            remote_level="partial",
        )
        opening = create_job_opening(
            self.connection,
            company_id=company_id,
            raw_title="Administrative Assistant",
            raw_location="Chicago",
            posting_url="https://legacy.example/jobs/admin",
            canonical_url="https://legacy.example/jobs/admin",
            rejection_reasons='["Onsite/hybrid outside Toulouse area"]',
            status="qualified",
        )
        self.connection.commit()

        response = self.client.get(f"/api/v1/openings/{opening.id}")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json()["data"]["rejection_reasons"],
            '["Onsite/hybrid outside target area: Lyon, Villeurbanne"]',
        )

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
