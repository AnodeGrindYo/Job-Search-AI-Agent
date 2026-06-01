"""Tests for the follow-up API endpoint — EVO-0027-B.

Tests: POST /api/v1/applications/{application_id}/followup
"""

from __future__ import annotations

import shutil
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from app.config import load_config
from app.db import bootstrap_from_config, connect_database
from app.db.persistence.applications import create_application
from app.db.persistence.users import create_session
from app.server.app import create_app


class FollowupAPITests(unittest.TestCase):
    def setUp(self) -> None:
        self.root_dir = Path(tempfile.mkdtemp(prefix="fjc_test_followup_api_")).resolve()
        config = load_config(self.root_dir)
        bootstrap_from_config(config)
        self.connection = connect_database(config.database.sqlite_path)
        self._seed_company(1)
        app = create_app(root_dir=self.root_dir)
        self.client = TestClient(app, raise_server_exceptions=True)
        token, _session = create_session(
            self.connection,
            1,
            label="followup-api-test",
        )
        self.connection.commit()
        self.client.headers.update({"Authorization": f"Bearer {token}"})

    def tearDown(self) -> None:
        self.client.close()
        self.connection.close()
        shutil.rmtree(self.root_dir, ignore_errors=True)

    def _seed_company(self, company_id: int) -> None:
        self.connection.execute(
            "INSERT INTO companies (id, name, canonical_name) VALUES (?, ?, ?);",
            (company_id, f"Company {company_id}", f"company-{company_id}"),
        )
        self.connection.commit()

    def _seed_application(self, status: str = "sent") -> int:
        app = create_application(
            self.connection,
            company_id=1,
            application_type="spontaneous",
            status=status,
        )
        self.connection.commit()
        return app.id

    def _set_followup_count(self, application_id: int, count: int) -> None:
        self.connection.execute(
            "UPDATE applications SET followup_count = ? WHERE id = ?;",
            (count, application_id),
        )
        self.connection.commit()

    def test_followup_requires_authentication(self) -> None:
        with TestClient(self.client.app, raise_server_exceptions=True) as client:
            response = client.post(
                "/api/v1/applications/1/followup",
                json={"channel": "email"},
            )

        self.assertEqual(response.status_code, 401)

    def test_valid_followup_returns_200(self) -> None:
        app_id = self._seed_application(status="sent")
        response = self.client.post(
            f"/api/v1/applications/{app_id}/followup",
            json={"channel": "email", "message_body": "Hello, following up."},
        )
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["application_id"], app_id)
        self.assertEqual(data["followup_count"], 1)
        self.assertIsNotNone(data["last_followup_at"])
        self.assertIsNotNone(data["next_followup_at"])

    def test_followup_without_body_returns_pending_generation(self) -> None:
        app_id = self._seed_application(status="sent")
        response = self.client.post(
            f"/api/v1/applications/{app_id}/followup",
            json={"channel": "email"},
        )
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["status"], "pending_generation")

    def test_followup_awaiting_response_status_eligible(self) -> None:
        app_id = self._seed_application(status="awaiting_response")
        response = self.client.post(
            f"/api/v1/applications/{app_id}/followup",
            json={"channel": "email"},
        )
        self.assertEqual(response.status_code, 200)

    def test_not_found_application(self) -> None:
        response = self.client.post(
            "/api/v1/applications/99999/followup",
            json={"channel": "email"},
        )
        self.assertEqual(response.status_code, 404)
        data = response.json()
        self.assertEqual(data["code"], "APPLICATION_NOT_ELIGIBLE")

    def test_draft_application_not_eligible(self) -> None:
        app_id = self._seed_application(status="draft")
        response = self.client.post(
            f"/api/v1/applications/{app_id}/followup",
            json={"channel": "email"},
        )
        self.assertEqual(response.status_code, 404)
        data = response.json()
        self.assertEqual(data["code"], "APPLICATION_NOT_ELIGIBLE")

    def test_max_followups_returns_409(self) -> None:
        app_id = self._seed_application(status="sent")
        self._set_followup_count(app_id, 2)
        response = self.client.post(
            f"/api/v1/applications/{app_id}/followup",
            json={"channel": "email"},
        )
        self.assertEqual(response.status_code, 409)
        data = response.json()
        self.assertEqual(data["code"], "MAX_FOLLOWUPS_REACHED")

    def test_second_followup_no_next_followup_at(self) -> None:
        """After the last follow-up, next_followup_at should be None."""
        app_id = self._seed_application(status="sent")
        self._set_followup_count(app_id, 1)
        response = self.client.post(
            f"/api/v1/applications/{app_id}/followup",
            json={"channel": "email"},
        )
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["followup_count"], 2)
        self.assertIsNone(data["next_followup_at"])

    def test_followup_creates_attempt_record(self) -> None:
        app_id = self._seed_application(status="sent")
        response = self.client.post(
            f"/api/v1/applications/{app_id}/followup",
            json={"channel": "email", "message_body": "Following up"},
        )
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIn("attempt_id", data)
        self.assertIsInstance(data["attempt_id"], int)
