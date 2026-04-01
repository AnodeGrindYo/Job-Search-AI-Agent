import unittest
import json
import subprocess
import sys
from pathlib import Path
import shutil
import tempfile
from app.config import load_config
from app.db import bootstrap_from_config

class TestApplicationsUpsertCLI(unittest.TestCase):


    def _resolve_test_db(self):
        import sqlite3
        root_dir = Path(tempfile.mkdtemp(prefix="fjc_test_applications_upsert_")).resolve()
        config = load_config(root_dir)
        sqlite_path = config.database.sqlite_path
        bootstrap_from_config(config)
        connection = sqlite3.connect(sqlite_path)
        now = __import__('datetime').datetime.now(__import__('datetime').timezone.utc).isoformat(sep=' ', timespec='seconds')
        # Insert required row for sources_registry to satisfy job_openings.source_id foreign key
        sources_registry_columns = (
            "id", "source_name", "root_url", "source_type", "access_mode", "query_template", "parser_name", "status", "success_rate", "last_checked_at", "next_check_at", "notes"
        )
        sources_registry_values = (
            1, "TestSource", "http://example.com", "test", "manual", None, None, "active", 1.0, now, now, None
        )
        connection.execute(
            f"INSERT INTO sources_registry ({', '.join(sources_registry_columns)}) VALUES ({', '.join(['?']*len(sources_registry_columns))});",
            sources_registry_values
        )
        # Insert all required NOT NULL columns for companies
        company_columns = (
            "id", "name", "canonical_name", "domain", "siret_or_identifier", "company_type", "sector", "size_band", "headquarters_city", "has_toulouse_presence", "toulouse_relevance_score", "careers_url", "ats_type", "spontaneous_application_possible", "spontaneous_application_url", "spontaneous_application_email", "best_positioning_angle", "secondary_positioning_angle", "fit_score", "priority_score", "last_investigated_at", "next_refresh_at", "notes"
        )
        company_values_1 = (
            1, "TestCo", "testco", "testco.com", "SIRET1", "ESN", "IT", "50-100", "Toulouse", 1, 1.0, "http://testco.com/careers", "None", 1, "", "", "AI", "Cloud", 0.9, 0.8, now, now, ""
        )
        company_values_2 = (
            2, "OtherCo", "otherco", "otherco.com", "SIRET2", "ESN", "IT", "10-50", "Toulouse", 1, 1.0, "http://otherco.com/careers", "None", 1, "", "", "AI", "Cloud", 0.8, 0.7, now, now, ""
        )
        connection.execute(
            f"INSERT INTO companies ({', '.join(company_columns)}) VALUES ({', '.join(['?']*len(company_columns))});",
            company_values_1
        )
        connection.execute(
            f"INSERT INTO companies ({', '.join(company_columns)}) VALUES ({', '.join(['?']*len(company_columns))});",
            company_values_2
        )
        # Insert all required NOT NULL columns for job_openings
        opening_columns = (
            "id", "company_id", "source_id", "raw_title", "normalized_title", "raw_location", "normalized_location", "remote_type", "contract_type", "salary_raw", "salary_min", "salary_max", "posting_url", "canonical_url", "published_at", "last_seen_at", "relevance_score", "seniority_hint", "relevance_reasons", "rejection_reasons", "status", "created_at", "updated_at"
        )
        opening_values = (
            10, 1, 1, "Test Job", "Test Job", "Toulouse", "Toulouse", "remote", "CDI", "", 0, 0, "http://example.com/job/10", "http://example.com/job/10", now, now, 1.0, "senior", "", "", "open", now, now
        )
        connection.execute(
            f"INSERT INTO job_openings ({', '.join(opening_columns)}) VALUES ({', '.join(['?']*len(opening_columns))});",
            opening_values
        )
        connection.commit()
        connection.close()
        return root_dir, sqlite_path

    def setUp(self):
        self.root_dir, self.sqlite_path = self._resolve_test_db()
        import os
        env = os.environ.copy()
        env["PYTHONPATH"] = str(Path(__file__).parent.parent / "src")
        env["FASTJOBCRAWLER_SKIP_BOOTSTRAP"] = "1"
        self.env = env

    def tearDown(self):
        shutil.rmtree(self.root_dir)

    def run_cli(self, *args):
        abs_root_dir = str(self.root_dir)
        cmd = [sys.executable, "-m", "app.cli.main", "--root-dir", abs_root_dir] + list(args)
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
