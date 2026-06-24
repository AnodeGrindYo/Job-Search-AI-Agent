"""Optional Langfuse integration.

The app never depends on Langfuse being installed or reachable. This adapter
only reports configuration status and keeps a small best-effort trace hook for
future expansion.
"""

from __future__ import annotations

import os
from typing import Any

from app.llm_observability.privacy import redact_observability_payload
from app.llm_observability.schemas import ObservabilityIntegration


def _env(name: str) -> str | None:
    value = os.environ.get(name)
    return value.strip() if value and value.strip() else None


def get_langfuse_status() -> ObservabilityIntegration:
    host = _env("FASTJOBCRAWLER_LANGFUSE_HOST") or _env("LANGFUSE_HOST")
    public_key = _env("LANGFUSE_PUBLIC_KEY")
    secret_key = _env("LANGFUSE_SECRET_KEY")
    if not host:
        return ObservabilityIntegration(
            key="langfuse",
            label="Langfuse",
            status="disabled",
            reason="FASTJOBCRAWLER_LANGFUSE_HOST or LANGFUSE_HOST is not configured.",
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
