"""Application channel dispatcher tests."""

from __future__ import annotations

import os
import shutil
import tempfile
import unittest
from pathlib import Path

from app.applier.dispatcher import API_CHANNEL, WEBFORM_CHANNEL, select_application_channel
from app.config import load_config
from app.db import bootstrap_from_config, connect_database
from app.db.persistence import create_application_target, create_form_template
from app.db.persistence.applications import create_application
from app.qualification.profile import upsert_profile


class ApplicationDispatcherTests(unittest.TestCase):
    def setUp(self) -> None:
        self._saved_db = os.environ.pop("FASTJOBCRAWLER_DB_PATH", None)
        self.root_dir = Path(tempfile.mkdtemp(prefix="fjc_test_applier_dispatcher_")).resolve()
        config = load_config(self.root_dir)
        bootstrap_from_config(config)
        self.connection = connect_database(config.database.sqlite_path)

    def tearDown(self) -> None:
        self.connection.close()
        shutil.rmtree(self.root_dir, ignore_errors=True)
        if self._saved_db is not None:
            os.environ["FASTJOBCRAWLER_DB_PATH"] = self._saved_db

    def _seed_company(self, email: str | None = "jobs@example.com") -> None:
        self.connection.execute(
            """
            INSERT INTO companies (
                id, name, canonical_name, spontaneous_application_email
            )
            VALUES (1, 'Company', 'company', ?);
            """,
            (email,),
        )
        self.connection.commit()

    def _seed_sender_profile(self) -> None:
        upsert_profile(
            self.connection,
            first_name="Alice",
            last_name="Martin",
            email="sender@example.com",
        )

    def test_selects_email_when_email_preflight_is_ready(self) -> None:
        self._seed_company()
        self._seed_sender_profile()
        application = create_application(
            self.connection,
            company_id=1,
            application_type="spontaneous",
            cover_letter_body="Hello",
        )

        decision = select_application_channel(self.connection, application.id)

        self.assertTrue(decision.ready)
        self.assertEqual(decision.channel, "email")
        self.assertEqual(decision.reason, "email_preflight_ready")
        self.assertEqual(decision.issues, ())
        self.assertEqual(decision.deferred_channels, ())

    def test_selects_webform_when_email_is_blocked_and_form_plan_is_ready(self) -> None:
        self._seed_company(email=None)
        self._seed_sender_profile()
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
            confidence_score=0.8,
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
                    "confidence_score": 0.95,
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

        decision = select_application_channel(self.connection, application.id)

        self.assertTrue(decision.ready)
        self.assertEqual(decision.channel, WEBFORM_CHANNEL)
        self.assertEqual(decision.reason, "webform_preflight_ready")
        self.assertEqual(decision.issues, ())
        self.assertEqual(decision.deferred_channels, ())

    def test_selects_api_when_email_and_webform_are_blocked_and_contract_is_ready(self) -> None:
        self._seed_company(email=None)
        self._seed_sender_profile()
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

        decision = select_application_channel(self.connection, application.id)

        self.assertTrue(decision.ready)
        self.assertEqual(decision.channel, API_CHANNEL)
        self.assertEqual(decision.reason, "api_preflight_ready")
        self.assertEqual(decision.issues, ())
        self.assertEqual(decision.deferred_channels, ())

    def test_blocks_when_no_supported_channel_is_ready(self) -> None:
        self._seed_company(email=None)
        application = create_application(
            self.connection,
            company_id=1,
            application_type="spontaneous",
        )

        decision = select_application_channel(self.connection, application.id)

        self.assertFalse(decision.ready)
        self.assertIsNone(decision.channel)
        self.assertEqual(decision.reason, "no_supported_channel_ready")
        self.assertEqual(
            {issue.code for issue in decision.issues},
            {
                "missing_apply_url",
                "missing_api_contract",
                "missing_api_endpoint",
                "missing_cover_letter_body",
                "missing_recipient_email",
                "missing_sender_email",
            },
        )
        self.assertEqual(decision.deferred_channels, ())


if __name__ == "__main__":
    unittest.main()
