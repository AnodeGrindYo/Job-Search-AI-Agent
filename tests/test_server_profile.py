"""API tests for profile and qualification endpoints."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from app.server import create_app


class TestProfileEndpoints(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        self.app = create_app(root_dir=Path(self.tmpdir.name))
        self.client = TestClient(self.app)

    def tearDown(self):
        self.tmpdir.cleanup()

    def test_get_profile_returns_defaults_when_absent(self):
        response = self.client.get("/api/v1/profile")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["onsite_zones"], [])
        self.assertEqual(data["remote_level"], "any")
        self.assertIsNone(data["min_salary"])

    def test_put_profile_stores_and_returns(self):
        payload = {
            "onsite_zones": ["Toulouse", "31"],
            "remote_level": "partial",
            "min_salary": 45000.0,
            "blacklisted_keywords": ["Stage", "CDD"],
        }
        response = self.client.put("/api/v1/profile", json=payload)
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["onsite_zones"], ["Toulouse", "31"])
        self.assertEqual(data["remote_level"], "partial")
        self.assertEqual(data["min_salary"], 45000.0)
        self.assertEqual(data["blacklisted_keywords"], ["Stage", "CDD"])

    def test_put_profile_then_get_profile_returns_stored(self):
        self.client.put("/api/v1/profile", json={"remote_level": "full"})
        response = self.client.get("/api/v1/profile")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["remote_level"], "full")

    def test_put_profile_partial_update_preserves_existing(self):
        self.client.put(
            "/api/v1/profile",
            json={"onsite_zones": ["Toulouse"], "min_salary": 50000.0},
        )
        self.client.put("/api/v1/profile", json={"remote_level": "full"})
        response = self.client.get("/api/v1/profile")
        data = response.json()
        # Previously stored values are preserved
        self.assertEqual(data["onsite_zones"], ["Toulouse"])
        self.assertEqual(data["min_salary"], 50000.0)
        self.assertEqual(data["remote_level"], "full")


class TestQualificationEndpoints(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        self.app = create_app(root_dir=Path(self.tmpdir.name))
        self.client = TestClient(self.app)

    def tearDown(self):
        self.tmpdir.cleanup()

    def test_qualification_summary_returns_counts(self):
        response = self.client.get("/api/v1/qualification/summary")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertIn("total", data)
        self.assertIn("discovered", data)
        self.assertIn("qualified", data)
        self.assertIn("rejected", data)
        self.assertEqual(data["total"], 0)

    def test_run_qualification_no_profile_returns_skipped(self):
        response = self.client.post("/api/v1/qualification/run", json={"dry_run": False})
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["status"], "skipped")
        self.assertEqual(data["reason"], "no_profile")

    def test_run_qualification_dry_run(self):
        self.client.put("/api/v1/profile", json={"remote_level": "any"})
        response = self.client.post("/api/v1/qualification/run", json={"dry_run": True})
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["status"], "ok")
        self.assertTrue(data["dry_run"])


if __name__ == "__main__":
    unittest.main()
