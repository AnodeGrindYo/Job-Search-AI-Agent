"""Tests for learned application form template persistence."""

from __future__ import annotations

import os
import shutil
import sqlite3
import tempfile
import unittest
from pathlib import Path

from app.config import load_config
from app.db import bootstrap_from_config, connect_database
from app.db.persistence import (
    FormTemplateRecord,
    FormTemplateValidationError,
    create_form_template,
    get_form_template_by_id,
    get_form_template_by_signature,
    list_form_templates,
    update_form_template,
)


class FormTemplatePersistenceTests(unittest.TestCase):
    def setUp(self) -> None:
        self._saved_db_path = os.environ.pop("FASTJOBCRAWLER_DB_PATH", None)
        self.root_dir = Path(tempfile.mkdtemp(prefix="fjc_test_forms_")).resolve()
        config = load_config(self.root_dir)
        self.sqlite_path = config.database.sqlite_path
        bootstrap_from_config(config)
        self.conn = connect_database(self.sqlite_path)

    def tearDown(self) -> None:
        self.conn.close()
        shutil.rmtree(self.root_dir, ignore_errors=True)
        if self._saved_db_path is not None:
            os.environ["FASTJOBCRAWLER_DB_PATH"] = self._saved_db_path
        elif "FASTJOBCRAWLER_DB_PATH" in os.environ:
            del os.environ["FASTJOBCRAWLER_DB_PATH"]

    def test_create_and_fetch_template_round_trips_json_payloads(self) -> None:
        created = create_form_template(
            self.conn,
            platform="greenhouse",
            source_url="https://jobs.example.test/apply",
            form_signature="greenhouse:example:backend",
            form_name="Backend Engineer application",
            learned=True,
            confidence_score=0.82,
            fields=[
                {
                    "name": "first_name",
                    "label": "First name",
                    "input_type": "text",
                    "required": True,
                },
                {
                    "name": "resume",
                    "label": "Resume",
                    "input_type": "file",
                    "required": True,
                },
            ],
            mapping={
                "first_name": {"source": "cv_profile", "path": "identity.first_name"},
                "resume": {"source": "cv_document", "path": "pdf"},
            },
        )
        self.conn.commit()

        self.assertIsInstance(created, FormTemplateRecord)
        self.assertEqual(created.platform, "greenhouse")
        self.assertEqual(created.source_url, "https://jobs.example.test/apply")
        self.assertEqual(created.form_signature, "greenhouse:example:backend")
        self.assertEqual(created.form_name, "Backend Engineer application")
        self.assertTrue(created.learned)
        self.assertEqual(created.confidence_score, 0.82)
        self.assertEqual(created.fields[0]["name"], "first_name")
        self.assertEqual(created.mapping["resume"]["source"], "cv_document")

        fetched = get_form_template_by_id(self.conn, created.id)
        by_signature = get_form_template_by_signature(
            self.conn, "greenhouse:example:backend"
        )

        self.assertEqual(fetched, created)
        self.assertEqual(by_signature, created)

    def test_list_filters_by_platform_and_learned_state(self) -> None:
        known = create_form_template(
            self.conn,
            platform="lever",
            source_url="https://jobs.example.test/lever",
            form_signature="lever:known",
            learned=True,
            confidence_score=0.7,
            fields=[{"name": "email", "input_type": "email"}],
            mapping={"email": {"source": "cv_profile", "path": "identity.email"}},
        )
        create_form_template(
            self.conn,
            platform="greenhouse",
            source_url="https://jobs.example.test/greenhouse",
            form_signature="greenhouse:draft",
            learned=False,
            confidence_score=0.2,
            fields=[{"name": "email", "input_type": "email"}],
        )
        self.conn.commit()

        records, total = list_form_templates(
            self.conn,
            platform="lever",
            learned=True,
        )

        self.assertEqual(total, 1)
        self.assertEqual([record.id for record in records], [known.id])

    def test_update_template_marks_learned_and_records_failure_notes(self) -> None:
        created = create_form_template(
            self.conn,
            platform="custom-ats",
            source_url="https://jobs.example.test/custom",
            form_signature="custom:draft",
            fields=[{"name": "full_name", "input_type": "text"}],
        )

        updated = update_form_template(
            self.conn,
            template_id=created.id,
            learned=True,
            confidence_score=0.91,
            mapping={
                "full_name": {"source": "cv_profile", "path": "identity.full_name"}
            },
            failure_notes="Previous run missed the required full name field.",
        )
        self.conn.commit()

        self.assertTrue(updated.learned)
        self.assertEqual(updated.confidence_score, 0.91)
        self.assertEqual(updated.mapping["full_name"]["source"], "cv_profile")
        self.assertIn("full name", updated.failure_notes)

    def test_validation_rejects_invalid_metadata_and_confidence(self) -> None:
        with self.assertRaises(FormTemplateValidationError):
            create_form_template(
                self.conn,
                platform=" ",
                source_url="https://jobs.example.test/apply",
                form_signature="sig",
            )
        with self.assertRaises(FormTemplateValidationError):
            create_form_template(
                self.conn,
                platform="lever",
                source_url="https://jobs.example.test/apply",
                form_signature="sig",
                confidence_score=1.5,
            )
        with self.assertRaises(FormTemplateValidationError):
            create_form_template(
                self.conn,
                platform="lever",
                source_url="https://jobs.example.test/apply",
                form_signature="sig",
                fields=[{"name": "email"}, "not-an-object"],
            )

    def test_validation_rejects_secret_like_fields_and_mapping(self) -> None:
        with self.assertRaises(FormTemplateValidationError):
            create_form_template(
                self.conn,
                platform="custom",
                source_url="https://jobs.example.test/apply",
                form_signature="secret-field",
                fields=[{"name": "account_password", "input_type": "password"}],
            )

        with self.assertRaises(FormTemplateValidationError):
            create_form_template(
                self.conn,
                platform="custom",
                source_url="https://jobs.example.test/apply",
                form_signature="secret-mapping",
                fields=[{"name": "email", "input_type": "email"}],
                mapping={"email": {"session_cookie": "do-not-store"}},
            )

    def test_unique_form_signature_is_enforced(self) -> None:
        create_form_template(
            self.conn,
            platform="lever",
            source_url="https://jobs.example.test/one",
            form_signature="duplicate",
        )
        self.conn.commit()

        with self.assertRaises(sqlite3.IntegrityError):
            create_form_template(
                self.conn,
                platform="lever",
                source_url="https://jobs.example.test/two",
                form_signature="duplicate",
            )


if __name__ == "__main__":
    unittest.main()
