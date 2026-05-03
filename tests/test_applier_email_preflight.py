"""Email preflight tests for EVO-0026-A."""

from __future__ import annotations

import os
import shutil
import tempfile
import unittest
from pathlib import Path

from app.applier.adapters.email import (
    EmailApplicationDraft,
    EmailTransportResult,
    build_email_send_preflight,
    send_email_application,
)
from app.config import load_config
from app.db import bootstrap_from_config, connect_database
from app.db.persistence.application_targets import upsert_application_target
from app.db.persistence.applications import create_application
from app.qualification.profile import upsert_profile


class EmailPreflightTests(unittest.TestCase):
    def setUp(self) -> None:
        self._saved_db = os.environ.pop("FASTJOBCRAWLER_DB_PATH", None)
        self.root_dir = Path(tempfile.mkdtemp(prefix="fjc_test_email_preflight_")).resolve()
        config = load_config(self.root_dir)
        bootstrap_from_config(config)
        self.connection = connect_database(config.database.sqlite_path)

    def tearDown(self) -> None:
        self.connection.close()
        shutil.rmtree(self.root_dir, ignore_errors=True)
        if self._saved_db is not None:
            os.environ["FASTJOBCRAWLER_DB_PATH"] = self._saved_db

    def _seed_company(
        self,
        *,
        company_id: int = 1,
        name: str = "TestCorp",
        spontaneous_email: str | None = None,
    ) -> None:
        self.connection.execute(
            """
            INSERT INTO companies (
                id, name, canonical_name, spontaneous_application_email
            )
            VALUES (?, ?, ?, ?);
            """,
            (company_id, name, name.lower(), spontaneous_email),
        )
        self.connection.commit()

    def _seed_opening(
        self,
        *,
        opening_id: int = 1,
        company_id: int = 1,
        title: str = "Python Developer",
    ) -> None:
        self.connection.execute(
            """
            INSERT INTO job_openings (
                id, company_id, raw_title, normalized_title, relevance_score
            )
            VALUES (?, ?, ?, ?, ?);
            """,
            (opening_id, company_id, title, title, 1.0),
        )
        self.connection.commit()

    def _seed_sender_profile(self, email: str = "sender@example.com") -> None:
        upsert_profile(
            self.connection,
            first_name="Alice",
            last_name="Martin",
            email=email,
        )

    def test_ready_preflight_uses_application_target_email(self) -> None:
        self._seed_company()
        self._seed_opening()
        self._seed_sender_profile()
        target = upsert_application_target(
            self.connection,
            company_id=1,
            job_opening_id=1,
            apply_type="email",
            contact_email="jobs@testcorp.example",
            contact_name="Recruiting",
            confidence_score=0.9,
        )
        application = create_application(
            self.connection,
            company_id=1,
            job_opening_id=1,
            application_target_id=target.id,
            application_type="targeted",
            cover_letter_body="Hello TestCorp",
        )

        result = build_email_send_preflight(self.connection, application.id)

        self.assertTrue(result.ready)
        self.assertEqual(result.issues, ())
        self.assertIsNotNone(result.draft)
        self.assertEqual(result.draft.recipient_email, "jobs@testcorp.example")
        self.assertEqual(result.draft.recipient_name, "Recruiting")
        self.assertEqual(result.draft.sender_email, "sender@example.com")
        self.assertEqual(result.draft.sender_name, "Alice Martin")
        self.assertEqual(result.draft.subject, "Candidature - Python Developer")
        self.assertEqual(result.draft.cover_letter_body, "Hello TestCorp")

    def test_contact_used_email_overrides_target_email(self) -> None:
        self._seed_company()
        self._seed_sender_profile()
        application = create_application(
            self.connection,
            company_id=1,
            application_type="spontaneous",
            contact_used="direct@testcorp.example",
            cover_letter_body="Hello",
        )
        upsert_application_target(
            self.connection,
            company_id=1,
            apply_type="email",
            contact_email="jobs@testcorp.example",
        )

        result = build_email_send_preflight(self.connection, application.id)

        self.assertTrue(result.ready)
        self.assertIsNotNone(result.draft)
        self.assertEqual(result.draft.recipient_email, "direct@testcorp.example")

    def test_company_spontaneous_email_is_fallback_recipient(self) -> None:
        self._seed_company(spontaneous_email="spontaneous@testcorp.example")
        self._seed_sender_profile()
        application = create_application(
            self.connection,
            company_id=1,
            application_type="spontaneous",
            cover_letter_body="Hello",
        )

        result = build_email_send_preflight(self.connection, application.id)

        self.assertTrue(result.ready)
        self.assertIsNotNone(result.draft)
        self.assertEqual(result.draft.recipient_email, "spontaneous@testcorp.example")

    def test_preflight_reports_all_blocking_issues(self) -> None:
        self._seed_company()
        application = create_application(
            self.connection,
            company_id=1,
            application_type="spontaneous",
            status="sent",
        )

        result = build_email_send_preflight(self.connection, application.id)

        self.assertFalse(result.ready)
        self.assertIsNone(result.draft)
        self.assertEqual(
            {issue.code for issue in result.issues},
            {
                "application_not_draft",
                "missing_cover_letter_body",
                "missing_sender_email",
                "missing_recipient_email",
            },
        )

    def test_missing_application_is_blocked_not_raised(self) -> None:
        result = build_email_send_preflight(self.connection, 999)

        self.assertFalse(result.ready)
        self.assertIsNone(result.draft)
        self.assertEqual(len(result.issues), 1)
        self.assertEqual(result.issues[0].code, "application_not_found")

    def test_send_success_tracks_attempt_and_marks_application_sent(self) -> None:
        self._seed_company()
        self._seed_opening()
        self._seed_sender_profile()
        target = upsert_application_target(
            self.connection,
            company_id=1,
            job_opening_id=1,
            apply_type="email",
            contact_email="jobs@testcorp.example",
        )
        application = create_application(
            self.connection,
            company_id=1,
            job_opening_id=1,
            application_target_id=target.id,
            application_type="targeted",
            cover_letter_body="Hello TestCorp",
        )
        transport = RecordingTransport(provider_message_id="provider-123")

        result = send_email_application(
            self.connection,
            application.id,
            transport=transport,
        )

        self.assertEqual(result.status, "sent")
        self.assertEqual(result.issues, ())
        self.assertEqual(len(transport.drafts), 1)
        self.assertIsNotNone(result.attempt)
        self.assertEqual(result.attempt.status, "sent")
        self.assertEqual(result.attempt.provider_message_id, "provider-123")
        self.assertEqual(result.attempt.recipient, "jobs@testcorp.example")
        row = self.connection.execute(
            "SELECT status, applied_at, contact_used FROM applications WHERE id = ?;",
            (application.id,),
        ).fetchone()
        self.assertEqual(row[0], "sent")
        self.assertIsNotNone(row[1])
        self.assertEqual(row[2], "jobs@testcorp.example")

    def test_send_is_idempotent_after_successful_attempt(self) -> None:
        self._seed_company(spontaneous_email="spontaneous@testcorp.example")
        self._seed_sender_profile()
        application = create_application(
            self.connection,
            company_id=1,
            application_type="spontaneous",
            cover_letter_body="Hello",
        )
        first_transport = RecordingTransport()
        second_transport = RecordingTransport()

        first = send_email_application(
            self.connection,
            application.id,
            transport=first_transport,
        )
        second = send_email_application(
            self.connection,
            application.id,
            transport=second_transport,
        )

        self.assertEqual(first.status, "sent")
        self.assertEqual(second.status, "skipped")
        self.assertEqual(second.issues[0].code, "already_sent")
        self.assertEqual(len(first_transport.drafts), 1)
        self.assertEqual(second_transport.drafts, [])
        rows = self.connection.execute(
            "SELECT status FROM application_send_attempts WHERE application_id = ?;",
            (application.id,),
        ).fetchall()
        self.assertEqual([row[0] for row in rows], ["sent"])

    def test_transport_failure_is_tracked_without_marking_application_sent(self) -> None:
        self._seed_company(spontaneous_email="spontaneous@testcorp.example")
        self._seed_sender_profile()
        application = create_application(
            self.connection,
            company_id=1,
            application_type="spontaneous",
            cover_letter_body="Hello",
        )

        result = send_email_application(
            self.connection,
            application.id,
            transport=FailingTransport(RuntimeError("smtp refused")),
        )

        self.assertEqual(result.status, "failed")
        self.assertEqual(result.issues[0].code, "transport_failed")
        self.assertIsNotNone(result.attempt)
        self.assertEqual(result.attempt.status, "failed")
        self.assertEqual(result.attempt.error_code, "RuntimeError")
        row = self.connection.execute(
            "SELECT status, applied_at FROM applications WHERE id = ?;",
            (application.id,),
        ).fetchone()
        self.assertEqual(row[0], "draft")
        self.assertIsNone(row[1])

    def test_blocked_preflight_does_not_call_transport_or_write_attempt(self) -> None:
        self._seed_company()
        application = create_application(
            self.connection,
            company_id=1,
            application_type="spontaneous",
        )
        transport = RecordingTransport()

        result = send_email_application(
            self.connection,
            application.id,
            transport=transport,
        )

        self.assertEqual(result.status, "blocked")
        self.assertGreaterEqual(len(result.issues), 1)
        self.assertEqual(transport.drafts, [])
        rows = self.connection.execute(
            "SELECT id FROM application_send_attempts WHERE application_id = ?;",
            (application.id,),
        ).fetchall()
        self.assertEqual(rows, [])


class RecordingTransport:
    def __init__(self, provider_message_id: str | None = None) -> None:
        self.provider_message_id = provider_message_id
        self.drafts: list[EmailApplicationDraft] = []

    def send(self, draft: EmailApplicationDraft) -> EmailTransportResult:
        self.drafts.append(draft)
        return EmailTransportResult(provider_message_id=self.provider_message_id)


class FailingTransport:
    def __init__(self, exc: Exception) -> None:
        self.exc = exc

    def send(self, draft: EmailApplicationDraft) -> EmailTransportResult:
        raise self.exc


if __name__ == "__main__":
    unittest.main()
