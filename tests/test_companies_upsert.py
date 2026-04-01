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


class TestCompaniesUpsertCLI(unittest.TestCase):

    def setUp(self):
        self._saved_db_path = os.environ.pop("FASTJOBCRAWLER_DB_PATH", None)
        self.root_dir = Path(tempfile.mkdtemp(prefix="fjc_test_companies_upsert_")).resolve()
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

    def run_cli(self, extra_args=None):
        args = [
            sys.executable, "-m", "app.cli.main",
            "companies", "upsert",
            "--root-dir", str(self.root_dir),
        ]
        if extra_args:
            args.extend(extra_args)
        return subprocess.run(args, capture_output=True, text=True, env=self.env)

    # --- Success: minimal create ---

    def test_create_minimal(self):
        result = self.run_cli(["--name", "Acme Corp", "--canonical-name", "acme-corp"])
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads(result.stdout)
        self.assertEqual(data["name"], "Acme Corp")
        self.assertEqual(data["canonical_name"], "acme-corp")
        self.assertIn("id", data)
        self.assertIn("created_at", data)
        self.assertIn("updated_at", data)

    # --- Success: create with all optional fields ---

    def test_create_with_optional_fields(self):
        result = self.run_cli([
            "--name", "BigCo",
            "--canonical-name", "bigco",
            "--domain", "bigco.com",
            "--headquarters-city", "Toulouse",
            "--has-toulouse-presence", "true",
            "--careers-url", "https://bigco.com/careers",
            "--notes", "A note",
            "--company-type", "ESN",
            "--sector", "IT",
            "--size-band", "500-1000",
        ])
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads(result.stdout)
        self.assertEqual(data["domain"], "bigco.com")
        self.assertEqual(data["headquarters_city"], "Toulouse")
        self.assertTrue(data["has_toulouse_presence"])
        self.assertEqual(data["careers_url"], "https://bigco.com/careers")
        self.assertEqual(data["notes"], "A note")
        self.assertEqual(data["company_type"], "ESN")
        self.assertEqual(data["sector"], "IT")
        self.assertEqual(data["size_band"], "500-1000")

    # --- Upsert: update on repeated canonical name ---

    def test_upsert_updates_on_repeated_canonical_name(self):
        self.run_cli(["--name", "V1 Name", "--canonical-name", "upsert-target"])
        result = self.run_cli([
            "--name", "V2 Name",
            "--canonical-name", "upsert-target",
            "--domain", "v2.com",
        ])
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads(result.stdout)
        self.assertEqual(data["canonical_name"], "upsert-target")
        self.assertEqual(data["name"], "V2 Name")
        self.assertEqual(data["domain"], "v2.com")

    # --- Idempotence: same args twice produce same id ---

    def test_idempotence(self):
        r1 = self.run_cli(["--name", "Idem Co", "--canonical-name", "idem-co"])
        r2 = self.run_cli(["--name", "Idem Co", "--canonical-name", "idem-co"])
        self.assertEqual(r1.returncode, 0, r1.stderr)
        self.assertEqual(r2.returncode, 0, r2.stderr)
        d1 = json.loads(r1.stdout)
        d2 = json.loads(r2.stdout)
        self.assertEqual(d1["id"], d2["id"])
        self.assertEqual(d1["canonical_name"], d2["canonical_name"])

    # --- Deterministic JSON output shape ---

    def test_json_output_shape(self):
        result = self.run_cli(["--name", "Shape Co", "--canonical-name", "shape-co"])
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads(result.stdout)
        expected_keys = {
            "id", "name", "canonical_name", "domain", "siret_or_identifier",
            "company_type", "sector", "size_band", "headquarters_city",
            "has_toulouse_presence", "toulouse_relevance_score", "careers_url",
            "ats_type", "spontaneous_application_possible",
            "spontaneous_application_url", "spontaneous_application_email",
            "best_positioning_angle", "secondary_positioning_angle",
            "fit_score", "priority_score", "last_investigated_at",
            "next_refresh_at", "notes", "inclusion_reason",
            "created_at", "updated_at",
        }
        self.assertEqual(set(data.keys()), expected_keys)

    # --- Missing required args ---

    def test_missing_name(self):
        result = self.run_cli(["--canonical-name", "no-name"])
        self.assertNotEqual(result.returncode, 0)

    def test_missing_canonical_name(self):
        result = self.run_cli(["--name", "No Canon"])
        self.assertNotEqual(result.returncode, 0)

    def test_missing_both_required(self):
        result = self.run_cli([])
        self.assertNotEqual(result.returncode, 0)

    # --- Invalid boolean flag ---

    def test_invalid_has_toulouse_presence(self):
        result = self.run_cli([
            "--name", "BadBool Co",
            "--canonical-name", "badbool-co",
            "--has-toulouse-presence", "maybe",
        ])
        self.assertEqual(result.returncode, 2)
        err = json.loads(result.stderr)
        self.assertIn("error", err)
        self.assertIn("--has-toulouse-presence", err["error"])

    # --- No regression on list / inspect / update ---

    def test_upsert_then_list(self):
        self.run_cli(["--name", "Listed Co", "--canonical-name", "listed-co"])
        args = [
            sys.executable, "-m", "app.cli.main",
            "companies", "list",
            "--root-dir", str(self.root_dir),
        ]
        result = subprocess.run(args, capture_output=True, text=True, env=self.env)
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads(result.stdout)
        names = [c["canonical_name"] for c in data]
        self.assertIn("listed-co", names)

    def test_upsert_then_inspect(self):
        r = self.run_cli(["--name", "Inspected Co", "--canonical-name", "inspected-co"])
        company_id = json.loads(r.stdout)["id"]
        args = [
            sys.executable, "-m", "app.cli.main",
            "companies", "inspect",
            "--root-dir", str(self.root_dir),
            "--company-id", str(company_id),
        ]
        result = subprocess.run(args, capture_output=True, text=True, env=self.env)
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads(result.stdout)
        self.assertEqual(data["canonical_name"], "inspected-co")

    def test_upsert_then_update(self):
        r = self.run_cli(["--name", "Updated Co", "--canonical-name", "updated-co"])
        company_id = json.loads(r.stdout)["id"]
        args = [
            sys.executable, "-m", "app.cli.main",
            "companies", "update",
            "--root-dir", str(self.root_dir),
            "--company-id", str(company_id),
            "--name", "Renamed Co",
        ]
        result = subprocess.run(args, capture_output=True, text=True, env=self.env)
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads(result.stdout)
        self.assertEqual(data["name"], "Renamed Co")


if __name__ == "__main__":
    unittest.main()
