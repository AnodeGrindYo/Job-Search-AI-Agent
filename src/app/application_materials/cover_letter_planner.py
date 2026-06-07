"""Cover-letter content planning — structure only, no rendering/export.

Like the resume planner, every paragraph claim proposed here goes through the
claim audit before being accepted. Skill packs that enable
``handle_special_cases`` add explicit narrative notes for career change,
employment gaps, underqualification and overqualification — these notes never
invent facts, they only frame existing (audited) evidence honestly.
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
from app.application_materials.matching import EvidenceMatch, gaps_in
from app.application_materials.skill_packs import SkillPack

_GENERIC_PHRASES = (
    "passionate about",
    "team player",
    "hard worker",
    "go-getter",
    "results-driven",
    "fast learner",
    "self-starter",
    "passionné par",
    "esprit d'équipe et de challenge",
    "force de proposition",
)


def _opening_paragraph(candidate_profile: dict[str, Any], job_analysis: JobAnalysis) -> str:
    role = job_analysis.title or "ce poste"
    company = job_analysis.company or "votre entreprise"
    name = str(candidate_profile.get("display_name") or "").strip() or "Le candidat"
    return f"{name} souhaite candidater au poste de {role} chez {company}."


def _body_paragraphs_baseline(
    evidence_items: tuple[EvidenceItem, ...],
    *,
    max_paragraphs: int = 3,
) -> tuple[list[str], tuple[Claim, ...]]:
    """Minimal baseline body: verbatim evidence statements, no job-requirement linkage.

    Mirrors the resume planner's baseline behavior — baseline never performs
    evidence-to-requirement matching, so it has no job-specific narrative to
    build on, only the candidate's own evidence.
    """
    paragraphs: list[str] = []
    claims: list[Claim] = []
    for evidence in evidence_items[:max_paragraphs]:
        text = f"{evidence.statement.rstrip('.')}."
        claim = audit_claim(text, evidence_items, keyword=None)
        claims.append(claim)
        if claim.status in ("SUPPORTED", "INFERRED"):
            paragraphs.append(text)
    return paragraphs, tuple(claims)


def _body_paragraphs_matched(
    matches: tuple[EvidenceMatch, ...],
    evidence_by_id: dict[str, EvidenceItem],
    *,
    max_paragraphs: int = 3,
) -> tuple[list[str], tuple[Claim, ...]]:
    """Job-aware body: links each paragraph explicitly to a matched requirement."""
    paragraphs: list[str] = []
    claims: list[Claim] = []
    for match in matches:
        if len(paragraphs) >= max_paragraphs:
            break
        if match.level in ("GAP",) or not match.supporting_evidence_ids:
            continue
        evidence = evidence_by_id.get(match.supporting_evidence_ids[0])
        if evidence is None:
            continue
        text = (
            f"En lien avec « {match.requirement_text} », {evidence.statement.rstrip('.').lower()}."
        )
        claim = audit_claim(text, tuple(evidence_by_id.values()), keyword=match.requirement_text)
        claims.append(claim)
        if claim.status in ("SUPPORTED", "INFERRED"):
            paragraphs.append(text)
    return paragraphs, tuple(claims)


def _body_paragraphs(
    matches: tuple[EvidenceMatch, ...],
    evidence_by_id: dict[str, EvidenceItem],
    *,
    skill_pack: SkillPack,
    max_paragraphs: int = 3,
) -> tuple[list[str], tuple[Claim, ...]]:
    """Dispatch on ``use_evidence_matching`` — baseline never references job requirements."""
    if skill_pack.use_evidence_matching:
        return _body_paragraphs_matched(matches, evidence_by_id, max_paragraphs=max_paragraphs)
    return _body_paragraphs_baseline(tuple(evidence_by_id.values()), max_paragraphs=max_paragraphs)


def _generic_phrase_count(paragraphs: list[str]) -> int:
    lowered = " ".join(paragraphs).lower()
    return sum(1 for phrase in _GENERIC_PHRASES if phrase in lowered)


def _special_case_notes(
    candidate_profile: dict[str, Any],
    job_analysis: JobAnalysis,
    matches: tuple[EvidenceMatch, ...],
) -> list[dict[str, str]]:
    notes: list[dict[str, str]] = []

    constraints = candidate_profile.get("constraints")
    if isinstance(constraints, (list, tuple)) and any(
        "reconversion" in str(item).lower() or "transition" in str(item).lower()
        for item in constraints
    ):
        notes.append(
            {
                "case": "career_change",
                "guidance": (
                    "Frame prior-role evidence as transferable strengths for the "
                    "target role rather than apologizing for the change of direction."
                ),
            }
        )

    experiences = candidate_profile.get("experiences")
    if isinstance(experiences, (list, tuple)) and len(experiences) <= 1:
        notes.append(
            {
                "case": "employment_gap_or_limited_history",
                "guidance": (
                    "Lead with concrete, audited evidence (projects, training, "
                    "volunteering) instead of years of tenure; do not invent dates."
                ),
            }
        )

    gap_count = len(gaps_in(matches))
    if matches and gap_count >= max(1, len(matches) // 2):
        notes.append(
            {
                "case": "underqualification",
                "guidance": (
                    "Acknowledge the gap honestly, point to the closest transferable "
                    "evidence, and express a concrete learning plan — never claim the "
                    "missing skill outright."
                ),
            }
        )

    if not gaps_in(matches) and matches and len(matches) <= 2:
        notes.append(
            {
                "case": "overqualification",
                "guidance": (
                    "Make the motivation for this specific role explicit (location, "
                    "team, mission) so the application doesn't read as a fallback."
                ),
            }
        )

    return notes


def plan_cover_letter(
    candidate_profile: dict[str, Any],
    job_analysis: JobAnalysis,
    evidence_items: tuple[EvidenceItem, ...],
    matches: tuple[EvidenceMatch, ...],
    skill_pack: SkillPack,
) -> dict[str, Any]:
    """Build a structured cover-letter plan, gated by the claim audit."""
    evidence_by_id = {item.id: item for item in evidence_items}

    opening = _opening_paragraph(candidate_profile, job_analysis)
    body_paragraphs, proposed_claims = _body_paragraphs(matches, evidence_by_id, skill_pack=skill_pack)

    allowed_claims, blocked_claims = split_allowed_and_blocked(proposed_claims)

    plan: dict[str, Any] = {
        "opening": opening,
        "body_paragraphs": body_paragraphs,
        "closing": "Disponible pour échanger à votre convenance.",
        "proposed_claims": [claim.text for claim in proposed_claims],
        "blocked_claims": [
            {"text": claim.text, "status": claim.status} for claim in blocked_claims
        ],
    }

    if skill_pack.use_anti_generic_rules:
        plan["generic_phrase_count"] = _generic_phrase_count([opening, *body_paragraphs])

    if skill_pack.use_company_strategy:
        plan["company_strategy"] = {
            "company": job_analysis.company,
            "focus_keywords": list(job_analysis.ats_keywords[:8]),
            "note": (
                "Reference concrete, sourced facts about the company when available; "
                "never invent company details that are not in the job offer/evidence."
            ),
        }

    if skill_pack.handle_special_cases:
        plan["special_case_notes"] = _special_case_notes(candidate_profile, job_analysis, matches)

    return plan
