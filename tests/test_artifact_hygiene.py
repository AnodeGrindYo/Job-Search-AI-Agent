from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from app.security.artifact_hygiene import (
    collect_distribution_files,
    should_exclude_from_distribution,
)


class ArtifactHygieneTests(unittest.TestCase):
    def test_excludes_private_and_generated_paths(self) -> None:
        for path in (
            ".env",
            ".git/config",
            "var/fastjobcrawler.sqlite3",
            "logs/private.log",
            "data/cv_dataset/raw/cv.pdf",
        ):
            with self.subTest(path=path):
                self.assertTrue(should_exclude_from_distribution(path))

    def test_collect_distribution_files_skips_excluded_entries(self) -> None:
        root_dir = Path(tempfile.mkdtemp(prefix="fjc_test_hygiene_")).resolve()
        (root_dir / "src").mkdir()
        (root_dir / "src" / "keep.py").write_text("print('ok')\n", encoding="utf-8")
        (root_dir / ".env").write_text("SECRET=1\n", encoding="utf-8")
        (root_dir / "var").mkdir()
        (root_dir / "var" / "fastjobcrawler.sqlite3").write_text("db", encoding="utf-8")

        files = collect_distribution_files(root_dir)

        self.assertEqual(files, [Path("src/keep.py")])

