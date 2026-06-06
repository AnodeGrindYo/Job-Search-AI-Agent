from __future__ import annotations

import os
import shutil
import unittest
from pathlib import Path
from unittest.mock import patch

from app.config import load_config


def make_root(name: str) -> Path:
    root_dir = Path(".test-work") / name
    if root_dir.exists():
        shutil.rmtree(root_dir, ignore_errors=True)
    root_dir.mkdir(parents=True, exist_ok=True)
    return root_dir.resolve()


class ConfigTests(unittest.TestCase):
    def test_load_config_uses_expected_defaults(self) -> None:
        root_dir = make_root("config-defaults")

        try:
            config = load_config(root_dir)

            self.assertEqual(config.paths.root_dir, root_dir)
            self.assertEqual(config.paths.data_dir, (root_dir / "var").resolve())
            self.assertEqual(
                config.database.sqlite_path,
                (root_dir / "var" / "fastjobcrawler.sqlite3").resolve(),
            )
            self.assertEqual(config.crawler.primary_backend, "crawl4ai")
            self.assertEqual(config.crawler.secondary_backend, "crawlee")
            self.assertEqual(config.llm.primary_model, "qwen3.5")
            self.assertEqual(config.llm.secondary_model, "nemotron-cascade-2-30b-a3b")
            self.assertTrue(config.scope.include_full_remote)
            # primary_geographies defaults to empty — geographies come from the
            # active TargetProfile, not a hardcoded product default.
            self.assertEqual(config.scope.primary_geographies, ())
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_load_config_respects_env_overrides(self) -> None:
        root_dir = make_root("config-env")
        env = os.environ.copy()
        env["FASTJOBCRAWLER_DATA_DIR"] = "runtime"
        env["FASTJOBCRAWLER_DB_PATH"] = "runtime/custom.sqlite3"

        try:
            with patch.dict(os.environ, env, clear=True):
                config = load_config(root_dir)

            self.assertEqual(config.paths.data_dir, (root_dir / "runtime").resolve())
            self.assertEqual(
                config.database.sqlite_path,
                (root_dir / "runtime" / "custom.sqlite3").resolve(),
            )
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
