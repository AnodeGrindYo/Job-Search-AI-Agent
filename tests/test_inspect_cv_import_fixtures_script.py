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

        self.assertEqual(
            result.returncode,
            0,
            f"Script exited with code {result.returncode}.\n"
            f"stderr: {result.stderr[:800]}\nstdout: {result.stdout[:400]}",
        )
        # Note: stderr is intentionally not asserted empty here.
        # On Linux, pdfminer-six emits WARNING-level log messages via
        # Python's logging module (e.g. font/encoding warnings for some PDFs).
        # These go to stderr through logging.lastResort when no handlers are
        # configured. The test only validates JSON correctness and exit code.
        payload = json.loads(result.stdout)
        self.assertEqual(len(payload["results"]), 4)
        self.assertTrue(payload["results"][0]["truncated"])
        for item in payload["results"]:
            self.assertGreater(item["summary"]["characters"], 0)
            self.assertIn(".pdf", item["file"])


if __name__ == "__main__":
    unittest.main()
