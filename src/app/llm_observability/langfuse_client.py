"""Optional Langfuse integration.

The app never depends on Langfuse being installed or reachable. This adapter
only reports configuration status and keeps a small best-effort trace hook for
future expansion.
"""

from __future__ import annotations

import os
import urllib.error
import urllib.request
from typing import Any

from app.llm_observability.privacy import redact_observability_payload
from app.llm_observability.schemas import ObservabilityIntegration

DEFAULT_LANGFUSE_HOST = "http://127.0.0.1:3000"
DEFAULT_LOCAL_LANGFUSE_PUBLIC_KEY = "pk-lf-fastjob-local"
DEFAULT_LOCAL_LANGFUSE_SECRET_KEY = "sk-lf-fastjob-local"


def _env(name: str) -> str | None:
    value = os.environ.get(name)
    return value.strip() if value and value.strip() else None


def _langfuse_host() -> str:
    return _env("FASTJOBCRAWLER_LANGFUSE_HOST") or _env("LANGFUSE_HOST") or DEFAULT_LANGFUSE_HOST


def _langfuse_public_key(host: str) -> str | None:
    return _env("LANGFUSE_PUBLIC_KEY") or (
        DEFAULT_LOCAL_LANGFUSE_PUBLIC_KEY if host.rstrip("/") == DEFAULT_LANGFUSE_HOST else None
    )


def _langfuse_secret_key(host: str) -> str | None:
    return _env("LANGFUSE_SECRET_KEY") or (
        DEFAULT_LOCAL_LANGFUSE_SECRET_KEY if host.rstrip("/") == DEFAULT_LANGFUSE_HOST else None
    )


def _is_reachable(url: str, *, timeout: float = 1.5) -> bool:
    request = urllib.request.Request(url.rstrip("/") + "/api/public/health", method="GET")
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return int(response.status) < 500
    except (OSError, urllib.error.URLError, TimeoutError):
        return False


def get_langfuse_status() -> ObservabilityIntegration:
    host = _langfuse_host()
    public_key = _langfuse_public_key(host)
    secret_key = _langfuse_secret_key(host)
    if not _is_reachable(host):
        return ObservabilityIntegration(
            key="langfuse",
            label="Langfuse",
            status="degraded",
            reason=(
                "Using the local self-hosted default. Start Langfuse on "
                "127.0.0.1:3000 or set FASTJOBCRAWLER_LANGFUSE_HOST."
            ),
            url=host,
        )
    if not public_key or not secret_key:
        return ObservabilityIntegration(
            key="langfuse",
            label="Langfuse",
            status="degraded",
            reason="Langfuse host is configured but API keys are missing.",
            url=host,
        )
    return ObservabilityIntegration(
        key="langfuse",
        label="Langfuse",
        status="configured",
        reason="Langfuse tracing can be enabled by the gateway.",
        url=host,
    )


def trace_llm_event(event: dict[str, Any]) -> bool:
    """Best-effort Langfuse trace placeholder.

    The repository intentionally has no hard dependency on the Langfuse SDK.
    Returning False is explicit degraded behavior until the optional SDK is
    installed and configured.
    """
    status = get_langfuse_status()
    if status.status != "configured":
        return False
    _ = redact_observability_payload(event)
    return False
