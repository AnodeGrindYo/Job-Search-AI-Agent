from __future__ import annotations

import io
import json
import shutil
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from app.cli.main import main


def make_root(name: str) -> Path:
    root_dir = Path(".test-work") / name
    if root_dir.exists():
        shutil.rmtree(root_dir, ignore_errors=True)
    root_dir.mkdir(parents=True, exist_ok=True)
    return root_dir.resolve()


class CliTests(unittest.TestCase):
    def test_cli_config_show_outputs_resolved_config(self) -> None:
        root_dir = make_root("cli-config-show")
        buffer = io.StringIO()

        try:
            with redirect_stdout(buffer):
                exit_code = main(["--root-dir", str(root_dir), "config", "show"])

            payload = json.loads(buffer.getvalue())
            self.assertEqual(exit_code, 0)
            self.assertEqual(payload["paths"]["root_dir"], str(root_dir))
            self.assertEqual(payload["crawler"]["primary_backend"], "crawl4ai")
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_cli_db_init_creates_database_file(self) -> None:
        root_dir = make_root("cli-db-init")
        buffer = io.StringIO()

        try:
            with redirect_stdout(buffer):
                exit_code = main(["--root-dir", str(root_dir), "db", "init"])

            sqlite_path = root_dir / "var" / "fastjobcrawler.sqlite3"
            output = buffer.getvalue()
            self.assertEqual(exit_code, 0)
            self.assertTrue(sqlite_path.exists())
            self.assertIn(str(sqlite_path), output)
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
