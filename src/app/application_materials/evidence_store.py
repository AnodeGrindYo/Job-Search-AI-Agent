"""Generic evidence model for application-materials generation.

An ``EvidenceItem`` is a single fact about the candidate that can be cited to
support a claim in a CV or cover letter (a past job, a project, a training, a
volunteering stint, ...). Evidence is the only thing a claim may be grounded
in — see :mod:`app.application_materials.claim_audit`.

This module is intentionally provider-neutral and profession-neutral: it
makes no assumption about the candidate's sector, location, or seniority.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

EVIDENCE_CATEGORIES = frozenset(
    {
        "experience",
        "education",
        "project",
        "training",
        "volunteering",
        "other",
    }
)


@dataclass(frozen=True)
class EvidenceItem:
    """A single, citable fact about a candidate.

    ``statement`` is the factual description (what actually happened).
    ``skills`` are the lowercase skill/keyword tags this evidence supports.
    ``category`` classifies the kind of evidence (see ``EVIDENCE_CATEGORIES``).
    """

    id: str
    statement: str
    skills: tuple[str, ...] = ()
    category: str = "experience"
    source: str | None = None

    def matches_keyword(self, keyword: str) -> bool:
        """Return True when this evidence plausibly supports ``keyword``.

        Matching is intentionally simple and local (substring on normalized
        skills/statement) so the engine stays deterministic and inspectable.
        """
        normalized = keyword.strip().lower()
        if not normalized:
            return False
        if any(normalized == skill or normalized in skill or skill in normalized for skill in self.skills):
            return True
        return normalized in self.statement.lower()


def _normalize_skills(value: Any) -> tuple[str, ...]:
    if value is None:
        return ()
    if isinstance(value, str):
        return (value.strip().lower(),) if value.strip() else ()
    if isinstance(value, (list, tuple)):
        seen: list[str] = []
        for item in value:
            text = str(item).strip().lower()
            if text and text not in seen:
                seen.append(text)
        return tuple(seen)
    return ()


def evidence_item_from_dict(raw: dict[str, Any]) -> EvidenceItem:
    """Build an :class:`EvidenceItem` from a raw dict (fixture or API payload)."""
    category = str(raw.get("category") or "experience").strip().lower()
    if category not in EVIDENCE_CATEGORIES:
        category = "other"
    return EvidenceItem(
        id=str(raw.get("id") or "").strip(),
        statement=str(raw.get("statement") or "").strip(),
        skills=_normalize_skills(raw.get("skills")),
        category=category,
        source=(str(raw.get("source")).strip() if raw.get("source") else None),
    )


def evidence_items_from_list(raw_items: list[dict[str, Any]] | None) -> tuple[EvidenceItem, ...]:
    """Build a tuple of :class:`EvidenceItem` from a list of raw dicts.

    Items missing an ``id`` or ``statement`` are skipped — evidence without a
    factual statement cannot ground any claim.
    """
    if not raw_items:
        return ()
    items: list[EvidenceItem] = []
    for raw in raw_items:
        if not isinstance(raw, dict):
            continue
        item = evidence_item_from_dict(raw)
        if item.id and item.statement:
            items.append(item)
    return tuple(items)


def find_supporting_evidence(
    keyword: str,
    evidence_items: tuple[EvidenceItem, ...],
) -> tuple[EvidenceItem, ...]:
    """Return the evidence items that plausibly support ``keyword``."""
    return tuple(item for item in evidence_items if item.matches_keyword(keyword))
