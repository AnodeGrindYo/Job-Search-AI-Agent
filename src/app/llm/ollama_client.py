"""Thin HTTP client for the Ollama REST API.

Provides a simple ``generate()`` function that sends a prompt to a local
Ollama instance and returns the model's text response.  No external
dependencies beyond the standard library.
"""
from __future__ import annotations

import json
import urllib.request
from typing import Any, Callable

_DEFAULT_BASE_URL = "http://localhost:11434"
_DEFAULT_TIMEOUT = 300  # seconds — LLM can be slow on large prompts

# Optional usage observer. The server registers one (app.usage.recorder) to
# persist token counts; the LLM layer itself stays free of any DB dependency.
_usage_observer: Callable[..., None] | None = None


def set_usage_observer(observer: Callable[..., None] | None) -> None:
    """Register (or clear) a callback invoked after each generation with the
    keyword args ``model``, ``prompt_tokens``, ``completion_tokens``."""
    global _usage_observer
    _usage_observer = observer


def _emit_usage(model: str, body: dict) -> None:
    if _usage_observer is None:
        return
    try:
        _usage_observer(
            model=model,
            prompt_tokens=int(body.get("prompt_eval_count", 0) or 0),
            completion_tokens=int(body.get("eval_count", 0) or 0),
        )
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
    response_format: str | dict[str, Any] | None = None,
    options: dict[str, Any] | None = None,
) -> str:
    """Send a generation request to a local Ollama instance.

    Returns the generated text.  Raises on network or API errors.
    """
    model_options: dict[str, Any] = {"temperature": temperature}
    if options:
        model_options.update(options)

    payload: dict = {
        "model": model,
        "prompt": prompt,
        "stream": False,
        "options": model_options,
    }
    if system:
        payload["system"] = system
    if response_format is not None:
        payload["format"] = response_format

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
