"""Thin HTTP client for the Ollama REST API.

Provides a simple ``generate()`` function that sends a prompt to a local
Ollama instance and returns the model's text response.  No external
dependencies beyond the standard library.
"""
from __future__ import annotations

import json
import urllib.request

_DEFAULT_BASE_URL = "http://localhost:11434"
_DEFAULT_TIMEOUT = 300  # seconds — LLM can be slow on large prompts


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

    return body.get("response", "")
