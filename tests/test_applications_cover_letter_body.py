"""Minimal round-trip test for cover_letter_body persistence (INIT-0067)."""
import shutil
import sqlite3
import tempfile
import unittest
from pathlib import Path

from app.config import load_config
from app.db import bootstrap_from_config
from app.db.persistence.applications import (
    create_application,
    get_application_by_id,
    update_application,
)


def _make_test_db() -> tuple[Path, Path]:
    root_dir = Path(tempfile.mkdtemp(prefix="fjc_test_clb_")).resolve()
    config = load_config(root_dir)
    bootstrap_from_config(config)
    sqlite_path = config.database.sqlite_path

    conn = sqlite3.connect(sqlite_path)
    try:
        conn.execute(
            "INSERT INTO companies (id, name, canonical_name, domain, company_type, has_toulouse_presence) "
            "VALUES (1, 'TestCo', 'testco', 'testco.com', 'ESN', 1);"
        )
        conn.commit()
    finally:
        conn.close()

    return root_dir, sqlite_path


class TestCoverLetterBodyPersistence(unittest.TestCase):
    def setUp(self):
        self.root_dir, self.sqlite_path = _make_test_db()
        self.conn = sqlite3.connect(self.sqlite_path)

    def tearDown(self):
        self.conn.close()
        shutil.rmtree(self.root_dir, ignore_errors=True)

    def test_create_with_cover_letter_body(self):
        body = "Dear Hiring Manager,\n\nI am interested in this role."
        app = create_application(
            self.conn,
            company_id=1,
            application_type="spontaneous",
            status="draft",
            cover_letter_body=body,
        )
        self.conn.commit()
        retrieved = get_application_by_id(self.conn, app.id)
        self.assertIsNotNone(retrieved)
        self.assertEqual(retrieved.cover_letter_body, body)

    def test_create_without_cover_letter_body_is_none(self):
        app = create_application(
            self.conn,
            company_id=1,
            application_type="spontaneous",
            status="draft",
        )
        self.conn.commit()
        retrieved = get_application_by_id(self.conn, app.id)
        self.assertIsNone(retrieved.cover_letter_body)

    def test_update_sets_cover_letter_body(self):
        app = create_application(
            self.conn,
            company_id=1,
            application_type="spontaneous",
            status="draft",
        )
        self.conn.commit()

        body = "Updated cover letter body."
        updated = update_application(
            self.conn,
            application_id=app.id,
            company_id=app.company_id,
            application_type=app.application_type,
            status=app.status,
            cover_letter_body=body,
        )
        self.conn.commit()
        self.assertEqual(updated.cover_letter_body, body)

        retrieved = get_application_by_id(self.conn, app.id)
        self.assertEqual(retrieved.cover_letter_body, body)

    def test_update_clears_cover_letter_body(self):
        app = create_application(
            self.conn,
            company_id=1,
            application_type="spontaneous",
            status="draft",
            cover_letter_body="Initial body.",
        )
        self.conn.commit()

        updated = update_application(
            self.conn,
            application_id=app.id,
            company_id=app.company_id,
            application_type=app.application_type,
            status=app.status,
            cover_letter_body=None,
        )
        self.conn.commit()
        self.assertIsNone(updated.cover_letter_body)


if __name__ == "__main__":
    unittest.main()
