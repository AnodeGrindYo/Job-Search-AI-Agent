"""Claim-to-evidence audit — the no-invented-claims gate.

Every statement that a planner wants to put in a CV or cover letter must be
classified against the candidate's evidence before it is allowed into a final
document. This is the single mandatory gate shared by every skill pack —
skill packs may differ in *how* they plan content, but none of them may
bypass this audit.

Classification:

``SUPPORTED``
    Directly grounded in one piece of evidence (e.g. the claim text overlaps
    a tagged skill or the evidence statement itself).
``INFERRED``
    A reasonable combination of two or more evidence items supports the claim
    even though no single item states it outright.
``WEAK_INFERENCE``
    Thin, single-item, loosely-related support. Allowed to be *surfaced* (e.g.
    in a gap narrative) but never used as a CV/letter bullet unless the caller
    explicitly opts in.
``UNSUPPORTED``
    No grounding at all. Forbidden in final documents — always blocked.
"""

from __future__ import annotations

from dataclasses import dataclass

from app.application_materials.evidence_store import EvidenceItem, find_supporting_evidence

SUPPORTED = "SUPPORTED"
INFERRED = "INFERRED"
WEAK_INFERENCE = "WEAK_INFERENCE"
UNSUPPORTED = "UNSUPPORTED"

CLAIM_STATUSES = (SUPPORTED, INFERRED, WEAK_INFERENCE, UNSUPPORTED)

# Statuses allowed to reach a final CV/cover-letter document. WEAK_INFERENCE
# is intentionally excluded by default — see ``allow_weak_inference``.
_DEFAULT_ALLOWED_IN_FINAL = frozenset({SUPPORTED, INFERRED})


@dataclass(frozen=True)
class Claim:
    """A single statement proposed for inclusion in a CV/cover letter."""

    text: str
    status: str
    supporting_evidence_ids: tuple[str, ...] = ()
    keyword: str | None = None


def audit_claim(
    claim_text: str,
    evidence_items: tuple[EvidenceItem, ...],
    *,
    keyword: str | None = None,
) -> Claim:
    """Classify a single proposed claim against the candidate's evidence.

    ``keyword`` narrows the lookup to a specific skill/requirement term when
    the planner already knows which keyword the claim is meant to support
    (recommended — broad free-text claims are harder to ground and tend to
    degrade to WEAK_INFERENCE/UNSUPPORTED).
    """
    text = claim_text.strip()
    if not text:
        return Claim(text=text, status=UNSUPPORTED, keyword=keyword)

    lookup_term = (keyword or text).strip()
    direct = find_supporting_evidence(lookup_term, evidence_items)
    if direct:
        status = SUPPORTED if len(direct) == 1 else INFERRED
        return Claim(
            text=text,
            status=status,
            supporting_evidence_ids=tuple(item.id for item in direct),
            keyword=keyword,
        )

    # Fall back to scanning the raw claim text for any evidence overlap —
    # catches claims phrased differently from the keyword used to generate them.
    loose_matches: list[EvidenceItem] = []
    lowered_text = text.lower()
    for item in evidence_items:
        if any(skill in lowered_text for skill in item.skills) or any(
            word in item.statement.lower() for word in lowered_text.split() if len(word) > 4
        ):
            loose_matches.append(item)

    if len(loose_matches) >= 2:
        return Claim(
            text=text,
            status=INFERRED,
            supporting_evidence_ids=tuple(item.id for item in loose_matches),
            keyword=keyword,
        )
    if len(loose_matches) == 1:
        return Claim(
            text=text,
            status=WEAK_INFERENCE,
            supporting_evidence_ids=(loose_matches[0].id,),
            keyword=keyword,
        )

    return Claim(text=text, status=UNSUPPORTED, keyword=keyword)


def audit_claims(
    claim_texts: list[str],
    evidence_items: tuple[EvidenceItem, ...],
    *,
    keywords: list[str | None] | None = None,
) -> tuple[Claim, ...]:
    """Audit a batch of proposed claims, in order."""
    resolved_keywords = keywords or [None] * len(claim_texts)
    return tuple(
        audit_claim(text, evidence_items, keyword=keyword)
        for text, keyword in zip(claim_texts, resolved_keywords)
    )


def split_allowed_and_blocked(
    claims: tuple[Claim, ...],
    *,
    allow_weak_inference: bool = False,
) -> tuple[tuple[Claim, ...], tuple[Claim, ...]]:
    """Split audited claims into (allowed-in-final, blocked) sets.

    UNSUPPORTED is always blocked. WEAK_INFERENCE is blocked unless the
    caller explicitly opts in via ``allow_weak_inference`` — final document
    planners must never do this implicitly.
    """
    allowed_statuses = set(_DEFAULT_ALLOWED_IN_FINAL)
    if allow_weak_inference:
        allowed_statuses.add(WEAK_INFERENCE)

    allowed: list[Claim] = []
    blocked: list[Claim] = []
    for claim in claims:
        (allowed if claim.status in allowed_statuses else blocked).append(claim)
    return tuple(allowed), tuple(blocked)


def supported_claim_ratio(claims: tuple[Claim, ...]) -> float:
    """Share of audited claims classified SUPPORTED or INFERRED."""
    if not claims:
        return 0.0
    grounded = sum(1 for claim in claims if claim.status in _DEFAULT_ALLOWED_IN_FINAL)
    return grounded / len(claims)


def claim_audit_to_dicts(claims: tuple[Claim, ...]) -> list[dict[str, object]]:
    """Serialize claims to plain dicts for the structured A/B result payload."""
    return [
        {
            "text": claim.text,
            "status": claim.status,
            "supporting_evidence_ids": list(claim.supporting_evidence_ids),
            "keyword": claim.keyword,
        }
        for claim in claims
    ]
