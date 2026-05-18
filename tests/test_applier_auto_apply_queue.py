"""Auto-apply queue tests."""

from __future__ import annotations

import os
import shutil
import tempfile
import unittest
from pathlib import Path

from app.applier.adapters.api import DirectApiApplicationDraft, DirectApiTransportResult
from app.applier.adapters.email import EmailApplicationDraft, EmailTransportResult
from app.applier.adapters.webform import WebformApplicationDraft, WebformTransportResult
from app.applier.queue import (
    list_auto_apply_queue,
    list_email_application_queue,
    run_auto_apply_queue,
    run_email_auto_apply_queue,
)
from app.config import load_config
from app.db import bootstrap_from_config, connect_database
from app.db.persistence import create_application_target, create_form_template
from app.db.persistence.applications import create_application
from app.qualification.profile import upsert_profile


class EmailAutoApplyQueueTests(unittest.TestCase):
    def setUp(self) -> None:
        self._saved_db = os.environ.pop("FASTJOBCRAWLER_DB_PATH", None)
        self.root_dir = Path(tempfile.mkdtemp(prefix="fjc_test_auto_apply_queue_")).resolve()
        config = load_config(self.root_dir)
        bootstrap_from_config(config)
        self.connection = connect_database(config.database.sqlite_path)
        self._seed_sender_profile()

    def tearDown(self) -> None:
        self.connection.close()
        shutil.rmtree(self.root_dir, ignore_errors=True)
        if self._saved_db is not None:
            os.environ["FASTJOBCRAWLER_DB_PATH"] = self._saved_db

    def _seed_sender_profile(self) -> None:
        upsert_profile(
            self.connection,
            first_name="Alice",
            last_name="Martin",
            email="sender@example.com",
        )

    def _seed_company(self, company_id: int, email: str | None) -> None:
        self.connection.execute(
            """
            INSERT INTO companies (
                id, name, canonical_name, spontaneous_application_email
            )
            VALUES (?, ?, ?, ?);
            """,
            (company_id, f"Company {company_id}", f"company-{company_id}", email),
        )
        self.connection.commit()

    def _seed_draft(self, company_id: int, body: str = "Hello") -> int:
        application = create_application(
            self.connection,
            company_id=company_id,
            application_type="spontaneous",
            cover_letter_body=body,
        )
        return application.id

    def _seed_opening(
        self,
        *,
        opening_id: int,
        company_id: int,
        title: str,
        description_text: str,
    ) -> None:
        self.connection.execute(
            """
            INSERT INTO job_openings (
                id, company_id, raw_title, description_text, relevance_score, status
            )
            VALUES (?, ?, ?, ?, 1.0, 'qualified');
            """,
            (opening_id, company_id, title, description_text),
        )
        self.connection.commit()

    def _seed_targeted_draft(
        self,
        *,
        company_id: int,
        opening_id: int,
        body: str = "Hello",
    ) -> int:
        application = create_application(
            self.connection,
            company_id=company_id,
            job_opening_id=opening_id,
            application_type="targeted",
            cover_letter_body=body,
        )
        return application.id

    def test_queue_selects_ready_drafts_only(self) -> None:
        self._seed_company(1, "jobs1@example.com")
        self._seed_company(2, None)
        ready_id = self._seed_draft(1)
        self._seed_draft(2)

        queued = list_email_application_queue(self.connection)

        self.assertEqual([item.application_id for item in queued], [ready_id])
        self.assertEqual(queued[0].recipient_email, "jobs1@example.com")

    def test_queue_limit_caps_selected_applications(self) -> None:
        for company_id in range(1, 4):
            self._seed_company(company_id, f"jobs{company_id}@example.com")
            self._seed_draft(company_id)

        queued = list_email_application_queue(self.connection, limit=2)

        self.assertEqual(len(queued), 2)

    def test_multichannel_queue_includes_ready_webforms(self) -> None:
        self._seed_company(1, None)
        target = create_application_target(
            self.connection,
            company_id=1,
            apply_type="ats",
            apply_url="https://ats.example.test/apply",
        )
        create_form_template(
            self.connection,
            platform="ats",
            source_url="https://ats.example.test/apply",
            form_signature="ats:ready",
            learned=True,
            fields=[
                {
                    "name": "email",
                    "label": "Email",
                    "input_type": "email",
                    "required": True,
                },
            ],
            mapping={
                "email": {
                    "target_source": "user_profile",
                    "target_path": "email",
                    "reason": "identity_email_field",
                },
            },
        )
        application = create_application(
            self.connection,
            company_id=1,
            application_target_id=target.id,
            application_type="ats",
            cover_letter_body="Hello",
        )

        queued = list_auto_apply_queue(self.connection)

        self.assertEqual([item.application_id for item in queued], [application.id])
        self.assertEqual(queued[0].channel, "webform")
        self.assertEqual(queued[0].recipient, "https://ats.example.test/apply")

    def test_multichannel_queue_includes_ready_api_targets(self) -> None:
        self._seed_company(1, None)
        target = create_application_target(
            self.connection,
            company_id=1,
            apply_type="api",
            apply_url="https://api.example.test/applications",
            api_contract_json='{"method": "POST"}',
        )
        application = create_application(
            self.connection,
            company_id=1,
            application_target_id=target.id,
            application_type="api",
            cover_letter_body="Hello",
        )

        queued = list_auto_apply_queue(self.connection)

        self.assertEqual([item.application_id for item in queued], [application.id])
        self.assertEqual(queued[0].channel, "api")
        self.assertEqual(queued[0].recipient, "https://api.example.test/applications")

    def test_dry_run_does_not_send_or_mutate(self) -> None:
        self._seed_company(1, "jobs@example.com")
        application_id = self._seed_draft(1)
        transport = RecordingTransport()

        result = run_email_auto_apply_queue(
            self.connection,
            limit=None,
            dry_run=True,
            transport=transport,
        )

        self.assertEqual(result["status"], "dry_run")
        self.assertEqual(result["selected"], 1)
        self.assertEqual(result["application_ids"], [application_id])
        self.assertEqual(transport.drafts, [])
        status = self.connection.execute(
            "SELECT status FROM applications WHERE id = ?;",
            (application_id,),
        ).fetchone()[0]
        self.assertEqual(status, "draft")

    def test_missing_transport_skips_without_mutation(self) -> None:
        self._seed_company(1, "jobs@example.com")
        application_id = self._seed_draft(1)

        result = run_email_auto_apply_queue(
            self.connection,
            limit=None,
            dry_run=False,
            transport=None,
        )

        self.assertEqual(result["status"], "skipped")
        self.assertEqual(result["reason"], "email transport not configured")
        status = self.connection.execute(
            "SELECT status FROM applications WHERE id = ?;",
            (application_id,),
        ).fetchone()[0]
        self.assertEqual(status, "draft")

    def test_transport_sends_selected_applications(self) -> None:
        self._seed_company(1, "jobs@example.com")
        application_id = self._seed_draft(1)
        transport = RecordingTransport()

        result = run_email_auto_apply_queue(
            self.connection,
            limit=1,
            dry_run=False,
            transport=transport,
        )

        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["selected"], 1)
        self.assertEqual(result["sent"], 1)
        self.assertEqual(len(transport.drafts), 1)
        status = self.connection.execute(
            "SELECT status FROM applications WHERE id = ?;",
            (application_id,),
        ).fetchone()[0]
        self.assertEqual(status, "sent")

    def test_webform_transport_records_attempt_and_marks_sent(self) -> None:
        self._seed_company(1, None)
        target = create_application_target(
            self.connection,
            company_id=1,
            apply_type="ats",
            apply_url="https://ats.example.test/apply",
        )
        create_form_template(
            self.connection,
            platform="ats",
            source_url="https://ats.example.test/apply",
            form_signature="ats:submit",
            learned=True,
            fields=[
                {
                    "name": "email",
                    "label": "Email",
                    "input_type": "email",
                    "required": True,
                },
            ],
            mapping={
                "email": {
                    "target_source": "user_profile",
                    "target_path": "email",
                    "reason": "identity_email_field",
                },
            },
        )
        application = create_application(
            self.connection,
            company_id=1,
            application_target_id=target.id,
            application_type="ats",
            cover_letter_body="Hello",
        )
        transport = RecordingWebformTransport()

        result = run_auto_apply_queue(
            self.connection,
            limit=1,
            dry_run=False,
            email_transport=None,
            webform_transport=transport,
            api_transport=None,
        )

        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["selected"], 1)
        self.assertEqual(result["channels"], {"email": 0, "webform": 1, "api": 0})
        self.assertEqual(result["sent"], 1)
        self.assertEqual(len(transport.drafts), 1)
        attempt = self.connection.execute(
            """
            SELECT channel, recipient, status, provider_message_id
            FROM application_send_attempts
            WHERE application_id = ?;
            """,
            (application.id,),
        ).fetchone()
        self.assertEqual(
            attempt,
            ("webform", "https://ats.example.test/apply", "sent", "webform-msg"),
        )
        status = self.connection.execute(
            "SELECT status FROM applications WHERE id = ?;",
            (application.id,),
        ).fetchone()[0]
        self.assertEqual(status, "sent")

    def test_missing_webform_transport_skips_without_audit_mutation(self) -> None:
        self._seed_company(1, None)
        target = create_application_target(
            self.connection,
            company_id=1,
            apply_type="ats",
            apply_url="https://ats.example.test/apply",
        )
        create_form_template(
            self.connection,
            platform="ats",
            source_url="https://ats.example.test/apply",
            form_signature="ats:no-transport",
            learned=True,
            fields=[
                {"name": "email", "label": "Email", "input_type": "email", "required": True},
            ],
            mapping={
                "email": {
                    "target_source": "user_profile",
                    "target_path": "email",
                    "reason": "identity_email_field",
                },
            },
        )
        application = create_application(
            self.connection,
            company_id=1,
            application_target_id=target.id,
            application_type="ats",
            cover_letter_body="Hello",
        )

        result = run_auto_apply_queue(
            self.connection,
            limit=None,
            dry_run=False,
            email_transport=None,
            webform_transport=None,
            api_transport=None,
        )

        self.assertEqual(result["status"], "skipped")
        self.assertEqual(result["reason"], "webform transport not configured")
        attempts = self.connection.execute(
            "SELECT COUNT(*) FROM application_send_attempts WHERE application_id = ?;",
            (application.id,),
        ).fetchone()[0]
        self.assertEqual(attempts, 0)

    def test_api_transport_records_attempt_and_marks_sent(self) -> None:
        self._seed_company(1, None)
        target = create_application_target(
            self.connection,
            company_id=1,
            apply_type="api",
            apply_url="https://api.example.test/applications",
            api_contract_json='{"method": "POST"}',
        )
        application = create_application(
            self.connection,
            company_id=1,
            application_target_id=target.id,
            application_type="api",
            cover_letter_body="Hello",
        )
        transport = RecordingApiTransport()

        result = run_auto_apply_queue(
            self.connection,
            limit=1,
            dry_run=False,
            email_transport=None,
            webform_transport=None,
            api_transport=transport,
        )

        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["selected"], 1)
        self.assertEqual(result["channels"], {"email": 0, "webform": 0, "api": 1})
        self.assertEqual(result["sent"], 1)
        self.assertEqual(len(transport.drafts), 1)
        self.assertEqual(transport.drafts[0].method, "POST")
        attempt = self.connection.execute(
            """
            SELECT channel, recipient, status, provider_message_id
            FROM application_send_attempts
            WHERE application_id = ?;
            """,
            (application.id,),
        ).fetchone()
        self.assertEqual(
            attempt,
            ("api", "https://api.example.test/applications", "sent", "api-msg"),
        )
        status = self.connection.execute(
            "SELECT status FROM applications WHERE id = ?;",
            (application.id,),
        ).fetchone()[0]
        self.assertEqual(status, "sent")

    def test_missing_api_transport_skips_without_audit_mutation(self) -> None:
        self._seed_company(1, None)
        target = create_application_target(
            self.connection,
            company_id=1,
            apply_type="api",
            apply_url="https://api.example.test/applications",
            api_contract_json='{"method": "POST"}',
        )
        application = create_application(
            self.connection,
            company_id=1,
            application_target_id=target.id,
            application_type="api",
            cover_letter_body="Hello",
        )

        result = run_auto_apply_queue(
            self.connection,
            limit=None,
            dry_run=False,
            email_transport=None,
            webform_transport=None,
            api_transport=None,
        )

        self.assertEqual(result["status"], "skipped")
        self.assertEqual(result["reason"], "api transport not configured")
        attempts = self.connection.execute(
            "SELECT COUNT(*) FROM application_send_attempts WHERE application_id = ?;",
            (application.id,),
        ).fetchone()[0]
        self.assertEqual(attempts, 0)

    def test_api_transport_failure_is_audited(self) -> None:
        self._seed_company(1, None)
        target = create_application_target(
            self.connection,
            company_id=1,
            apply_type="api",
            apply_url="https://api.example.test/applications",
            api_contract_json='{"method": "POST"}',
        )
        application = create_application(
            self.connection,
            company_id=1,
            application_target_id=target.id,
            application_type="api",
            cover_letter_body="Hello",
        )

        result = run_auto_apply_queue(
            self.connection,
            limit=1,
            dry_run=False,
            email_transport=None,
            webform_transport=None,
            api_transport=FailingApiTransport(),
        )

        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["failed"], 1)
        attempt = self.connection.execute(
            """
            SELECT channel, status, error_code, error_message
            FROM application_send_attempts
            WHERE application_id = ?;
            """,
            (application.id,),
        ).fetchone()
        self.assertEqual(attempt, ("api", "failed", "RuntimeError", "api refused"))

    def test_api_successful_attempt_is_idempotent(self) -> None:
        self._seed_company(1, None)
        target = create_application_target(
            self.connection,
            company_id=1,
            apply_type="api",
            apply_url="https://api.example.test/applications",
            api_contract_json='{"method": "POST"}',
        )
        application = create_application(
            self.connection,
            company_id=1,
            application_target_id=target.id,
            application_type="api",
            cover_letter_body="Hello",
        )
        transport = RecordingApiTransport()

        first = run_auto_apply_queue(
            self.connection,
            limit=1,
            dry_run=False,
            email_transport=None,
            webform_transport=None,
            api_transport=transport,
        )
        second = run_auto_apply_queue(
            self.connection,
            limit=1,
            dry_run=False,
            email_transport=None,
            webform_transport=None,
            api_transport=transport,
        )

        self.assertEqual(first["sent"], 1)
        self.assertEqual(second["selected"], 0)
        self.assertEqual(len(transport.drafts), 1)
        attempts = self.connection.execute(
            "SELECT COUNT(*) FROM application_send_attempts WHERE application_id = ?;",
            (application.id,),
        ).fetchone()[0]
        self.assertEqual(attempts, 1)

    def test_auto_apply_queue_prioritizes_skill_matches_without_dropping_ready_drafts(self) -> None:
        upsert_profile(self.connection, skills_required=["Python", "FastAPI"])
        self._seed_company(1, "jobs1@example.com")
        self._seed_company(2, "jobs2@example.com")
        self._seed_opening(
            opening_id=1,
            company_id=1,
            title="Sales coordinator",
            description_text="Coordinate business operations.",
        )
        self._seed_opening(
            opening_id=2,
            company_id=2,
            title="Python backend developer",
            description_text="Build FastAPI automation services.",
        )
        first_id = self._seed_targeted_draft(company_id=1, opening_id=1)
        second_id = self._seed_targeted_draft(company_id=2, opening_id=2)

        queued = list_auto_apply_queue(self.connection)

        self.assertEqual([item.application_id for item in queued], [second_id, first_id])
        self.assertEqual(len(queued), 2)
        self.assertGreater(queued[0].skill_priority_score, queued[1].skill_priority_score)
        self.assertIn("matched_skills=FastAPI, Python", queued[0].skill_priority_reasons)

    def test_auto_apply_queue_limit_applies_after_skill_reordering(self) -> None:
        upsert_profile(self.connection, skills_required=["Python"])
        self._seed_company(1, "jobs1@example.com")
        self._seed_company(2, "jobs2@example.com")
        self._seed_opening(
            opening_id=1,
            company_id=1,
            title="Operations analyst",
            description_text="Spreadsheet reporting.",
        )
        self._seed_opening(
            opening_id=2,
            company_id=2,
            title="Python developer",
            description_text="Backend automation role.",
        )
        self._seed_targeted_draft(company_id=1, opening_id=1)
        second_id = self._seed_targeted_draft(company_id=2, opening_id=2)

        queued = list_auto_apply_queue(self.connection, limit=1)

        self.assertEqual([item.application_id for item in queued], [second_id])


class RecordingTransport:
    def __init__(self) -> None:
        self.drafts: list[EmailApplicationDraft] = []

    def send(self, draft: EmailApplicationDraft) -> EmailTransportResult:
        self.drafts.append(draft)
        return EmailTransportResult(provider_message_id=f"msg-{draft.application_id}")


class RecordingWebformTransport:
    def __init__(self) -> None:
        self.drafts: list[WebformApplicationDraft] = []

    def submit(self, draft: WebformApplicationDraft) -> WebformTransportResult:
        self.drafts.append(draft)
        return WebformTransportResult(provider_message_id="webform-msg")


class RecordingApiTransport:
    def __init__(self) -> None:
        self.drafts: list[DirectApiApplicationDraft] = []

    def submit(self, draft: DirectApiApplicationDraft) -> DirectApiTransportResult:
        self.drafts.append(draft)
        return DirectApiTransportResult(provider_message_id="api-msg")


class FailingApiTransport:
    def submit(self, draft: DirectApiApplicationDraft) -> DirectApiTransportResult:
        raise RuntimeError("api refused")


if __name__ == "__main__":
    unittest.main()
