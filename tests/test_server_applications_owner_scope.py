"""Owner-scope tests for application routes and direct send/follow-up paths."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from app.db import connect_database
from app.db.persistence import create_application_target, create_company, create_job_opening
from app.db.persistence.users import create_session, create_user
from app.qualification.profile import upsert_profile
from app.server import create_app


class ServerApplicationsOwnerScopeTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmpdir = tempfile.TemporaryDirectory()
        self.app = create_app(root_dir=Path(self.tmpdir.name))
        self.client = TestClient(self.app)
        self.conn = connect_database(self.app.state.sqlite_path)

        token_a, _session_a = create_session(
            self.conn,
            1,
            label="applications-owner-a",
        )
        self.user_b = create_user(
            self.conn,
            "applications-owner-b@example.test",
            "Applications Owner B",
        )
        token_b, _session_b = create_session(
            self.conn,
            self.user_b.id,
            label="applications-owner-b",
        )
        self.headers_a = {"Authorization": f"Bearer {token_a}"}
        self.headers_b = {"Authorization": f"Bearer {token_b}"}

        upsert_profile(
            self.conn,
            user_id=1,
            first_name="Alpha",
            last_name="Applicant",
            email="alpha@example.test",
        )
        upsert_profile(
            self.conn,
            user_id=self.user_b.id,
            first_name="Beta",
            last_name="Applicant",
            email="beta@example.test",
        )

        company = create_company(
            self.conn,
            name="Applications Owner Co",
            canonical_name="applications-owner-co",
            spontaneous_application_email="jobs@applications-owner.example.test",
        )
        self.opening = create_job_opening(
            self.conn,
            company_id=company.id,
            raw_title="Backend Product Engineer",
            normalized_title="backend product engineer",
            posting_url="https://applications-owner.example.test/jobs/backend",
            canonical_url="https://applications-owner.example.test/jobs/backend",
            status="qualified",
        )
        self.target = create_application_target(
            self.conn,
            company_id=company.id,
            job_opening_id=self.opening.id,
            apply_type="email",
            contact_email="jobs@applications-owner.example.test",
        )
        self.conn.commit()

    def tearDown(self) -> None:
        self.conn.close()
        self.client.close()
        self.tmpdir.cleanup()

    def _create_application(
        self,
        headers: dict[str, str],
        *,
        status: str = "draft",
        notes: str = "Owner-scoped application",
    ) -> dict[str, object]:
        response = self.client.post(
            "/api/v1/applications",
            headers=headers,
            json={
                "opening_id": self.opening.id,
                "application_target_id": self.target.id,
                "status": status,
                "channel": "email",
                "notes": notes,
            },
        )
        self.assertEqual(response.status_code, 200)
        return response.json()["data"]

    def test_users_can_create_separate_applications_for_same_global_opening(self) -> None:
        app_a = self._create_application(self.headers_a, notes="Alpha application")
        app_b = self._create_application(self.headers_b, notes="Beta application")

        self.assertNotEqual(app_a["id"], app_b["id"])
        self.assertEqual(app_a["user_id"], 1)
        self.assertEqual(app_b["user_id"], self.user_b.id)
        self.assertEqual(app_a["job_opening_id"], self.opening.id)
        self.assertEqual(app_b["job_opening_id"], self.opening.id)

        second_a = self._create_application(self.headers_a, notes="Alpha update")
        self.assertEqual(second_a["id"], app_a["id"])
        self.assertEqual(second_a["notes"], "Alpha update")

    def test_list_and_detail_are_scoped_to_authenticated_owner(self) -> None:
        app_a = self._create_application(self.headers_a, notes="Alpha only")
        app_b = self._create_application(self.headers_b, notes="Beta only")

        list_a = self.client.get("/api/v1/applications", headers=self.headers_a)
        self.assertEqual(list_a.status_code, 200)
        self.assertEqual(list_a.json()["total"], 1)
        self.assertEqual(list_a.json()["data"][0]["id"], app_a["id"])

        list_b = self.client.get("/api/v1/applications", headers=self.headers_b)
        self.assertEqual(list_b.status_code, 200)
        self.assertEqual(list_b.json()["total"], 1)
        self.assertEqual(list_b.json()["data"][0]["id"], app_b["id"])

        own_detail = self.client.get(
            f"/api/v1/applications/{app_a['id']}",
            headers=self.headers_a,
        )
        self.assertEqual(own_detail.status_code, 200)

        cross_detail = self.client.get(
            f"/api/v1/applications/{app_a['id']}",
            headers=self.headers_b,
        )
        self.assertEqual(cross_detail.status_code, 404)
        self.assertEqual(cross_detail.json()["error"]["code"], "APPLICATION_NOT_FOUND")

    def test_cross_user_mutations_send_and_followup_are_rejected(self) -> None:
        app_a = self._create_application(self.headers_a)
        app_id = int(app_a["id"])

        cross_patch = self.client.patch(
            f"/api/v1/applications/{app_id}",
            headers=self.headers_b,
            json={"status": "sent", "notes": "Beta should not patch Alpha"},
        )
        self.assertEqual(cross_patch.status_code, 404)
        self.assertEqual(cross_patch.json()["error"]["code"], "APPLICATION_NOT_FOUND")

        cross_letter = self.client.put(
            f"/api/v1/applications/{app_id}/letter",
            headers=self.headers_b,
            json={
                "message_version": "beta-message",
                "cover_letter_body": "Beta should not edit Alpha letter.",
            },
        )
        self.assertEqual(cross_letter.status_code, 404)
        self.assertEqual(cross_letter.json()["error"]["code"], "APPLICATION_NOT_FOUND")

        cross_send = self.client.post(
            f"/api/v1/applications/{app_id}/send",
            headers=self.headers_b,
            params={"dry_run": "true"},
        )
        self.assertEqual(cross_send.status_code, 404)
        self.assertEqual(cross_send.json()["error"]["code"], "APPLICATION_NOT_FOUND")

        cross_followup = self.client.post(
            f"/api/v1/applications/{app_id}/followup",
            headers=self.headers_b,
            json={"channel": "email", "message_body": "Beta should not follow up."},
        )
        self.assertEqual(cross_followup.status_code, 404)
        self.assertEqual(cross_followup.json()["code"], "APPLICATION_NOT_ELIGIBLE")

    def test_owner_can_update_letter_send_dry_run_and_followup(self) -> None:
        app_a = self._create_application(self.headers_a)
        app_id = int(app_a["id"])

        letter = self.client.put(
            f"/api/v1/applications/{app_id}/letter",
            headers=self.headers_a,
            json={
                "message_version": "alpha-message",
                "cover_letter_body": "Dear team, this is an owned application.",
            },
        )
        self.assertEqual(letter.status_code, 200)
        self.assertEqual(letter.json()["data"]["message_version"], "alpha-message")

        dry_run = self.client.post(
            f"/api/v1/applications/{app_id}/send",
            headers=self.headers_a,
            params={"dry_run": "true"},
        )
        self.assertEqual(dry_run.status_code, 200)
        self.assertEqual(dry_run.json()["data"]["status"], "dry_run_ready")

        patch = self.client.patch(
            f"/api/v1/applications/{app_id}",
            headers=self.headers_a,
            json={"status": "sent"},
        )
        self.assertEqual(patch.status_code, 200)

        followup = self.client.post(
            f"/api/v1/applications/{app_id}/followup",
            headers=self.headers_a,
            json={"channel": "email", "message_body": "Alpha follow-up."},
        )
        self.assertEqual(followup.status_code, 200)
        self.assertEqual(followup.json()["application_id"], app_id)


if __name__ == "__main__":
    unittest.main()
