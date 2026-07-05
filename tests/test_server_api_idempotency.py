from __future__ import annotations

import json
import shutil
import tempfile
import unittest
from pathlib import Path
from typing import Any

from fastapi.testclient import TestClient

from app.applier.adapters.email import EmailTransportResult
from app.db import connect_database
from app.db.persistence import (
    create_application,
    create_company,
)
from app.db.persistence.live_action_audit import list_live_action_audit_entries
from app.db.persistence.users import create_session, create_user
from app.onboarding.wizard import save_profile_step
from app.qualification.profile import upsert_profile
from app.server import create_app
from app.server.api_contract import IDEMPOTENCY_KEY_HEADER


class FakeTransport:
    def __init__(self) -> None:
        self.calls: list[object] = []

    def send(self, draft: object) -> EmailTransportResult:
        self.calls.append(draft)
        return EmailTransportResult()


def _seed_target_profile(connection, user_id: int = 1) -> None:
    save_profile_step(
        connection,
        user_id,
        {
            "display_name": "Test User",
            "target_roles": ["restaurant server"],
            "target_locations": ["lyon"],
            "target_countries": ["fr"],
            "remote_policy": "no_remote",
        },
    )
    connection.commit()


class APIIdempotencyRouteTests(unittest.TestCase):
    def setUp(self) -> None:
        self.root_dir = Path(tempfile.mkdtemp(prefix="fjc_test_api_idem_")).resolve()
        self.app = create_app(root_dir=self.root_dir)
        self.connection = connect_database(self.app.state.sqlite_path)
        self.client = TestClient(self.app, raise_server_exceptions=True)
        token, _session = create_session(
            self.connection,
            1,
            label="api-idempotency-test",
        )
        self.connection.commit()
        self.client.headers.update({"Authorization": f"Bearer {token}"})

    def tearDown(self) -> None:
        self.client.close()
        self.connection.close()
        shutil.rmtree(self.root_dir, ignore_errors=True)

    def _seed_company(self) -> int:
        company = create_company(
            self.connection,
            name="IdempotencyCo",
            canonical_name="idempotencyco",
            spontaneous_application_email="jobs@example.test",
        )
        self.connection.commit()
        return company.id

    def _set_send_permission(self, value: bool, user_id: int = 1) -> None:
        prefs_dir = self.app.state.runtime_config.paths.data_dir / "game_preferences"
        prefs_dir.mkdir(parents=True, exist_ok=True)
        (prefs_dir / f"user_{user_id}.json").write_text(
            json.dumps({"consent": {"automation_permission": True, "send_permission": value}}),
            encoding="utf-8",
        )

    def _seed_sender_profile(self, user_id: int = 1) -> None:
        upsert_profile(
            self.connection,
            user_id=user_id,
            first_name="Alice",
            last_name="Martin",
            email=f"user{user_id}@example.test",
        )
        self.connection.commit()

    def _seed_draft_application(self, company_id: int, user_id: int = 1) -> int:
        application = create_application(
            self.connection,
            user_id=user_id,
            company_id=company_id,
            application_type="spontaneous",
            status="draft",
            cover_letter_body="Dear Hiring Manager, ...",
        )
        self.connection.commit()
        return application.id

    def test_create_application_replays_same_key_and_payload(self) -> None:
        company_id = self._seed_company()
        body = {"company_id": company_id, "status": "draft", "notes": "first"}

        first = self.client.post(
            "/api/v1/applications",
            headers={IDEMPOTENCY_KEY_HEADER: "create-1"},
            json=body,
        )
        second = self.client.post(
            "/api/v1/applications",
            headers={IDEMPOTENCY_KEY_HEADER: "create-1"},
            json=body,
        )

        self.assertEqual(first.status_code, 200)
        self.assertEqual(second.status_code, 200)
        self.assertEqual(second.json(), first.json())
        self.assertEqual(first.json()["idempotency"]["storage"], "persistent")
        count = self.connection.execute(
            "SELECT COUNT(*) FROM applications WHERE user_id = 1;"
        ).fetchone()[0]
        self.assertEqual(count, 1)

    def test_create_application_conflicts_on_same_key_different_payload(self) -> None:
        company_id = self._seed_company()
        response = self.client.post(
            "/api/v1/applications",
            headers={IDEMPOTENCY_KEY_HEADER: "create-conflict"},
            json={"company_id": company_id, "status": "draft"},
        )
        conflict = self.client.post(
            "/api/v1/applications",
            headers={IDEMPOTENCY_KEY_HEADER: "create-conflict"},
            json={"company_id": company_id, "status": "sent"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(conflict.status_code, 409)
        self.assertEqual(conflict.json()["error"]["code"], "IDEMPOTENCY_KEY_CONFLICT")
        count = self.connection.execute(
            "SELECT COUNT(*) FROM applications WHERE user_id = 1;"
        ).fetchone()[0]
        self.assertEqual(count, 1)

    def test_idempotency_keys_are_scoped_by_user(self) -> None:
        company_id = self._seed_company()
        user_b = create_user(self.connection, "other@example.test", "Other User")
        token_b, _session = create_session(self.connection, user_b.id, label="api-idem-b")
        self.connection.commit()

        body = {"company_id": company_id, "status": "draft"}
        first = self.client.post(
            "/api/v1/applications",
            headers={IDEMPOTENCY_KEY_HEADER: "shared-key"},
            json=body,
        )
        with TestClient(self.app, raise_server_exceptions=True) as client_b:
            client_b.headers.update({"Authorization": f"Bearer {token_b}"})
            second = client_b.post(
                "/api/v1/applications",
                headers={IDEMPOTENCY_KEY_HEADER: "shared-key"},
                json=body,
            )

        self.assertEqual(first.status_code, 200)
        self.assertEqual(second.status_code, 200)
        self.assertNotEqual(first.json()["data"]["id"], second.json()["data"]["id"])

    def test_live_send_replays_success_without_sending_again(self) -> None:
        company_id = self._seed_company()
        self._seed_sender_profile()
        self._set_send_permission(True)
        app_id = self._seed_draft_application(company_id)
        transport = FakeTransport()

        from unittest.mock import patch

        with patch(
            "app.server.routes.applications._build_smtp_transport_from_environment",
            return_value=transport,
        ):
            first = self.client.post(
                f"/api/v1/applications/{app_id}/send",
                headers={IDEMPOTENCY_KEY_HEADER: "send-1"},
                params={"dry_run": "false"},
            )
            second = self.client.post(
                f"/api/v1/applications/{app_id}/send",
                headers={IDEMPOTENCY_KEY_HEADER: "send-1"},
                params={"dry_run": "false"},
            )

        self.assertEqual(first.status_code, 200)
        self.assertEqual(second.status_code, 200)
        self.assertEqual(second.json(), first.json())
        self.assertEqual(len(transport.calls), 1)
        audit_rows = [
            row
            for row in list_live_action_audit_entries(self.connection)
            if row["action_type"] == "application_email_send"
        ]
        self.assertEqual(len(audit_rows), 1)

    def test_send_without_stored_success_still_requires_consent(self) -> None:
        company_id = self._seed_company()
        self._seed_sender_profile()
        self._set_send_permission(False)
        app_id = self._seed_draft_application(company_id)
        transport = FakeTransport()

        from unittest.mock import patch

        with patch(
            "app.server.routes.applications._build_smtp_transport_from_environment",
            return_value=transport,
        ):
            response = self.client.post(
                f"/api/v1/applications/{app_id}/send",
                headers={IDEMPOTENCY_KEY_HEADER: "send-no-consent"},
                params={"dry_run": "false"},
            )

        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.json()["detail"], "SEND_CONSENT_REQUIRED")
        self.assertEqual(len(transport.calls), 0)

    def test_send_conflicts_when_same_key_changes_dry_run_payload(self) -> None:
        company_id = self._seed_company()
        self._seed_sender_profile()
        app_id = self._seed_draft_application(company_id)

        first = self.client.post(
            f"/api/v1/applications/{app_id}/send",
            headers={IDEMPOTENCY_KEY_HEADER: "send-dry-run"},
            params={"dry_run": "true"},
        )
        conflict = self.client.post(
            f"/api/v1/applications/{app_id}/send",
            headers={IDEMPOTENCY_KEY_HEADER: "send-dry-run"},
            params={"dry_run": "false"},
        )

        self.assertEqual(first.status_code, 200)
        self.assertEqual(conflict.status_code, 409)
        self.assertEqual(conflict.json()["error"]["code"], "IDEMPOTENCY_KEY_CONFLICT")

    def test_workflow_start_replays_without_starting_again(self) -> None:
        _seed_target_profile(self.connection)
        calls: list[Any] = []

        def fake_start(config: object) -> dict[str, object]:
            calls.append(config)
            return {
                "status": "starting",
                "mode": "once",
                "dry_run": True,
                "thread_name": "fastjobcrawler-workflow",
            }

        self.app.state.workflow_controller.start = fake_start
        body = {"once": True, "dry_run": True, "max_cycles": 1}

        first = self.client.post(
            "/api/v1/workflow/start",
            headers={IDEMPOTENCY_KEY_HEADER: "workflow-1"},
            json=body,
        )
        second = self.client.post(
            "/api/v1/workflow/start",
            headers={IDEMPOTENCY_KEY_HEADER: "workflow-1"},
            json=body,
        )

        self.assertEqual(first.status_code, 200)
        self.assertEqual(second.status_code, 200)
        self.assertEqual(second.json(), first.json())
        self.assertEqual(len(calls), 1)


if __name__ == "__main__":
    unittest.main()
