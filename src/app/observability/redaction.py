"""PII and secret redaction for FastJobCrawler logs (INIT-0135).

Rules cover the most common sensitive fields that could appear in log payloads:
- Email addresses
- Phone numbers (French and international)
- Street/postal addresses
- Bearer tokens and API keys (high-entropy strings)
- Names when paired with PII markers
- CV raw text (large blobs flagged)

The redaction is best-effort and text-based. It is not a substitute for
not logging PII in the first place, but it is a safety net for structured
log payloads where the presence of PII is uncertain.

Usage::

    from app.observability.redaction import redact, redact_dict

    safe_text = redact("Contact: alice@example.com, tél. 06 12 34 56 78")
    safe_dict = redact_dict({"email": "bob@test.com", "notes": "some text"})
"""

from __future__ import annotations

import json
import re
from typing import Any


# ---------------------------------------------------------------------------
# Redaction patterns
# ---------------------------------------------------------------------------

_REDACTED = "[REDACTED]"

_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    # Email addresses
    (
        re.compile(r"\b[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}\b"),
        "[EMAIL]",
    ),
    # Bearer tokens / API keys (40+ hex chars or URL-safe base64 with dashes)
    (
        re.compile(r"\b(?:Bearer\s+)?[A-Za-z0-9_\-]{40,}\b"),
        "[TOKEN]",
    ),
    # French phone numbers (0X XX XX XX XX or +33 X XX XX XX XX)
    (
        re.compile(
            r"(?:\+33|0033|0)\s*[1-9](?:[\s.\-]?\d{2}){4}"
        ),
        "[PHONE]",
    ),
    # International phone numbers (+XX followed by digits)
    (
        re.compile(r"\+\d{1,3}[\s.\-]?\d[\s.\-]?\d{2}[\s.\-]?\d{2}[\s.\-]?\d{2}[\s.\-]?\d{2}"),
        "[PHONE]",
    ),
    # French postal codes embedded in addresses (5 digits that look like zip)
    # Only when followed by a city name pattern — conservative
    (
        re.compile(r"\b\d{5}\s+[A-ZÉÈÊËÀÂÙÛÎÏÔŒÆ][a-zéèêëàâùûîïôœæ\-]{2,}"),
        "[ADDRESS]",
    ),
    # IBAN (bank account numbers)
    (
        re.compile(r"\b[A-Z]{2}\d{2}[A-Z0-9]{11,30}\b"),
        "[IBAN]",
    ),
    # Social security / INSEE number (French: 13 digits + 2 check digits)
    (
        re.compile(r"\b[12]\s*\d{2}\s*\d{2}\s*\d{2}\s*\d{3}\s*\d{3}\s*\d{2}\b"),
        "[SSN]",
    ),
]

# Field name patterns that indicate the value is always PII regardless of content
_SENSITIVE_FIELD_NAMES: frozenset[str] = frozenset({
    "email", "mail", "phone", "telephone", "tel", "mobile",
    "address", "adresse", "rue", "street",
    "token", "secret", "password", "api_key", "bearer",
    "cv_raw", "cv_text", "cover_letter_body", "letter_body",
    "github_token", "linkedin_url",
    "first_name", "last_name", "nom", "prenom",
    "iban", "ssn", "insee",
})

# Keys whose values are large blobs and should be truncated in logs
_BLOB_FIELD_NAMES: frozenset[str] = frozenset({
    "cv_raw", "cv_text", "cover_letter_body", "description_text",
    "letter_body", "content_json", "profile_snapshot_json",
})

_BLOB_MAX_CHARS = 80


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def redact(text: str) -> str:
    """Apply all redaction rules to *text* and return the sanitized version."""
    if not text:
        return text
    result = text
    for pattern, replacement in _PATTERNS:
        result = pattern.sub(replacement, result)
    return result


def redact_value(key: str, value: Any) -> Any:
    """Redact a single (key, value) pair based on field name and content rules."""
    key_lower = key.lower()

    # Always-sensitive fields
    if key_lower in _SENSITIVE_FIELD_NAMES:
        if value is None or value == "":
            return value
        return _REDACTED

    # Blob fields — truncate
    if key_lower in _BLOB_FIELD_NAMES and isinstance(value, str) and len(value) > _BLOB_MAX_CHARS:
        return value[:_BLOB_MAX_CHARS] + "…[TRUNCATED]"

    # String values — apply pattern redaction
    if isinstance(value, str):
        return redact(value)

    # Numeric, bool — safe as-is
    return value


def redact_dict(data: dict[str, Any], *, depth: int = 0) -> dict[str, Any]:
    """Recursively redact a dict, applying field-name and content rules.

    Depth limit of 3 to avoid runaway recursion on deeply nested structures.
    """
    if depth > 3:
        return {"[DEPTH_LIMIT]": True}

    result: dict[str, Any] = {}
    for k, v in data.items():
        if isinstance(v, dict):
            result[k] = redact_dict(v, depth=depth + 1)
        elif isinstance(v, list):
            result[k] = [
                redact_dict(item, depth=depth + 1) if isinstance(item, dict)
                else redact_value(k, item) if isinstance(item, str)
                else item
                for item in v
            ]
        else:
            result[k] = redact_value(k, v)
    return result


def redact_json_str(json_str: str | None) -> str | None:
    """Redact a JSON string by parsing → redacting → re-serializing."""
    if not json_str:
        return json_str
    try:
        data = json.loads(json_str)
        if isinstance(data, dict):
            return json.dumps(redact_dict(data), ensure_ascii=False)
        if isinstance(data, str):
            return redact(data)
        return json_str
    except (json.JSONDecodeError, TypeError):
        return redact(json_str)
