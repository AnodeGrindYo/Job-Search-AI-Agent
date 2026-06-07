"""Resume content planning — structure only, no DOCX/PDF/LaTeX export.

Produces a structured ``resume_plan`` dict that downstream renderers (out of
scope for this slice) can turn into a document. Every bullet text proposed
here is run through :mod:`app.application_materials.claim_audit` before being
accepted — unsupported claims never make it into ``bullets``, they land in
``blocked_claims`` instead so the caller can see exactly what was rejected
and why.
"""

from __future__ import annotations

from typing import Any

from app.application_materials.claim_audit import (
    Claim,
    audit_claim,
    split_allowed_and_blocked,
)
from app.application_materials.evidence_store import EvidenceItem
from app.application_materials.job_analysis import JobAnalysis
from app.application_materials.matching import (
    DIRECT,
    EvidenceMatch,
    MATCH_LEVELS,
    TRANSFERABLE,
)
from app.application_materials.skill_packs import SkillPack

# CAR = Context-Action-Result. A bullet planned in CAR shape carries these
# three fields explicitly so the writer (or a future renderer) never has to
# guess which part is which.
_CAR_TEMPLATE = "{context} — {action}, {result}"


def _level_at_least(level: str, minimum: str) -> bool:
    return MATCH_LEVELS.index(level) <= MATCH_LEVELS.index(minimum)


def _bullet_text_for(evidence: EvidenceItem, requirement_text: str, *, car: bool) -> str:
    if car:
        return _CAR_TEMPLATE.format(
            context=requirement_text.strip().rstrip("."),
            action=evidence.statement.strip().rstrip("."),
            result="directly relevant to this requirement",
        )
    return evidence.statement


def _plan_bullets_from_matches(
    evidence_by_id: dict[str, EvidenceItem],
    matches: tuple[EvidenceMatch, ...],
    *,
    skill_pack: SkillPack,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], tuple[Claim, ...]]:
    bullets: list[dict[str, Any]] = []
    proposed_claims: list[Claim] = []
    keywords_used: list[str] = []

    for match in matches:
        if match.level == "GAP" or not match.supporting_evidence_ids:
            continue
        if not _level_at_least(match.level, skill_pack.min_match_level_for_bullet):
            continue

        evidence = evidence_by_id.get(match.supporting_evidence_ids[0])
        if evidence is None:
            continue

        text = _bullet_text_for(evidence, match.requirement_text, car=skill_pack.use_car_bullets)
        claim = audit_claim(text, tuple(evidence_by_id.values()), keyword=match.requirement_text)
        proposed_claims.append(claim)

        if claim.status in ("SUPPORTED", "INFERRED"):
            bullets.append(
                {
                    "text": text,
                    "requirement_id": match.requirement_id,
                    "match_level": match.level,
                    "confidence": match.confidence,
                    "evidence_ids": list(claim.supporting_evidence_ids),
                    "claim_status": claim.status,
                }
            )
            keywords_used.append(match.requirement_text)

    return bullets, [], tuple(proposed_claims)


def _plan_bullets_baseline(
    evidence_items: tuple[EvidenceItem, ...],
    *,
    limit: int = 8,
) -> tuple[list[dict[str, Any]], tuple[Claim, ...]]:
    bullets: list[dict[str, Any]] = []
    claims: list[Claim] = []
    for evidence in evidence_items[:limit]:
        claim = audit_claim(evidence.statement, evidence_items, keyword=None)
        claims.append(claim)
        if claim.status in ("SUPPORTED", "INFERRED"):
            bullets.append(
                {
                    "text": evidence.statement,
                    "requirement_id": None,
                    "match_level": DIRECT,
                    "confidence": 0.95,
                    "evidence_ids": list(claim.supporting_evidence_ids),
                    "claim_status": claim.status,
                }
            )
    return bullets, tuple(claims)


def _gap_narrative(matches: tuple[EvidenceMatch, ...]) -> list[dict[str, Any]]:
    notes: list[dict[str, Any]] = []
    for match in matches:
        if match.level in ("GAP", "WEAK"):
            notes.append(
                {
                    "requirement_id": match.requirement_id,
                    "requirement_text": match.requirement_text,
                    "level": match.level,
                    "note": match.note,
                }
            )
    return notes


def plan_resume(
    candidate_profile: dict[str, Any],
    job_analysis: JobAnalysis,
    evidence_items: tuple[EvidenceItem, ...],
    matches: tuple[EvidenceMatch, ...],
    skill_pack: SkillPack,
) -> dict[str, Any]:
    """Build a structured resume plan, gated entirely by the claim audit.

    Returns a dict with ``headline``, ``summary``, ``bullets``,
    ``ats_keywords`` (only present when the pack plans for ATS), ``gaps``
    (only present when the pack uses gap narratives), ``blocked_claims`` and
    ``proposed_claims`` (full audit trail, including rejected items).
    """
    headline = str(candidate_profile.get("headline") or "").strip()
    summary = str(candidate_profile.get("summary") or "").strip()
    evidence_by_id = {item.id: item for item in evidence_items}

    if skill_pack.use_evidence_matching:
        bullets, _, proposed_claims = _plan_bullets_from_matches(
            evidence_by_id, matches, skill_pack=skill_pack
        )
    else:
        bullets, proposed_claims = _plan_bullets_baseline(evidence_items)

    allowed_claims, blocked_claims = split_allowed_and_blocked(
        proposed_claims, allow_weak_inference=skill_pack.allow_weak_inference_in_gap_narrative
    )

    plan: dict[str, Any] = {
        "headline": headline,
        "summary": summary,
        "bullets": bullets,
        "proposed_claims": [claim.text for claim in proposed_claims],
        "blocked_claims": [
            {"text": claim.text, "status": claim.status} for claim in blocked_claims
        ],
    }

    if skill_pack.use_ats_keyword_planning:
        plan["ats_keywords"] = list(job_analysis.ats_keywords)

    if skill_pack.use_gap_narrative:
        plan["gaps"] = _gap_narrative(matches)

    return plan
