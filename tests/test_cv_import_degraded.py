"""Tests for graceful CV import: degraded (model-free) extraction and typed
errors when the local model is unavailable (INIT-0161-B).

The product promise: handing over a CV must never dead-end on a raw HTTP 500.
When the local model is down or missing, the user still gets a minimal profile
and a plain-language explanation, and the provided CV text is never lost.
"""

from __future__ import annotations

import tempfile
import unittest
import urllib.error
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.profile.cv_importer import (
    describe_extraction_error,
    extract_profile_fields_basic,
)
from app.server import create_app


SAMPLE_CV = """\
Jean Dupont
Développeur Python Senior
jean.dupont@example.com
+33 6 12 34 56 78

Compétences: Python, Django, SQL, Docker, AWS

Expérience
ACME — Développeur backend (2019-2024)
"""


class TestBasicExtraction(unittest.TestCase):
    def test_extracts_email(self):
        fields = extract_profile_fields_basic(SAMPLE_CV)
        self.assertEqual(fields["email"], "jean.dupont@example.com")

    def test_extracts_phone(self):
        fields = extract_profile_fields_basic(SAMPLE_CV)
        digits = "".join(ch for ch in fields["phone"] if ch.isdigit())
        self.assertEqual(digits, "33612345678")

    def test_extracts_name(self):
        fields = extract_profile_fields_basic(SAMPLE_CV)
        self.assertEqual(fields["first_name"], "Jean")
        self.assertEqual(fields["last_name"], "Dupont")

    def test_extracts_skills(self):
        fields = extract_profile_fields_basic(SAMPLE_CV)
        self.assertIn("Python", fields["skills"])
        self.assertIn("Docker", fields["skills"])
        self.assertIn("AWS", fields["skills"])

    def test_empty_text_returns_empty(self):
        self.assertEqual(extract_profile_fields_basic("   "), {})


class TestErrorClassification(unittest.TestCase):
    def test_http_404_is_model_unavailable(self):
        exc = urllib.error.HTTPError("http://x", 404, "Not Found", {}, None)
        code, message = describe_extraction_error(exc)
        self.assertEqual(code, "LOCAL_MODEL_UNAVAILABLE")
        self.assertTrue(message)

    def test_http_500_is_model_error(self):
        exc = urllib.error.HTTPError("http://x", 500, "Server Error", {}, None)
        code, _ = describe_extraction_error(exc)
        self.assertEqual(code, "LOCAL_MODEL_ERROR")

    def test_url_error_is_offline(self):
        code, _ = describe_extraction_error(urllib.error.URLError("refused"))
        self.assertEqual(code, "LOCAL_MODEL_OFFLINE")

    def test_timeout_is_timeout(self):
        code, _ = describe_extraction_error(TimeoutError("slow"))
        self.assertEqual(code, "LOCAL_MODEL_TIMEOUT")

    def test_generic_is_extraction_failed(self):
        code, _ = describe_extraction_error(ValueError("bad json"))
        self.assertEqual(code, "CV_EXTRACTION_FAILED")


class TestImportCvRoute(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        self.app = create_app(root_dir=Path(self.tmpdir.name))
        self.client = TestClient(self.app)

    def tearDown(self):
        self.tmpdir.cleanup()

    def test_model_404_returns_typed_error_not_500(self):
        def _raise(*args, **kwargs):
            raise urllib.error.HTTPError("http://x", 404, "Not Found", {}, None)

        with (
            patch.dict("os.environ", {"FASTJOBCRAWLER_LOCAL_DEV_MODE": "1"}),
            patch("app.llm.ollama_client.generate", _raise),
        ):
            response = self.client.post(
                "/api/v1/profile/import-cv",
                json={"cv_text": SAMPLE_CV, "skip_llm": False, "confirm": True},
            )
        self.assertEqual(response.status_code, 503)
        data = response.json()
        self.assertEqual(data["code"], "LOCAL_MODEL_UNAVAILABLE")
        # The CV text must never be lost, and a degraded preview is offered.
        self.assertEqual(data["cv_text"], SAMPLE_CV)
        self.assertTrue(data["degraded_available"])
        self.assertEqual(
            data["degraded_preview"]["identity"]["email"],
            "jean.dupont@example.com",
        )

    def test_degraded_flag_persists_minimal_profile_without_model(self):
        def _fail(*args, **kwargs):
            raise AssertionError("LLM must not be called in degraded mode")

        with (
            patch.dict("os.environ", {"FASTJOBCRAWLER_LOCAL_DEV_MODE": "1"}),
            patch("app.llm.ollama_client.generate", _fail),
        ):
            response = self.client.post(
                "/api/v1/profile/import-cv",
                json={"cv_text": SAMPLE_CV, "degraded": True},
            )
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data["degraded"])
        self.assertIn("user_profile.email", data["fields_updated"])

        with patch.dict("os.environ", {"FASTJOBCRAWLER_LOCAL_DEV_MODE": "1"}):
            profile = self.client.get("/api/v1/profile").json()
        self.assertEqual(profile["email"], "jean.dupont@example.com")


if __name__ == "__main__":
    unittest.main()
