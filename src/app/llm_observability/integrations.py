"""Runtime status for optional observability and analytics services."""

from __future__ import annotations

import os
import urllib.error
import urllib.request

from app.llm_observability.langfuse_client import get_langfuse_status
from app.llm_observability.litellm_client import get_litellm_status
from app.llm_observability.schemas import ObservabilityIntegration


LOCAL_SERVICE_DEFAULTS = {
    "promptfoo": "http://127.0.0.1:15500",
    "openpanel": "http://127.0.0.1:3001",
    "session_replay": "http://127.0.0.1:3002",
    "glitchtip": "http://127.0.0.1:8001",
    "growthbook": "http://127.0.0.1:3100",
    "metabase": "http://127.0.0.1:3003",
}


def _env(name: str) -> str | None:
    value = os.environ.get(name)
    return value.strip() if value and value.strip() else None


def _is_http_reachable(url: str, *, timeout: float = 0.2) -> bool:
    request = urllib.request.Request(url.rstrip("/") + "/", method="GET")
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return int(response.status) < 500
    except (OSError, urllib.error.URLError, TimeoutError):
        return False


def _status_from_url(
    *,
    key: str,
    label: str,
    url_env: str,
    default_url: str,
    extra_env: str | None = None,
) -> ObservabilityIntegration:
    url = _env(url_env) or default_url
    is_default = _env(url_env) is None
    if not _is_http_reachable(url):
        reason = (
            f"{url_env} is not set; using the local self-hosted default. "
            f"Start the local observability stack or set {url_env}."
            if is_default
            else f"{url_env} is configured but the service is not reachable."
        )
        return ObservabilityIntegration(
            key=key,
            label=label,
            status="degraded",
            reason=reason,
            url=url,
        )
    if extra_env and not _env(extra_env):
        return ObservabilityIntegration(
            key=key,
            label=label,
            status="degraded",
            reason=f"{url_env} is reachable but {extra_env} is not configured.",
            url=url,
        )
    return ObservabilityIntegration(
        key=key,
        label=label,
        status="configured",
        reason=f"{label} is reachable.",
        url=url,
    )


def list_integration_statuses() -> list[ObservabilityIntegration]:
    """Return status for every optional self-hosted observability component."""
    return [
        get_litellm_status(),
        get_langfuse_status(),
        _status_from_url(
            key="promptfoo",
            label="Promptfoo",
            url_env="FASTJOBCRAWLER_PROMPTFOO_URL",
            default_url=LOCAL_SERVICE_DEFAULTS["promptfoo"],
        ),
        _status_from_url(
            key="openpanel",
            label="OpenPanel",
            url_env="FASTJOBCRAWLER_OPENPANEL_URL",
            default_url=LOCAL_SERVICE_DEFAULTS["openpanel"],
        ),
        _status_from_url(
            key="session_replay",
            label="OpenReplay / Highlight",
            url_env="FASTJOBCRAWLER_SESSION_REPLAY_URL",
            default_url=LOCAL_SERVICE_DEFAULTS["session_replay"],
        ),
        _status_from_url(
            key="glitchtip",
            label="GlitchTip",
            url_env="FASTJOBCRAWLER_GLITCHTIP_URL",
            default_url=LOCAL_SERVICE_DEFAULTS["glitchtip"],
            extra_env="FASTJOBCRAWLER_GLITCHTIP_DSN",
        ),
        _status_from_url(
            key="growthbook",
            label="GrowthBook",
            url_env="FASTJOBCRAWLER_GROWTHBOOK_URL",
            default_url=LOCAL_SERVICE_DEFAULTS["growthbook"],
        ),
        _status_from_url(
            key="metabase",
            label="Metabase",
            url_env="FASTJOBCRAWLER_METABASE_URL",
            default_url=LOCAL_SERVICE_DEFAULTS["metabase"],
        ),
    ]
