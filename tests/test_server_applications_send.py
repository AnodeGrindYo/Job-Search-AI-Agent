"""Tests for POST /api/v1/applications/:id/send — INIT-0099.

Covers:
- dry_run=True: preflight only, no send
- SMTP not configured → 503
- Application not found → 404
- Already sent → 409
- Preflight blocked (no letter) → 422
- Successful send → 200
- Transport failure → 502
- send_permission consent gate (INIT-0153-C)
"""

from __future__ import annotations

import json
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.applier.adapters.email import EmailTransportResult
from app.config import load_config
from app.db import bootstrap_from_config, connect_database
from app.db.persistence.applications import create_application
from app.db.persistence.users import create_session, create_user
from app.qualification.profile import upsert_profile
from app.server.app import create_app


class FakeTransport:
    """Fake EmailTransport for testing — records calls and optionally raises."""

    def __init__(self, *, fail: bool = False) -> None:
        self.calls: list = []
        self._fail = fail

    def send(self, draft) -> EmailTransportResult:
        self.calls.append(draft)
        if self._fail:
            raise RuntimeError("SMTP connection refused")
        return EmailTransportResult()


class ApplicationSendAPITests(unittest.TestCase):
    def setUp(self) -> None:
        self.root_dir = Path(tempfile.mkdtemp(prefix="fjc_test_app_send_")).resolve()
        self.config = load_config(self.root_dir)
        bootstrap_from_config(self.config)
        self.connection = connect_database(self.config.database.sqlite_path)
        app = create_app(root_dir=self.root_dir)
        self.client = TestClient(app, raise_server_exceptions=True)
        token, _session = create_session(
            self.connection,
            1,
            label="applications-send-api-test",
        )
        self.connection.commit()
        self.client.headers.update({"Authorization": f"Bearer {token}"})
        self._set_send_permission(True)

    def tearDown(self) -> None:
        self.client.close()
        self.connection.close()
        shutil.rmtree(self.root_dir, ignore_errors=True)

    # ------------------------------------------------------------------
    # helpers
    # ------------------------------------------------------------------

    def _seed_company(
        self,
        company_id: int = 1,
        *,
        spontaneous_email: str | None = "jobs@example.com",
    ) -> None:
        self.connection.execute(
            """
            INSERT INTO companies (id, name, canonical_name, spontaneous_application_email)
            VALUES (?, ?, ?, ?);
            """,
            (company_id, f"Company {company_id}", f"company-{company_id}", spontaneous_email),
        )
        self.connection.commit()

    def _seed_profile(self, email: str = "sender@example.com") -> None:
        upsert_profile(
            self.connection,
            first_name="Alice",
            last_name="Martin",
            email=email,
        )
        self.connection.commit()

    def _seed_draft(
        self,
        company_id: int = 1,
        cover_letter_body: str | None = "Dear Hiring Manager, ...",
        status: str = "draft",
    ) -> int:
        app = create_application(
            self.connection,
            company_id=company_id,
            application_type="spontaneous",
            status=status,
            cover_letter_body=cover_letter_body,
        )
        self.connection.commit()
        return app.id

    def _set_send_permission(self, value: bool, user_id: int = 1) -> None:
        prefs_dir = self.config.paths.data_dir / "game_preferences"
        prefs_dir.mkdir(parents=True, exist_ok=True)
        prefs_path = prefs_dir / f"user_{user_id}.json"
        prefs_path.write_text(
            json.dumps({"consent": {"automation_permission": True, "send_permission": value}}),
            encoding="utf-8",
        )

    # ------------------------------------------------------------------
    # dry_run tests
    # ------------------------------------------------------------------

    def test_dry_run_ready_when_preflight_passes(self) -> None:
        self._seed_company()
        self._seed_profile()
        app_id = self._seed_draft()

        response = self.client.post(
            f"/api/v1/applications/{app_id}/send",
            params={"dry_run": "true"},
        )

        self.assertEqual(response.status_code, 200)
        data = response.json()["data"]
        self.assertEqual(data["status"], "dry_run_ready")
        self.assertTrue(data["dry_run"])
        self.assertEqual(data["channel"], "email")
        self.assertIsNotNone(data["recipient"])
        self.assertIsNotNone(data["subject"])
        self.assertEqual(data["issues"], [])

    def test_send_defaults_to_dry_run_preflight(self) -> None:
        self._seed_company()
        self._seed_profile()
        app_id = self._seed_draft()
        transport = FakeTransport()

        with patch(
            "app.server.routes.applications._build_smtp_transport_from_environment",
            return_value=transport,
        ):
            response = self.client.post(f"/api/v1/applications/{app_id}/send")

        self.assertEqual(response.status_code, 200)
        data = response.json()["data"]
        self.assertEqual(data["status"], "dry_run_ready")
        self.assertTrue(data["dry_run"])
        self.assertEqual(len(transport.calls), 0)

    def test_dry_run_blocked_when_no_cover_letter(self) -> None:
        self._seed_company()
        self._seed_profile()
        app_id = self._seed_draft(cover_letter_body=None)

        response = self.client.post(
            f"/api/v1/applications/{app_id}/send",
            params={"dry_run": "true"},
        )

        self.assertEqual(response.status_code, 200)
        data = response.json()["data"]
        self.assertEqual(data["status"], "dry_run_blocked")
        self.assertTrue(data["dry_run"])
        issue_codes = [i["code"] for i in data["issues"]]
        self.assertIn("missing_cover_letter_body", issue_codes)

    def test_dry_run_not_found_returns_404(self) -> None:
        response = self.client.post(
            "/api/v1/applications/99999/send",
            params={"dry_run": "true"},
        )

        self.assertEqual(response.status_code, 404)
        data = response.json()
        self.assertEqual(data["error"]["code"], "APPLICATION_NOT_FOUND")

    # ------------------------------------------------------------------
    # SMTP not configured
    # ------------------------------------------------------------------

    def test_no_smtp_returns_503(self) -> None:
        self._seed_company()
        self._seed_profile()
        app_id = self._seed_draft()

        # Ensure FASTJOBCRAWLER_SMTP_HOST is absent (default in test env)
        with patch.dict("os.environ", {}, clear=False):
            import os as _os
            _os.environ.pop("FASTJOBCRAWLER_SMTP_HOST", None)
            response = self.client.post(
                f"/api/v1/applications/{app_id}/send",
                params={"dry_run": "false"},
            )

        self.assertEqual(response.status_code, 503)
        data = response.json()
        self.assertEqual(data["error"]["code"], "SMTP_NOT_CONFIGURED")

    # ------------------------------------------------------------------
    # live-send tests (fake transport injected)
    # ------------------------------------------------------------------

    def _post_send_with_transport(self, app_id: int, transport):
        """Post to /send with a fake transport injected via patch."""
        with patch(
            "app.server.routes.applications._build_smtp_transport_from_environment",
            return_value=transport,
        ):
            return self.client.post(
                f"/api/v1/applications/{app_id}/send",
                params={"dry_run": "false"},
            )

    def test_send_success_returns_200(self) -> None:
        self._seed_company()
        self._seed_profile()
        app_id = self._seed_draft()
        transport = FakeTransport()

        response = self._post_send_with_transport(app_id, transport)

        self.assertEqual(response.status_code, 200)
        data = response.json()["data"]
        self.assertEqual(data["status"], "sent")
        self.assertFalse(data["dry_run"])
        self.assertEqual(data["channel"], "email")
        self.assertIsNotNone(data["recipient"])
        self.assertEqual(len(transport.calls), 1)

    def test_send_records_attempt_in_db(self) -> None:
        self._seed_company()
        self._seed_profile()
        app_id = self._seed_draft()
        transport = FakeTransport()

        self._post_send_with_transport(app_id, transport)

        row = self.connection.execute(
            "SELECT status FROM application_send_attempts WHERE application_id = ?;",
            (app_id,),
        ).fetchone()
        self.assertIsNotNone(row)
        self.assertEqual(row[0], "sent")

    def test_send_marks_application_as_sent(self) -> None:
        self._seed_company()
        self._seed_profile()
        app_id = self._seed_draft()
        transport = FakeTransport()

        self._post_send_with_transport(app_id, transport)

        row = self.connection.execute(
            "SELECT status FROM applications WHERE id = ?;",
            (app_id,),
        ).fetchone()
        self.assertEqual(row[0], "sent")

    def test_already_sent_returns_409(self) -> None:
        self._seed_company()
        self._seed_profile()
        app_id = self._seed_draft()
        transport = FakeTransport()

        # First send — succeeds
        self._post_send_with_transport(app_id, transport)
        # Second send — already sent
        response = self._post_send_with_transport(app_id, transport)

        self.assertEqual(response.status_code, 409)
        data = response.json()["data"]
        self.assertEqual(data["status"], "skipped")
        issue_codes = [i["code"] for i in data["issues"]]
        self.assertIn("already_sent", issue_codes)

    def test_blocked_preflight_returns_422(self) -> None:
        self._seed_company(spontaneous_email=None)
        self._seed_profile()
        app_id = self._seed_draft()
        transport = FakeTransport()

        response = self._post_send_with_transport(app_id, transport)

        self.assertEqual(response.status_code, 422)
        data = response.json()["data"]
        self.assertEqual(data["status"], "blocked")
        issue_codes = [i["code"] for i in data["issues"]]
        self.assertIn("missing_recipient_email", issue_codes)

    def test_transport_failure_returns_502(self) -> None:
        self._seed_company()
        self._seed_profile()
        app_id = self._seed_draft()
        transport = FakeTransport(fail=True)

        response = self._post_send_with_transport(app_id, transport)

        self.assertEqual(response.status_code, 502)
        data = response.json()["data"]
        self.assertEqual(data["status"], "failed")

    def test_not_found_returns_404(self) -> None:
        transport = FakeTransport()

        response = self._post_send_with_transport(99999, transport)

        self.assertEqual(response.status_code, 404)
        data = response.json()
        self.assertEqual(data["error"]["code"], "APPLICATION_NOT_FOUND")


