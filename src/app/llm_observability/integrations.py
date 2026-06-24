"""Runtime status for optional observability and analytics services."""

from __future__ import annotations

import os

from app.llm_observability.langfuse_client import get_langfuse_status
from app.llm_observability.litellm_client import get_litellm_status
from app.llm_observability.schemas import ObservabilityIntegration


def _status_from_env(key: str, label: str, url_env: str, reason: str) -> ObservabilityIntegration:
    url = os.environ.get(url_env, "").strip()
    if not url:
        return ObservabilityIntegration(key=key, label=label, status="disabled", reason=reason)
    return ObservabilityIntegration(
        key=key,
        label=label,
        status="configured",
        reason=f"{url_env} is configured.",
        url=url,
    )


def list_integration_statuses() -> list[ObservabilityIntegration]:
    """Return status for every optional self-hosted observability component."""
    return [
        get_litellm_status(),
        get_langfuse_status(),
        _status_from_env(
            "promptfoo",
            "Promptfoo",
            "FASTJOBCRAWLER_PROMPTFOO_URL",
            "FASTJOBCRAWLER_PROMPTFOO_URL is not configured.",
        ),
        _status_from_env(
            "openpanel",
            "OpenPanel",
            "FASTJOBCRAWLER_OPENPANEL_URL",
            "FASTJOBCRAWLER_OPENPANEL_URL is not configured.",
        ),
        _status_from_env(
            "session_replay",
            "OpenReplay / Highlight",
            "FASTJOBCRAWLER_SESSION_REPLAY_URL",
            "FASTJOBCRAWLER_SESSION_REPLAY_URL is not configured.",
        ),
        _status_from_env(
            "glitchtip",
            "GlitchTip",
            "FASTJOBCRAWLER_GLITCHTIP_DSN",
            "FASTJOBCRAWLER_GLITCHTIP_DSN is not configured.",
        ),
        _status_from_env(
            "growthbook",
            "GrowthBook",
            "FASTJOBCRAWLER_GROWTHBOOK_URL",
            "FASTJOBCRAWLER_GROWTHBOOK_URL is not configured.",
        ),
        _status_from_env(
            "metabase",
            "Metabase",
            "FASTJOBCRAWLER_METABASE_URL",
            "FASTJOBCRAWLER_METABASE_URL is not configured.",
        ),
    ]
