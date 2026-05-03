"""Follow-up escalator — EVO-0027-D.

Classifies received email replies using keyword matching (no ML).
Interview keywords take priority over rejection keywords.
Notification is console-only in EVO-0027 scope; UI notifications deferred to EVO-0057+.
"""
from __future__ import annotations

from dataclasses import dataclass


INTERVIEW_KEYWORDS: tuple[str, ...] = (
    "entretien",
    "interview",
    "rendez-vous",
    "visio",
    "meeting",
    "call",
)

REJECTION_KEYWORDS: tuple[str, ...] = (
    "ne donnons pas suite",
    "n'avons pas retenu",
    "sans suite",
    "regret",
)


@dataclass(frozen=True, slots=True)
class EscalationResult:
    application_id: int
    classification: str  # "interview" | "rejection" | "unknown"
    matched_keyword: str | None


def classify_response(subject: str, body: str) -> str:
    """Classify a received email reply via keyword matching.

    Interview keywords take priority over rejection keywords.

    Parameters
    ----------
    subject:
        Email subject line.
    body:
        Email body text.

    Returns
    -------
    str
        One of ``"interview"``, ``"rejection"``, or ``"unknown"``.
    """
    text = f"{subject} {body}".lower()
    for kw in INTERVIEW_KEYWORDS:
        if kw in text:
            return "interview"
    for kw in REJECTION_KEYWORDS:
        if kw in text:
            return "rejection"
    return "unknown"


def escalate(application_id: int, subject: str, body: str) -> EscalationResult:
    """Classify a reply and log the result to console.

    Parameters
    ----------
    application_id:
        The ID of the matched application.
    subject:
        Email subject line.
    body:
        Email body text.

    Returns
    -------
    EscalationResult
        Classification result with matched keyword.
    """
    text = f"{subject} {body}".lower()
    classification = "unknown"
    matched: str | None = None

    for kw in INTERVIEW_KEYWORDS:
        if kw in text:
            classification = "interview"
            matched = kw
            break

    if classification == "unknown":
        for kw in REJECTION_KEYWORDS:
            if kw in text:
                classification = "rejection"
                matched = kw
                break

    result = EscalationResult(
        application_id=application_id,
        classification=classification,
        matched_keyword=matched,
    )
    print(
        f"[RELANCE] application={application_id}"
        f" classification={classification}"
        + (f" keyword={matched!r}" if matched else "")
    )
    return result
