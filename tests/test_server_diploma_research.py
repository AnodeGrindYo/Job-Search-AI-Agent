"""Tests for the asynchronous diploma-research job endpoints."""

from __future__ import annotations

import tempfile
import time
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from app.server import create_app


class DiplomaResearchJobTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmpdir = tempfile.TemporaryDirectory()
        self.app = create_app(root_dir=Path(self.tmpdir.name))
        self.client = TestClient(self.app)

    def tearDown(self) -> None:
        self.client.close()
        self.tmpdir.cleanup()

    def test_start_requires_consent(self) -> None:
        response = self.client.post(
            "/api/v1/profile/research-diplomas/start", json={"confirm": False}
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()["code"], "RESEARCH_CONSENT_REQUIRED")

    def test_status_is_empty_before_any_job(self) -> None:
        response = self.client.get("/api/v1/profile/research-diplomas/status")
        self.assertEqual(response.status_code, 200)
        self.assertIsNone(response.json()["latest_job"])

    def test_start_runs_background_job_to_completion(self) -> None:
        response = self.client.post(
            "/api/v1/profile/research-diplomas/start", json={"confirm": True}
        )
        self.assertEqual(response.status_code, 202)
        job_id = response.json()["job_id"]
        self.assertTrue(job_id)

        # No cv_profile / education entries => research_all_diplomas returns
        # early with no LLM or network call, so the job finishes near-instantly.
        terminal = None
        for _ in range(100):
            latest = self.client.get(
                "/api/v1/profile/research-diplomas/status"
            ).json()["latest_job"]
            self.assertIsNotNone(latest)
            if latest["status"] in ("succeeded", "failed"):
                terminal = latest
                break
            time.sleep(0.05)

        self.assertIsNotNone(terminal, "background job did not finish in time")
        self.assertEqual(terminal["status"], "succeeded")
        self.assertEqual(terminal["diplomas_processed"], 0)


if __name__ == "__main__":
    unittest.main()
