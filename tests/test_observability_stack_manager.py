from __future__ import annotations

import unittest
from unittest.mock import patch

from app.llm_observability.stack_manager import get_stack_status, start_stack


class ObservabilityStackManagerTests(unittest.TestCase):
    def test_status_is_blocked_when_docker_is_missing(self) -> None:
        with patch("app.llm_observability.stack_manager.shutil.which", return_value=None):
            with patch("app.llm_observability.stack_manager.WINDOWS_DOCKER_CANDIDATES", ()):
                status = get_stack_status()

        self.assertEqual(status["status"], "blocked")
        self.assertFalse(status["docker_available"])
        self.assertIn("Docker", status["message"])

    def test_start_returns_blocked_when_docker_is_missing(self) -> None:
        with patch("app.llm_observability.stack_manager.shutil.which", return_value=None):
            with patch("app.llm_observability.stack_manager.WINDOWS_DOCKER_CANDIDATES", ()):
                status = start_stack()

        self.assertEqual(status["status"], "blocked")
        self.assertFalse(status["docker_available"])

    def test_status_reports_stopped_docker_desktop_engine(self) -> None:
        daemon_error = "error during connect: this error may indicate that the docker daemon is not running"
        with patch("app.llm_observability.stack_manager.shutil.which", return_value="docker"):
            with patch("app.llm_observability.stack_manager._run_compose", return_value=(1, "", daemon_error)):
                status = get_stack_status()

        self.assertEqual(status["status"], "error")
        self.assertIn("Docker Desktop engine is not running", status["message"])

    def test_start_returns_actionable_error_when_desktop_autostart_unavailable(self) -> None:
        daemon_error = "error during connect: this error may indicate that the docker daemon is not running"
        with patch("app.llm_observability.stack_manager.shutil.which", return_value="docker"):
            with patch("app.llm_observability.stack_manager._run_compose", return_value=(1, "", daemon_error)):
                with patch("app.llm_observability.stack_manager._try_start_docker_desktop", return_value=False):
                    status = start_stack()

        self.assertEqual(status["status"], "error")
        self.assertIn("auto-start is unavailable or disabled", status["message"])


if __name__ == "__main__":
    unittest.main()
