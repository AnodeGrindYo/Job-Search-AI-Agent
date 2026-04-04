"""Deterministic relevance scoring for raw job opening data.

Returns a (score, reasons, rejections) triple where:
  score      -- float in [0.0, 1.0]
  reasons    -- list of human-readable strings explaining positive signals
  rejections -- list of human-readable strings explaining negative signals
"""

from __future__ import annotations

import re

from app.scoring.normalizer import infer_remote_type


# ---------------------------------------------------------------------------
# Keyword lists – deterministic, editable in one place
# ---------------------------------------------------------------------------

_POSITIVE_TITLE_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"\b(python)\b", re.IGNORECASE), "Python developer"),
    (re.compile(r"\b(data\s+engineer|data engineer)\b", re.IGNORECASE), "Data Engineer"),
    (re.compile(r"\b(data\s+scientist|data scientist)\b", re.IGNORECASE), "Data Scientist"),
    (re.compile(r"\b(machine\s+learning|ML\s+engineer)\b", re.IGNORECASE), "ML Engineer"),
    (re.compile(r"\b(backend|back[- ]end)\b", re.IGNORECASE), "Backend"),
    (re.compile(r"\b(fullstack|full[- ]stack)\b", re.IGNORECASE), "Full-stack"),
    (re.compile(r"\b(devops|platform\s+engineer|SRE)\b", re.IGNORECASE), "DevOps/Platform"),
    (re.compile(r"\b(software\s+engineer|développeur|developpeur)\b", re.IGNORECASE), "Software Engineer"),
    (re.compile(r"\b(architect[e]?)\b", re.IGNORECASE), "Architect"),
]

_NEGATIVE_TITLE_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"\b(commercial|sales|account\s+manager)\b", re.IGNORECASE), "Sales role"),
    (re.compile(r"\b(comptable|finance|comptabilité|accounting)\b", re.IGNORECASE), "Finance role"),
    (re.compile(r"\b(RH|ressources\s+humaines|HR\b|recruteur)\b", re.IGNORECASE), "HR role"),
    (re.compile(r"\b(marketing|SEO|SEA|growth)\b", re.IGNORECASE), "Marketing role"),
    (re.compile(r"\b(designer|UX|UI\b|graphiste)\b", re.IGNORECASE), "Design role (non-dev)"),
    (re.compile(r"\b(chef\s+de\s+projet|project\s+manager|PO\b|product\s+owner)\b", re.IGNORECASE), "PM/PO role"),
    (re.compile(r"\b(support|helpdesk|technicien|hotline)\b", re.IGNORECASE), "Support/Helpdesk role"),
    (re.compile(r"\b(stagiaire|stage\b|alternant|alternance|apprenti)\b", re.IGNORECASE), "Internship/Apprenticeship"),
]

_POSITIVE_LOCATION_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"\btoulouse\b", re.IGNORECASE), "Toulouse location"),
    (re.compile(r"\b(full[- ]?remote|remote\s+ok|100\s*%\s*remote|télétravail\s+complet)\b", re.IGNORECASE), "Full remote"),
]

_NEGATIVE_LOCATION_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"\b(non[- ]?remote|présentiel\s+obligatoire|no\s+remote)\b", re.IGNORECASE), "No remote"),
]

# Toulouse metropolitan area – used to reject onsite jobs outside this zone
_TOULOUSE_AREA_PATTERN = re.compile(
    r"\b(toulouse|labège|labege|balma|blagnac|colomiers|ramonville"
    r"|tournefeuille|cugnaux|basso\s*cambo|castanet|saint[- ]orens"
    r"|aucamville|fenouillet|l['\u2019]union|launaguet|muret|portet"
    r"|haute[- ]garonne|occitanie|31\d{3})\b",
    re.IGNORECASE,
)

# Score weights
_WEIGHT_POSITIVE_TITLE = 0.35
_WEIGHT_POSITIVE_LOCATION = 0.20
_WEIGHT_NO_REJECTION = 0.45  # awarded when no rejection signal fires


def score_job_opening(
    raw_title: str,
    raw_location: str | None,
) -> tuple[float, list[str], list[str]]:
    """Return (relevance_score, reasons, rejections) for a job opening.

    All inputs are treated as read-only text; no DB access.
    """
    reasons: list[str] = []
    rejections: list[str] = []

    location_text = raw_location or ""
    combined = f"{raw_title} {location_text}"

    # --- negative title signals -------------------------------------------
    for pattern, label in _NEGATIVE_TITLE_PATTERNS:
        if pattern.search(raw_title):
            rejections.append(label)

    # --- positive title signals -------------------------------------------
    title_hits: list[str] = []
    for pattern, label in _POSITIVE_TITLE_PATTERNS:
        if pattern.search(raw_title):
            title_hits.append(label)
    reasons.extend(title_hits)

    # --- positive location signals ----------------------------------------
    location_hits: list[str] = []
    for pattern, label in _POSITIVE_LOCATION_PATTERNS:
        if pattern.search(combined):
            location_hits.append(label)
    reasons.extend(location_hits)

    # --- negative location signals ----------------------------------------
    for pattern, label in _NEGATIVE_LOCATION_PATTERNS:
        if pattern.search(combined):
            rejections.append(label)

    # --- location relevance: onsite/hybrid must be Toulouse area ----------
    remote_type = infer_remote_type(raw_title, location_text)
    if remote_type != "full" and location_text:
        if not _TOULOUSE_AREA_PATTERN.search(location_text):
            rejections.append("Onsite/hybrid outside Toulouse area")

    # --- score calculation -----------------------------------------------
    if rejections:
        # Any rejection hard-caps at low score
        score = 0.05 * len(title_hits)  # tiny residual for partial credit
        score = min(score, 0.25)
    else:
        title_score = _WEIGHT_POSITIVE_TITLE if title_hits else 0.0
        location_score = _WEIGHT_POSITIVE_LOCATION if location_hits else 0.0
        base_score = _WEIGHT_NO_REJECTION + title_score + location_score
        # Clamp to [0, 1]
        score = min(max(base_score, 0.0), 1.0)

    return round(score, 4), reasons, rejections
