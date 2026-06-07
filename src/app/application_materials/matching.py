"""Evidence-to-requirement matching with confidence scoring.

Inspired by the "evidence-to-requirement matching" idea audited from the
Varun resume-tailoring skill pack, reimplemented natively and deterministically
(no external runtime dependency, no invented claims).

Each requirement is classified against the candidate's evidence as one of:

``DIRECT``
    A skill/keyword on the requirement is directly tagged on an evidence item.
``TRANSFERABLE``
    The requirement keyword is not directly tagged, but a related/adjacent
    skill family is present in the evidence (e.g. "service client" evidence
    transfers to a "relation client" requirement).
``ADJACENT``
    The evidence statement mentions the requirement keyword in passing
    (substring match in free text) without it being a tagged skill.
``WEAK``
    Only a generic category overlap exists (e.g. both are "experience"-type
    evidence in a related field) — too thin to cite directly.
``GAP``
    No supporting evidence at all was found for this requirement.
"""

from __future__ import annotations

from dataclasses import dataclass

from app.application_materials.evidence_store import EvidenceItem
from app.application_materials.job_analysis import JobRequirement

DIRECT = "DIRECT"
TRANSFERABLE = "TRANSFERABLE"
ADJACENT = "ADJACENT"
WEAK = "WEAK"
GAP = "GAP"

MATCH_LEVELS = (DIRECT, TRANSFERABLE, ADJACENT, WEAK, GAP)

# Confidence assigned per match level. Deterministic and inspectable —
# never invented at generation time, always derived from the match level.
_LEVEL_CONFIDENCE = {
    DIRECT: 0.95,
    TRANSFERABLE: 0.7,
    ADJACENT: 0.5,
    WEAK: 0.3,
    GAP: 0.0,
}

# Small, explicit transferable-skill-family map. Intentionally generic and
# multi-profession — covers customer-facing, manual, organizational and
# care-oriented families rather than privileging any one sector.
_TRANSFERABLE_FAMILIES: tuple[tuple[str, ...], ...] = (
    ("service client", "relation client", "accueil client", "customer support",
     "customer service", "service en salle", "accueil", "satisfaction client"),
    ("caisse", "encaissement", "gestion de caisse", "cash handling"),
    ("travail en équipe", "esprit d'équipe", "collaboration", "teamwork", "équipe"),
    ("organisation", "planning", "gestion du temps", "rigueur", "ponctualité",
     "fiabilité", "autonomie"),
    ("communication", "pédagogie", "accompagnement", "écoute", "patience",
     "soin relationnel"),
    ("sécurité", "hygiène", "respect des consignes", "règles de sécurité",
     "normes d'hygiène"),
    ("manutention", "port de charges", "travail physique", "chantier"),
    ("gestion administrative", "classement", "secrétariat", "accueil téléphonique",
     "traitement de courriers", "saisie de données"),
)


@dataclass(frozen=True)
class EvidenceMatch:
    """The match between one job requirement and the candidate's evidence."""

    requirement_id: str
    requirement_text: str
    level: str
    confidence: float
    supporting_evidence_ids: tuple[str, ...] = ()
    note: str | None = None


def _family_for(term: str) -> tuple[str, ...] | None:
    normalized = term.strip().lower()
    for family in _TRANSFERABLE_FAMILIES:
        if normalized in family:
            return family
    return None


def _direct_matches(keyword: str, evidence_items: tuple[EvidenceItem, ...]) -> tuple[EvidenceItem, ...]:
    """Evidence whose *tagged skills* directly cover ``keyword``.

    Job-offer keywords are extracted as single tokens while evidence skills
    are often multi-word phrases ("ticketing systems", "relation client"), so
    a same-family substring overlap on the tagged skill itself still counts
    as DIRECT — it is the same skill, just a different granularity. Genuinely
    different-but-related skill families are handled by ``_transferable_matches``.
    """
    normalized = keyword.strip().lower()
    if len(normalized) < 3:
        return ()
    return tuple(
        item
        for item in evidence_items
        if any(normalized == skill or normalized in skill or skill in normalized for skill in item.skills)
    )