class ApplicationSendConsentTests(unittest.TestCase):
    """INIT-0153-C: send_permission consent gate on POST /applications/:id/send."""

    def setUp(self) -> None:
        self.root_dir = Path(tempfile.mkdtemp(prefix="fjc_test_send_consent_")).resolve()
        self.config = load_config(self.root_dir)
        bootstrap_from_config(self.config)
        self.connection = connect_database(self.config.database.sqlite_path)
        app = create_app(root_dir=self.root_dir)
        self.client = TestClient(app, raise_server_exceptions=True)
        token, _session = create_session(
            self.connection,
            1,
            label="send-consent-test",
        )
        self.connection.commit()
        self.client.headers.update({"Authorization": f"Bearer {token}"})

    def tearDown(self) -> None:
        self.client.close()
        self.connection.close()
        shutil.rmtree(self.root_dir, ignore_errors=True)

    def _seed_company(self, company_id: int = 1) -> None:
        self.connection.execute(
            "INSERT INTO companies (id, name, canonical_name, spontaneous_application_email)"
            " VALUES (?, ?, ?, ?);",
            (company_id, f"Company {company_id}", f"company-{company_id}", "jobs@example.com"),
        )
        self.connection.commit()

    def _seed_profile(self, user_id: int = 1, email: str = "sender@example.com") -> None:
        upsert_profile(
            self.connection,
            user_id=user_id,
            first_name="Alice",
            last_name="Martin",
            email=email,
        )
        self.connection.commit()

    def _seed_draft(self, company_id: int = 1, user_id: int = 1) -> int:
        app = create_application(
            self.connection,
            user_id=user_id,
            company_id=company_id,
            application_type="spontaneous",
            status="draft",
            cover_letter_body="Dear Hiring Manager, ...",
        )
        self.connection.commit()
        return app.id

    def _set_send_permission(self, value: bool, user_id: int = 1) -> None:
        prefs_dir = self.config.paths.data_dir / "game_preferences"
        prefs_dir.mkdir(parents=True, exist_ok=True)
        prefs_path = prefs_dir / f"user_{user_id}.json"
        prefs_path.write_text(
            json.dumps({"consent": {"automation_permission": True, "send_permission": value}}),
            encoding="utf-8",
        )

    def _post_live_send(self, app_id: int, transport: FakeTransport):
        with patch(
            "app.server.routes.applications._build_smtp_transport_from_environment",
            return_value=transport,
        ):
            return self.client.post(
                f"/api/v1/applications/{app_id}/send",
                params={"dry_run": "false"},
            )

    # ------------------------------------------------------------------
    # Consent gate — blocked
    # ------------------------------------------------------------------

    def test_live_send_without_consent_returns_403(self) -> None:
        self._seed_company()
        self._seed_profile()
        app_id = self._seed_draft()
        self._set_send_permission(False)
        transport = FakeTransport()

        response = self._post_live_send(app_id, transport)

        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.json()["detail"], "SEND_CONSENT_REQUIRED")
        self.assertEqual(len(transport.calls), 0)

    def test_no_preferences_file_blocks_live_send(self) -> None:
        self._seed_company()
        self._seed_profile()
        app_id = self._seed_draft()
        transport = FakeTransport()

        response = self._post_live_send(app_id, transport)

        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.json()["detail"], "SEND_CONSENT_REQUIRED")
        self.assertEqual(len(transport.calls), 0)

    # ------------------------------------------------------------------
    # Consent gate — allowed
    # ------------------------------------------------------------------

    def test_live_send_with_consent_reaches_send_path(self) -> None:
        self._seed_company()
        self._seed_profile()
        app_id = self._seed_draft()
        self._set_send_permission(True)
        transport = FakeTransport()

        response = self._post_live_send(app_id, transport)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["data"]["status"], "sent")
        self.assertEqual(len(transport.calls), 1)

    # ------------------------------------------------------------------
    # Dry-run bypass
    # ------------------------------------------------------------------

    def test_dry_run_allowed_without_consent(self) -> None:
        self._seed_company()
        self._seed_profile()
        app_id = self._seed_draft()
        self._set_send_permission(False)

        response = self.client.post(
            f"/api/v1/applications/{app_id}/send",
            params={"dry_run": "true"},
        )

        self.assertEqual(response.status_code, 200)
        data = response.json()["data"]
        self.assertEqual(data["status"], "dry_run_ready")
        self.assertTrue(data["dry_run"])

    # ------------------------------------------------------------------
    # Cross-user isolation
    # ------------------------------------------------------------------

    def test_cross_user_application_returns_404_not_403(self) -> None:
        user_b = create_user(self.connection, "other@example.test", "Other User")
        self.connection.commit()
        self._seed_company()
        self._seed_profile(user_id=user_b.id, email="bob@example.test")
        app_id = self._seed_draft(user_id=user_b.id)
        self._set_send_permission(False)
        transport = FakeTransport()

        response = self._post_live_send(app_id, transport)

        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.json()["error"]["code"], "APPLICATION_NOT_FOUND")
        self.assertEqual(len(transport.calls), 0)


