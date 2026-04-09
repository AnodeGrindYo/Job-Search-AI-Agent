from __future__ import annotations

import io
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import call, patch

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

    def test_install_command_uses_editable_install_with_repo_local_temp(self) -> None:
        completed = subprocess.CompletedProcess(args=['python'], returncode=0)

        with patch('dev.importlib.util.find_spec', return_value=object()):
            with patch('dev.ensure_ui_dependencies_installed', return_value=0):
                with patch('dev.subprocess.run', return_value=completed) as run:
                    exit_code = dev.main(['install'])

        self.assertEqual(exit_code, 0)
        run.assert_called_once_with(
            [sys.executable, '-m', 'pip', 'install', '-e', '.'],
            cwd=dev.REPO_ROOT,
            check=False,
            env=dev.build_repo_temp_env(),
        )

    def test_apply_repo_temp_environment_sets_tempfile_directory(self) -> None:
        env_keys = ('TEMP', 'TMP', 'TMPDIR')
        original_env = {key: os.environ.get(key) for key in env_keys}
        original_tempdir = tempfile.tempdir

        try:
            for key in env_keys:
                os.environ[key] = str(Path('C:/broken-temp'))

            repo_temp = dev.apply_repo_temp_environment()

            self.assertEqual(repo_temp, dev.REPO_TEMP_DIR)
            self.assertEqual(os.environ['TEMP'], str(dev.REPO_TEMP_DIR))
            self.assertEqual(os.environ['TMP'], str(dev.REPO_TEMP_DIR))
            self.assertEqual(os.environ['TMPDIR'], str(dev.REPO_TEMP_DIR))
            self.assertEqual(tempfile.gettempdir(), str(dev.REPO_TEMP_DIR))
        finally:
            tempfile.tempdir = original_tempdir
            for key, value in original_env.items():
                if value is None:
                    os.environ.pop(key, None)
                else:
                    os.environ[key] = value

    def test_install_bootstraps_pip_when_missing(self) -> None:
        completed = subprocess.CompletedProcess(args=['python'], returncode=0)

        with patch('dev.importlib.util.find_spec', return_value=None):
            with patch('dev.ensure_ui_dependencies_installed', return_value=0):
                with patch('dev.subprocess.run', side_effect=[completed, completed]) as run:
                    exit_code = dev.main(['install'])

        self.assertEqual(exit_code, 0)
        self.assertEqual(
            run.call_args_list,
            [
                call(
                    [sys.executable, '-m', 'ensurepip', '--upgrade'],
                    cwd=dev.REPO_ROOT,
                    check=False,
                    env=dev.build_repo_temp_env(),
                ),
                call(
                    [sys.executable, '-m', 'pip', 'install', '-e', '.'],
                    cwd=dev.REPO_ROOT,
                    check=False,
                    env=dev.build_repo_temp_env(),
                ),
            ],
        )

    def test_validate_cleans_smoke_root_after_success(self) -> None:
        smoke_root = dev.VALIDATION_SMOKE_ROOT
        buffer = io.StringIO()

        if smoke_root.exists():
            shutil.rmtree(smoke_root, ignore_errors=True)

        try:
            with patch('dev.run_test_command', return_value=0):
                with patch('dev.run_ui_build', return_value=0):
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
