
import unittest
import json
import subprocess
import sys
import os
import shutil
import tempfile
from pathlib import Path
from app.config import load_config
from app.db import bootstrap_from_config

class TestApplicationsList(unittest.TestCase):
    def setUp(self):
        self.root_dir = Path(tempfile.mkdtemp(prefix="fjc_test_applications_list_")).resolve()
        config = load_config(self.root_dir)
        self.sqlite_path = config.database.sqlite_path
        bootstrap_from_config(config)
        self.env = os.environ.copy()
        self.env["PYTHONPATH"] = str(Path(__file__).parent.parent / "src")
        self.env["FASTJOBCRAWLER_SKIP_BOOTSTRAP"] = "1"
        self.env["FASTJOBCRAWLER_DB_PATH"] = str(self.sqlite_path)

    def tearDown(self):
        shutil.rmtree(self.root_dir)

    def seed_company(self, company_id=1):
        import sqlite3
        now = __import__('datetime').datetime.now(__import__('datetime').timezone.utc).isoformat(sep=' ', timespec='seconds')
        company_columns = (
            "id", "name", "canonical_name", "domain", "siret_or_identifier", "company_type", "sector", "size_band", "headquarters_city", "has_toulouse_presence", "toulouse_relevance_score", "careers_url", "ats_type", "spontaneous_application_possible", "spontaneous_application_url", "spontaneous_application_email", "best_positioning_angle", "secondary_positioning_angle", "fit_score", "priority_score", "last_investigated_at", "next_refresh_at", "notes"
        )
        company_values = (
            company_id, f"TestCo{company_id}", f"testco{company_id}", f"testco{company_id}.com", f"SIRET{company_id}", "ESN", "IT", "50-100", "Toulouse", 1, 1.0, f"http://testco{company_id}.com/careers", "None", 1, "", "", "AI", "Cloud", 0.9, 0.8, now, now, ""
        )
        conn = sqlite3.connect(self.sqlite_path)
        conn.execute(
            f"INSERT INTO companies ({', '.join(company_columns)}) VALUES ({', '.join(['?']*len(company_columns))});",
            company_values
        )
        conn.commit()
        conn.close()

    def run_cli(self, extra_args=None):
        args = [sys.executable, "-m", "app.cli.main", "applications", "list", "--root-dir", str(self.root_dir)]
        if extra_args:
            args.extend(extra_args)
        result = subprocess.run(args, capture_output=True, text=True, env=self.env)
        return result

    def test_list_empty(self):
        result = self.run_cli()
        self.assertEqual(result.returncode, 0)
        data = json.loads(result.stdout)
        self.assertIsInstance(data, list)
        self.assertEqual(len(data), 0)

    def test_list_with_status_filter(self):
        self.seed_company(1)
        upsert_args = [sys.executable, "-m", "app.cli.main", "applications", "upsert", "--company-id", "1", "--status", "sent", "--root-dir", str(self.root_dir)]
        upsert_result = subprocess.run(upsert_args, capture_output=True, text=True, env=self.env)
        # Diagnostic: print upsert and unfiltered list after upsert
        unfiltered = self.run_cli()
        result = self.run_cli(["--status", "sent"])
        self.assertEqual(result.returncode, 0)
        data = json.loads(result.stdout)
        self.assertTrue(any(app["status"] == "sent" for app in data))

    def test_list_with_limit(self):
        for i in range(3):
            self.seed_company(100+i)
            subprocess.run([
                sys.executable, "-m", "app.cli.main", "applications", "upsert", "--company-id", str(100+i), "--status", "draft", "--root-dir", str(self.root_dir)
            ], check=True, env=self.env)
        result = self.run_cli(["--limit", "2"])
        self.assertEqual(result.returncode, 0)
        data = json.loads(result.stdout)
        self.assertLessEqual(len(data), 2)

    def test_invalid_filter(self):
        result = self.run_cli(["--company-id", "notanint"])
        self.assertNotEqual(result.returncode, 0)

if __name__ == "__main__":
    unittest.main()
