import unittest
import json
import subprocess
import sys
from pathlib import Path
import shutil
import tempfile

class TestApplicationsUpsertCLI(unittest.TestCase):
    def setUp(self):
        self.root_dir = Path(tempfile.mkdtemp(prefix="fjc_test_applications_upsert_"))
        self.sqlite_path = self.root_dir / "var" / "fastjobcrawler.sqlite3"
        env = os.environ.copy()
        env["PYTHONPATH"] = str(Path(__file__).parent.parent / "src")
        self.env = env
        # Bootstrap DB
        subprocess.run([
            sys.executable, "-m", "app.cli.main", "db", "init", "--root-dir", str(self.root_dir)
        ], check=True, env=self.env)
        # Insert a company
        import sqlite3
        self.connection = sqlite3.connect(self.sqlite_path)
        self.connection.execute("INSERT INTO companies (id, name) VALUES (?, ?);", (1, "TestCo"))
        self.connection.execute("INSERT INTO companies (id, name) VALUES (?, ?);", (2, "OtherCo"))
        self.connection.execute("INSERT INTO job_openings (id, company_id, status) VALUES (?, ?, ?);", (10, 1, "open"))
        self.connection.commit()

    def tearDown(self):
        self.connection.close()
        shutil.rmtree(self.root_dir)

    def run_cli(self, *args):
        cmd = [sys.executable, "-m", "app.cli.main"] + list(args) + ["--root-dir", str(self.root_dir)]
        result = subprocess.run(cmd, capture_output=True, text=True, env=self.env)
        return result

    def test_upsert_from_opening_success(self):
        result = self.run_cli("applications", "upsert", "--opening-id", "10", "--status", "sent")
        self.assertEqual(result.returncode, 0)
        data = json.loads(result.stdout)
        self.assertEqual(data["opening_id"], 10)
        self.assertEqual(data["company_id"], 1)
        self.assertEqual(data["status"], "sent")
        self.assertEqual(data["mode"], "opening_application")

    def test_upsert_from_company_success(self):
        result = self.run_cli("applications", "upsert", "--company-id", "2", "--status", "draft")
        self.assertEqual(result.returncode, 0)
        data = json.loads(result.stdout)
        self.assertEqual(data["company_id"], 2)
        self.assertIsNone(data["opening_id"])
        self.assertEqual(data["status"], "draft")
        self.assertEqual(data["mode"], "company_only_application")

    def test_repeated_upsert_idempotent(self):
        r1 = self.run_cli("applications", "upsert", "--opening-id", "10", "--status", "sent")
        r2 = self.run_cli("applications", "upsert", "--opening-id", "10", "--status", "interview")
        self.assertEqual(r2.returncode, 0)
        d1 = json.loads(r1.stdout)
        d2 = json.loads(r2.stdout)
        self.assertEqual(d1["application_id"], d2["application_id"])
        self.assertEqual(d2["status"], "interview")

    def test_missing_required_status(self):
        result = self.run_cli("applications", "upsert", "--company-id", "1")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("--status is required", result.stderr)

    def test_both_opening_and_company_given(self):
        result = self.run_cli("applications", "upsert", "--opening-id", "10", "--company-id", "1", "--status", "sent")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Exactly one of", result.stderr)

    def test_neither_opening_nor_company_given(self):
        result = self.run_cli("applications", "upsert", "--status", "sent")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Exactly one of", result.stderr)

    def test_missing_referenced_opening(self):
        result = self.run_cli("applications", "upsert", "--opening-id", "999", "--status", "sent")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("does not exist", result.stderr)

    def test_missing_referenced_company(self):
        result = self.run_cli("applications", "upsert", "--company-id", "999", "--status", "sent")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("does not exist", result.stderr)

    def test_json_output_shape(self):
        result = self.run_cli("applications", "upsert", "--opening-id", "10", "--status", "sent", "--application-date", "2026-03-31", "--channel", "email", "--notes", "Test note")
        self.assertEqual(result.returncode, 0)
        data = json.loads(result.stdout)
        expected_keys = {"application_id", "company_id", "opening_id", "status", "application_date", "channel", "notes", "created_at", "updated_at", "mode"}
        self.assertEqual(set(data.keys()), expected_keys)

import os
if __name__ == "__main__":
    unittest.main()
