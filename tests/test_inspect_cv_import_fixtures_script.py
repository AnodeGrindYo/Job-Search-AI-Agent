"""Tests for the manual CV fixture inspection script."""

from __future__ import annotations

import json
import subprocess
import sys
import unittest
from pathlib import Path


REPO_ROOT = Path(__file__).resolve().parents[1]
SCRIPT_PATH = REPO_ROOT / "scripts" / "inspect_cv_import_fixtures.py"


class TestInspectCVImportFixturesScript(unittest.TestCase):
    def test_json_mode_outputs_fixture_summaries(self):
        result = subprocess.run(
            [
                sys.executable,
                str(SCRIPT_PATH),
                "--json",
                "--chars",
                "80",
            ],
            cwd=REPO_ROOT,
            capture_output=True,
            text=True,
            check=False,
        )

        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stderr, "")
        payload = json.loads(result.stdout)
        self.assertEqual(len(payload["results"]), 3)
        self.assertTrue(payload["results"][0]["truncated"])
        for item in payload["results"]:
            self.assertGreater(item["summary"]["characters"], 0)
            self.assertIn(".pdf", item["file"])


if __name__ == "__main__":
    unittest.main()
