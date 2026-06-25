from __future__ import annotations

import unittest
from unittest.mock import patch

from app.llm_observability.stack_manager import get_stack_status, start_stack


class ObservabilityStackManagerTests(unittest.TestCase):
    def test_status_is_blocked_when_docker_is_missing(self) -> None:
        with patch("app.llm_observability.stack_manager.shutil.which", return_value=None):
            status = get_stack_status()

        self.assertEqual(status["status"], "blocked")
        self.assertFalse(status["docker_available"])
        self.assertIn("Docker", status["message"])

    def test_start_returns_blocked_when_docker_is_missing(self) -> None:
        with patch("app.llm_observability.stack_manager.shutil.which", return_value=None):
            status = start_stack()

        self.assertEqual(status["status"], "blocked")
        self.assertFalse(status["docker_available"])


if __name__ == "__main__":
    unittest.main()