class ApplicationSendAuditTests(unittest.TestCase):
    """INIT-0153-E: live_action_audit_log rows are written at send consent-gate boundary."""

    def setUp(self) -> None:
        self.root_dir = Path(tempfile.mkdtemp(prefix="fjc_test_send_audit_")).resolve()
        self.config = load_config(self.root_dir)
        bootstrap_from_config(self.config)
        self.connection = connect_database(self.config.database.sqlite_path)
        app = create_app(root_dir=self.root_dir)
        self.client = TestClient(app, raise_server_exceptions=True)
        token, _session = create_session(
            self.connection,
            1,
            label="send-audit-test",
        )
        self.connection.commit()
        self.client.headers.update({"Authorization": f"Bearer {token}"})

    def tearDown(self) -> None:
        self.client.close()
        self.connection.close()
        shutil.rmtree(self.root_dir, ignore_errors=True)

    def _seed_company(self, company_id: int = 1) -> None:
        self.connection.execute(
            "INSERT INTO companies (id, name, canonical_name, spontaneous_application_email)"
            " VALUES (?, ?, ?, ?);",
            (company_id, f"Company {company_id}", f"company-{company_id}", "jobs@example.com"),
        )
        self.connection.commit()

    def _seed_profile(self, user_id: int = 1, email: str = "sender@example.com") -> None:
        upsert_profile(
            self.connection,
            user_id=user_id,
            first_name="Alice",
            last_name="Martin",
            email=email,
        )
        self.connection.commit()

    def _seed_draft(self, company_id: int = 1, user_id: int = 1) -> int:
        app = create_application(
            self.connection,
            user_id=user_id,
            company_id=company_id,
            application_type="spontaneous",
            status="draft",
            cover_letter_body="Dear Hiring Manager, ...",
        )
        self.connection.commit()
        return app.id

    def _set_send_permission(self, value: bool, user_id: int = 1) -> None:
        prefs_dir = self.config.paths.data_dir / "game_preferences"
        prefs_dir.mkdir(parents=True, exist_ok=True)
        prefs_path = prefs_dir / f"user_{user_id}.json"
        prefs_path.write_text(
            json.dumps({"consent": {"automation_permission": True, "send_permission": value}}),
            encoding="utf-8",
        )

    def _post_live_send(self, app_id: int) -> object:
        transport = FakeTransport()
        with patch(
            "app.server.routes.applications._build_smtp_transport_from_environment",
            return_value=transport,
        ):
            return self.client.post(
                f"/api/v1/applications/{app_id}/send",
                params={"dry_run": "false"},
            )

    def _audit_rows(self) -> list:
        from app.db.persistence.live_action_audit import list_live_action_audit_entries
        return list_live_action_audit_entries(self.connection)

    def test_blocked_send_writes_audit_row(self) -> None:
        self._seed_company()
        self._seed_profile()
        app_id = self._seed_draft()
        self._set_send_permission(False)

        resp = self._post_live_send(app_id)

        self.assertEqual(resp.status_code, 403)
        rows = self._audit_rows()
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertEqual(row["action_type"], "application_email_send")
        self.assertFalse(row["allowed"])
        self.assertEqual(row["status"], "blocked")
        self.assertEqual(row["consent_key"], "send_permission")
        self.assertEqual(row["error_code"], "SEND_CONSENT_REQUIRED")
        self.assertFalse(row["dry_run"])
        self.assertEqual(row["target_type"], "application")
        self.assertEqual(row["target_id"], str(app_id))

    def test_allowed_send_writes_audit_row(self) -> None:
        self._seed_company()
        self._seed_profile()
        app_id = self._seed_draft()
        self._set_send_permission(True)

        resp = self._post_live_send(app_id)

        self.assertEqual(resp.status_code, 200)
        rows = self._audit_rows()
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertEqual(row["action_type"], "application_email_send")
        self.assertTrue(row["allowed"])
        self.assertEqual(row["status"], "allowed")
        self.assertEqual(row["consent_key"], "send_permission")
        self.assertFalse(row["dry_run"])
        self.assertEqual(row["target_type"], "application")
        self.assertEqual(row["target_id"], str(app_id))

    def test_dry_run_send_writes_no_audit_row(self) -> None:
        """Dry-run send returns early before require_send_consent; no audit row expected."""
        self._seed_company()
        self._seed_profile()
        app_id = self._seed_draft()
        self._set_send_permission(False)

        resp = self.client.post(
            f"/api/v1/applications/{app_id}/send",
            params={"dry_run": "true"},
        )

        self.assertEqual(resp.status_code, 200)
        self.assertEqual(self._audit_rows(), [])


