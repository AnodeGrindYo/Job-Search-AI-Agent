"""Tests for server topology and inference capability detection (INIT-0139).

Covers:
- Ollama probe: available, unavailable, degraded (no models)
- Accelerator probe: graceful when PyTorch/nvidia-smi absent
- ServerTopology: is_capable_for_automation, degraded flag
- Execution boundaries: browser gated on inference
- to_dict: all required fields present, no fake metrics
"""

import unittest
from unittest.mock import MagicMock, patch
from io import BytesIO

from app.infra.topology import (
    AcceleratorCapability,
    ExecutionBoundary,
    InferenceCapability,
    ServerTopology,
    _probe_accelerator,
    _probe_ollama,
    resolve_server_topology,
)


# ---------------------------------------------------------------------------
# Ollama probe
# ---------------------------------------------------------------------------

class TestOllamaProbe(unittest.TestCase):

    def _mock_urlopen(self, status: int, body: bytes):
        """Return a context-manager mock for urlopen."""
        resp = MagicMock()
        resp.status = status
        resp.read.return_value = body
        resp.__enter__ = lambda s: s
        resp.__exit__ = MagicMock(return_value=False)
        return resp

    @patch("app.infra.topology.urllib.request.urlopen")
    def test_available_with_models(self, mock_open):
        import json
        body = json.dumps({"models": [
            {"name": "qwen3:8b"}, {"name": "mistral:7b"}
        ]}).encode()
        mock_open.return_value = self._mock_urlopen(200, body)
        cap = _probe_ollama(primary_model="qwen3:8b")
        self.assertTrue(cap.ollama_available)
        self.assertEqual(cap.status, "available")
        self.assertIn("qwen3:8b", cap.available_models)
        self.assertTrue(cap.primary_model_available)

    @patch("app.infra.topology.urllib.request.urlopen")
    def test_degraded_no_models(self, mock_open):
        import json
        body = json.dumps({"models": []}).encode()
        mock_open.return_value = self._mock_urlopen(200, body)
        cap = _probe_ollama()
        self.assertTrue(cap.ollama_available)
        self.assertEqual(cap.status, "degraded")
        self.assertIn("no models", cap.note.lower())

    @patch("app.infra.topology.urllib.request.urlopen")
    def test_primary_model_not_available(self, mock_open):
        import json
        body = json.dumps({"models": [{"name": "mistral:7b"}]}).encode()
        mock_open.return_value = self._mock_urlopen(200, body)
        cap = _probe_ollama(primary_model="qwen3:8b")
        self.assertTrue(cap.ollama_available)
        self.assertFalse(cap.primary_model_available)

    @patch("app.infra.topology.urllib.request.urlopen")
    def test_unavailable_on_url_error(self, mock_open):
        import urllib.error
        mock_open.side_effect = urllib.error.URLError("Connection refused")
        cap = _probe_ollama()
        self.assertFalse(cap.ollama_available)
        self.assertEqual(cap.status, "unavailable")
        self.assertIn("URLError", cap.note)

    @patch("app.infra.topology.urllib.request.urlopen")
    def test_degraded_on_non_200(self, mock_open):
        import json
        mock_open.return_value = self._mock_urlopen(503, b"{}")
        cap = _probe_ollama()
        self.assertFalse(cap.ollama_available)
        self.assertEqual(cap.status, "degraded")

    @patch("app.infra.topology.urllib.request.urlopen")
    def test_latency_populated(self, mock_open):
        import json
        body = json.dumps({"models": [{"name": "llama3"}]}).encode()
        mock_open.return_value = self._mock_urlopen(200, body)
        cap = _probe_ollama()
        self.assertIsNotNone(cap.latency_ms)
        self.assertGreaterEqual(cap.latency_ms, 0)


# ---------------------------------------------------------------------------
# Accelerator probe
# ---------------------------------------------------------------------------

class TestAcceleratorProbe(unittest.TestCase):

    def test_returns_unknown_without_torch_or_nvidiasmi(self):
        """When neither PyTorch nor nvidia-smi are available, status=unknown."""
        with patch.dict("sys.modules", {"torch": None}):
            with patch("app.infra.topology.subprocess.run") as mock_run:
                mock_run.side_effect = FileNotFoundError("nvidia-smi not found")
                cap = _probe_accelerator()
        self.assertFalse(cap.detected)
        self.assertIn(cap.status, ("unknown", "unavailable"))

    def test_no_fake_metrics(self):
        """Accelerator probe must never return detected=True without evidence."""
        with patch.dict("sys.modules", {"torch": None}):
            with patch("app.infra.topology.subprocess.run") as mock_run:
                mock_run.side_effect = Exception("all probes fail")
                cap = _probe_accelerator()
        self.assertFalse(cap.detected)
        self.assertIsNone(cap.total_vram_gb)


# ---------------------------------------------------------------------------
# ServerTopology
# ---------------------------------------------------------------------------

