"""Tests for applications create-from-company CLI command (INIT-0040)."""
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
    """Shared DB setup for create-from-company tests."""

    def _build_test_db(self, *, include_company=True):
        root_dir = Path(tempfile.mkdtemp(prefix="fjc_test_cfc_")).resolve()
        config = load_config(root_dir)
        sqlite_path = config.database.sqlite_path
        bootstrap_from_config(config)
        conn = sqlite3.connect(sqlite_path)

        if include_company:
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


class TestCreateFromCompanySuccess(_TestDBMixin, unittest.TestCase):
    """Happy-path creation and output shape."""

    def setUp(self):
        self.root_dir, self.sqlite_path = self._build_test_db()

    def tearDown(self):
        shutil.rmtree(self.root_dir)

    def test_create_success(self):
        r = self._cli(self.root_dir, "applications", "create-from-company",
                       "--company-id", "1", "--status", "sent")
        self.assertEqual(r.returncode, 0, r.stderr)
        data = json.loads(r.stdout)
        self.assertEqual(data["company_id"], 1)
        self.assertIsNone(data["opening_id"])
        self.assertEqual(data["status"], "sent")
        self.assertEqual(data["mode"], "spontaneous_application")

    def test_output_is_deterministic_json(self):
        r = self._cli(self.root_dir, "applications", "create-from-company",
                       "--company-id", "1", "--status", "draft")
        self.assertEqual(r.returncode, 0, r.stderr)
        data = json.loads(r.stdout)
        expected_keys = {"application_id", "company_id", "opening_id",
                         "status", "application_date", "channel", "notes", "mode"}
        self.assertEqual(set(data.keys()), expected_keys)
        keys = list(json.loads(r.stdout).keys())
        self.assertEqual(keys, sorted(keys))

    def test_notes_propagate(self):
        r = self._cli(self.root_dir, "applications", "create-from-company",
                       "--company-id", "1", "--status", "sent", "--notes", "spontaneous fit")
        self.assertEqual(r.returncode, 0, r.stderr)
        data = json.loads(r.stdout)
        self.assertEqual(data["notes"], "spontaneous fit")

    def test_channel_propagates(self):
        r = self._cli(self.root_dir, "applications", "create-from-company",
                       "--company-id", "1", "--status", "sent", "--channel", "linkedin")
        self.assertEqual(r.returncode, 0, r.stderr)
        data = json.loads(r.stdout)
        self.assertEqual(data["channel"], "linkedin")

    def test_application_date_propagates(self):
        r = self._cli(self.root_dir, "applications", "create-from-company",
                       "--company-id", "1", "--status", "sent",
                       "--application-date", "2025-07-01 09:00:00+00:00")
        self.assertEqual(r.returncode, 0, r.stderr)
        data = json.loads(r.stdout)
        self.assertEqual(data["application_date"], "2025-07-01 09:00:00+00:00")


class TestCreateFromCompanyErrors(_TestDBMixin, unittest.TestCase):
    """Validation and not-found errors."""

    def setUp(self):
        self.root_dir, self.sqlite_path = self._build_test_db()

    def tearDown(self):
        shutil.rmtree(self.root_dir)

    def test_company_not_found(self):
        r = self._cli(self.root_dir, "applications", "create-from-company",
                       "--company-id", "999", "--status", "sent")
        self.assertEqual(r.returncode, 2)
        self.assertIn("Company not found", r.stderr)
        self.assertEqual(r.stdout.strip(), "")

    def test_invalid_status(self):
        r = self._cli(self.root_dir, "applications", "create-from-company",
                       "--company-id", "1", "--status", "bogus")
        self.assertEqual(r.returncode, 2)
        self.assertIn("Invalid status", r.stderr)

    def test_stderr_clean_on_expected_failure(self):
        r = self._cli(self.root_dir, "applications", "create-from-company",
                       "--company-id", "999", "--status", "sent")
        self.assertEqual(r.returncode, 2)
        self.assertNotIn("Traceback", r.stderr)


