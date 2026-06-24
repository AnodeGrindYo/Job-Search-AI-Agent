"""Thin HTTP client for the Ollama REST API.

Provides a simple ``generate()`` function that sends a prompt to a local
Ollama instance and returns the model's text response.  No external
dependencies beyond the standard library.
"""
from __future__ import annotations

import json
import urllib.request
from collections.abc import Iterator
from typing import Callable

from app.llm_observability.litellm_client import (
    chat_completion,
    completion_text,
    get_litellm_status,
    usage_counts,
)

_DEFAULT_BASE_URL = "http://localhost:11434"
_DEFAULT_TIMEOUT = 300  # seconds — LLM can be slow on large prompts

# Optional usage observer. The server registers one (app.usage.recorder) to
# persist token counts; the LLM layer itself stays free of any DB dependency.
_usage_observer: Callable[..., None] | None = None


def set_usage_observer(observer: Callable[..., None] | None) -> None:
    """Register (or clear) a callback invoked after each generation with the
    keyword args ``model``, ``prompt_tokens``, ``completion_tokens`` and
    optional ``provider``."""
    global _usage_observer
    _usage_observer = observer


def _emit_usage(model: str, body: dict, *, provider: str = "ollama") -> None:
    if _usage_observer is None:
        return
    try:
        kwargs = {
            "model": model,
            "prompt_tokens": int(body.get("prompt_eval_count", 0) or 0),
            "completion_tokens": int(body.get("eval_count", 0) or 0),
        }
        try:
            _usage_observer(provider=provider, **kwargs)
        except TypeError:
            _usage_observer(**kwargs)
    except Exception:
        # An accounting failure must never break generation.
        pass


def generate(
    prompt: str,
    *,
    model: str = "qwen3:8b",
    system: str | None = None,
    base_url: str = _DEFAULT_BASE_URL,
    timeout: int = _DEFAULT_TIMEOUT,
    temperature: float = 0.1,
) -> str:
    """Send a generation request to a local Ollama instance.

    Returns the generated text.  Raises on network or API errors.
    """
    if get_litellm_status().status == "configured":
        response = chat_completion(
            model=model,
            prompt=prompt,
            system=system,
            temperature=temperature,
            timeout=timeout,
        )
        prompt_tokens, completion_tokens = usage_counts(response)
        _emit_usage(
            model,
            {
                "prompt_eval_count": prompt_tokens,
                "eval_count": completion_tokens,
            },
            provider="litellm",
        )
        return completion_text(response)

    payload: dict = {
        "model": model,
        "prompt": prompt,
        "stream": False,
        "options": {"temperature": temperature},
    }
    if system:
        payload["system"] = system

    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        f"{base_url}/api/generate",
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        body = json.loads(resp.read())

    _emit_usage(model, body)
    return body.get("response", "")


def stream_generate(
    prompt: str,
    *,
    model: str = "qwen3:8b",
    system: str | None = None,
    base_url: str = _DEFAULT_BASE_URL,
    timeout: int = _DEFAULT_TIMEOUT,
    temperature: float = 0.1,
) -> Iterator[str]:
    """Stream generated text fragments from a local Ollama instance.

    Yields only text emitted by the model through Ollama's ``response`` field.
    Raises on network or API errors. Usage accounting is emitted when the final
    ``done`` event carries token counters.
    """
    payload: dict = {
        "model": model,
        "prompt": prompt,
        "stream": True,
        "options": {"temperature": temperature},
    }
    if system:
        payload["system"] = system

    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        f"{base_url}/api/generate",
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        for raw_line in resp:
            line = raw_line.decode("utf-8").strip()
            if not line:
                continue
            body = json.loads(line)
            text = body.get("response")
            if isinstance(text, str) and text:
                yield text
            if body.get("done"):
                _emit_usage(model, body)
