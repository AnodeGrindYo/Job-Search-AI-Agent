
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

class TestApplicationsInspect(unittest.TestCase):
    def setUp(self):
        self.root_dir = Path(tempfile.mkdtemp(prefix="fjc_test_applications_inspect_")).resolve()
        config = load_config(self.root_dir)
        self.sqlite_path = config.database.sqlite_path
        bootstrap_from_config(config)
        self.env = os.environ.copy()
        self.env["PYTHONPATH"] = str(Path(__file__).parent.parent / "src")
        self.env["FASTJOBCRAWLER_SKIP_BOOTSTRAP"] = "1"
        self.env["FASTJOBCRAWLER_DB_PATH"] = str(self.sqlite_path)
        self.seed_company(2)
        upsert_args = [sys.executable, "-m", "app.cli.main", "applications", "upsert", "--company-id", "2", "--status", "sent", "--root-dir", str(self.root_dir)]
        upsert_result = subprocess.run(upsert_args, capture_output=True, text=True, env=self.env)
        list_args = [sys.executable, "-m", "app.cli.main", "applications", "list", "--company-id", "2", "--root-dir", str(self.root_dir)]
        list_result = subprocess.run(list_args, capture_output=True, text=True, env=self.env)
        data = json.loads(list_result.stdout)
        if not data:
            print("[DIAG] upsert_args:", upsert_args)
            print("[DIAG] upsert returncode:", upsert_result.returncode)
            print("[DIAG] upsert stdout:\n", upsert_result.stdout)
            print("[DIAG] upsert stderr:\n", upsert_result.stderr)
            print("[DIAG] list_args:", list_args)
            print("[DIAG] list returncode:", list_result.returncode)
            print("[DIAG] list stdout:\n", list_result.stdout)
            print("[DIAG] list stderr:\n", list_result.stderr)
            raise RuntimeError("No application found in setup for inspect test. List output: {}".format(list_result.stdout))
        self.app_id = data[0]["application_id"]

    def tearDown(self):
        shutil.rmtree(self.root_dir)

    def seed_company(self, company_id=2):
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
        args = [sys.executable, "-m", "app.cli.main", "applications", "inspect", "--root-dir", str(self.root_dir)]
        if extra_args:
            args.extend(extra_args)
        result = subprocess.run(args, capture_output=True, text=True, env=self.env)
        return result

    def test_inspect_valid(self):
        result = self.run_cli(["--application-id", str(self.app_id)])
        print("\n[DIAG] test_inspect_valid command:", result.args)
        print("[DIAG] returncode:", result.returncode)
        print("[DIAG] stdout:\n", result.stdout)
        print("[DIAG] stderr:\n", result.stderr)
        self.assertEqual(result.returncode, 0)
        data = json.loads(result.stdout)
        self.assertEqual(int(data["application_id"]), int(self.app_id))
        self.assertIn("status", data)

    def test_inspect_missing(self):
        result = self.run_cli(["--application-id", "999999"])
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("not found", result.stderr.lower())

    def test_inspect_invalid(self):
        result = self.run_cli(["--application-id", "notanint"])
        self.assertNotEqual(result.returncode, 0)

if __name__ == "__main__":
    unittest.main()
