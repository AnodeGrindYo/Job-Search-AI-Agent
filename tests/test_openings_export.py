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


class OpeningsExportCLITests(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.mkdtemp()
        self.db_path = os.path.join(self.tmpdir, "test.sqlite3")
        schema_path = Path(__file__).parent.parent / "src" / "app" / "db" / "schema.sql"
        conn = sqlite3.connect(self.db_path)
        with open(schema_path) as f:
            conn.executescript(f.read())
        conn.commit()
        conn.close()
        self.project_root = str(Path(__file__).parent.parent)

    def tearDown(self):
        shutil.rmtree(self.tmpdir)

    def run_cli(self, args):
        env = os.environ.copy()
        env["FASTJOBCRAWLER_DB_PATH"] = self.db_path
        env["FASTJOBCRAWLER_SQLITE_PATH"] = self.db_path
        result = subprocess.run(
            [sys.executable, "-m", "app.cli.main", *args],
            capture_output=True,
            text=True,
            cwd=self.project_root,
            env=env,
        )
        return result

    def seed_openings(self, openings):
        conn = sqlite3.connect(self.db_path)
        company_ids = set(o[0] for o in openings)
        source_ids = set(o[1] for o in openings)
        for cid in company_ids:
            conn.execute(
                "INSERT OR IGNORE INTO companies (id, name, canonical_name, created_at, updated_at) "
                "VALUES (?, ?, ?, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)",
                (cid, f"Company {cid}", f"company_{cid}"),
            )
        for sid in source_ids:
            conn.execute(
                "INSERT OR IGNORE INTO sources_registry (id, source_name, source_type, status) "
                "VALUES (?, ?, 'job_board', 'active')",
                (sid, f"Source {sid}"),
            )
        for opening in openings:
            conn.execute(
                "INSERT INTO job_openings ("
                "company_id, source_id, raw_title, normalized_title, raw_location, "
                "normalized_location, remote_type, contract_type, salary_raw, salary_min, "
                "salary_max, posting_url, canonical_url, published_at, last_seen_at, "
                "relevance_score, seniority_hint, relevance_reasons, rejection_reasons, status"
                ") VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                opening,
            )
        conn.commit()
        conn.close()

    def _output_path(self, filename):
        return os.path.join(self.tmpdir, filename)

    # --- CSV tests ---

    def test_export_csv_empty_table(self):
        out = self._output_path("empty.csv")
        result = self.run_cli(["openings", "export", "--format", "csv", "--output", out])
        self.assertEqual(result.returncode, 0)
        with open(out, encoding="utf-8") as f:
            reader = csv.reader(f)
            rows = list(reader)
        self.assertEqual(len(rows), 1)  # header only
        self.assertEqual(rows[0], [
            "opening_id", "title", "company_name", "opening_url",
            "source_name", "remote_type", "location_raw", "score", "published_at",
        ])

    def test_export_csv_with_one_opening(self):
        self.seed_openings([
            (1, 1, "Dev Python", "Developer Python", "Paris", "Paris", "remote",
             "CDI", "50k", 50000, 60000, "https://example.com/job1", "https://example.com/canon1",
             "2024-06-01", "2024-06-02", 0.92, "senior", None, None, "active"),
        ])
        out = self._output_path("one.csv")
        result = self.run_cli(["openings", "export", "--format", "csv", "--output", out])
        self.assertEqual(result.returncode, 0)
        with open(out, encoding="utf-8") as f:
            reader = csv.DictReader(f)
            rows = list(reader)
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertEqual(row["opening_id"], "1")
        self.assertEqual(row["title"], "Dev Python")
        self.assertEqual(row["company_name"], "Company 1")
        self.assertEqual(row["opening_url"], "https://example.com/canon1")
        self.assertEqual(row["source_name"], "Source 1")
        self.assertEqual(row["remote_type"], "remote")
        self.assertEqual(row["location_raw"], "Paris")
        self.assertEqual(row["score"], "0.92")
        self.assertEqual(row["published_at"], "2024-06-01")

    # --- JSON tests ---

    def test_export_json_empty_table(self):
        out = self._output_path("empty.json")
        result = self.run_cli(["openings", "export", "--format", "json", "--output", out])
        self.assertEqual(result.returncode, 0)
        with open(out, encoding="utf-8") as f:
            data = json.load(f)
        self.assertEqual(data, [])

    def test_export_json_with_one_opening(self):
        self.seed_openings([
            (1, 1, "Dev Python", "Developer Python", "Paris", "Paris", "remote",
             "CDI", "50k", 50000, 60000, "https://example.com/job1", "https://example.com/canon1",
             "2024-06-01", "2024-06-02", 0.92, "senior", None, None, "active"),
        ])
        out = self._output_path("one.json")
        result = self.run_cli(["openings", "export", "--format", "json", "--output", out])
        self.assertEqual(result.returncode, 0)
        with open(out, encoding="utf-8") as f:
            data = json.load(f)
        self.assertEqual(len(data), 1)
        rec = data[0]
        self.assertEqual(rec["opening_id"], 1)
        self.assertEqual(rec["title"], "Dev Python")
        self.assertEqual(rec["company_name"], "Company 1")
        self.assertEqual(rec["opening_url"], "https://example.com/canon1")
        self.assertEqual(rec["source_name"], "Source 1")
        self.assertEqual(rec["remote_type"], "remote")
        self.assertEqual(rec["location_raw"], "Paris")
        self.assertEqual(rec["score"], 0.92)
        self.assertEqual(rec["published_at"], "2024-06-01")

    # --- Filter tests ---

    def test_export_respects_limit(self):
        self.seed_openings([
            (1, 1, "Dev A", "Dev A", "Paris", "Paris", "remote", "CDI", None, None, None, "url1", "canon1", "2024-01-01", None, 0.9, None, None, None, "active"),
            (2, 1, "Dev B", "Dev B", "Lyon", "Lyon", "hybrid", "CDI", None, None, None, "url2", "canon2", "2024-01-02", None, 0.8, None, None, None, "active"),
            (3, 1, "Dev C", "Dev C", "Toulouse", "Toulouse", "onsite", "CDI", None, None, None, "url3", "canon3", "2024-01-03", None, 0.7, None, None, None, "active"),
        ])
        out = self._output_path("limit.json")
        result = self.run_cli(["openings", "export", "--format", "json", "--output", out, "--limit", "2"])
        self.assertEqual(result.returncode, 0)
        with open(out, encoding="utf-8") as f:
            data = json.load(f)
        self.assertEqual(len(data), 2)

    def test_export_respects_min_score(self):
        self.seed_openings([
            (1, 1, "Dev A", "Dev A", "Paris", "Paris", "remote", "CDI", None, None, None, "url1", "canon1", "2024-01-01", None, 0.9, None, None, None, "active"),
            (2, 1, "Dev B", "Dev B", "Lyon", "Lyon", "hybrid", "CDI", None, None, None, "url2", "canon2", "2024-01-02", None, 0.5, None, None, None, "active"),
        ])
        out = self._output_path("minscore.json")
        result = self.run_cli(["openings", "export", "--format", "json", "--output", out, "--min-score", "0.8"])
        self.assertEqual(result.returncode, 0)
        with open(out, encoding="utf-8") as f:
            data = json.load(f)
        self.assertEqual(len(data), 1)
        self.assertGreaterEqual(data[0]["score"], 0.8)

    def test_export_respects_company_filter(self):
        self.seed_openings([
            (1, 1, "Dev A", "Dev A", "Paris", "Paris", "remote", "CDI", None, None, None, "url1", "canon1", "2024-01-01", None, 0.9, None, None, None, "active"),
            (2, 1, "Dev B", "Dev B", "Lyon", "Lyon", "hybrid", "CDI", None, None, None, "url2", "canon2", "2024-01-02", None, 0.8, None, None, None, "active"),
        ])
        out = self._output_path("company.json")
        result = self.run_cli(["openings", "export", "--format", "json", "--output", out, "--company", "1"])
        self.assertEqual(result.returncode, 0)
        with open(out, encoding="utf-8") as f:
            data = json.load(f)
        self.assertEqual(len(data), 1)
        self.assertEqual(data[0]["company_name"], "Company 1")

    def test_export_respects_source_name_filter(self):
        self.seed_openings([
            (1, 1, "Dev A", "Dev A", "Paris", "Paris", "remote", "CDI", None, None, None, "url1", "canon1", "2024-01-01", None, 0.9, None, None, None, "active"),
            (1, 2, "Dev B", "Dev B", "Lyon", "Lyon", "hybrid", "CDI", None, None, None, "url2", "canon2", "2024-01-02", None, 0.8, None, None, None, "active"),
        ])
        out = self._output_path("source.json")
        result = self.run_cli(["openings", "export", "--format", "json", "--output", out, "--source-name", "Source 1"])
        self.assertEqual(result.returncode, 0)
        with open(out, encoding="utf-8") as f:
            data = json.load(f)
        self.assertEqual(len(data), 1)
        self.assertEqual(data[0]["source_name"], "Source 1")

    def test_export_respects_remote_type_filter(self):
        self.seed_openings([
            (1, 1, "Dev A", "Dev A", "Paris", "Paris", "remote", "CDI", None, None, None, "url1", "canon1", "2024-01-01", None, 0.9, None, None, None, "active"),
            (2, 1, "Dev B", "Dev B", "Lyon", "Lyon", "hybrid", "CDI", None, None, None, "url2", "canon2", "2024-01-02", None, 0.8, None, None, None, "active"),
        ])
        out = self._output_path("remote.json")
        result = self.run_cli(["openings", "export", "--format", "json", "--output", out, "--remote-type", "remote"])
        self.assertEqual(result.returncode, 0)
        with open(out, encoding="utf-8") as f:
            data = json.load(f)
        self.assertEqual(len(data), 1)
        self.assertEqual(data[0]["remote_type"], "remote")

    # --- Edge cases ---

    def test_export_creates_nested_output_directory(self):
        nested = os.path.join(self.tmpdir, "a", "b", "c", "out.csv")
        result = self.run_cli(["openings", "export", "--format", "csv", "--output", nested])
        self.assertEqual(result.returncode, 0)
        self.assertTrue(os.path.isfile(nested))

    def test_invalid_format_returns_exit_code_2(self):
        out = self._output_path("bad.txt")
        result = self.run_cli(["openings", "export", "--format", "xml", "--output", out])
        self.assertNotEqual(result.returncode, 0)

    # --- Determinism ---

    def test_deterministic_output_across_repeated_runs(self):
        self.seed_openings([
            (1, 1, "Dev A", "Dev A", "Paris", "Paris", "remote", "CDI", None, None, None, "url1", "canon1", "2024-01-01", None, 0.9, None, None, None, "active"),
            (2, 1, "Dev B", "Dev B", "Lyon", "Lyon", "hybrid", "CDI", None, None, None, "url2", "canon2", "2024-01-02", None, 0.8, None, None, None, "active"),
        ])
        out1 = self._output_path("run1.json")
        out2 = self._output_path("run2.json")
        self.run_cli(["openings", "export", "--format", "json", "--output", out1])
        self.run_cli(["openings", "export", "--format", "json", "--output", out2])
        with open(out1) as f1, open(out2) as f2:
            self.assertEqual(f1.read(), f2.read())

    def test_deterministic_csv_across_repeated_runs(self):
        self.seed_openings([
            (1, 1, "Dev A", "Dev A", "Paris", "Paris", "remote", "CDI", None, None, None, "url1", "canon1", "2024-01-01", None, 0.9, None, None, None, "active"),
            (2, 1, "Dev B", "Dev B", "Lyon", "Lyon", "hybrid", "CDI", None, None, None, "url2", "canon2", "2024-01-02", None, 0.8, None, None, None, "active"),
        ])
        out1 = self._output_path("run1.csv")
        out2 = self._output_path("run2.csv")
        self.run_cli(["openings", "export", "--format", "csv", "--output", out1])
        self.run_cli(["openings", "export", "--format", "csv", "--output", out2])
        with open(out1) as f1, open(out2) as f2:
            self.assertEqual(f1.read(), f2.read())

    # --- Summary JSON shape ---

    def test_summary_json_shape(self):
        out = self._output_path("summary.json")
        result = self.run_cli(["openings", "export", "--format", "json", "--output", out])
        self.assertEqual(result.returncode, 0)
        summary = json.loads(result.stdout)
        self.assertEqual(summary["status"], "ok")
        self.assertEqual(summary["format"], "json")
        self.assertIn("output_path", summary)
        self.assertIn("exported_count", summary)
        self.assertIn("filters_applied", summary)
        self.assertIsInstance(summary["exported_count"], int)
        self.assertIsInstance(summary["filters_applied"], dict)

    def test_summary_reflects_filters(self):
        out = self._output_path("filtered.json")
        result = self.run_cli([
            "openings", "export", "--format", "json", "--output", out,
            "--min-score", "0.5", "--limit", "10",
        ])
        self.assertEqual(result.returncode, 0)
        summary = json.loads(result.stdout)
        self.assertEqual(summary["filters_applied"]["min_score"], 0.5)
        self.assertEqual(summary["filters_applied"]["limit"], 10)

    # --- URL fallback: posting_url when canonical_url is None ---

    def test_export_uses_posting_url_when_canonical_url_is_none(self):
        self.seed_openings([
            (1, 1, "Dev X", "Dev X", "Bordeaux", "Bordeaux", "onsite",
             "CDI", None, None, None, "https://example.com/posting99", None,
             "2024-03-01", None, 0.75, None, None, None, "active"),
        ])
        out = self._output_path("fallback.json")
        result = self.run_cli(["openings", "export", "--format", "json", "--output", out])
        self.assertEqual(result.returncode, 0)
        with open(out, encoding="utf-8") as f:
            data = json.load(f)
        self.assertEqual(data[0]["opening_url"], "https://example.com/posting99")


if __name__ == "__main__":
    unittest.main()
