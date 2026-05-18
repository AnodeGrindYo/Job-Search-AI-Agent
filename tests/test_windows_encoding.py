"""Tests for EVO-0084 Bug 3: Windows stdout UTF-8 reconfiguration in main()."""

from __future__ import annotations

import sys
import unittest
from unittest.mock import MagicMock, patch


class TestWindowsEncodingReconfigure(unittest.TestCase):
    def test_stdout_reconfigured_on_win32(self) -> None:
        """On win32, sys.stdout.reconfigure is called with utf-8/replace."""
        mock_stdout = MagicMock()
        mock_stderr = MagicMock()

        with (
            patch.object(sys, "platform", "win32"),
            patch.object(sys, "stdout", mock_stdout),
            patch.object(sys, "stderr", mock_stderr),
        ):
            from app.cli.main import main  # noqa: PLC0415

            main([])  # No subcommand: prints help and returns 0

        mock_stdout.reconfigure.assert_called_once_with(
            encoding="utf-8", errors="replace"
        )
        mock_stderr.reconfigure.assert_called_once_with(
            encoding="utf-8", errors="replace"
        )

    def test_stdout_not_reconfigured_on_non_windows(self) -> None:
        """On non-Windows platforms, reconfigure must not be called on stdout."""
        mock_stdout = MagicMock()
        mock_stderr = MagicMock()

        with (
            patch.object(sys, "platform", "linux"),
            patch.object(sys, "stdout", mock_stdout),
            patch.object(sys, "stderr", mock_stderr),
        ):
            from app.cli.main import main  # noqa: PLC0415

            main([])

        mock_stdout.reconfigure.assert_not_called()
        mock_stderr.reconfigure.assert_not_called()


if __name__ == "__main__":
    unittest.main()