class TestServerTopology(unittest.TestCase):

    def _make_topology(self, ollama_ok: bool, models: tuple = ("qwen3:8b",)) -> ServerTopology:
        inf = InferenceCapability(
            ollama_available=ollama_ok,
            available_models=models if ollama_ok else (),
            status="available" if ollama_ok and models else ("degraded" if ollama_ok else "unavailable"),
        )
        acc = AcceleratorCapability(status="unknown")
        exec_ = ExecutionBoundary(
            browser_execution_allowed=ollama_ok,
            inference_execution_allowed=ollama_ok,
        )
        return ServerTopology(
            host="test-host",
            platform="Linux",
            python_version="3.13.0",
            inference=inf,
            accelerator=acc,
            execution=exec_,
            resolved_at="2026-05-31T00:00:00+00:00",
        )

    def test_capable_when_ollama_available(self):
        t = self._make_topology(ollama_ok=True)
        self.assertTrue(t.is_capable_for_automation)

    def test_not_capable_when_ollama_unavailable(self):
        t = self._make_topology(ollama_ok=False)
        self.assertFalse(t.is_capable_for_automation)

    def test_browser_gated_on_inference(self):
        t_no_ollama = self._make_topology(ollama_ok=False)
        self.assertFalse(t_no_ollama.execution.browser_execution_allowed)
        t_with_ollama = self._make_topology(ollama_ok=True)
        self.assertTrue(t_with_ollama.execution.browser_execution_allowed)

    def test_to_dict_has_required_fields(self):
        t = self._make_topology(ollama_ok=True)
        d = t.to_dict()
        self.assertIn("inference", d)
        self.assertIn("accelerator", d)
        self.assertIn("execution", d)
        self.assertIn("is_capable_for_automation", d)
        self.assertIn("degraded", d)
        self.assertIn("resolved_at", d)

    def test_to_dict_no_fake_data(self):
        t = self._make_topology(ollama_ok=False)
        d = t.to_dict()
        self.assertFalse(d["inference"]["ollama_available"])
        self.assertEqual(d["inference"]["available_models"], [])
        self.assertFalse(d["is_capable_for_automation"])

    def test_degraded_flag_set_when_inference_degraded(self):
        inf = InferenceCapability(ollama_available=True, status="degraded")
        t = ServerTopology(inference=inf, accelerator=AcceleratorCapability(),
                           execution=ExecutionBoundary())
        self.assertTrue(t.degraded)

    def test_not_degraded_when_available(self):
        inf = InferenceCapability(ollama_available=True, status="available")
        t = ServerTopology(inference=inf, accelerator=AcceleratorCapability(status="available"),
                           execution=ExecutionBoundary())
        self.assertFalse(t.degraded)


# ---------------------------------------------------------------------------
# resolve_server_topology integration
# ---------------------------------------------------------------------------

class TestResolveTopology(unittest.TestCase):

    @patch("app.infra.topology._probe_ollama")
    @patch("app.infra.topology._probe_accelerator")
    def test_uses_probe_results(self, mock_acc, mock_ollama):
        mock_ollama.return_value = InferenceCapability(
            ollama_available=True, status="available",
            available_models=("qwen3:8b",), primary_model="qwen3:8b",
            primary_model_available=True,
        )
        mock_acc.return_value = AcceleratorCapability(
            detected=True, backend="cuda", device_count=1, status="available",
        )
        t = resolve_server_topology()
        self.assertTrue(t.inference.ollama_available)
        self.assertTrue(t.accelerator.detected)
        self.assertTrue(t.is_capable_for_automation)

    @patch("app.infra.topology._probe_ollama")
    @patch("app.infra.topology._probe_accelerator")
    def test_unavailable_when_ollama_down(self, mock_acc, mock_ollama):
        mock_ollama.return_value = InferenceCapability(status="unavailable")
        mock_acc.return_value = AcceleratorCapability(status="unknown")
        t = resolve_server_topology()
        self.assertFalse(t.is_capable_for_automation)
        self.assertFalse(t.execution.inference_execution_allowed)
        self.assertFalse(t.execution.browser_execution_allowed)

    @patch("app.infra.topology._probe_ollama")
    def test_skip_accelerator_probe(self, mock_ollama):
        mock_ollama.return_value = InferenceCapability(status="unavailable")
        t = resolve_server_topology(probe_accelerator=False)
        self.assertEqual(t.accelerator.status, "unknown")
        self.assertIn("skipped", t.accelerator.note.lower())

    @patch("app.infra.topology._probe_ollama")
    @patch("app.infra.topology._probe_accelerator")
    def test_topology_has_host_and_platform(self, mock_acc, mock_ollama):
        mock_ollama.return_value = InferenceCapability(status="unavailable")
        mock_acc.return_value = AcceleratorCapability(status="unknown")
        t = resolve_server_topology()
        self.assertNotEqual(t.host, "")
        self.assertNotEqual(t.platform, "")
        self.assertNotEqual(t.python_version, "")
        self.assertNotEqual(t.resolved_at, "")


if __name__ == "__main__":
    unittest.main()
