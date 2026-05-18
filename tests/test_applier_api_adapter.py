"""Direct API application adapter tests."""

from __future__ import annotations

import os
import shutil
import tempfile
import unittest
from pathlib import Path

from app.applier.adapters.api import build_api_send_preflight
from app.config import load_config
from app.db import bootstrap_from_config, connect_database
from app.db.persistence import create_application_target
from app.db.persistence.applications import create_application
from app.qualification.profile import upsert_profile


class DirectApiAdapterTests(unittest.TestCase):
    def setUp(self) -> None:
        self._saved_db = os.environ.pop("FASTJOBCRAWLER_DB_PATH", None)
        self._saved_token = os.environ.pop("FASTJOBCRAWLER_TEST_API_TOKEN", None)
        self.root_dir = Path(tempfile.mkdtemp(prefix="fjc_test_applier_api_")).resolve()
        config = load_config(self.root_dir)
        bootstrap_from_config(config)
        self.connection = connect_database(config.database.sqlite_path)
        self._seed_company()
        upsert_profile(
            self.connection,
            first_name="Alice",
            last_name="Martin",
            email="sender@example.com",
        )

    def tearDown(self) -> None:
        self.connection.close()
        shutil.rmtree(self.root_dir, ignore_errors=True)
        if self._saved_db is not None:
            os.environ["FASTJOBCRAWLER_DB_PATH"] = self._saved_db
        else:
            os.environ.pop("FASTJOBCRAWLER_DB_PATH", None)
        if self._saved_token is not None:
            os.environ["FASTJOBCRAWLER_TEST_API_TOKEN"] = self._saved_token
        else:
            os.environ.pop("FASTJOBCRAWLER_TEST_API_TOKEN", None)

    def _seed_company(self) -> None:
        self.connection.execute(
            """
            INSERT INTO companies (id, name, canonical_name)
            VALUES (1, 'API Company', 'api-company');
            """
        )
        self.connection.commit()

    def _create_api_application(self, *, contract: str | None) -> int:
        target = create_application_target(
            self.connection,
            company_id=1,
            apply_type="api",
            apply_url="https://api.example.test/applications",
            api_contract_json=contract,
        )
        application = create_application(
            self.connection,
            company_id=1,
            application_target_id=target.id,
            application_type="api",
            cover_letter_body="Hello",
        )
        return application.id

    def test_builds_ready_direct_api_draft_from_target_contract(self) -> None:
        application_id = self._create_api_application(contract='{"method": "PUT"}')

        preflight = build_api_send_preflight(self.connection, application_id)

        self.assertTrue(preflight.ready)
        self.assertEqual(preflight.issues, ())
        self.assertIsNotNone(preflight.draft)
        assert preflight.draft is not None
        self.assertEqual(preflight.draft.endpoint_url, "https://api.example.test/applications")
        self.assertEqual(preflight.draft.method, "PUT")
        self.assertEqual(preflight.draft.sender_email, "sender@example.com")
        self.assertEqual(preflight.draft.payload["application_id"], application_id)
        self.assertEqual(preflight.draft.payload["cover_letter_body"], "Hello")

    def test_blocks_when_api_contract_json_is_missing(self) -> None:
        application_id = self._create_api_application(contract=None)

        preflight = build_api_send_preflight(self.connection, application_id)

        self.assertFalse(preflight.ready)
        self.assertIn("missing_api_contract", {issue.code for issue in preflight.issues})

    def test_blocks_when_api_contract_json_is_invalid(self) -> None:
        application_id = self._create_api_application(contract="{bad")

        preflight = build_api_send_preflight(self.connection, application_id)

        self.assertFalse(preflight.ready)
        self.assertIn("invalid_api_contract_json", {issue.code for issue in preflight.issues})

    def test_blocks_when_required_credential_env_var_is_missing(self) -> None:
        application_id = self._create_api_application(
            contract='{"method": "POST", "credential_env_var": "FASTJOBCRAWLER_TEST_API_TOKEN"}'
        )

        preflight = build_api_send_preflight(self.connection, application_id)

        self.assertFalse(preflight.ready)
        self.assertIn("missing_api_credentials", {issue.code for issue in preflight.issues})

    def test_accepts_required_credential_env_var_when_present(self) -> None:
        os.environ["FASTJOBCRAWLER_TEST_API_TOKEN"] = "secret"
        application_id = self._create_api_application(
            contract='{"method": "POST", "credential_env_var": "FASTJOBCRAWLER_TEST_API_TOKEN"}'
        )

        preflight = build_api_send_preflight(self.connection, application_id)

        self.assertTrue(preflight.ready)
        self.assertEqual(preflight.issues, ())
        assert preflight.draft is not None
        self.assertEqual(
            preflight.draft.credential_env_var,
            "FASTJOBCRAWLER_TEST_API_TOKEN",
        )


if __name__ == "__main__":
    unittest.main()
