"""Privacy redaction helpers for logs, diagnostics, and API metadata."""

from __future__ import annotations

import re
from collections.abc import Mapping, Sequence
from typing import Any


REDACTED = "[REDACTED]"
PRIVATE_DOCUMENT_REDACTED = "[REDACTED_PRIVATE_DOCUMENT]"

SECRET_KEY_MARKERS = (
    "api_key",
    "apikey",
    "auth",
    "bearer",
    "client_secret",
    "cookie",
    "credential",
    "github_token",
    "imap_password",
    "password",
    "private_key",
    "refresh_token",
    "secret",
    "session",
    "smtp_password",
    "token",
)

PRIVATE_DOCUMENT_KEY_MARKERS = (
    "cover_letter",
    "cv_text",
    "document_content",
    "letter_body",
    "message_body",
    "profile_snapshot",
    "raw_cv",
    "resume_text",
)

TOKEN_PATTERNS = (
    re.compile(r"\bgh[pousr]_[A-Za-z0-9_]{20,}\b"),
    re.compile(r"\b(?:Bearer|Token)\s+[A-Za-z0-9._~+/=-]{12,}\b", re.IGNORECASE),
    re.compile(r"\b[A-Za-z0-9_-]{32,}\.[A-Za-z0-9_-]{16,}\.[A-Za-z0-9_-]{16,}\b"),
)

EMAIL_PATTERN = re.compile(r"\b[^@\s]+@[^@\s]+\.[^@\s]+\b")
PHONE_PATTERN = re.compile(r"(?<!\w)(?:\+?\d[\d .()/-]{7,}\d)(?!\w)")


def _key_contains(key: str, markers: Sequence[str]) -> bool:
    normalized = key.lower().replace("-", "_")
    return any(marker in normalized for marker in markers)


def redact_text(value: str) -> str:
    """Redact token-like strings, email addresses, and phone-like values."""
    redacted = value
    for pattern in TOKEN_PATTERNS:
        redacted = pattern.sub(REDACTED, redacted)
    redacted = EMAIL_PATTERN.sub(REDACTED, redacted)
    redacted = PHONE_PATTERN.sub(REDACTED, redacted)
    return redacted


def redact_value(value: Any, *, key: str | None = None) -> Any:
    """Recursively redact a diagnostics/log value."""
    if key and _key_contains(key, SECRET_KEY_MARKERS):
        return REDACTED
    if key and _key_contains(key, PRIVATE_DOCUMENT_KEY_MARKERS):
        return PRIVATE_DOCUMENT_REDACTED
    if isinstance(value, str):
        return redact_text(value)
    if isinstance(value, Mapping):
        return {str(k): redact_value(v, key=str(k)) for k, v in value.items()}
    if isinstance(value, list):
        return [redact_value(item) for item in value]
    if isinstance(value, tuple):
        return tuple(redact_value(item) for item in value)
    return value