class TestCreateFromCompanyIdempotence(_TestDBMixin, unittest.TestCase):
    """Repeated runs for the same company must not create duplicates."""

    def setUp(self):
        self.root_dir, self.sqlite_path = self._build_test_db()

    def tearDown(self):
        shutil.rmtree(self.root_dir)

    def test_idempotent_upsert(self):
        r1 = self._cli(self.root_dir, "applications", "create-from-company",
                        "--company-id", "1", "--status", "draft")
        self.assertEqual(r1.returncode, 0, r1.stderr)
        id1 = json.loads(r1.stdout)["application_id"]

        r2 = self._cli(self.root_dir, "applications", "create-from-company",
                        "--company-id", "1", "--status", "sent")
        self.assertEqual(r2.returncode, 0, r2.stderr)
        id2 = json.loads(r2.stdout)["application_id"]

        self.assertEqual(id1, id2, "Idempotent upsert must reuse the same application id")
        self.assertEqual(json.loads(r2.stdout)["status"], "sent")

    def test_idempotent_no_duplicate_rows(self):
        self._cli(self.root_dir, "applications", "create-from-company",
                  "--company-id", "1", "--status", "draft")
        self._cli(self.root_dir, "applications", "create-from-company",
                  "--company-id", "1", "--status", "sent")

        conn = sqlite3.connect(self.sqlite_path)
        count = conn.execute(
            "SELECT COUNT(*) FROM applications WHERE company_id = 1 AND job_opening_id IS NULL;"
        ).fetchone()[0]
        conn.close()
        self.assertEqual(count, 1)

    def test_different_companies_create_separate_records(self):
        r1 = self._cli(self.root_dir, "applications", "create-from-company",
                        "--company-id", "1", "--status", "draft")
        r2 = self._cli(self.root_dir, "applications", "create-from-company",
                        "--company-id", "2", "--status", "draft")
        self.assertEqual(r1.returncode, 0, r1.stderr)
        self.assertEqual(r2.returncode, 0, r2.stderr)
        id1 = json.loads(r1.stdout)["application_id"]
        id2 = json.loads(r2.stdout)["application_id"]
        self.assertNotEqual(id1, id2)


class TestCreateFromCompanyIntegration(_TestDBMixin, unittest.TestCase):
    """Created record appears in applications list and inspect."""

    def setUp(self):
        self.root_dir, self.sqlite_path = self._build_test_db()

    def tearDown(self):
        shutil.rmtree(self.root_dir)

    def test_appears_in_list(self):
        r_create = self._cli(self.root_dir, "applications", "create-from-company",
                             "--company-id", "1", "--status", "sent")
        self.assertEqual(r_create.returncode, 0, r_create.stderr)

        r_list = self._cli(self.root_dir, "applications", "list")
        self.assertEqual(r_list.returncode, 0, r_list.stderr)
        items = json.loads(r_list.stdout)
        self.assertEqual(len(items), 1)
        self.assertIsNone(items[0]["job_opening_id"])
        self.assertEqual(items[0]["company_id"], 1)

    def test_appears_in_inspect(self):
        r_create = self._cli(self.root_dir, "applications", "create-from-company",
                             "--company-id", "1", "--status", "sent",
                             "--notes", "via create-from-company")
        self.assertEqual(r_create.returncode, 0, r_create.stderr)
        app_id = json.loads(r_create.stdout)["application_id"]

        r_inspect = self._cli(self.root_dir, "applications", "inspect",
                              "--application-id", str(app_id))
        self.assertEqual(r_inspect.returncode, 0, r_inspect.stderr)
        data = json.loads(r_inspect.stdout)
        self.assertEqual(data["application_id"], app_id)
        self.assertEqual(data["notes"], "via create-from-company")

    def test_stderr_clean_on_success(self):
        r = self._cli(self.root_dir, "applications", "create-from-company",
                       "--company-id", "1", "--status", "draft")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stderr.strip(), "")


if __name__ == "__main__":
    unittest.main()
