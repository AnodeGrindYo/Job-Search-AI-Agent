from __future__ import annotations

import subprocess
import sys
import unittest
from unittest.mock import call, patch

import launch_tests


class LaunchTestsScriptTests(unittest.TestCase):
    def test_main_runs_workflow_commands_in_order(self) -> None:
        completed = subprocess.CompletedProcess(args=["python"], returncode=0)

        with patch(
            "launch_tests.subprocess.run",
            side_effect=[completed, completed, completed, completed],
        ) as mocked_run:
            exit_code = launch_tests.main()

        self.assertEqual(exit_code, 0)
        self.assertEqual(
            mocked_run.call_args_list,
            [
                call(
                    [sys.executable, "dev.py", "install"],
                    cwd=launch_tests.REPO_ROOT,
                    check=False,
                ),
                call(
                    [sys.executable, "dev.py", "bootstrap"],
                    cwd=launch_tests.REPO_ROOT,
                    check=False,
                ),
                call(
                    [sys.executable, "dev.py", "test"],
                    cwd=launch_tests.REPO_ROOT,
                    check=False,
                ),
                call(
                    [sys.executable, "dev.py", "validate"],
                    cwd=launch_tests.REPO_ROOT,
                    check=False,
                ),
            ],
        )

    def test_main_stops_on_first_failed_command(self) -> None:
        success = subprocess.CompletedProcess(args=["python"], returncode=0)
        failure = subprocess.CompletedProcess(args=["python"], returncode=7)

        with patch(
            "launch_tests.subprocess.run",
            side_effect=[success, failure],
        ) as mocked_run:
            exit_code = launch_tests.main()

        self.assertEqual(exit_code, 7)
        self.assertEqual(mocked_run.call_count, 2)


if __name__ == "__main__":
    unittest.main()
