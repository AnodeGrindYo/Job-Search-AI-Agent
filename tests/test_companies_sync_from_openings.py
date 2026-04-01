import unittest
import json
import subprocess
import sys
import os
import shutil
import tempfile
from pathlib import Path
from app.config import load_config
from app.db import bootstrap_from_config, connect_database


class TestCompaniesSyncFromOpeningsCLI(unittest.TestCase):

    def setUp(self):
        self._saved_db_path = os.environ.pop("FASTJOBCRAWLER_DB_PATH", None)
        self.root_dir = Path(tempfile.mkdtemp(prefix="fjc_test_sync_")).resolve()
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

    def run_sync(self):
        args = [
            sys.executable, "-m", "app.cli.main",
            "companies", "sync-from-openings",
            "--root-dir", str(self.root_dir),
        ]
        return subprocess.run(args, capture_output=True, text=True, env=self.env)

    def _insert_company(self, name, canonical_name, domain=None):
        conn = connect_database(self.sqlite_path)
        conn.execute(
            "INSERT INTO companies (name, canonical_name, domain, has_toulouse_presence, spontaneous_application_possible) "
            "VALUES (?, ?, ?, 0, 0);",
            (name, canonical_name, domain),
        )
        conn.commit()
        cid = conn.execute(
            "SELECT id FROM companies WHERE canonical_name = ?;",
            (canonical_name,),
        ).fetchone()[0]
        conn.close()
        return cid

    def _insert_opening(self, company_id, raw_title, posting_url=None, canonical_url=None):
        conn = connect_database(self.sqlite_path)
        conn.execute(
            "INSERT INTO job_openings (company_id, raw_title, posting_url, canonical_url, status) "
            "VALUES (?, ?, ?, ?, 'discovered');",
            (company_id, raw_title, posting_url, canonical_url),
        )
        conn.commit()
        conn.close()

    # --- empty openings table returns successful no-op ---

    def test_empty_openings_noop(self):
        result = self.run_sync()
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads(result.stdout)
        self.assertEqual(data["status"], "ok")
        self.assertEqual(data["openings_scanned"], 0)
        self.assertEqual(data["companies_created"], 0)
        self.assertEqual(data["companies_matched"], 0)
        self.assertEqual(data["companies_skipped"], 0)
        self.assertEqual(data["created_ids"], [])

    # --- one opening with a company creates one enriched company ---

    def test_one_opening_enriches_company(self):
        cid = self._insert_company("Acme Corp", "acme-corp")
        self._insert_opening(cid, "Dev Python", posting_url="https://careers.acme.com/jobs/123")
        result = self.run_sync()
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads(result.stdout)
        self.assertEqual(data["openings_scanned"], 1)
        self.assertEqual(data["companies_created"], 1)
        self.assertIn(cid, data["created_ids"])
        # Verify domain was set
        conn = connect_database(self.sqlite_path)
        row = conn.execute("SELECT domain FROM companies WHERE id = ?;", (cid,)).fetchone()
        conn.close()
        self.assertEqual(row[0], "acme.com")

    # --- multiple openings from same company stay idempotent ---

    def test_multiple_openings_same_company(self):
        cid = self._insert_company("BigCo", "bigco")
        self._insert_opening(cid, "Dev Java", posting_url="https://bigco.com/jobs/1")
        self._insert_opening(cid, "Dev Rust", posting_url="https://bigco.com/jobs/2")
        self._insert_opening(cid, "Dev Go", posting_url="https://bigco.com/jobs/3")
        result = self.run_sync()
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads(result.stdout)
        self.assertEqual(data["openings_scanned"], 3)
        self.assertEqual(data["companies_created"], 1)
        self.assertEqual(len(data["created_ids"]), 1)

    # --- repeated command runs stay idempotent ---

    def test_repeated_runs_idempotent(self):
        cid = self._insert_company("RerunCo", "rerunco")
        self._insert_opening(cid, "Dev", posting_url="https://rerunco.io/jobs/1")
        r1 = self.run_sync()
        r2 = self.run_sync()
        self.assertEqual(r1.returncode, 0, r1.stderr)
        self.assertEqual(r2.returncode, 0, r2.stderr)
        d1 = json.loads(r1.stdout)
        d2 = json.loads(r2.stdout)
        # First run enriches
        self.assertEqual(d1["companies_created"], 1)
        # Second run finds domain already set -> matched
        self.assertEqual(d2["companies_created"], 0)
        self.assertEqual(d2["companies_matched"], 1)

    # --- existing company with domain is matched, not duplicated ---

    def test_existing_company_with_domain_matched(self):
        cid = self._insert_company("DomainCo", "domainco", domain="domainco.com")
        self._insert_opening(cid, "Dev", posting_url="https://domainco.com/jobs/1")
        result = self.run_sync()
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads(result.stdout)
        self.assertEqual(data["companies_matched"], 1)
        self.assertEqual(data["companies_created"], 0)
        self.assertEqual(data["created_ids"], [])

    # --- deterministic JSON summary shape ---

    def test_json_summary_shape(self):
        result = self.run_sync()
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads(result.stdout)
        expected_keys = {
            "status", "openings_scanned", "companies_created",
            "companies_matched", "companies_skipped", "created_ids",
        }
        self.assertEqual(set(data.keys()), expected_keys)

    # --- company with no derivable URL is skipped ---

    def test_company_no_url_skipped(self):
        cid = self._insert_company("NoUrlCo", "nourlco")
        self._insert_opening(cid, "Dev", posting_url=None, canonical_url=None)
        result = self.run_sync()
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads(result.stdout)
        self.assertEqual(data["companies_skipped"], 1)
        self.assertEqual(data["companies_created"], 0)

    # --- integration with companies list after sync ---

    def test_integration_with_list(self):
        cid = self._insert_company("ListCo", "listco")
        self._insert_opening(cid, "Dev", posting_url="https://listco.io/j/1")
        self.run_sync()
        args = [
            sys.executable, "-m", "app.cli.main",
            "companies", "list",
            "--root-dir", str(self.root_dir),
        ]
        result = subprocess.run(args, capture_output=True, text=True, env=self.env)
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads(result.stdout)
        names = [c["canonical_name"] for c in data]
        self.assertIn("listco", names)
        domains = [c["domain"] for c in data if c["canonical_name"] == "listco"]
        self.assertEqual(domains[0], "listco.io")

    # --- integration with companies inspect after sync ---

    def test_integration_with_inspect(self):
        cid = self._insert_company("InspCo", "inspco")
        self._insert_opening(cid, "Dev", posting_url="https://www.inspco.fr/careers/42")
        self.run_sync()
        args = [
            sys.executable, "-m", "app.cli.main",
            "companies", "inspect",
            "--root-dir", str(self.root_dir),
            "--company-id", str(cid),
        ]
        result = subprocess.run(args, capture_output=True, text=True, env=self.env)
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads(result.stdout)
        self.assertEqual(data["canonical_name"], "inspco")
        self.assertEqual(data["domain"], "inspco.fr")

    # --- mixed scenario: some matched, some enriched, some skipped ---

    def test_mixed_scenario(self):
        cid1 = self._insert_company("HasDomain", "has-domain", domain="hasdomain.com")
        self._insert_opening(cid1, "Dev1", posting_url="https://hasdomain.com/j/1")

        cid2 = self._insert_company("NoDomain", "no-domain")
        self._insert_opening(cid2, "Dev2", posting_url="https://nodomain.io/j/2")

        cid3 = self._insert_company("NoUrl", "no-url")
        self._insert_opening(cid3, "Dev3", posting_url=None)

        result = self.run_sync()
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads(result.stdout)
        self.assertEqual(data["openings_scanned"], 3)
        self.assertEqual(data["companies_matched"], 1)
        self.assertEqual(data["companies_created"], 1)
        self.assertEqual(data["companies_skipped"], 1)
        self.assertIn(cid2, data["created_ids"])


if __name__ == "__main__":
    unittest.main()
