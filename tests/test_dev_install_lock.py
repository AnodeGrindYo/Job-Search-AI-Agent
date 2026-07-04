from __future__ import annotations

import argparse
import unittest
from unittest.mock import patch

import dev


class DevInstallLockTests(unittest.TestCase):
    def test_install_uses_python_constraints_when_lock_exists(self) -> None:
        with patch("dev.ensure_pip_available", return_value=0), patch(
            "dev.PYTHON_CONSTRAINTS_FILE"
        ) as constraints_file, patch("dev.run_command", return_value=0) as run_command, patch(
            "dev.ensure_ui_dependencies_installed", return_value=0
        ):
            constraints_file.exists.return_value = True
            constraints_file.__str__.return_value = "requirements-lock.txt"

            exit_code = dev.handle_install(argparse.Namespace())

        self.assertEqual(exit_code, 0)
        command = run_command.call_args.args[0]
        self.assertIn("--constraint", command)
        self.assertLess(command.index("--constraint"), command.index("-e"))
        self.assertEqual(command[-2:], ["-e", "."])


if __name__ == "__main__":
    unittest.main()
