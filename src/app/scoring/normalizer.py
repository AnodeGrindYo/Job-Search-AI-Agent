"""Deterministic text normalization helpers for job opening fields."""

from __future__ import annotations

import re


# ---------------------------------------------------------------------------
# Title normalization
# ---------------------------------------------------------------------------

_TITLE_SUBS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"\s*[HFX]\s*/\s*[HFX]\b", re.IGNORECASE), ""),
    (re.compile(r"\s*\(H/F\)", re.IGNORECASE), ""),
    (re.compile(r"\s*\(F/H\)", re.IGNORECASE), ""),
    (re.compile(r"\s+", re.IGNORECASE), " "),
]

_SENIORITY_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"\b(senior|sr\.?)\b", re.IGNORECASE), "senior"),
    (re.compile(r"\b(lead|tech lead|principal)\b", re.IGNORECASE), "lead"),
    (re.compile(r"\b(junior|jr\.?|débutant)\b", re.IGNORECASE), "junior"),
    (re.compile(r"\b(mid[- ]?level|confirmé|expérimenté)\b", re.IGNORECASE), "mid"),
    (re.compile(r"\b(staff)\b", re.IGNORECASE), "staff"),
]


def normalize_title(raw_title: str) -> str:
    """Return a cleaned job title stripped of gender markers and extra whitespace."""
    result = raw_title
    for pattern, replacement in _TITLE_SUBS:
        result = pattern.sub(replacement, result)
    # Remove any empty parentheses left after gender marker removal
    result = re.sub(r"\(\s*\)", "", result)
    return result.strip()


def infer_seniority(raw_title: str) -> str | None:
    """Return a canonical seniority label inferred from the job title, or None."""
    for pattern, label in _SENIORITY_PATTERNS:
        if pattern.search(raw_title):
            return label
    return None


# ---------------------------------------------------------------------------
# Location normalization
# ---------------------------------------------------------------------------

_TOULOUSE_PATTERN = re.compile(r"\btoulouse\b", re.IGNORECASE)
_PARIS_PATTERN = re.compile(r"\bparis\b", re.IGNORECASE)
_LYON_PATTERN = re.compile(r"\blyon\b", re.IGNORECASE)
_BORDEAUX_PATTERN = re.compile(r"\bbordeaux\b", re.IGNORECASE)
_REMOTE_PATTERN = re.compile(
    r"\b(remote|full[- ]?remote|télétravail|teletravail|distanciel)\b",
    re.IGNORECASE,
)
_HYBRID_PATTERN = re.compile(
    r"\b(hybrid|hybride|partiel|partial[- ]?remote)\b",
    re.IGNORECASE,
)


def normalize_location(raw_location: str | None) -> str | None:
    """Return a simplified city/region label or None when absent."""
    if not raw_location:
        return None
    text = raw_location.strip()
    if _TOULOUSE_PATTERN.search(text):
        return "Toulouse"
    if _PARIS_PATTERN.search(text):
        return "Paris"
    if _LYON_PATTERN.search(text):
        return "Lyon"
    if _BORDEAUX_PATTERN.search(text):
        return "Bordeaux"
    if _REMOTE_PATTERN.search(text):
        return "Remote"
    # Fallback: return the first comma-separated token, capitalized
    first_token = text.split(",")[0].strip()
    return first_token.title() if first_token else None


def infer_remote_type(
    raw_title: str,
    raw_location: str | None,
) -> str | None:
    """Return 'full', 'hybrid', or 'onsite' inferred from title + location signals."""
    combined = f"{raw_title} {raw_location or ''}"
    if _REMOTE_PATTERN.search(combined):
        return "full"
    if _HYBRID_PATTERN.search(combined):
        return "hybrid"
    if raw_location and not _REMOTE_PATTERN.search(raw_location):
        return "onsite"
    return None
