"""Tests for applications create-from-opening CLI command (INIT-0039)."""
import json
import subprocess
import sys
import shutil
import sqlite3
import tempfile
import unittest
from pathlib import Path

from app.config import load_config
from app.db import bootstrap_from_config


class _TestDBMixin:
    """Shared DB setup for create-from-opening tests."""

    def _build_test_db(self, *, include_opening=True, opening_company_id=1):
        root_dir = Path(tempfile.mkdtemp(prefix="fjc_test_cfo_")).resolve()
        config = load_config(root_dir)
        sqlite_path = config.database.sqlite_path
        bootstrap_from_config(config)
        conn = sqlite3.connect(sqlite_path)

        now = "2025-01-01 00:00:00+00:00"

        # source
        conn.execute(
            "INSERT INTO sources_registry (id, source_name, root_url, source_type, status) "
            "VALUES (1, 'TestSource', 'http://example.com', 'test', 'active');"
        )

        # companies
        company_cols = (
            "id", "name", "canonical_name", "domain", "company_type",
            "has_toulouse_presence", "spontaneous_application_possible",
        )
        for cid, cname in [(1, "TestCo"), (2, "OtherCo")]:
            conn.execute(
                f"INSERT INTO companies ({', '.join(company_cols)}) "
                f"VALUES ({', '.join(['?'] * len(company_cols))});",
                (cid, cname, cname.lower(), f"{cname.lower()}.com", "ESN", 1, 0),
            )

        # opening
        if include_opening:
            opening_cols = (
                "id", "company_id", "source_id", "raw_title", "status", "created_at", "updated_at",
            )
            conn.execute(
                f"INSERT INTO job_openings ({', '.join(opening_cols)}) "
                f"VALUES ({', '.join(['?'] * len(opening_cols))});",
                (10, opening_company_id, 1, "ML Engineer", "open", now, now),
            )

        conn.commit()
        conn.close()
        return root_dir, sqlite_path

    def _cli(self, root_dir, *args):
        import os
        env = os.environ.copy()
        env["PYTHONPATH"] = str(Path(__file__).parent.parent / "src")
        env["FASTJOBCRAWLER_SKIP_BOOTSTRAP"] = "1"
        cmd = [sys.executable, "-m", "app.cli.main", "--root-dir", str(root_dir)] + list(args)
        return subprocess.run(cmd, capture_output=True, text=True, env=env)


class TestCreateFromOpeningSuccess(_TestDBMixin, unittest.TestCase):
    """Happy-path creation and output shape."""

    def setUp(self):
        self.root_dir, self.sqlite_path = self._build_test_db()

    def tearDown(self):
        shutil.rmtree(self.root_dir)

    def test_create_success(self):
        r = self._cli(self.root_dir, "applications", "create-from-opening",
                       "--opening-id", "10", "--status", "sent")
        self.assertEqual(r.returncode, 0, r.stderr)
        data = json.loads(r.stdout)
        self.assertEqual(data["opening_id"], 10)
        self.assertEqual(data["company_id"], 1)
        self.assertEqual(data["status"], "sent")
        self.assertEqual(data["mode"], "opening_application")

    def test_output_is_deterministic_json(self):
        r = self._cli(self.root_dir, "applications", "create-from-opening",
                       "--opening-id", "10", "--status", "draft")
        self.assertEqual(r.returncode, 0, r.stderr)
        data = json.loads(r.stdout)
        expected_keys = {"application_id", "company_id", "opening_id",
                         "status", "application_date", "channel", "notes", "mode"}
        self.assertEqual(set(data.keys()), expected_keys)
        # Keys must be sorted (deterministic JSON)
        keys = list(json.loads(r.stdout).keys())
        self.assertEqual(keys, sorted(keys))

    def test_notes_propagate(self):
        r = self._cli(self.root_dir, "applications", "create-from-opening",
                       "--opening-id", "10", "--status", "sent", "--notes", "great fit")
        self.assertEqual(r.returncode, 0, r.stderr)
        data = json.loads(r.stdout)
        self.assertEqual(data["notes"], "great fit")

    def test_channel_propagates(self):
        r = self._cli(self.root_dir, "applications", "create-from-opening",
                       "--opening-id", "10", "--status", "sent", "--channel", "email")
        self.assertEqual(r.returncode, 0, r.stderr)
        data = json.loads(r.stdout)
        self.assertEqual(data["channel"], "email")

    def test_application_date_propagates(self):
        r = self._cli(self.root_dir, "applications", "create-from-opening",
                       "--opening-id", "10", "--status", "sent",
                       "--application-date", "2025-06-15 10:00:00+00:00")
        self.assertEqual(r.returncode, 0, r.stderr)
        data = json.loads(r.stdout)
        self.assertEqual(data["application_date"], "2025-06-15 10:00:00+00:00")


