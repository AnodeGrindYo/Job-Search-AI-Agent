"""Local server topology and inference capability detection (INIT-0139).

Probes the actual environment to report what is available for inference
and tool execution. Never fakes metrics — returns UNAVAILABLE when
a capability cannot be measured.

Key design principles:
- Honest: UNAVAILABLE is a valid, expected state. Do not invent health.
- Non-blocking: all probes have timeouts and fail gracefully.
- Cloud-compatible: ServerTopology maps to a future provider abstraction.
- Separation of concerns: inference execution vs unsafe tool/browser
  execution are flagged separately.

Usage::

    from app.infra.topology import resolve_server_topology

    topology = resolve_server_topology()
    if topology.inference.ollama_available:
        models = topology.inference.available_models
    if not topology.is_capable_for_automation:
        # Cannot run full workflow — degrade gracefully
        pass
"""

from __future__ import annotations

import platform
import subprocess
import sys
import urllib.request
import urllib.error
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any


# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

OLLAMA_DEFAULT_URL = "http://localhost:11434"
OLLAMA_HEALTH_TIMEOUT = 2  # seconds — fast probe
OLLAMA_MODELS_TIMEOUT = 3

AVAILABILITY = frozenset({"available", "unavailable", "degraded", "unknown"})


# ---------------------------------------------------------------------------
# Capability sub-records
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class InferenceCapability:
    """State of the local LLM inference layer."""
    ollama_available: bool = False
    ollama_url: str = OLLAMA_DEFAULT_URL
    available_models: tuple[str, ...] = ()
    primary_model: str | None = None       # model from config
    primary_model_available: bool = False
    status: str = "unavailable"            # "available" | "unavailable" | "degraded"
    latency_ms: float | None = None        # response time of health probe
    note: str = ""


@dataclass(frozen=True)
class AcceleratorCapability:
    """State of GPU / neural accelerator."""
    detected: bool = False
    backend: str | None = None    # "cuda" | "rocm" | "mps" | "cpu"
    device_count: int = 0
    device_names: tuple[str, ...] = ()
    total_vram_gb: float | None = None
    status: str = "unknown"
    note: str = ""


@dataclass(frozen=True)
class ExecutionBoundary:
    """Separation of safe inference vs unsafe browser/tool execution."""
    browser_execution_allowed: bool = False
    crawler_execution_allowed: bool = True    # safer than browser
    inference_execution_allowed: bool = True
    # In future: per-boundary queue limits
    max_concurrent_workflows: int = 2
    max_concurrent_crawls: int = 4
    note: str = ""


@dataclass(frozen=True)
class ServerTopology:
    """Complete capability snapshot for this machine."""
    host: str = ""
    platform: str = ""
    python_version: str = ""
    inference: InferenceCapability = field(default_factory=InferenceCapability)
    accelerator: AcceleratorCapability = field(default_factory=AcceleratorCapability)
    execution: ExecutionBoundary = field(default_factory=ExecutionBoundary)
    resolved_at: str = ""

    @property
    def is_capable_for_automation(self) -> bool:
        """True when the minimum requirements for full automation are met."""
        return self.inference.ollama_available

    @property
    def degraded(self) -> bool:
        return (
            self.inference.status == "degraded"
            or self.accelerator.status == "degraded"
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "host": self.host,
            "platform": self.platform,
            "python_version": self.python_version,
            "inference": {
                "ollama_available": self.inference.ollama_available,
                "ollama_url": self.inference.ollama_url,
                "available_models": list(self.inference.available_models),
                "primary_model": self.inference.primary_model,
                "primary_model_available": self.inference.primary_model_available,
                "status": self.inference.status,
                "latency_ms": self.inference.latency_ms,
                "note": self.inference.note,
            },
            "accelerator": {
                "detected": self.accelerator.detected,
                "backend": self.accelerator.backend,
                "device_count": self.accelerator.device_count,
                "device_names": list(self.accelerator.device_names),
                "total_vram_gb": self.accelerator.total_vram_gb,
                "status": self.accelerator.status,
                "note": self.accelerator.note,
            },
            "execution": {
                "browser_execution_allowed": self.execution.browser_execution_allowed,
                "crawler_execution_allowed": self.execution.crawler_execution_allowed,
                "inference_execution_allowed": self.execution.inference_execution_allowed,
                "max_concurrent_workflows": self.execution.max_concurrent_workflows,
                "max_concurrent_crawls": self.execution.max_concurrent_crawls,
                "note": self.execution.note,
            },
            "is_capable_for_automation": self.is_capable_for_automation,
            "degraded": self.degraded,
            "resolved_at": self.resolved_at,
        }


# ---------------------------------------------------------------------------
# Probe: Ollama
# ---------------------------------------------------------------------------

