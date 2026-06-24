"""Privacy helpers for LLM observability.

Observability records must never contain raw CVs, application letters, emails,
phone numbers, access tokens, passwords, or full private prompts/responses.
"""

from __future__ import annotations

import hashlib
from typing import Any

from app.observability.redaction import redact, redact_dict

_MAX_TEXT_CHARS = 180


def redact_observability_payload(payload: dict[str, Any]) -> dict[str, Any]:
    """Return a sanitized copy suitable for logs, traces and admin APIs."""
    return redact_dict(payload)


def summarize_text(value: str | None) -> str | None:
    """Redact and truncate text; never use this for full prompt storage."""
    if not value:
        return None
    safe = redact(value)
    if len(safe) <= _MAX_TEXT_CHARS:
        return safe
    return safe[:_MAX_TEXT_CHARS] + "...[TRUNCATED]"


def fingerprint_text(value: str | None) -> str | None:
    """Return a stable content fingerprint without storing the content."""
    if not value:
        return None
    return hashlib.sha256(value.encode("utf-8")).hexdigest()