class TestCreateFromOpeningErrors(_TestDBMixin, unittest.TestCase):
    """Validation and not-found errors."""

    def setUp(self):
        self.root_dir, self.sqlite_path = self._build_test_db()

    def tearDown(self):
        shutil.rmtree(self.root_dir)

    def test_opening_not_found(self):
        r = self._cli(self.root_dir, "applications", "create-from-opening",
                       "--opening-id", "999", "--status", "sent")
        self.assertEqual(r.returncode, 2)
        self.assertIn("Opening not found", r.stderr)
        self.assertEqual(r.stdout.strip(), "")

    def test_invalid_status(self):
        r = self._cli(self.root_dir, "applications", "create-from-opening",
                       "--opening-id", "10", "--status", "bogus")
        self.assertEqual(r.returncode, 2)
        self.assertIn("Invalid status", r.stderr)


class TestCreateFromOpeningMissingCompany(unittest.TestCase):
    """Opening exists but has NULL company_id (defensive check via mock)."""

    def test_missing_company_id(self):
        from unittest.mock import patch, MagicMock
        from io import StringIO
        from app.cli.applications.create_from_opening import handle_applications_create_from_opening

        fake_opening = MagicMock()
        fake_opening.company_id = None

        args = MagicMock()
        args.opening_id = 10
        args.status = "sent"
        args.notes = None
        args.channel = None
        args.application_date = None
        args.root_dir = None

        with patch(
            "app.cli.applications.create_from_opening.get_job_opening_by_id",
            return_value=fake_opening,
        ), patch(
            "app.cli.applications.create_from_opening.load_config",
        ) as mock_config, patch(
            "app.cli.applications.create_from_opening.bootstrap_from_config",
            return_value=":memory:",
        ), patch(
            "app.cli.applications.create_from_opening.connect_database",
        ) as mock_conn:
            mock_conn.return_value = MagicMock()
            stderr_capture = StringIO()
            with patch("sys.stderr", stderr_capture):
                rc = handle_applications_create_from_opening(args)

        self.assertEqual(rc, 2)
        self.assertIn("no company_id", stderr_capture.getvalue())


class TestCreateFromOpeningIdempotence(_TestDBMixin, unittest.TestCase):
    """Repeated runs for the same opening must not create duplicates."""

    def setUp(self):
        self.root_dir, self.sqlite_path = self._build_test_db()

    def tearDown(self):
        shutil.rmtree(self.root_dir)

    def test_idempotent_upsert(self):
        r1 = self._cli(self.root_dir, "applications", "create-from-opening",
                        "--opening-id", "10", "--status", "draft")
        self.assertEqual(r1.returncode, 0, r1.stderr)
        id1 = json.loads(r1.stdout)["application_id"]

        r2 = self._cli(self.root_dir, "applications", "create-from-opening",
                        "--opening-id", "10", "--status", "sent")
        self.assertEqual(r2.returncode, 0, r2.stderr)
        id2 = json.loads(r2.stdout)["application_id"]

        self.assertEqual(id1, id2, "Idempotent upsert must reuse the same application id")
        self.assertEqual(json.loads(r2.stdout)["status"], "sent")

    def test_idempotent_no_duplicate_rows(self):
        self._cli(self.root_dir, "applications", "create-from-opening",
                  "--opening-id", "10", "--status", "draft")
        self._cli(self.root_dir, "applications", "create-from-opening",
                  "--opening-id", "10", "--status", "sent")

        conn = sqlite3.connect(self.sqlite_path)
        count = conn.execute(
            "SELECT COUNT(*) FROM applications WHERE job_opening_id = 10;"
        ).fetchone()[0]
        conn.close()
        self.assertEqual(count, 1)


class TestCreateFromOpeningIntegration(_TestDBMixin, unittest.TestCase):
    """Created record appears in applications list and inspect."""

    def setUp(self):
        self.root_dir, self.sqlite_path = self._build_test_db()

    def tearDown(self):
        shutil.rmtree(self.root_dir)

    def test_appears_in_list(self):
        r_create = self._cli(self.root_dir, "applications", "create-from-opening",
                             "--opening-id", "10", "--status", "sent")
        self.assertEqual(r_create.returncode, 0, r_create.stderr)

        r_list = self._cli(self.root_dir, "applications", "list")
        self.assertEqual(r_list.returncode, 0, r_list.stderr)
        items = json.loads(r_list.stdout)
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0]["job_opening_id"], 10)

    def test_appears_in_inspect(self):
        r_create = self._cli(self.root_dir, "applications", "create-from-opening",
                             "--opening-id", "10", "--status", "sent",
                             "--notes", "via create-from-opening")
        self.assertEqual(r_create.returncode, 0, r_create.stderr)
        app_id = json.loads(r_create.stdout)["application_id"]

        r_inspect = self._cli(self.root_dir, "applications", "inspect",
                              "--application-id", str(app_id))
        self.assertEqual(r_inspect.returncode, 0, r_inspect.stderr)
        data = json.loads(r_inspect.stdout)
        self.assertEqual(data["application_id"], app_id)
        self.assertEqual(data["notes"], "via create-from-opening")

    def test_stderr_clean_on_success(self):
        r = self._cli(self.root_dir, "applications", "create-from-opening",
                       "--opening-id", "10", "--status", "draft")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stderr.strip(), "")


if __name__ == "__main__":
    unittest.main()
