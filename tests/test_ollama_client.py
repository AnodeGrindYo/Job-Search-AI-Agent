"""Tests for the Ollama client module.

All tests are offline — HTTP calls are mocked.
"""
from __future__ import annotations

import json
import unittest
from unittest.mock import patch, MagicMock


class OllamaGenerateTests(unittest.TestCase):
    """Tests for ollama_client.generate."""

    def _mock_urlopen(self, response_body: dict):
        """Create a mock for urllib.request.urlopen returning *response_body*."""
        mock_resp = MagicMock()
        mock_resp.read.return_value = json.dumps(response_body).encode("utf-8")
        mock_resp.__enter__ = lambda s: s
        mock_resp.__exit__ = MagicMock(return_value=False)
        return patch("app.llm.ollama_client.urllib.request.urlopen", return_value=mock_resp)

    def test_basic_generate(self):
        with patch("app.llm.ollama_client.get_litellm_status") as status:
            status.return_value.status = "degraded"
            with self._mock_urlopen({"response": "Hello world"}):
                from app.llm.ollama_client import generate
                result = generate("Say hello", model="qwen3:8b")

        self.assertEqual(result, "Hello world")

    def test_empty_response(self):
        with patch("app.llm.ollama_client.get_litellm_status") as status:
            status.return_value.status = "degraded"
            with self._mock_urlopen({"response": ""}):
                from app.llm.ollama_client import generate
                result = generate("Empty test")

        self.assertEqual(result, "")

    def test_missing_response_key(self):
        with patch("app.llm.ollama_client.get_litellm_status") as status:
            status.return_value.status = "degraded"
            with self._mock_urlopen({"done": True}):
                from app.llm.ollama_client import generate
                result = generate("No response key")

        self.assertEqual(result, "")

    def test_sends_correct_payload(self):
        captured = {}

        def fake_urlopen(req, **kwargs):
            captured["data"] = json.loads(req.data.decode("utf-8"))
            captured["url"] = req.full_url
            mock_resp = MagicMock()
            mock_resp.read.return_value = json.dumps({"response": "ok"}).encode()
            mock_resp.__enter__ = lambda s: s
            mock_resp.__exit__ = MagicMock(return_value=False)
            return mock_resp

        with patch("app.llm.ollama_client.get_litellm_status") as status:
            status.return_value.status = "degraded"
            with patch("app.llm.ollama_client.urllib.request.urlopen", side_effect=fake_urlopen):
                from app.llm.ollama_client import generate
                generate(
                    "test prompt",
                    model="qwen3:8b",
                    system="You are helpful",
                    temperature=0.5,
                )

        payload = captured["data"]
        self.assertEqual(payload["model"], "qwen3:8b")
        self.assertEqual(payload["prompt"], "test prompt")
        self.assertEqual(payload["system"], "You are helpful")
        self.assertFalse(payload["stream"])
        self.assertEqual(payload["options"]["temperature"], 0.5)
        self.assertIn("/api/generate", captured["url"])

    def test_custom_base_url(self):
        captured = {}

        def fake_urlopen(req, **kwargs):
            captured["url"] = req.full_url
            mock_resp = MagicMock()
            mock_resp.read.return_value = json.dumps({"response": ""}).encode()
            mock_resp.__enter__ = lambda s: s
            mock_resp.__exit__ = MagicMock(return_value=False)
            return mock_resp

        with patch("app.llm.ollama_client.get_litellm_status") as status:
            status.return_value.status = "degraded"
            with patch("app.llm.ollama_client.urllib.request.urlopen", side_effect=fake_urlopen):
                from app.llm.ollama_client import generate
                generate("test", base_url="http://myhost:9999")

        self.assertTrue(captured["url"].startswith("http://myhost:9999/"))

    def test_network_error_propagates(self):
        with patch("app.llm.ollama_client.get_litellm_status") as status:
            status.return_value.status = "degraded"
            with patch(
                "app.llm.ollama_client.urllib.request.urlopen",
                side_effect=ConnectionError("refused"),
            ):
                from app.llm.ollama_client import generate
                with self.assertRaises(ConnectionError):
                    generate("test")


if __name__ == "__main__":
    unittest.main()
