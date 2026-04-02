"""Tests for applications shortlist-export CLI command (INIT-0044)."""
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


class ApplicationsShortlistExportCLITests(unittest.TestCase):
    def setUp(self):
        self.root_dir = Path(tempfile.mkdtemp(prefix="fjc_test_shortlist_")).resolve()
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
            "applications", "shortlist-export",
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
                          status="draft", applied_at=None,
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

    # --- 1. Empty export ---

    def test_empty_export(self):
        out = self._output_path("empty.json")
        result = self.run_cli(["--format", "json", "--output", out])
        self.assertEqual(result.returncode, 0)
        with open(out, encoding="utf-8") as f:
            data = json.load(f)
        self.assertEqual(data, [])

    # --- 2. Default actionable statuses applied when no --status ---

    def test_default_actionable_statuses(self):
        self._seed_company(1)
        # Actionable
        self._seed_application(app_id=1, company_id=1, status="draft")
        self._seed_application(app_id=2, company_id=1, status="ready")
        self._seed_application(app_id=3, company_id=1, status="to_review")
        self._seed_application(app_id=4, company_id=1, status="sent")
        self._seed_application(app_id=5, company_id=1, status="follow_up")
        # Not actionable
        self._seed_application(app_id=6, company_id=1, status="rejected")
        self._seed_application(app_id=7, company_id=1, status="accepted")
        self._seed_application(app_id=8, company_id=1, status="interview")

        out = self._output_path("defaults.json")
        result = self.run_cli(["--format", "json", "--output", out])
        self.assertEqual(result.returncode, 0)
        with open(out, encoding="utf-8") as f:
            data = json.load(f)
        self.assertEqual(len(data), 5)
        exported_ids = {r["application_id"] for r in data}
        self.assertEqual(exported_ids, {1, 2, 3, 4, 5})
        summary = json.loads(result.stdout)
        self.assertEqual(summary["statuses_used"], ["draft", "ready", "to_review", "sent", "follow_up"])

    # --- 3. Explicit --status overrides defaults ---

    def test_explicit_status_overrides_defaults(self):
        self._seed_company(1)
        self._seed_application(app_id=1, company_id=1, status="draft")
        self._seed_application(app_id=2, company_id=1, status="interview")
        self._seed_application(app_id=3, company_id=1, status="rejected")

        out = self._output_path("override.json")
        result = self.run_cli(["--format", "json", "--output", out, "--status", "interview", "--status", "rejected"])
        self.assertEqual(result.returncode, 0)
        with open(out, encoding="utf-8") as f:
            data = json.load(f)
        self.assertEqual(len(data), 2)
        exported_statuses = {r["status"] for r in data}
        self.assertEqual(exported_statuses, {"interview", "rejected"})
        summary = json.loads(result.stdout)
        self.assertEqual(summary["statuses_used"], ["interview", "rejected"])

    # --- 4. Deterministic status priority ordering ---

    def test_status_priority_ordering(self):
        self._seed_company(1)
        # Insert in non-priority order
        self._seed_application(app_id=1, company_id=1, status="sent")
        self._seed_application(app_id=2, company_id=1, status="draft")
        self._seed_application(app_id=3, company_id=1, status="follow_up")
        self._seed_application(app_id=4, company_id=1, status="ready")
        self._seed_application(app_id=5, company_id=1, status="to_review")

        out = self._output_path("priority.json")
        result = self.run_cli(["--format", "json", "--output", out])
        self.assertEqual(result.returncode, 0)
        with open(out, encoding="utf-8") as f:
            data = json.load(f)
        statuses = [r["status"] for r in data]
        self.assertEqual(statuses, ["follow_up", "ready", "draft", "to_review", "sent"])

    # --- 5. Deterministic tie-breaking (date asc, then id asc) ---

    def test_tiebreaking_by_date_then_id(self):
        self._seed_company(1)
        self._seed_application(app_id=10, company_id=1, status="draft", applied_at="2026-03-02")
        self._seed_application(app_id=11, company_id=1, status="draft", applied_at="2026-03-01")
        self._seed_application(app_id=12, company_id=1, status="draft", applied_at="2026-03-01")

        out = self._output_path("tiebreak.json")
        result = self.run_cli(["--format", "json", "--output", out])
        self.assertEqual(result.returncode, 0)
        with open(out, encoding="utf-8") as f:
            data = json.load(f)
        ids = [r["application_id"] for r in data]
        # Same status (draft), then date asc, then id asc
        self.assertEqual(ids, [11, 12, 10])

    # --- 6. CSV export shape ---

    def test_csv_export_shape(self):
        self._seed_company(1, "AcmeCo")
        self._seed_opening(10, 1, "Dev Python", "https://example.com/job/10")
        self._seed_application(app_id=1, company_id=1, opening_id=10, status="draft",
                               applied_at="2026-03-15", notes="Test note",
                               application_type="email")

        out = self._output_path("shape.csv")
        result = self.run_cli(["--format", "csv", "--output", out])
        self.assertEqual(result.returncode, 0)
        with open(out, encoding="utf-8") as f:
            reader = csv.DictReader(f)
            rows = list(reader)
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertEqual(row["application_id"], "1")
        self.assertEqual(row["status"], "draft")
        self.assertEqual(row["application_date"], "2026-03-15")
        self.assertEqual(row["company_id"], "1")
        self.assertEqual(row["company_name"], "AcmeCo")
        self.assertEqual(row["opening_id"], "10")
        self.assertEqual(row["opening_title"], "Dev Python")
        self.assertEqual(row["channel"], "email")
        self.assertEqual(row["notes"], "Test note")
        # Verify header order
        with open(out, encoding="utf-8") as f:
            header = f.readline().strip()
        self.assertEqual(
            header,
            "application_id,status,application_date,company_id,company_name,"
            "opening_id,opening_title,opening_url,channel,notes,created_at,updated_at"
        )

    # --- 7. JSON export shape ---

    def test_json_export_shape(self):
        self._seed_company(1, "AcmeCo")
        self._seed_opening(10, 1, "Dev Python", "https://example.com/job/10")
        self._seed_application(app_id=1, company_id=1, opening_id=10, status="ready",
                               applied_at="2026-03-15", application_type="portal")

        out = self._output_path("shape.json")
        result = self.run_cli(["--format", "json", "--output", out])
        self.assertEqual(result.returncode, 0)
        with open(out, encoding="utf-8") as f:
            data = json.load(f)
        self.assertEqual(len(data), 1)
        rec = data[0]
        self.assertEqual(list(rec.keys()), [
            "application_id", "status", "application_date",
            "company_id", "company_name", "opening_id", "opening_title",
            "opening_url", "channel", "notes", "created_at", "updated_at",
        ])
        self.assertEqual(rec["application_id"], 1)
        self.assertEqual(rec["status"], "ready")
        self.assertEqual(rec["channel"], "portal")

    # --- 8. Filter by company-id ---

    def test_filter_by_company_id(self):
        self._seed_company(1, "Co1")
        self._seed_company(2, "Co2")
        self._seed_application(app_id=1, company_id=1, status="draft")
        self._seed_application(app_id=2, company_id=2, status="draft")

        out = self._output_path("company_filter.json")
        result = self.run_cli(["--format", "json", "--output", out, "--company-id", "2"])
        self.assertEqual(result.returncode, 0)
        with open(out, encoding="utf-8") as f:
            data = json.load(f)
        self.assertEqual(len(data), 1)
        self.assertEqual(data[0]["company_name"], "Co2")

    # --- 9. Filter by opening-id ---

    def test_filter_by_opening_id(self):
        self._seed_company(1)
        self._seed_opening(10, 1, "Job A")
        self._seed_opening(20, 1, "Job B")
        self._seed_application(app_id=1, company_id=1, opening_id=10, status="ready")
        self._seed_application(app_id=2, company_id=1, opening_id=20, status="ready")

        out = self._output_path("opening_filter.json")
        result = self.run_cli(["--format", "json", "--output", out, "--opening-id", "10"])
        self.assertEqual(result.returncode, 0)
        with open(out, encoding="utf-8") as f:
            data = json.load(f)
        self.assertEqual(len(data), 1)
        self.assertEqual(data[0]["opening_title"], "Job A")

    # --- 10. Filter by channel ---

    def test_filter_by_channel(self):
        self._seed_company(1)
        self._seed_application(app_id=1, company_id=1, status="draft", application_type="email")
        self._seed_application(app_id=2, company_id=1, status="draft", application_type="portal")

        out = self._output_path("channel_filter.json")
        result = self.run_cli(["--format", "json", "--output", out, "--channel", "email"])
        self.assertEqual(result.returncode, 0)
        with open(out, encoding="utf-8") as f:
            data = json.load(f)
        self.assertEqual(len(data), 1)
        self.assertEqual(data[0]["channel"], "email")

    # --- 11. Include-notes yes ---

    def test_include_notes_yes(self):
        self._seed_company(1)
        self._seed_application(app_id=1, company_id=1, status="draft", notes="Important note")

        out = self._output_path("notes_yes.json")
        result = self.run_cli(["--format", "json", "--output", out, "--include-notes", "yes"])
        self.assertEqual(result.returncode, 0)
        with open(out, encoding="utf-8") as f:
            data = json.load(f)
        self.assertIn("notes", data[0])
        self.assertEqual(data[0]["notes"], "Important note")

    # --- 12. Include-notes no ---

    def test_include_notes_no(self):
        self._seed_company(1)
        self._seed_application(app_id=1, company_id=1, status="draft", notes="Should not appear")

        out = self._output_path("notes_no.json")
        result = self.run_cli(["--format", "json", "--output", out, "--include-notes", "no"])
        self.assertEqual(result.returncode, 0)
        with open(out, encoding="utf-8") as f:
            data = json.load(f)
        self.assertNotIn("notes", data[0])

    def test_include_notes_no_csv(self):
        self._seed_company(1)
        self._seed_application(app_id=1, company_id=1, status="draft", notes="Should not appear")

        out = self._output_path("notes_no.csv")
        result = self.run_cli(["--format", "csv", "--output", out, "--include-notes", "no"])
        self.assertEqual(result.returncode, 0)
        with open(out, encoding="utf-8") as f:
            header = f.readline().strip()
        self.assertNotIn("notes", header.split(","))

    # --- 13. Limit works after ordering ---

    def test_limit_after_ordering(self):
        self._seed_company(1)
        self._seed_application(app_id=1, company_id=1, status="sent")
        self._seed_application(app_id=2, company_id=1, status="follow_up")
        self._seed_application(app_id=3, company_id=1, status="draft")
        self._seed_application(app_id=4, company_id=1, status="ready")

        out = self._output_path("limit.json")
        result = self.run_cli(["--format", "json", "--output", out, "--limit", "2"])
        self.assertEqual(result.returncode, 0)
        with open(out, encoding="utf-8") as f:
            data = json.load(f)
        self.assertEqual(len(data), 2)
        # follow_up first (priority 0), then ready (priority 1)
        self.assertEqual(data[0]["status"], "follow_up")
        self.assertEqual(data[1]["status"], "ready")

    # --- 14. Parent directories auto-created ---

    def test_parent_directories_autocreated(self):
        out = os.path.join(str(self.root_dir), "sub", "deep", "shortlist.csv")
        result = self.run_cli(["--format", "csv", "--output", out])
        self.assertEqual(result.returncode, 0)
        self.assertTrue(os.path.isfile(out))

    # --- 15. Invalid format rejected ---

    def test_invalid_format_rejected(self):
        out = self._output_path("bad.txt")
        result = self.run_cli(["--format", "xml", "--output", out])
        self.assertEqual(result.returncode, 2)

    # --- Summary JSON shape ---

    def test_summary_json_shape(self):
        self._seed_company(1)
        self._seed_application(app_id=1, company_id=1, status="draft")

        out = self._output_path("summary.json")
        result = self.run_cli(["--format", "json", "--output", out])
        self.assertEqual(result.returncode, 0)
        summary = json.loads(result.stdout)
        self.assertEqual(summary["status"], "ok")
        self.assertEqual(summary["format"], "json")
        self.assertIn("output_path", summary)
        self.assertEqual(summary["exported_count"], 1)
        self.assertIn("statuses_used", summary)
        self.assertIn("filters_applied", summary)

    def test_summary_with_explicit_status_filter(self):
        self._seed_company(1)
        self._seed_application(app_id=1, company_id=1, status="interview")

        out = self._output_path("summary_status.json")
        result = self.run_cli(["--format", "json", "--output", out, "--status", "interview"])
        self.assertEqual(result.returncode, 0)
        summary = json.loads(result.stdout)
        self.assertEqual(summary["statuses_used"], ["interview"])
        self.assertEqual(summary["filters_applied"]["status"], ["interview"])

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
        self._seed_company(1, "Co1")
        self._seed_application(app_id=1, company_id=1, status="draft")
        self._seed_application(app_id=2, company_id=1, status="ready")

        out1 = self._output_path("det1.json")
        out2 = self._output_path("det2.json")
        self.run_cli(["--format", "json", "--output", out1])
        self.run_cli(["--format", "json", "--output", out2])
        with open(out1, encoding="utf-8") as f1, open(out2, encoding="utf-8") as f2:
            self.assertEqual(f1.read(), f2.read())


if __name__ == "__main__":
    unittest.main()