def _transferable_matches(
    keyword: str,
    evidence_items: tuple[EvidenceItem, ...],
) -> tuple[EvidenceItem, ...]:
    family = _family_for(keyword)
    if not family:
        return ()
    matches: list[EvidenceItem] = []
    for item in evidence_items:
        if any(member in item.skills for member in family):
            matches.append(item)
    return tuple(matches)


def _adjacent_matches(keyword: str, evidence_items: tuple[EvidenceItem, ...]) -> tuple[EvidenceItem, ...]:
    normalized = keyword.strip().lower()
    return tuple(item for item in evidence_items if normalized in item.statement.lower())


def match_requirement(
    requirement: JobRequirement,
    evidence_items: tuple[EvidenceItem, ...],
) -> EvidenceMatch:
    """Classify how well ``evidence_items`` support a single requirement."""
    keywords = requirement.keywords or (requirement.text,)

    for keyword in keywords:
        direct = _direct_matches(keyword, evidence_items)
        if direct:
            return EvidenceMatch(
                requirement_id=requirement.id,
                requirement_text=requirement.text,
                level=DIRECT,
                confidence=_LEVEL_CONFIDENCE[DIRECT],
                supporting_evidence_ids=tuple(item.id for item in direct),
                note=f"Direct skill match on '{keyword}'.",
            )

    for keyword in keywords:
        transferable = _transferable_matches(keyword, evidence_items)
        if transferable:
            return EvidenceMatch(
                requirement_id=requirement.id,
                requirement_text=requirement.text,
                level=TRANSFERABLE,
                confidence=_LEVEL_CONFIDENCE[TRANSFERABLE],
                supporting_evidence_ids=tuple(item.id for item in transferable),
                note=f"Transferable skill family covers '{keyword}'.",
            )

    for keyword in keywords:
        adjacent = _adjacent_matches(keyword, evidence_items)
        if adjacent:
            return EvidenceMatch(
                requirement_id=requirement.id,
                requirement_text=requirement.text,
                level=ADJACENT,
                confidence=_LEVEL_CONFIDENCE[ADJACENT],
                supporting_evidence_ids=tuple(item.id for item in adjacent),
                note=f"'{keyword}' appears in evidence narrative only.",
            )

    if evidence_items:
        return EvidenceMatch(
            requirement_id=requirement.id,
            requirement_text=requirement.text,
            level=WEAK,
            confidence=_LEVEL_CONFIDENCE[WEAK],
            supporting_evidence_ids=(evidence_items[0].id,),
            note="Only generic evidence overlap — too thin to cite directly.",
        )

    return EvidenceMatch(
        requirement_id=requirement.id,
        requirement_text=requirement.text,
        level=GAP,
        confidence=_LEVEL_CONFIDENCE[GAP],
        supporting_evidence_ids=(),
        note="No supporting evidence found — this is a genuine gap.",
    )


def match_all(
    requirements: tuple[JobRequirement, ...],
    evidence_items: tuple[EvidenceItem, ...],
) -> tuple[EvidenceMatch, ...]:
    """Match every requirement against the candidate's evidence."""
    return tuple(match_requirement(requirement, evidence_items) for requirement in requirements)


def gaps_in(matches: tuple[EvidenceMatch, ...]) -> tuple[EvidenceMatch, ...]:
    """Return the matches classified as genuine gaps (no evidence at all)."""
    return tuple(match for match in matches if match.level == GAP)


def coverage_ratio(matches: tuple[EvidenceMatch, ...]) -> float:
    """Share of requirements that have at least WEAK supporting evidence."""
    if not matches:
        return 0.0
    covered = sum(1 for match in matches if match.level != GAP)
    return covered / len(matches)