def _probe_ollama(
    base_url: str = OLLAMA_DEFAULT_URL,
    primary_model: str | None = None,
) -> InferenceCapability:
    """Probe the local Ollama instance. Returns unavailable on any failure."""
    import time

    health_url = base_url.rstrip("/") + "/api/tags"
    t0 = time.monotonic()
    try:
        req = urllib.request.Request(health_url, method="GET")
        with urllib.request.urlopen(req, timeout=OLLAMA_HEALTH_TIMEOUT) as resp:
            latency_ms = (time.monotonic() - t0) * 1000
            if resp.status != 200:
                return InferenceCapability(
                    ollama_url=base_url,
                    status="degraded",
                    latency_ms=round(latency_ms, 1),
                    note=f"Ollama returned HTTP {resp.status}",
                )
            import json as _json
            data = _json.loads(resp.read())
            models = tuple(
                m.get("name", "") for m in data.get("models", []) if m.get("name")
            )
            primary_available = (primary_model in models) if primary_model else False
            status = "available" if models else "degraded"
            note = "" if models else "Ollama running but no models installed"
            return InferenceCapability(
                ollama_available=True,
                ollama_url=base_url,
                available_models=models,
                primary_model=primary_model,
                primary_model_available=primary_available,
                status=status,
                latency_ms=round(latency_ms, 1),
                note=note,
            )
    except urllib.error.URLError:
        return InferenceCapability(
            ollama_url=base_url,
            status="unavailable",
            note="Ollama not reachable (URLError — not running or wrong port)",
        )
    except Exception as exc:
        return InferenceCapability(
            ollama_url=base_url,
            status="unavailable",
            note=f"Ollama probe failed: {type(exc).__name__}",
        )


# ---------------------------------------------------------------------------
# Probe: Accelerator
# ---------------------------------------------------------------------------

def _probe_accelerator() -> AcceleratorCapability:
    """Detect GPU/accelerator. Returns 'unknown' if not detectable — never fakes."""
    # Try PyTorch CUDA (most common for local ML)
    try:
        import torch  # optional dependency
        if torch.cuda.is_available():
            n = torch.cuda.device_count()
            names = tuple(torch.cuda.get_device_name(i) for i in range(n))
            vram = None
            try:
                vram = round(
                    sum(torch.cuda.get_device_properties(i).total_memory for i in range(n)) / 1e9,
                    1,
                )
            except Exception:
                pass
            return AcceleratorCapability(
                detected=True, backend="cuda",
                device_count=n, device_names=names,
                total_vram_gb=vram, status="available",
                note=f"CUDA {torch.version.cuda or 'unknown'}",
            )
        if hasattr(torch.backends, "mps") and torch.backends.mps.is_available():
            return AcceleratorCapability(
                detected=True, backend="mps",
                device_count=1, status="available",
                note="Apple MPS (Metal Performance Shaders)",
            )
        return AcceleratorCapability(
            detected=False, backend="cpu",
            status="available",
            note="PyTorch available but no GPU detected — CPU inference only",
        )
    except ImportError:
        pass

    # Try nvidia-smi as fallback (no Python binding needed)
    try:
        result = subprocess.run(
            ["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader,nounits"],
            capture_output=True, text=True, timeout=3,
        )
        if result.returncode == 0 and result.stdout.strip():
            lines = [l.strip() for l in result.stdout.strip().splitlines() if l.strip()]
            names = tuple(l.split(",")[0].strip() for l in lines)
            try:
                vram = round(sum(float(l.split(",")[1].strip()) for l in lines) / 1024, 1)
            except Exception:
                vram = None
            return AcceleratorCapability(
                detected=True, backend="cuda",
                device_count=len(names), device_names=names,
                total_vram_gb=vram, status="available",
                note="Detected via nvidia-smi (PyTorch not installed)",
            )
    except Exception:
        pass

    # Cannot detect — be honest
    return AcceleratorCapability(
        detected=False, status="unknown",
        note="Accelerator detection unavailable (PyTorch not installed, nvidia-smi not found)",
    )


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def resolve_server_topology(
    ollama_url: str = OLLAMA_DEFAULT_URL,
    primary_model: str | None = None,
    *,
    probe_accelerator: bool = True,
) -> ServerTopology:
    """Probe and return the current server topology.

    All probes are best-effort with short timeouts. The result is honest —
    unavailable components are reported as UNAVAILABLE, not faked.
    """
    import socket

    try:
        hostname = socket.gethostname()
    except Exception:
        hostname = "unknown"

    inference = _probe_ollama(ollama_url, primary_model)
    accelerator = _probe_accelerator() if probe_accelerator else AcceleratorCapability(
        status="unknown", note="Accelerator probe skipped",
    )

    # Execution boundaries depend on inference + accelerator state
    browser_allowed = inference.ollama_available  # only allow browser if inference is up
    execution = ExecutionBoundary(
        browser_execution_allowed=browser_allowed,
        crawler_execution_allowed=True,
        inference_execution_allowed=inference.ollama_available,
        max_concurrent_workflows=1 if inference.status == "degraded" else 2,
        max_concurrent_crawls=4,
        note=(
            "browser_execution gated on inference availability"
            if not browser_allowed
            else ""
        ),
    )

    return ServerTopology(
        host=hostname,
        platform=platform.system(),
        python_version=sys.version.split()[0],
        inference=inference,
        accelerator=accelerator,
        execution=execution,
        resolved_at=datetime.now(timezone.utc).isoformat(),
    )
