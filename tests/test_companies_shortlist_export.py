"""Tests for companies shortlist-export CLI command (INIT-0045)."""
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


class CompaniesShortlistExportCLITests(unittest.TestCase):
    def setUp(self):
        self.root_dir = Path(tempfile.mkdtemp(prefix="fjc_test_co_shortlist_")).resolve()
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
            "companies", "shortlist-export",
            *args,
        ]
        return subprocess.run(cmd, capture_output=True, text=True, env=self.env)

    def _seed_company(self, company_id=1, name="TestCo", canonical_name=None,
                      domain=None, headquarters_city=None,
                      has_toulouse_presence=0, company_type=None,
                      sector=None, fit_score=None, priority_score=None,
                      notes=None):
        conn = self._conn()
        now = "2026-01-01 00:00:00"
        cn = canonical_name or f"co_{company_id}"
        conn.execute(
            "INSERT OR IGNORE INTO companies "
            "(id, name, canonical_name, domain, headquarters_city, "
            "has_toulouse_presence, company_type, sector, fit_score, priority_score, "
            "spontaneous_application_possible, notes, created_at, updated_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, ?, ?, ?)",
            (company_id, name, cn, domain, headquarters_city,
             has_toulouse_presence, company_type, sector, fit_score, priority_score,
             notes, now, now),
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
                          status="draft", application_type="opening_application"):
        conn = self._conn()
        conn.execute(
            "INSERT INTO applications "
            "(id, company_id, job_opening_id, application_type, status) "
            "VALUES (?, ?, ?, ?, ?)",
            (app_id, company_id, opening_id, application_type, status),
        )
        conn.commit()
        conn.close()

    # --- 1. Empty export ---

    def test_empty_export(self):
        out = self._output_path("empty.json")
        result = self.run_cli(["--format", "json", "--output", out])
        self.assertEqual(result.returncode, 0)
        with open(out, encoding="utf-8") as f:
            data = json.load(f)
        self.assertEqual(data, [])

    # --- 2. Default rules include company with no application ---

    def test_default_includes_company_no_application(self):
        self._seed_company(1, "NoAppCo")
        out = self._output_path("no_app.json")
        result = self.run_cli(["--format", "json", "--output", out])
        self.assertEqual(result.returncode, 0)
        with open(out, encoding="utf-8") as f:
            data = json.load(f)
        self.assertEqual(len(data), 1)
        self.assertEqual(data[0]["company_id"], 1)
        self.assertEqual(data[0]["applications_count"], 0)

    # --- 3. Default rules include company with opening ---

    def test_default_includes_company_with_opening(self):
        self._seed_company(1, "WithOpeningCo")
        self._seed_opening(10, 1, "Dev Job")
        self._seed_application(app_id=1, company_id=1, status="draft")
        out = self._output_path("with_opening.json")
        result = self.run_cli(["--format", "json", "--output", out])
        self.assertEqual(result.returncode, 0)
        with open(out, encoding="utf-8") as f:
            data = json.load(f)
        ids = [r["company_id"] for r in data]
        self.assertIn(1, ids)
        matching = [r for r in data if r["company_id"] == 1]
        self.assertEqual(matching[0]["openings_count"], 1)

    # --- 4. Default rules include company with priority_score above threshold ---

    def test_default_includes_company_with_priority_score(self):
        self._seed_company(1, "HighPriority", priority_score=0.85)
        self._seed_application(app_id=1, company_id=1, status="draft")
        out = self._output_path("priority.json")
        result = self.run_cli(["--format", "json", "--output", out])
        self.assertEqual(result.returncode, 0)
        with open(out, encoding="utf-8") as f:
            data = json.load(f)
        ids = [r["company_id"] for r in data]
        self.assertIn(1, ids)

    # --- 5. Default rules include company with fit_score above threshold ---

    def test_default_includes_company_with_fit_score(self):
        self._seed_company(1, "HighFit", fit_score=0.90)
        self._seed_application(app_id=1, company_id=1, status="draft")
        out = self._output_path("fit.json")
        result = self.run_cli(["--format", "json", "--output", out])
        self.assertEqual(result.returncode, 0)
        with open(out, encoding="utf-8") as f:
            data = json.load(f)
        ids = [r["company_id"] for r in data]
        self.assertIn(1, ids)

    # --- 6. Explicit min-fit-score overrides default ---

    def test_explicit_min_fit_score_overrides_default(self):
        # Company with fit_score 0.50: excluded by default (0.70), included with 0.40
        self._seed_company(1, "MedFit", fit_score=0.50)
        self._seed_application(app_id=1, company_id=1, status="draft")

        out_default = self._output_path("fit_default.json")
        result = self.run_cli(["--format", "json", "--output", out_default])
        self.assertEqual(result.returncode, 0)
        with open(out_default, encoding="utf-8") as f:
            data = json.load(f)
        # Has application but no opening, fit_score below default threshold, no priority => excluded
        excluded_ids = [r["company_id"] for r in data]
        self.assertNotIn(1, excluded_ids)

        out_override = self._output_path("fit_override.json")
        result = self.run_cli(["--format", "json", "--output", out_override, "--min-fit-score", "0.40"])
        self.assertEqual(result.returncode, 0)
        with open(out_override, encoding="utf-8") as f:
            data = json.load(f)
        ids = [r["company_id"] for r in data]
        self.assertIn(1, ids)
        summary = json.loads(result.stdout)
        self.assertEqual(summary["thresholds_used"]["fit_score"], 0.40)

    # --- 7. Explicit min-priority-score overrides default ---

    def test_explicit_min_priority_score_overrides_default(self):
        self._seed_company(1, "MedPriority", priority_score=0.50)
        self._seed_application(app_id=1, company_id=1, status="draft")

        out_default = self._output_path("pri_default.json")
        result = self.run_cli(["--format", "json", "--output", out_default])
        self.assertEqual(result.returncode, 0)
        with open(out_default, encoding="utf-8") as f:
            data = json.load(f)
        excluded_ids = [r["company_id"] for r in data]
        self.assertNotIn(1, excluded_ids)

        out_override = self._output_path("pri_override.json")
        result = self.run_cli(["--format", "json", "--output", out_override, "--min-priority-score", "0.40"])
        self.assertEqual(result.returncode, 0)
        with open(out_override, encoding="utf-8") as f:
            data = json.load(f)
        ids = [r["company_id"] for r in data]
        self.assertIn(1, ids)
        summary = json.loads(result.stdout)
        self.assertEqual(summary["thresholds_used"]["priority_score"], 0.40)

    # --- 8. only-without-application yes ---

    def test_only_without_application_yes(self):
        self._seed_company(1, "NoApp")
        self._seed_company(2, "HasApp")
        self._seed_application(app_id=1, company_id=2, status="draft")

        out = self._output_path("no_app_only.json")
        result = self.run_cli(["--format", "json", "--output", out, "--only-without-application", "yes"])
        self.assertEqual(result.returncode, 0)
        with open(out, encoding="utf-8") as f:
            data = json.load(f)
        ids = [r["company_id"] for r in data]
        self.assertIn(1, ids)
        self.assertNotIn(2, ids)

    # --- 9. only-with-openings yes ---

    def test_only_with_openings_yes(self):
        self._seed_company(1, "WithOpening")
        self._seed_company(2, "NoOpening")
        self._seed_opening(10, 1, "Dev Job")

        out = self._output_path("with_openings.json")
        result = self.run_cli(["--format", "json", "--output", out, "--only-with-openings", "yes"])
        self.assertEqual(result.returncode, 0)
        with open(out, encoding="utf-8") as f:
            data = json.load(f)
        ids = [r["company_id"] for r in data]
        self.assertIn(1, ids)
        self.assertNotIn(2, ids)

    # --- 10. Filter by canonical-name ---

    def test_filter_by_canonical_name(self):
        self._seed_company(1, "AlphaCo", canonical_name="alpha")
        self._seed_company(2, "BetaCo", canonical_name="beta")

        out = self._output_path("cn_filter.json")
        result = self.run_cli(["--format", "json", "--output", out, "--canonical-name", "alpha"])
        self.assertEqual(result.returncode, 0)
        with open(out, encoding="utf-8") as f:
            data = json.load(f)
        self.assertEqual(len(data), 1)
        self.assertEqual(data[0]["canonical_name"], "alpha")

    # --- 11. Filter by company-type ---

    def test_filter_by_company_type(self):
        self._seed_company(1, "ESN1", company_type="esn")
        self._seed_company(2, "Startup1", company_type="startup")

        out = self._output_path("type_filter.json")
        result = self.run_cli(["--format", "json", "--output", out, "--company-type", "esn"])
        self.assertEqual(result.returncode, 0)
        with open(out, encoding="utf-8") as f:
            data = json.load(f)
        self.assertEqual(len(data), 1)
        self.assertEqual(data[0]["company_type"], "esn")

    # --- 12. Filter by sector ---

    def test_filter_by_sector(self):
        self._seed_company(1, "TechCo", sector="tech")
        self._seed_company(2, "HealthCo", sector="health")

        out = self._output_path("sector_filter.json")
        result = self.run_cli(["--format", "json", "--output", out, "--sector", "tech"])
        self.assertEqual(result.returncode, 0)
        with open(out, encoding="utf-8") as f:
            data = json.load(f)
        self.assertEqual(len(data), 1)
        self.assertEqual(data[0]["sector"], "tech")

    # --- 13. Filter by headquarters-city ---

    def test_filter_by_headquarters_city(self):
        self._seed_company(1, "TlsCo", headquarters_city="Toulouse")
        self._seed_company(2, "ParisCo", headquarters_city="Paris")

        out = self._output_path("city_filter.json")
        result = self.run_cli(["--format", "json", "--output", out, "--headquarters-city", "Toulouse"])
        self.assertEqual(result.returncode, 0)
        with open(out, encoding="utf-8") as f:
            data = json.load(f)
        self.assertEqual(len(data), 1)
        self.assertEqual(data[0]["headquarters_city"], "Toulouse")

    # --- 14. Filter by has-toulouse-presence yes ---

    def test_filter_by_has_toulouse_presence_yes(self):
        self._seed_company(1, "TlsPresent", has_toulouse_presence=1)
        self._seed_company(2, "NoTls", has_toulouse_presence=0)

        out = self._output_path("tls_filter.json")
        result = self.run_cli(["--format", "json", "--output", out, "--has-toulouse-presence", "yes"])
        self.assertEqual(result.returncode, 0)
        with open(out, encoding="utf-8") as f:
            data = json.load(f)
        self.assertEqual(len(data), 1)
        self.assertTrue(data[0]["has_toulouse_presence"])

    # --- 15. include-notes yes ---

    def test_include_notes_yes(self):
        self._seed_company(1, "NotedCo", notes="Important note")
        out = self._output_path("notes_yes.json")
        result = self.run_cli(["--format", "json", "--output", out, "--include-notes", "yes"])
        self.assertEqual(result.returncode, 0)
        with open(out, encoding="utf-8") as f:
            data = json.load(f)
        self.assertEqual(len(data), 1)
        self.assertIn("notes", data[0])
        self.assertEqual(data[0]["notes"], "Important note")

    # --- 16. include-notes no ---

    def test_include_notes_no(self):
        self._seed_company(1, "NotedCo", notes="Should not appear")
        out = self._output_path("notes_no.json")
        result = self.run_cli(["--format", "json", "--output", out, "--include-notes", "no"])
        self.assertEqual(result.returncode, 0)
        with open(out, encoding="utf-8") as f:
            data = json.load(f)
        self.assertEqual(len(data), 1)
        self.assertNotIn("notes", data[0])

    # --- 17. Deterministic ordering ---

    def test_deterministic_ordering(self):
        # Company 1: no application (highest priority in ordering)
        self._seed_company(1, "NoApp", priority_score=0.50)
        # Company 2: has application, has opening
        self._seed_company(2, "HasOpeningAndApp", priority_score=0.90)
        self._seed_opening(10, 2, "Dev Job")
        self._seed_application(app_id=1, company_id=2, status="draft")
        # Company 3: has application, no opening, high priority
        self._seed_company(3, "HighPriOnly", priority_score=0.95)
        self._seed_application(app_id=2, company_id=3, status="draft")
        # Company 4: no application, high priority
        self._seed_company(4, "NoAppHighPri", priority_score=0.99)

        out = self._output_path("ordering.json")
        result = self.run_cli(["--format", "json", "--output", out])
        self.assertEqual(result.returncode, 0)
        with open(out, encoding="utf-8") as f:
            data = json.load(f)
        ids = [r["company_id"] for r in data]
        # Without application first (1, 4), then with opening (2), then priority desc (3)
        # Within no-app group: both no openings, priority 0.99 > 0.50 => 4 before 1
        self.assertEqual(ids, [4, 1, 2, 3])

    # --- 18. Limit applied after ordering ---

    def test_limit_after_ordering(self):
        self._seed_company(1, "Co1", priority_score=0.80)
        self._seed_company(2, "Co2")
        self._seed_company(3, "Co3")

        out = self._output_path("limit.json")
        result = self.run_cli(["--format", "json", "--output", out, "--limit", "2"])
        self.assertEqual(result.returncode, 0)
        with open(out, encoding="utf-8") as f:
            data = json.load(f)
        self.assertEqual(len(data), 2)

    # --- 19. CSV export shape ---

    def test_csv_export_shape(self):
        self._seed_company(1, "CsvCo", canonical_name="csvco", domain="csvco.com",
                           headquarters_city="Toulouse", has_toulouse_presence=1,
                           company_type="esn", sector="tech", fit_score=0.85,
                           priority_score=0.90, notes="A note")
        self._seed_opening(10, 1, "Dev Python", "https://csvco.com/job/1")

        out = self._output_path("shape.csv")
        result = self.run_cli(["--format", "csv", "--output", out])
        self.assertEqual(result.returncode, 0)
        with open(out, encoding="utf-8") as f:
            reader = csv.DictReader(f)
            rows = list(reader)
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertEqual(row["company_id"], "1")
        self.assertEqual(row["name"], "CsvCo")
        self.assertEqual(row["canonical_name"], "csvco")
        self.assertEqual(row["domain"], "csvco.com")
        self.assertEqual(row["headquarters_city"], "Toulouse")
        self.assertEqual(row["has_toulouse_presence"], "True")
        self.assertEqual(row["company_type"], "esn")
        self.assertEqual(row["sector"], "tech")
        self.assertEqual(row["fit_score"], "0.85")
        self.assertEqual(row["priority_score"], "0.9")
        self.assertEqual(row["openings_count"], "1")
        self.assertEqual(row["last_opening_title"], "Dev Python")
        self.assertEqual(row["notes"], "A note")
        # Verify header order
        with open(out, encoding="utf-8") as f:
            header = f.readline().strip()
        self.assertEqual(
            header,
            "company_id,name,canonical_name,domain,headquarters_city,"
            "has_toulouse_presence,company_type,sector,fit_score,priority_score,"
            "openings_count,applications_count,last_opening_url,last_opening_title,"
            "notes,created_at,updated_at"
        )

    # --- 20. JSON export shape ---

    def test_json_export_shape(self):
        self._seed_company(1, "JsonCo", canonical_name="jsonco", domain="jsonco.com",
                           headquarters_city="Toulouse", has_toulouse_presence=1,
                           company_type="startup", sector="ai", fit_score=0.75,
                           priority_score=0.80, notes="JSON note")
        self._seed_opening(10, 1, "ML Engineer", "https://jsonco.com/job/1", "https://jsonco.com/job/1/canonical")

        out = self._output_path("shape.json")
        result = self.run_cli(["--format", "json", "--output", out])
        self.assertEqual(result.returncode, 0)
        with open(out, encoding="utf-8") as f:
            data = json.load(f)
        self.assertEqual(len(data), 1)
        rec = data[0]
        self.assertEqual(list(rec.keys()), [
            "company_id", "name", "canonical_name", "domain",
            "headquarters_city", "has_toulouse_presence", "company_type",
            "sector", "fit_score", "priority_score",
            "openings_count", "applications_count",
            "last_opening_url", "last_opening_title",
            "notes", "created_at", "updated_at",
        ])
        self.assertEqual(rec["company_id"], 1)
        self.assertEqual(rec["name"], "JsonCo")
        self.assertEqual(rec["openings_count"], 1)
        self.assertEqual(rec["applications_count"], 0)
        self.assertTrue(rec["has_toulouse_presence"])

    # --- 21. Parent directories auto-created ---

    def test_parent_directories_autocreated(self):
        out = os.path.join(str(self.root_dir), "sub", "deep", "shortlist.csv")
        result = self.run_cli(["--format", "csv", "--output", out])
        self.assertEqual(result.returncode, 0)
        self.assertTrue(os.path.isfile(out))

    # --- 22. Invalid format rejected ---

    def test_invalid_format_rejected(self):
        out = self._output_path("bad.txt")
        result = self.run_cli(["--format", "xml", "--output", out])
        self.assertEqual(result.returncode, 2)

    # --- Summary JSON shape ---

    def test_summary_json_shape(self):
        self._seed_company(1, "SumCo")
        out = self._output_path("summary.json")
        result = self.run_cli(["--format", "json", "--output", out])
        self.assertEqual(result.returncode, 0)
        summary = json.loads(result.stdout)
        self.assertEqual(summary["status"], "ok")
        self.assertEqual(summary["format"], "json")
        self.assertIn("output_path", summary)
        self.assertEqual(summary["exported_count"], 1)
        self.assertIn("thresholds_used", summary)
        self.assertIn("filters_applied", summary)
        self.assertEqual(summary["thresholds_used"]["fit_score"], 0.70)
        self.assertEqual(summary["thresholds_used"]["priority_score"], 0.70)

    # --- Company excluded when has app, no opening, scores below threshold ---

    def test_company_excluded_when_ineligible(self):
        self._seed_company(1, "IneligibleCo", fit_score=0.10, priority_score=0.10)
        self._seed_application(app_id=1, company_id=1, status="draft")
        out = self._output_path("excluded.json")
        result = self.run_cli(["--format", "json", "--output", out])
        self.assertEqual(result.returncode, 0)
        with open(out, encoding="utf-8") as f:
            data = json.load(f)
        self.assertEqual(len(data), 0)

    # --- Enriched opening fields ---

    def test_last_opening_fields_populated(self):
        self._seed_company(1, "MultiOpen")
        self._seed_opening(10, 1, "First Job", "https://example.com/1")
        self._seed_opening(20, 1, "Second Job", "https://example.com/2", "https://example.com/2/canonical")

        out = self._output_path("opening_fields.json")
        result = self.run_cli(["--format", "json", "--output", out])
        self.assertEqual(result.returncode, 0)
        with open(out, encoding="utf-8") as f:
            data = json.load(f)
        self.assertEqual(len(data), 1)
        rec = data[0]
        self.assertEqual(rec["openings_count"], 2)
        self.assertIsNotNone(rec["last_opening_url"])
        self.assertIsNotNone(rec["last_opening_title"])

    # --- Include-notes no on CSV ---

    def test_include_notes_no_csv(self):
        self._seed_company(1, "NotesCo", notes="hidden")
        out = self._output_path("notes_no.csv")
        result = self.run_cli(["--format", "csv", "--output", out, "--include-notes", "no"])
        self.assertEqual(result.returncode, 0)
        with open(out, encoding="utf-8") as f:
            header = f.readline().strip()
        self.assertNotIn("notes", header.split(","))

    # --- Empty CSV has only header ---

    def test_empty_csv_has_header(self):
        out = self._output_path("empty.csv")
        result = self.run_cli(["--format", "csv", "--output", out])
        self.assertEqual(result.returncode, 0)
        with open(out, encoding="utf-8") as f:
            reader = csv.reader(f)
            rows = list(reader)
        self.assertEqual(len(rows), 1)  # header only

    # --- Deterministic output across runs ---

    def test_deterministic_output(self):
        self._seed_company(1, "DetCo1")
        self._seed_company(2, "DetCo2")
        out1 = self._output_path("det1.json")
        out2 = self._output_path("det2.json")
        self.run_cli(["--format", "json", "--output", out1])
        self.run_cli(["--format", "json", "--output", out2])
        with open(out1, encoding="utf-8") as f1, open(out2, encoding="utf-8") as f2:
            self.assertEqual(f1.read(), f2.read())


if __name__ == "__main__":
    unittest.main()
