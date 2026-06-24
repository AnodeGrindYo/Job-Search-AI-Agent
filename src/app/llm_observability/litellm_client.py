"""Optional LiteLLM Proxy client using the OpenAI-compatible chat API."""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from typing import Any

from app.llm_observability.schemas import ObservabilityIntegration


def _env(name: str) -> str | None:
    value = os.environ.get(name)
    return value.strip() if value and value.strip() else None


def get_litellm_status() -> ObservabilityIntegration:
    url = _env("FASTJOBCRAWLER_LITELLM_PROXY_URL") or _env("LITELLM_PROXY_URL")
    key = _env("FASTJOBCRAWLER_LITELLM_API_KEY") or _env("LITELLM_API_KEY")
    if not url:
        return ObservabilityIntegration(
            key="litellm",
            label="LiteLLM Proxy",
            status="disabled",
            reason="FASTJOBCRAWLER_LITELLM_PROXY_URL or LITELLM_PROXY_URL is not configured.",
        )
    if not key:
        return ObservabilityIntegration(
            key="litellm",
            label="LiteLLM Proxy",
            status="degraded",
            reason="LiteLLM proxy URL is configured but no API key is configured.",
            url=url,
        )
    return ObservabilityIntegration(
        key="litellm",
        label="LiteLLM Proxy",
        status="configured",
        reason="Gateway can route LLM calls through LiteLLM.",
        url=url,
    )


def chat_completion(
    *,
    model: str,
    prompt: str,
    system: str | None = None,
    temperature: float = 0.1,
    timeout: int = 300,
) -> dict[str, Any]:
    """Call a configured LiteLLM proxy via the OpenAI chat-completions API."""
    url = _env("FASTJOBCRAWLER_LITELLM_PROXY_URL") or _env("LITELLM_PROXY_URL")
    key = _env("FASTJOBCRAWLER_LITELLM_API_KEY") or _env("LITELLM_API_KEY")
    if not url or not key:
        raise RuntimeError("LiteLLM proxy is not configured")

    messages: list[dict[str, str]] = []
    if system:
        messages.append({"role": "system", "content": system})
    messages.append({"role": "user", "content": prompt})
    payload = {
        "model": model,
        "messages": messages,
        "temperature": temperature,
        "stream": False,
    }
    endpoint = url.rstrip("/") + "/v1/chat/completions"
    request = urllib.request.Request(
        endpoint,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")[:300]
        raise RuntimeError(f"LiteLLM HTTP {exc.code}: {body}") from exc


def completion_text(response: dict[str, Any]) -> str:
    choices = response.get("choices")
    if not isinstance(choices, list) or not choices:
        return ""
    first = choices[0]
    if not isinstance(first, dict):
        return ""
    message = first.get("message")
    if isinstance(message, dict) and isinstance(message.get("content"), str):
        return message["content"]
    if isinstance(first.get("text"), str):
        return first["text"]
    return ""


def usage_counts(response: dict[str, Any]) -> tuple[int, int]:
    usage = response.get("usage")
    if not isinstance(usage, dict):
        return 0, 0
    return (
        int(usage.get("prompt_tokens") or 0),
        int(usage.get("completion_tokens") or 0),
    )
