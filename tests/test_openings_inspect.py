import unittest
import sqlite3
import json
import sys
import os
import tempfile
from subprocess import run, PIPE
from app.db import bootstrap_from_config, connect_database
from app.config import load_config
from app.db.persistence.companies import get_company_by_id
from app.db.persistence.sources_registry import get_source_by_id
from app.db.persistence.job_openings import get_job_opening_by_id

class TestOpeningsInspectCLI(unittest.TestCase):
    def setUp(self):
        self.tempdir = tempfile.TemporaryDirectory()
        self.db_path = os.path.join(self.tempdir.name, "test.sqlite3")
        # Minimal config
        from pathlib import Path
        self.config_path = os.path.join(self.tempdir.name, "config.json")
        with open(self.config_path, "w", encoding="utf-8") as f:
            json.dump({"sqlite_path": self.db_path}, f)
        # Ensure DB is created at the expected path by setting env var
        os.environ["FASTJOBCRAWLER_DB_PATH"] = self.db_path
        # Bootstrap DB schema before seeding
        config = load_config(Path(self.tempdir.name))
        sqlite_path = bootstrap_from_config(config)
        # Now seed DB
        conn = connect_database(sqlite_path)
        self.seed_db(conn)
        conn.close()  # Ensure all data is committed and visible to subprocess
        # On Windows, wait for file unlock
        import time
        for _ in range(10):
            try:
                with open(self.db_path, "rb"):
                    break
            except PermissionError:
                time.sleep(0.1)

    def tearDown(self):
        os.environ.pop("FASTJOBCRAWLER_DB_PATH", None)
        self.tempdir.cleanup()

    def seed_db(self, conn):
        c = conn.cursor()
        # Seed company
        c.execute("INSERT INTO companies (id, name, canonical_name, created_at, updated_at) VALUES (1, 'TestCo', 'testco', '2024-01-01', '2024-01-01')")
        # Seed source
        c.execute("INSERT INTO sources_registry (id, source_name, source_type, status) VALUES (1, 'TestSource', 'jobboard', 'active')")
        # Seed opening
        c.execute("""
            INSERT INTO job_openings (
                id, company_id, source_id, raw_title, normalized_title, raw_location, normalized_location, remote_type, canonical_url, salary_raw, published_at, relevance_score, seniority_hint, relevance_reasons, rejection_reasons, status, created_at, updated_at
            ) VALUES (
                1, 1, 1, 'Raw Title', 'Norm Title', 'Raw Loc', 'Norm Loc', 'remote', 'https://job/1', '50k', '2024-01-02', 0.9, 'senior', '[\"reason1\"]', '[\"reject1\"]', 'active', '2024-01-02', '2024-01-03'
            )
        """)
        conn.commit()

    def run_cli(self, args):
        cmd = [sys.executable, '-m', 'app.cli.main', '--root-dir', self.tempdir.name, 'openings', 'inspect'] + args
        env = os.environ.copy()
        env["FASTJOBCRAWLER_DB_PATH"] = self.db_path
        env["FASTJOBCRAWLER_SKIP_BOOTSTRAP"] = "1"
        result = run(cmd, stdout=PIPE, stderr=PIPE, encoding='utf-8', env=env)
        return result

    def test_success(self):
        result = self.run_cli(['--opening-id', '1'])
        if result.returncode != 0:
            print("STDOUT:", result.stdout)
            print("STDERR:", result.stderr)
        self.assertEqual(result.returncode, 0)
        data = json.loads(result.stdout)
        self.assertEqual(data['opening_id'], 1)
        self.assertEqual(data['company_id'], 1)
        self.assertEqual(data['source_id'], 1)
        self.assertEqual(data['company_name'], 'TestCo')
        self.assertEqual(data['company_canonical_name'], 'testco')
        self.assertEqual(data['source_name'], 'TestSource')
        self.assertEqual(data['raw_title'], 'Raw Title')
        self.assertEqual(data['normalized_title'], 'Norm Title')
        self.assertEqual(data['raw_location'], 'Raw Loc')
        self.assertEqual(data['normalized_location'], 'Norm Loc')
        self.assertEqual(data['remote_type'], 'remote')
        self.assertEqual(data['canonical_url'], 'https://job/1')
        self.assertEqual(data['salary_raw'], '50k')
        self.assertEqual(data['published_at'], '2024-01-02')
        self.assertEqual(data['created_at'], '2024-01-02')
        self.assertEqual(data['updated_at'], '2024-01-03')
        self.assertEqual(data['relevance_score'], 0.9)
        self.assertEqual(data['seniority_hint'], 'senior')
        self.assertEqual(data['relevance_reasons'], ["reason1"])
        self.assertEqual(data['rejection_reasons'], ["reject1"])
        self.assertEqual(data['status'], 'active')
        self.assertEqual(result.stderr.strip(), '')

    def test_not_found(self):
        result = self.run_cli(['--opening-id', '999'])
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('not found', result.stderr.lower())

    def test_missing_argument(self):
        result = self.run_cli([])
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('required', result.stderr.lower())

    def test_invalid_argument(self):
        result = self.run_cli(['--opening-id', 'notanint'])
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('invalid', result.stderr.lower())

    def test_deterministic_output(self):
        result1 = self.run_cli(['--opening-id', '1'])
        result2 = self.run_cli(['--opening-id', '1'])
        self.assertEqual(result1.stdout, result2.stdout)
        data = json.loads(result1.stdout)
        self.assertEqual(sorted(data.keys()), sorted([
            'opening_id', 'company_id', 'source_id', 'company_name', 'company_canonical_name', 'source_name',
            'raw_title', 'normalized_title', 'raw_location', 'normalized_location', 'remote_type', 'canonical_url',
            'salary_raw', 'published_at', 'created_at', 'updated_at', 'relevance_score', 'seniority_hint',
            'relevance_reasons', 'rejection_reasons', 'status', 'description_text', 'description_source',
        ]))

    def test_reasons_json_parsing(self):
        # Always bootstrap schema before update
        from app.db import connect_database
        from app.config import load_config
        from app.db import bootstrap_from_config
        from pathlib import Path
        config = load_config(Path(self.tempdir.name))
        sqlite_path = bootstrap_from_config(config)
        conn = connect_database(sqlite_path)
        c = conn.cursor()
        c.execute("UPDATE job_openings SET relevance_reasons = 'null', rejection_reasons = 'null' WHERE id = 1")
        conn.commit()
        conn.close()
        # On Windows, wait for file unlock
        import time
        for _ in range(10):
            try:
                with open(self.db_path, "rb"):
                    break
            except PermissionError:
                time.sleep(0.1)
        result = self.run_cli(['--opening-id', '1'])
        data = json.loads(result.stdout)
        self.assertIsNone(data['relevance_reasons'])
        self.assertIsNone(data['rejection_reasons'])

if __name__ == '__main__':
    unittest.main()
