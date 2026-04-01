import csv
import json
import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from app.config import load_config
from app.db import bootstrap_from_config


class ApplicationsExportCLITests(unittest.TestCase):
    def setUp(self):
        self.root_dir = Path(tempfile.mkdtemp(prefix="fjc_test_app_export_")).resolve()
        config = load_config(self.root_dir)
        self.sqlite_path = config.database.sqlite_path
        bootstrap_from_config(config)
        self.env = os.environ.copy()
        self.env["PYTHONPATH"] = str(Path(__file__).parent.parent / "src")
        self.env["FASTJOBCRAWLER_SKIP_BOOTSTRAP"] = "1"

    def tearDown(self):
        shutil.rmtree(self.root_dir)

    def _conn(self):
        return sqlite3.connect(self.sqlite_path)

    def _output_path(self, filename):
        return os.path.join(str(self.root_dir), filename)

    def run_cli(self, args):
        cmd = [
            sys.executable, "-m", "app.cli.main",
            "--root-dir", str(self.root_dir),
            "applications", "export",
            *args,
        ]
        return subprocess.run(cmd, capture_output=True, text=True, env=self.env)

    def _seed_company(self, company_id=1, name="TestCo"):
        conn = self._conn()
        now = "2026-01-01 00:00:00"
        conn.execute(
            "INSERT OR IGNORE INTO companies "
            "(id, name, canonical_name, has_toulouse_presence, spontaneous_application_possible, created_at, updated_at) "
            "VALUES (?, ?, ?, 0, 0, ?, ?)",
            (company_id, name, f"co_{company_id}", now, now),
        )
        conn.commit()
        conn.close()

    def _seed_opening(self, opening_id=1, company_id=1, title="Dev Python",
                      posting_url="https://example.com/job/1", canonical_url=None):
        conn = self._conn()
        now = "2026-01-01 00:00:00"
        conn.execute(
            "INSERT OR IGNORE INTO job_openings "
            "(id, company_id, raw_title, posting_url, canonical_url, status, created_at, updated_at) "
            "VALUES (?, ?, ?, ?, ?, 'active', ?, ?)",
            (opening_id, company_id, title, posting_url, canonical_url, now, now),
        )
        conn.commit()
        conn.close()

    def _seed_application(self, app_id=None, company_id=1, opening_id=None,
                          status="sent", applied_at="2026-03-15",
                          application_type="opening_application", notes=None):
        conn = self._conn()
        conn.execute(
            "INSERT INTO applications "
            "(id, company_id, job_opening_id, applied_at, application_type, status, notes) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (app_id, company_id, opening_id, applied_at, application_type, status, notes),
        )
        conn.commit()
        conn.close()

    # --- CSV tests ---

    def test_export_csv_empty_table(self):
        out = self._output_path("empty.csv")
        result = self.run_cli(["--format", "csv", "--output", out])
        self.assertEqual(result.returncode, 0)
        with open(out, encoding="utf-8") as f:
            reader = csv.reader(f)
            rows = list(reader)
        self.assertEqual(len(rows), 1)  # header only
        self.assertEqual(rows[0], [
            "application_id", "status", "application_date", "mode",
            "company_id", "company_name", "opening_id", "opening_title",
            "opening_url", "notes", "created_at", "updated_at",
        ])

    def test_export_csv_with_one_application(self):
        self._seed_company(1, "Acme Corp")
        self._seed_opening(10, 1, "Senior Dev", "https://acme.com/job/10")
        self._seed_application(app_id=1, company_id=1, opening_id=10,
                               status="sent", notes="Cover letter sent")
        out = self._output_path("one.csv")
        result = self.run_cli(["--format", "csv", "--output", out])
        self.assertEqual(result.returncode, 0)
        with open(out, encoding="utf-8") as f:
            reader = csv.DictReader(f)
            rows = list(reader)
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertEqual(row["application_id"], "1")
        self.assertEqual(row["status"], "sent")
        self.assertEqual(row["company_name"], "Acme Corp")
        self.assertEqual(row["opening_title"], "Senior Dev")
        self.assertEqual(row["opening_url"], "https://acme.com/job/10")
        self.assertEqual(row["notes"], "Cover letter sent")

    # --- JSON tests ---

    def test_export_json_empty_table(self):
        out = self._output_path("empty.json")
        result = self.run_cli(["--format", "json", "--output", out])
        self.assertEqual(result.returncode, 0)
        with open(out, encoding="utf-8") as f:
            data = json.load(f)
        self.assertIsInstance(data, list)
        self.assertEqual(len(data), 0)

    def test_export_json_with_one_application(self):
        self._seed_company(1, "Acme Corp")
        self._seed_opening(10, 1, "Senior Dev", "https://acme.com/job/10")
        self._seed_application(app_id=1, company_id=1, opening_id=10, status="sent")
        out = self._output_path("one.json")
        result = self.run_cli(["--format", "json", "--output", out])
        self.assertEqual(result.returncode, 0)
        with open(out, encoding="utf-8") as f:
            data = json.load(f)
        self.assertEqual(len(data), 1)
        rec = data[0]
        self.assertEqual(rec["application_id"], 1)
        self.assertEqual(rec["status"], "sent")
        self.assertEqual(rec["company_name"], "Acme Corp")
        self.assertEqual(rec["opening_title"], "Senior Dev")
        self.assertEqual(list(rec.keys()), [
            "application_id", "status", "application_date", "mode",
            "company_id", "company_name", "opening_id", "opening_title",
            "opening_url", "notes", "created_at", "updated_at",
        ])

    # --- Related data tests ---

    def test_export_includes_company_name(self):
        self._seed_company(5, "SpecialCo")
        self._seed_application(app_id=1, company_id=5, status="draft",
                               application_type="company_only_application")
        out = self._output_path("company.json")
        result = self.run_cli(["--format", "json", "--output", out])
        self.assertEqual(result.returncode, 0)
        with open(out, encoding="utf-8") as f:
            data = json.load(f)
        self.assertEqual(data[0]["company_name"], "SpecialCo")
        self.assertIsNone(data[0]["opening_id"])
        self.assertIsNone(data[0]["opening_title"])

    def test_export_includes_opening_data(self):
        self._seed_company(1, "TestCo")
        self._seed_opening(20, 1, "ML Engineer", "https://testco.com/ml",
                           canonical_url="https://testco.com/ml-canonical")
        self._seed_application(app_id=1, company_id=1, opening_id=20, status="interview")
        out = self._output_path("opening.json")
        result = self.run_cli(["--format", "json", "--output", out])
        self.assertEqual(result.returncode, 0)
        with open(out, encoding="utf-8") as f:
            data = json.load(f)
        self.assertEqual(data[0]["opening_title"], "ML Engineer")
        # canonical_url takes precedence over posting_url
        self.assertEqual(data[0]["opening_url"], "https://testco.com/ml-canonical")

    # --- Filter tests ---

    def test_export_respects_status_filter(self):
        self._seed_company(1)
        self._seed_application(app_id=1, company_id=1, status="sent",
                               application_type="company_only_application")
        self._seed_application(app_id=2, company_id=1, status="draft",
                               application_type="company_only_application")
        out = self._output_path("status.json")
        result = self.run_cli(["--format", "json", "--output", out, "--status", "sent"])
        self.assertEqual(result.returncode, 0)
        with open(out, encoding="utf-8") as f:
            data = json.load(f)
        self.assertEqual(len(data), 1)
        self.assertEqual(data[0]["status"], "sent")

    def test_export_respects_company_id_filter(self):
        self._seed_company(1, "Co1")
        self._seed_company(2, "Co2")
        self._seed_application(app_id=1, company_id=1, status="sent",
                               application_type="company_only_application")
        self._seed_application(app_id=2, company_id=2, status="sent",
                               application_type="company_only_application")
        out = self._output_path("company_filter.json")
        result = self.run_cli(["--format", "json", "--output", out, "--company-id", "2"])
        self.assertEqual(result.returncode, 0)
        with open(out, encoding="utf-8") as f:
            data = json.load(f)
        self.assertEqual(len(data), 1)
        self.assertEqual(data[0]["company_name"], "Co2")

    def test_export_respects_opening_id_filter(self):
        self._seed_company(1)
        self._seed_opening(10, 1, "Job A")
        self._seed_opening(20, 1, "Job B")
        self._seed_application(app_id=1, company_id=1, opening_id=10, status="sent")
        self._seed_application(app_id=2, company_id=1, opening_id=20, status="sent")
        out = self._output_path("opening_filter.json")
        result = self.run_cli(["--format", "json", "--output", out, "--opening-id", "10"])
        self.assertEqual(result.returncode, 0)
        with open(out, encoding="utf-8") as f:
            data = json.load(f)
        self.assertEqual(len(data), 1)
        self.assertEqual(data[0]["opening_title"], "Job A")

    def test_export_respects_limit(self):
        self._seed_company(1)
        for i in range(5):
            self._seed_application(app_id=100 + i, company_id=1, status="sent",
                                   application_type="company_only_application")
        out = self._output_path("limit.json")
        result = self.run_cli(["--format", "json", "--output", out, "--limit", "3"])
        self.assertEqual(result.returncode, 0)
        with open(out, encoding="utf-8") as f:
            data = json.load(f)
        self.assertEqual(len(data), 3)

    # --- Directory creation ---

    def test_export_creates_nested_directory(self):
        out = os.path.join(str(self.root_dir), "sub", "deep", "export.csv")
        result = self.run_cli(["--format", "csv", "--output", out])
        self.assertEqual(result.returncode, 0)
        self.assertTrue(os.path.isfile(out))

    # --- Invalid format ---

    def test_invalid_format_returns_exit_code_2(self):
        out = self._output_path("bad.txt")
        result = self.run_cli(["--format", "xml", "--output", out])
        self.assertEqual(result.returncode, 2)

    # --- Determinism ---

    def test_deterministic_output(self):
        self._seed_company(1, "Co1")
        self._seed_company(2, "Co2")
        self._seed_application(app_id=1, company_id=1, status="sent",
                               application_type="company_only_application")
        self._seed_application(app_id=2, company_id=2, status="draft",
                               application_type="company_only_application")
        out1 = self._output_path("det1.json")
        out2 = self._output_path("det2.json")
        self.run_cli(["--format", "json", "--output", out1])
        self.run_cli(["--format", "json", "--output", out2])
        with open(out1, encoding="utf-8") as f1, open(out2, encoding="utf-8") as f2:
            self.assertEqual(f1.read(), f2.read())

    # --- Summary JSON ---

    def test_summary_json_shape(self):
        self._seed_company(1)
        self._seed_application(app_id=1, company_id=1, status="sent",
                               application_type="company_only_application")
        out = self._output_path("summary.json")
        result = self.run_cli(["--format", "json", "--output", out, "--status", "sent"])
        self.assertEqual(result.returncode, 0)
        summary = json.loads(result.stdout)
        self.assertEqual(summary["status"], "ok")
        self.assertEqual(summary["format"], "json")
        self.assertIn("output_path", summary)
        self.assertEqual(summary["exported_count"], 1)
        self.assertIn("filters_applied", summary)
        self.assertEqual(summary["filters_applied"]["status"], "sent")

    def test_summary_empty_filters(self):
        out = self._output_path("no_filters.json")
        result = self.run_cli(["--format", "json", "--output", out])
        self.assertEqual(result.returncode, 0)
        summary = json.loads(result.stdout)
        self.assertEqual(summary["filters_applied"], {})
        self.assertEqual(summary["exported_count"], 0)


if __name__ == "__main__":
    unittest.main()
