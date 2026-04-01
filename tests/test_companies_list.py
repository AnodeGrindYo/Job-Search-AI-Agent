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

class TestCompaniesList(unittest.TestCase):
    def setUp(self):
        self._saved_db_path = os.environ.pop("FASTJOBCRAWLER_DB_PATH", None)
        self.root_dir = Path(tempfile.mkdtemp(prefix="fjc_test_companies_list_")).resolve()
        config = load_config(self.root_dir)
        self.sqlite_path = config.database.sqlite_path
        bootstrap_from_config(config)
        self.env = os.environ.copy()
        self.env["PYTHONPATH"] = str(Path(__file__).parent.parent / "src")
        self.env["FASTJOBCRAWLER_SKIP_BOOTSTRAP"] = "1"
        self.env["FASTJOBCRAWLER_DB_PATH"] = str(self.sqlite_path)

    def tearDown(self):
        shutil.rmtree(self.root_dir)
        if self._saved_db_path is not None:
            os.environ["FASTJOBCRAWLER_DB_PATH"] = self._saved_db_path
        else:
            os.environ.pop("FASTJOBCRAWLER_DB_PATH", None)

    def seed_company(self, company_id=1, canonical_name=None):
        import sqlite3
        now = __import__('datetime').datetime.now(__import__('datetime').timezone.utc).isoformat(sep=' ', timespec='seconds')
        company_columns = (
            "id", "name", "canonical_name", "domain", "siret_or_identifier", "company_type", "sector", "size_band", "headquarters_city", "has_toulouse_presence", "toulouse_relevance_score", "careers_url", "ats_type", "spontaneous_application_possible", "spontaneous_application_url", "spontaneous_application_email", "best_positioning_angle", "secondary_positioning_angle", "fit_score", "priority_score", "last_investigated_at", "next_refresh_at", "notes", "inclusion_reason", "created_at", "updated_at"
        )
        company_values = (
            company_id, f"TestCo{company_id}", canonical_name or f"testco{company_id}", f"testco{company_id}.com", f"SIRET{company_id}", "ESN", "IT", "50-100", "Toulouse", 1, 1.0, f"http://testco{company_id}.com/careers", "None", 1, "", "", "AI", "Cloud", 0.9, 0.8, now, now, "", "reason", now, now
        )
        conn = sqlite3.connect(self.sqlite_path)
        conn.execute(
            f"INSERT INTO companies ({', '.join(company_columns)}) VALUES ({', '.join(['?']*len(company_columns))});",
            company_values
        )
        conn.commit()
        conn.close()

    def run_cli(self, extra_args=None):
        args = [sys.executable, "-m", "app.cli.main", "companies", "list", "--root-dir", str(self.root_dir)]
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

    def test_list_with_canonical_name_filter(self):
        self.seed_company(1, canonical_name="uniquecompany")
        self.seed_company(2, canonical_name="othercompany")
        result = self.run_cli(["--canonical-name", "uniquecompany"])
        self.assertEqual(result.returncode, 0)
        data = json.loads(result.stdout)
        self.assertEqual(len(data), 1)
        self.assertEqual(data[0]["canonical_name"], "uniquecompany")

    def test_list_limit(self):
        for i in range(1, 6):
            self.seed_company(i)
        result = self.run_cli(["--limit", "2"])
        self.assertEqual(result.returncode, 0)
        data = json.loads(result.stdout)
        self.assertEqual(len(data), 2)
        # Check deterministic ordering
        self.assertLessEqual(data[0]["canonical_name"], data[1]["canonical_name"])

    def test_invalid_limit(self):
        self.seed_company(1)
        result = self.run_cli(["--limit", "notanumber"])
        self.assertEqual(result.returncode, 2)
        self.assertIn("error", result.stderr)
