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

class TestCompaniesUpdate(unittest.TestCase):
    def setUp(self):
        self._saved_db_path = os.environ.pop("FASTJOBCRAWLER_DB_PATH", None)
        self.root_dir = Path(tempfile.mkdtemp(prefix="fjc_test_companies_update_")).resolve()
        config = load_config(self.root_dir)
        self.sqlite_path = config.database.sqlite_path
        bootstrap_from_config(config)
        self.env = os.environ.copy()
        self.env["PYTHONPATH"] = str(Path(__file__).parent.parent / "src")
        self.env["FASTJOBCRAWLER_SKIP_BOOTSTRAP"] = "1"
        self.env["FASTJOBCRAWLER_DB_PATH"] = str(self.sqlite_path)
        self.seed_company(20)

    def tearDown(self):
        shutil.rmtree(self.root_dir)
        if self._saved_db_path is not None:
            os.environ["FASTJOBCRAWLER_DB_PATH"] = self._saved_db_path
        else:
            os.environ.pop("FASTJOBCRAWLER_DB_PATH", None)

    def seed_company(self, company_id=20):
        import sqlite3
        now = __import__('datetime').datetime.now(__import__('datetime').timezone.utc).isoformat(sep=' ', timespec='seconds')
        company_columns = (
            "id", "name", "canonical_name", "domain", "siret_or_identifier", "company_type", "sector", "size_band", "headquarters_city", "has_toulouse_presence", "toulouse_relevance_score", "careers_url", "ats_type", "spontaneous_application_possible", "spontaneous_application_url", "spontaneous_application_email", "best_positioning_angle", "secondary_positioning_angle", "fit_score", "priority_score", "last_investigated_at", "next_refresh_at", "notes", "inclusion_reason", "created_at", "updated_at"
        )
        company_values = (
            company_id, f"TestCo{company_id}", f"testco{company_id}", f"testco{company_id}.com", f"SIRET{company_id}", "ESN", "IT", "50-100", "Toulouse", 1, 1.0, f"http://testco{company_id}.com/careers", "None", 1, "", "", "AI", "Cloud", 0.9, 0.8, now, now, "", "reason", now, now
        )
        conn = sqlite3.connect(self.sqlite_path)
        conn.execute(
            f"INSERT INTO companies ({', '.join(company_columns)}) VALUES ({', '.join(['?']*len(company_columns))});",
            company_values
        )
        conn.commit()
        conn.close()

    def run_cli(self, extra_args=None):
        args = [sys.executable, "-m", "app.cli.main", "companies", "update", "--root-dir", str(self.root_dir)]
        if extra_args:
            args.extend(extra_args)
        result = subprocess.run(args, capture_output=True, text=True, env=self.env)
        return result

    def test_update_success(self):
        result = self.run_cli(["--company-id", "20", "--name", "UpdatedName"])
        self.assertEqual(result.returncode, 0)
        data = json.loads(result.stdout)
        self.assertEqual(data["id"], 20)
        self.assertEqual(data["name"], "UpdatedName")

    def test_update_no_fields(self):
        result = self.run_cli(["--company-id", "20"])
        self.assertEqual(result.returncode, 2)
        self.assertIn("error", result.stderr)

    def test_update_not_found(self):
        result = self.run_cli(["--company-id", "9999", "--name", "Nope"])
        self.assertEqual(result.returncode, 2)
        self.assertIn("error", result.stderr)