class ApplicationSendQuotaTests(unittest.TestCase):
    """INIT-0153-G: per-user daily email send quota on POST /applications/:id/send."""

    def setUp(self) -> None:
        self.root_dir = Path(tempfile.mkdtemp(prefix="fjc_test_send_quota_")).resolve()
        self.config = load_config(self.root_dir)
        bootstrap_from_config(self.config)
        self.connection = connect_database(self.config.database.sqlite_path)
        app = create_app(root_dir=self.root_dir)
        self.client = TestClient(app, raise_server_exceptions=True)
        token, _session = create_session(
            self.connection,
            1,
            label="quota-test",
        )
        self.connection.commit()
        self.client.headers.update({"Authorization": f"Bearer {token}"})
        self._set_user_prefs(send_permission=True, quota=5)

    def tearDown(self) -> None:
        self.client.close()
        self.connection.close()
        shutil.rmtree(self.root_dir, ignore_errors=True)

    # ------------------------------------------------------------------
    # helpers
    # ------------------------------------------------------------------

    def _seed_company(self, company_id: int = 1) -> None:
        self.connection.execute(
            "INSERT INTO companies (id, name, canonical_name, spontaneous_application_email)"
            " VALUES (?, ?, ?, ?);",
            (company_id, f"Company {company_id}", f"co-{company_id}", "jobs@example.com"),
        )
        self.connection.commit()

    def _seed_profile(self, user_id: int = 1) -> None:
        upsert_profile(
            self.connection,
            user_id=user_id,
            first_name="Alice",
            last_name="M",
            email=f"user{user_id}@example.com",
        )
        self.connection.commit()

    def _seed_draft(self, user_id: int = 1, company_id: int = 1) -> int:
        app = create_application(
            self.connection,
            user_id=user_id,
            company_id=company_id,
            application_type="spontaneous",
            status="draft",
            cover_letter_body="Dear Hiring Manager, ...",
        )
        self.connection.commit()
        return app.id

    def _set_user_prefs(
        self,
        *,
        send_permission: bool = True,
        quota: int = 10,
        user_id: int = 1,
    ) -> None:
        prefs_dir = self.config.paths.data_dir / "game_preferences"
        prefs_dir.mkdir(parents=True, exist_ok=True)
        prefs_path = prefs_dir / f"user_{user_id}.json"
        prefs_path.write_text(
            json.dumps({
                "consent": {"automation_permission": True, "send_permission": send_permission},
                "quotas": {"daily_email_send_quota": quota},
            }),
            encoding="utf-8",
        )

    def _seed_quota_audit_rows(self, count: int, user_id: int = 1) -> None:
        from app.db.persistence.live_action_audit import record_live_action_attempt
        for _ in range(count):
            record_live_action_attempt(
                self.connection,
                user_id=user_id,
                action_type="application_email_send",
                dry_run=False,
                allowed=True,
                status="allowed",
                target_type="application",
                consent_key="send_permission",
                consent_value=True,
            )
        self.connection.commit()

    def _post_live_send(self, app_id: int, transport: FakeTransport) -> object:
        with patch(
            "app.server.routes.applications._build_smtp_transport_from_environment",
            return_value=transport,
        ):
            return self.client.post(
                f"/api/v1/applications/{app_id}/send",
                params={"dry_run": "false"},
            )

    def _quota_blocked_rows(self) -> list:
        from app.db.persistence.live_action_audit import list_live_action_audit_entries
        rows = list_live_action_audit_entries(self.connection)
        return [r for r in rows if r.get("error_code") == "EMAIL_QUOTA_EXCEEDED"]

    # ------------------------------------------------------------------
    # quota enforcement tests
    # ------------------------------------------------------------------

    def test_under_quota_live_send_allowed(self) -> None:
        """4 prior sends with quota=5: send proceeds normally."""
        self._seed_company()
        self._seed_profile()
        app_id = self._seed_draft()
        self._seed_quota_audit_rows(4)
        transport = FakeTransport()

        response = self._post_live_send(app_id, transport)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["data"]["status"], "sent")
        self.assertEqual(len(transport.calls), 1)
        self.assertEqual(self._quota_blocked_rows(), [])

    def test_at_quota_live_send_blocked(self) -> None:
        """5 prior sends with quota=5: live send is blocked with 403 EMAIL_QUOTA_EXCEEDED."""
        self._seed_company()
        self._seed_profile()
        app_id = self._seed_draft()
        self._seed_quota_audit_rows(5)
        transport = FakeTransport()

        response = self._post_live_send(app_id, transport)

        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.json()["detail"], "EMAIL_QUOTA_EXCEEDED")
        self.assertEqual(len(transport.calls), 0)
        blocked = self._quota_blocked_rows()
        self.assertEqual(len(blocked), 1)
        self.assertEqual(blocked[0]["action_type"], "application_email_send")
        self.assertFalse(blocked[0]["allowed"])
        self.assertEqual(blocked[0]["status"], "blocked")
        self.assertEqual(blocked[0]["error_code"], "EMAIL_QUOTA_EXCEEDED")
        self.assertFalse(blocked[0]["dry_run"])

    def test_dry_run_not_blocked_at_quota(self) -> None:
        """Dry-run bypasses quota check even when the user is at their limit."""
        self._seed_company()
        self._seed_profile()
        app_id = self._seed_draft()
        self._seed_quota_audit_rows(5)

        response = self.client.post(
            f"/api/v1/applications/{app_id}/send",
            params={"dry_run": "true"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn(
            response.json()["data"]["status"],
            ("dry_run_ready", "dry_run_blocked"),
        )
        self.assertTrue(response.json()["data"]["dry_run"])

    def test_consent_blocked_before_quota(self) -> None:
        """No send_permission raises SEND_CONSENT_REQUIRED, not EMAIL_QUOTA_EXCEEDED."""
        self._seed_company()
        self._seed_profile()
        app_id = self._seed_draft()
        self._set_user_prefs(send_permission=False, quota=5)
        self._seed_quota_audit_rows(5)
        transport = FakeTransport()

        response = self._post_live_send(app_id, transport)

        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.json()["detail"], "SEND_CONSENT_REQUIRED")
        self.assertEqual(len(transport.calls), 0)
        self.assertEqual(self._quota_blocked_rows(), [])

    def test_user_a_quota_does_not_block_user_b(self) -> None:
        """User A at quota does not affect User B's sends."""
        from app.db.persistence.users import create_user

        user_b = create_user(self.connection, "b@example.test", "User B")
        self.connection.commit()
        token_b, _s = create_session(self.connection, user_b.id, label="quota-b")
        self.connection.commit()
        self._set_user_prefs(send_permission=True, quota=5, user_id=user_b.id)

        self._seed_company()
        self._seed_profile(user_id=1)
        self._seed_profile(user_id=user_b.id)

        # User A is at quota
        self._seed_quota_audit_rows(5, user_id=1)

        # User B's application
        app_id_b = self._seed_draft(user_id=user_b.id)
        transport = FakeTransport()

        client_b = TestClient(create_app(root_dir=self.root_dir), raise_server_exceptions=True)
        client_b.headers.update({"Authorization": f"Bearer {token_b}"})
        try:
            with patch(
                "app.server.routes.applications._build_smtp_transport_from_environment",
                return_value=transport,
            ):
                response = client_b.post(
                    f"/api/v1/applications/{app_id_b}/send",
                    params={"dry_run": "false"},
                )
        finally:
            client_b.close()

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["data"]["status"], "sent")
        self.assertEqual(len(transport.calls), 1)
