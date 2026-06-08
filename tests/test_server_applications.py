from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from app.db import connect_database
from app.db.persistence import (
    create_application,
    create_application_target,
    create_company,
    create_job_opening,
)
from app.db.persistence.users import create_session
from app.server import create_app


class ServerApplicationsTests(unittest.TestCase):
    def setUp(self) -> None:
        self._temp_dir = tempfile.TemporaryDirectory()
        self.root_dir = Path(self._temp_dir.name)
        self.app = create_app(root_dir=self.root_dir)
        self.connection = connect_database(self.app.state.sqlite_path)
        self.client = TestClient(self.app)
        token, _session = create_session(
            self.connection,
            1,
            label="applications-api-test",
        )
        self.connection.commit()
        self.client.headers.update({"Authorization": f"Bearer {token}"})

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

    def test_list_applications_requires_authentication(self) -> None:
        with TestClient(self.app) as client:
            response = client.get("/api/v1/applications")

        self.assertEqual(response.status_code, 401)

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
        self.assertEqual(payload["pagination"]["total"], 1)
        self.assertEqual(payload["pagination"]["limit"], 10)
        self.assertEqual(payload["pagination"]["offset"], 0)
        self.assertFalse(payload["pagination"]["has_more"])
        self.assertEqual(payload["items"], payload["data"])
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
            {
                "error": {
                    "code": "APPLICATION_NOT_FOUND",
                    "message": "Application not found: 999",
                },
            },
        )

    def test_invalid_sort_returns_400(self) -> None:
        response = self.client.get("/api/v1/applications", params={"sort": "bad-field"})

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
        response = self.client.get("/api/v1/applications", params={"order": "sideways"})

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

    def test_post_applications_creates_opening_application_and_is_idempotent(self) -> None:
        company_id = self._seed_company(name="CreateCo", canonical_name="createco")
        opening = create_job_opening(
            self.connection,
            company_id=company_id,
            raw_title="AI Engineer",
            posting_url="https://createco/jobs/1",
            canonical_url="https://createco/jobs/1",
        )
        target = create_application_target(
            self.connection,
            company_id=company_id,
            job_opening_id=opening.id,
            apply_type="ats",
            apply_url="https://createco/jobs/1/apply",
        )
        self.connection.commit()

        first = self.client.post(
            "/api/v1/applications",
            json={
                "opening_id": opening.id,
                "application_target_id": target.id,
                "status": "sent",
                "channel": "email",
                "notes": "First send",
                "message_version": "message-v1",
            },
        )
        second = self.client.post(
            "/api/v1/applications",
            json={
                "opening_id": opening.id,
                "application_target_id": target.id,
                "status": "interview",
                "channel": "linkedin",
                "notes": "Updated existing record",
                "message_version": "message-v2",
            },
        )

        self.assertEqual(first.status_code, 200)
        self.assertEqual(second.status_code, 200)
        first_payload = first.json()["data"]
        second_payload = second.json()["data"]
        self.assertEqual(first_payload["id"], second_payload["id"])
        self.assertEqual(second_payload["company_id"], company_id)
        self.assertEqual(second_payload["job_opening_id"], opening.id)
        self.assertEqual(second_payload["status"], "interview")
        self.assertEqual(second_payload["contact_used"], "linkedin")
        self.assertEqual(second_payload["notes"], "Updated existing record")
        self.assertEqual(second_payload["message_version"], "message-v2")

    def test_post_applications_creates_spontaneous_application(self) -> None:
        company_id = self._seed_company(name="SpontaneousCo", canonical_name="spontaneousco")

        response = self.client.post(
            "/api/v1/applications",
            json={
                "company_id": company_id,
                "status": "draft",
                "channel": "portal",
                "notes": "Spontaneous application",
            },
        )

        self.assertEqual(response.status_code, 200)
        payload = response.json()["data"]
        self.assertEqual(payload["company_id"], company_id)
        self.assertIsNone(payload["job_opening_id"])
        self.assertEqual(payload["application_type"], "spontaneous_application")
        self.assertEqual(payload["contact_used"], "portal")
        self.assertEqual(payload["notes"], "Spontaneous application")

    def test_post_applications_rejects_invalid_parent_selection(self) -> None:
        company_id = self._seed_company(name="ParentCo", canonical_name="parentco")
        opening = create_job_opening(
            self.connection,
            company_id=company_id,
            raw_title="Platform Engineer",
            canonical_url="https://parentco/jobs/1",
        )
        self.connection.commit()

        response = self.client.post(
            "/api/v1/applications",
            json={"company_id": company_id, "opening_id": opening.id, "status": "draft"},
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(
            response.json(),
            {
                "error": {
                    "code": "INVALID_APPLICATION_CREATE",
                    "message": "Exactly one of opening_id or company_id is required",
                },
            },
        )

    def test_post_applications_rejects_invalid_status(self) -> None:
        company_id = self._seed_company(name="StatusCo", canonical_name="statusco")

        response = self.client.post(
            "/api/v1/applications",
            json={"company_id": company_id, "status": "sideways"},
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(
            response.json(),
            {
                "error": {
                    "code": "INVALID_APPLICATION_CREATE",
                    "message": "Unsupported application status: sideways",
                },
            },
        )

    def test_patch_application_updates_partial_fields(self) -> None:
        company_id = self._seed_company(name="PatchCo", canonical_name="patchco")
        application = create_application(
            self.connection,
            company_id=company_id,
            application_type="spontaneous_application",
            applied_at="2026-04-08T12:00:00",
            status="draft",
            contact_used="email",
            notes="Before patch",
        )
        self.connection.commit()

        response = self.client.patch(
            f"/api/v1/applications/{application.id}",
            json={
                "status": "sent",
                "channel": "linkedin",
                "notes": "After patch",
                "application_date": "2026-04-09T09:30:00",
            },
        )

        self.assertEqual(response.status_code, 200)
        payload = response.json()["data"]
        self.assertEqual(payload["id"], application.id)
        self.assertEqual(payload["status"], "sent")
        self.assertEqual(payload["contact_used"], "linkedin")
        self.assertEqual(payload["notes"], "After patch")
        self.assertEqual(payload["applied_at"], "2026-04-09T09:30:00")
        self.assertEqual(payload["application_type"], "spontaneous_application")

    def test_patch_application_rejects_empty_payload(self) -> None:
        company_id = self._seed_company(name="EmptyPatchCo", canonical_name="emptypatchco")
        application = create_application(
            self.connection,
            company_id=company_id,
            application_type="spontaneous_application",
            status="draft",
        )
        self.connection.commit()

        response = self.client.patch(f"/api/v1/applications/{application.id}", json={})

        self.assertEqual(response.status_code, 400)
        self.assertEqual(
            response.json(),
            {
                "error": {
                    "code": "INVALID_APPLICATION_UPDATE",
                    "message": "Empty update payload",
                },
            },
        )

    def test_put_application_letter_updates_message_version_metadata(self) -> None:
        company_id = self._seed_company(name="LetterCo", canonical_name="letterco")
        application = create_application(
            self.connection,
            company_id=company_id,
            application_type="spontaneous_application",
            status="draft",
            message_version="message-v1",
            notes="Initial note",
        )
        self.connection.commit()

        response = self.client.put(
            f"/api/v1/applications/{application.id}/letter",
            json={"message_version": "message-v2", "notes": "Letter manually edited"},
        )

        self.assertEqual(response.status_code, 200)
        payload = response.json()["data"]
        self.assertEqual(payload["message_version"], "message-v2")
        self.assertEqual(payload["notes"], "Letter manually edited")
        self.assertEqual(
            payload["letter_storage"],
            {"kind": "message_version_metadata", "field": "message_version"},
        )

    def test_put_application_letter_rejects_empty_payload(self) -> None:
        company_id = self._seed_company(name="LetterEmptyCo", canonical_name="letteremptyco")
        application = create_application(
            self.connection,
            company_id=company_id,
            application_type="spontaneous_application",
            status="draft",
        )
        self.connection.commit()

        response = self.client.put(f"/api/v1/applications/{application.id}/letter", json={})

        self.assertEqual(response.status_code, 400)
        self.assertEqual(
            response.json(),
            {
                "error": {
                    "code": "INVALID_APPLICATION_LETTER_UPDATE",
                    "message": "Empty letter payload",
                },
            },
        )


if __name__ == "__main__":
    unittest.main()
