from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from app.db import connect_database
from app.observability.diagnostics import list_recent_events
from app.server import create_app


class ServerDiagnosticsMiddlewareTests(unittest.TestCase):
    def setUp(self) -> None:
        self._temp_dir = tempfile.TemporaryDirectory()
        self.root_dir = Path(self._temp_dir.name)
        self.app = create_app(root_dir=self.root_dir)
        self.client = TestClient(self.app)
        self.connection = connect_database(self.app.state.sqlite_path)

    def tearDown(self) -> None:
        self.connection.close()
        self.client.close()
        self._temp_dir.cleanup()

    def test_public_health_request_is_logged_and_headers_exposed(self) -> None:
        response = self.client.get("/api/v1/health")

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.headers["X-Request-ID"])
        self.assertEqual(
            response.headers["X-Request-ID"],
            response.headers["X-Correlation-ID"],
        )

        events = list_recent_events(self.connection, event_type="api_request")
        self.assertTrue(any(event["route"] == "/api/v1/health" for event in events))

    def test_api_error_request_is_logged_with_http_status(self) -> None:
        response = self.client.get("/api/v1/cv/profile")

        self.assertEqual(response.status_code, 401)
        events = list_recent_events(self.connection, event_type="api_error")
        matching = [event for event in events if event["route"] == "/api/v1/cv/profile"]
        self.assertTrue(matching)
        self.assertEqual(matching[0]["status"], "http_401")
        self.assertEqual(matching[0]["detail"]["http_status"], 401)

    def test_diagnostics_jsonl_file_is_written(self) -> None:
        response = self.client.get("/api/v1/health")

        self.assertEqual(response.status_code, 200)
        log_path = self.app.state.diagnostics_log_path
        self.assertTrue(log_path.exists())
        lines = [line for line in log_path.read_text(encoding="utf-8").splitlines() if line]
        self.assertGreaterEqual(len(lines), 1)
        payload = json.loads(lines[-1])
        self.assertEqual(payload["route"], "/api/v1/health")
        self.assertEqual(payload["event_type"], "api_request")


if __name__ == "__main__":
    unittest.main()
