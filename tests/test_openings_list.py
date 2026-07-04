import json
import subprocess
import tempfile
import os
import sqlite3
import shutil
import sys
import unittest
from pathlib import Path

class OpeningsListCLITests(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.mkdtemp()
        self.db_path = os.path.join(self.tmpdir, "test.sqlite3")
        schema_path = Path(__file__).parent.parent / "src/app/db/schema.sql"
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
        result = subprocess.run([
            sys.executable, "-m", "app.cli.main", *args
        ], capture_output=True, text=True, cwd=self.project_root, env=env)
        return result

    def seed_openings(self, openings):
        conn = sqlite3.connect(self.db_path)
        # Seed companies and sources referenced by job_openings
        company_ids = set(o[0] for o in openings)
        source_ids = set(o[1] for o in openings)
        for cid in company_ids:
            conn.execute(
                """
                INSERT OR IGNORE INTO companies (id, name, canonical_name, created_at, updated_at)
                VALUES (?, ?, ?, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
                """,
                (cid, f"Company {cid}", f"company_{cid}")
            )
        for sid in source_ids:
            conn.execute(
                """
                INSERT OR IGNORE INTO sources_registry (id, source_name, source_type, status)
                VALUES (?, ?, 'job_board', 'active')
                """,
                (sid, f"Source {sid}")
            )
        for opening in openings:
            conn.execute(
                """
                INSERT INTO job_openings (
                    company_id, source_id, raw_title, normalized_title, raw_location, normalized_location, remote_type, contract_type, salary_raw, salary_min, salary_max, posting_url, canonical_url, published_at, last_seen_at, relevance_score, seniority_hint, relevance_reasons, rejection_reasons, status
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                opening
            )
        conn.commit()
        conn.close()

    def test_list_all_openings(self):
        self.seed_openings([
            (1, 1, "Dev", "Developer", "Paris", "Paris", "remote", "CDI", "50k", 50000, 60000, "url1", "canon1", "2024-01-01", "2024-01-02", 0.9, "senior", None, None, "active"),
            (2, 2, "Data", "Data Scientist", "Lyon", "Lyon", "hybrid", "CDD", "60k", 60000, 70000, "url2", "canon2", "2024-01-03", "2024-01-04", 0.8, "junior", None, None, "active"),
        ])
        result = self.run_cli(["openings", "list", "--limit", "10", "--min-score", "0.0"])
        self.assertEqual(result.returncode, 0)
        data = json.loads(result.stdout)
        self.assertEqual(len(data), 2)
        self.assertEqual(data[0]["raw_title"], "Dev")
        self.assertEqual(data[1]["raw_title"], "Data")

    def test_filter_by_company(self):
        self.seed_openings([
            (1, 1, "Dev", "Developer", "Paris", "Paris", "remote", "CDI", "50k", 50000, 60000, "url1", "canon1", "2024-01-01", "2024-01-02", 0.9, "senior", None, None, "active"),
            (2, 2, "Data", "Data Scientist", "Lyon", "Lyon", "hybrid", "CDD", "60k", 60000, 70000, "url2", "canon2", "2024-01-03", "2024-01-04", 0.8, "junior", None, None, "active"),
        ])
        result = self.run_cli(["openings", "list", "--company", "1", "--limit", "10"])
        self.assertEqual(result.returncode, 0)
        data = json.loads(result.stdout)
        self.assertEqual(len(data), 1)
        self.assertEqual(data[0]["company_id"], 1)

    def test_filter_by_source_name(self):
        self.seed_openings([
            (1, 1, "Dev", "Developer", "Paris", "Paris", "remote", "CDI", "50k", 50000, 60000, "url1", "canon1", "2024-01-01", "2024-01-02", 0.9, "senior", None, None, "active"),
            (2, 2, "Data", "Data Scientist", "Lyon", "Lyon", "hybrid", "CDD", "60k", 60000, 70000, "url2", "canon2", "2024-01-03", "2024-01-04", 0.8, "junior", None, None, "active"),
        ])
        result = self.run_cli(["openings", "list", "--source-name", "AIJobs.com", "--limit", "10"])
        self.assertEqual(result.returncode, 0)

    def test_filter_by_remote_type(self):
        self.seed_openings([
            (1, 1, "Dev", "Developer", "Paris", "Paris", "remote", "CDI", "50k", 50000, 60000, "url1", "canon1", "2024-01-01", "2024-01-02", 0.9, "senior", None, None, "active"),
            (2, 2, "Data", "Data Scientist", "Lyon", "Lyon", "hybrid", "CDD", "60k", 60000, 70000, "url2", "canon2", "2024-01-03", "2024-01-04", 0.8, "junior", None, None, "active"),
        ])
        result = self.run_cli(["openings", "list", "--remote-type", "remote", "--limit", "10"])
        self.assertEqual(result.returncode, 0)
        data = json.loads(result.stdout)
        self.assertTrue(all(o["remote_type"] == "remote" for o in data))

    def test_filter_by_min_score(self):
        self.seed_openings([
            (1, 1, "Dev", "Developer", "Paris", "Paris", "remote", "CDI", "50k", 50000, 60000, "url1", "canon1", "2024-01-01", "2024-01-02", 0.9, "senior", None, None, "active"),
            (2, 2, "Data", "Data Scientist", "Lyon", "Lyon", "hybrid", "CDD", "60k", 60000, 70000, "url2", "canon2", "2024-01-03", "2024-01-04", 0.8, "junior", None, None, "active"),
        ])
        result = self.run_cli(["openings", "list", "--min-score", "0.85", "--limit", "10"])
        self.assertEqual(result.returncode, 0)
        data = json.loads(result.stdout)
        self.assertEqual(len(data), 1)
        self.assertGreaterEqual(data[0]["relevance_score"], 0.85)

    def test_empty_result(self):
        result = self.run_cli(["openings", "list", "--company", "999", "--limit", "10"])
        self.assertEqual(result.returncode, 0)
        data = json.loads(result.stdout)
        self.assertEqual(data, [])

    def test_invalid_filter(self):
        result = self.run_cli(["openings", "list", "--min-score", "notafloat"])
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("error", result.stderr.lower())

    def test_deterministic_ordering(self):
        self.seed_openings([
            (1, 1, "Dev", "Developer", "Paris", "Paris", "remote", "CDI", "50k", 50000, 60000, "url1", "canon1", "2024-01-01", "2024-01-02", 0.9, "senior", None, None, "active"),
            (2, 2, "Data", "Data Scientist", "Lyon", "Lyon", "hybrid", "CDD", "60k", 60000, 70000, "url2", "canon2", "2024-01-03", "2024-01-04", 0.8, "junior", None, None, "active"),
            (3, 3, "Eng", "Engineer", "Nice", "Nice", "onsite", "CDI", "70k", 70000, 80000, "url3", "canon3", "2024-01-05", "2024-01-06", 0.95, "mid", None, None, "active"),
        ])
        result = self.run_cli(["openings", "list", "--limit", "10"])
        self.assertEqual(result.returncode, 0)
        data = json.loads(result.stdout)
        scores = [o["relevance_score"] for o in data]
        self.assertEqual(scores, sorted(scores, reverse=True))

if __name__ == "__main__":
    unittest.main()

# 4. Test filtering by remote type
def test_filter_by_remote_type(tmp_path):
    db_path = make_temp_db(tmp_path)
    seed_openings(db_path, [
        (1, 1, "Dev", "Developer", "Paris", "Paris", "remote", "CDI", "50k", 50000, 60000, "url1", "canon1", "2024-01-01", "2024-01-02", 0.9, "senior", None, None, "active"),
        (2, 2, "Data", "Data Scientist", "Lyon", "Lyon", "hybrid", "CDD", "60k", 60000, 70000, "url2", "canon2", "2024-01-03", "2024-01-04", 0.8, "junior", None, None, "active"),
    ])
    result = run_cli(["openings", "list", "--remote-type", "remote", "--limit", "10"], cwd=Path(__file__).parent.parent)
    assert result.returncode == 0
    data = json.loads(result.stdout)
    assert all(o["remote_type"] == "remote" for o in data)

# 5. Test filtering by min score
def test_filter_by_min_score(tmp_path):
    db_path = make_temp_db(tmp_path)
    seed_openings(db_path, [
        (1, 1, "Dev", "Developer", "Paris", "Paris", "remote", "CDI", "50k", 50000, 60000, "url1", "canon1", "2024-01-01", "2024-01-02", 0.9, "senior", None, None, "active"),
        (2, 2, "Data", "Data Scientist", "Lyon", "Lyon", "hybrid", "CDD", "60k", 60000, 70000, "url2", "canon2", "2024-01-03", "2024-01-04", 0.8, "junior", None, None, "active"),
    ])
    result = run_cli(["openings", "list", "--min-score", "0.85", "--limit", "10"], cwd=Path(__file__).parent.parent)
    assert result.returncode == 0
    data = json.loads(result.stdout)
    assert len(data) == 1
    assert data[0]["relevance_score"] >= 0.85

# 6. Test empty result handling
def test_empty_result(tmp_path):
    db_path = make_temp_db(tmp_path)
    result = run_cli(["openings", "list", "--company", "999", "--limit", "10"], cwd=Path(__file__).parent.parent)
    assert result.returncode == 0
    data = json.loads(result.stdout)
    assert data == []

# 7. Test invalid filter handling
def test_invalid_filter(tmp_path):
    db_path = make_temp_db(tmp_path)
    # Invalid min-score (string instead of float)
    result = run_cli(["openings", "list", "--min-score", "notafloat"], cwd=Path(__file__).parent.parent)
    assert result.returncode != 0
    assert "error" in result.stderr.lower()

# 8. Test deterministic ordering
def test_deterministic_ordering(tmp_path):
    db_path = make_temp_db(tmp_path)
    seed_openings(db_path, [
        (1, 1, "Dev", "Developer", "Paris", "Paris", "remote", "CDI", "50k", 50000, 60000, "url1", "canon1", "2024-01-01", "2024-01-02", 0.9, "senior", None, None, "active"),
        (2, 2, "Data", "Data Scientist", "Lyon", "Lyon", "hybrid", "CDD", "60k", 60000, 70000, "url2", "canon2", "2024-01-03", "2024-01-04", 0.8, "junior", None, None, "active"),
        (3, 3, "Eng", "Engineer", "Nice", "Nice", "onsite", "CDI", "70k", 70000, 80000, "url3", "canon3", "2024-01-05", "2024-01-06", 0.95, "mid", None, None, "active"),
    ])
    result = run_cli(["openings", "list", "--limit", "10"], cwd=Path(__file__).parent.parent)
    assert result.returncode == 0
    data = json.loads(result.stdout)
    scores = [o["relevance_score"] for o in data]
    assert scores == sorted(scores, reverse=True)
