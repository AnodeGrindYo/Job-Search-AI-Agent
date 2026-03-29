from __future__ import annotations

import io
import shutil
import subprocess
import sys
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

import dev


def make_root(name: str) -> Path:
    root_dir = Path('.test-work') / name
    if root_dir.exists():
        shutil.rmtree(root_dir, ignore_errors=True)
    root_dir.mkdir(parents=True, exist_ok=True)
    return root_dir.resolve()


class DevWorkflowTests(unittest.TestCase):
    def test_bootstrap_command_creates_database_file(self) -> None:
        root_dir = make_root('dev-bootstrap')
        buffer = io.StringIO()

        try:
            with redirect_stdout(buffer):
                exit_code = dev.main(['bootstrap', '--root-dir', str(root_dir)])

            sqlite_path = root_dir / 'var' / 'fastjobcrawler.sqlite3'
            output = buffer.getvalue()
            self.assertEqual(exit_code, 0)
            self.assertTrue(sqlite_path.exists())
            self.assertIn(str(sqlite_path), output)
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_run_test_command_uses_unittest_discovery(self) -> None:
        completed = subprocess.CompletedProcess(args=['python'], returncode=0)

        with patch('dev.subprocess.run', return_value=completed) as run:
            exit_code = dev.run_test_command()

        self.assertEqual(exit_code, 0)
        run.assert_called_once_with(
            [sys.executable, '-m', 'unittest', 'discover', '-s', 'tests', '-v'],
            cwd=dev.REPO_ROOT,
            check=False,
            env=dev.build_test_env(),
        )

    def test_validate_cleans_smoke_root_after_success(self) -> None:
        smoke_root = dev.REPO_ROOT / '.tmp-tests' / 'validate-bootstrap'
        buffer = io.StringIO()

        if smoke_root.exists():
            shutil.rmtree(smoke_root, ignore_errors=True)

        try:
            with patch('dev.run_test_command', return_value=0):
                with redirect_stdout(buffer):
                    exit_code = dev.main(['validate'])

            output = buffer.getvalue()
            self.assertEqual(exit_code, 0)
            self.assertFalse(smoke_root.exists())
            self.assertIn('Validation smoke check completed.', output)
        finally:
            shutil.rmtree(smoke_root, ignore_errors=True)


if __name__ == '__main__':
    unittest.main()
