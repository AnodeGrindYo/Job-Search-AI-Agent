"""Internal application-materials skill packs.

A "skill pack" is a named bundle of *planning behaviors* that the resume and
cover-letter planners apply on top of the shared, mandatory matching and
claim-audit machinery. Skill packs never bypass the claim audit — they only
change how aggressively evidence is matched and how the narrative is shaped.

These packs are FastJobCrawler-native reinterpretations of ideas audited from
external Claude/job-application skills (see INIT-0154-F tracking item for the
attribution). No external repository code or runtime is imported — every
behavior here is implemented locally and deterministically.
"""

from __future__ import annotations

from dataclasses import dataclass

BASELINE = "baseline"
VARUN_MATCHING = "varun_matching"
ZEYAD_WORKFLOW = "zeyad_workflow"
JEZWEB_WRITER = "jezweb_writer"
COMBINED_V1 = "combined_v1"

SKILL_PACK_IDS = (BASELINE, VARUN_MATCHING, ZEYAD_WORKFLOW, JEZWEB_WRITER, COMBINED_V1)


@dataclass(frozen=True)
class SkillPack:
    """Declarative bundle of planning behaviors.

    Flags are intentionally explicit booleans rather than a free-form config
    blob — every behavior toggle here must be inspectable and testable on its
    own. ``min_match_level_for_bullet`` gates which evidence-match levels are
    strong enough to become resume bullets (weaker levels still feed gap
    narratives, never silent omissions).
    """

    id: str
    name: str
    description: str
    use_evidence_matching: bool = False
    use_ats_keyword_planning: bool = False
    use_gap_narrative: bool = False
    use_company_strategy: bool = False
    use_car_bullets: bool = False
    use_anti_generic_rules: bool = False
    handle_special_cases: bool = False
    allow_weak_inference_in_gap_narrative: bool = True
    min_match_level_for_bullet: str = "ADJACENT"


_PACKS: dict[str, SkillPack] = {
    BASELINE: SkillPack(
        id=BASELINE,
        name="Baseline",
        description=(
            "Minimal current-style planning: evidence is listed close to "
            "verbatim, no advanced matching, classification, or ATS tuning. "
            "Still runs every claim through the mandatory audit — baseline "
            "is 'simple', never 'unsafe'."
        ),
        use_evidence_matching=False,
        use_ats_keyword_planning=False,
        use_gap_narrative=False,
        use_company_strategy=False,
        use_car_bullets=False,
        use_anti_generic_rules=False,
        handle_special_cases=False,
        min_match_level_for_bullet="DIRECT",
    ),
    VARUN_MATCHING: SkillPack(
        id=VARUN_MATCHING,
        name="Evidence-to-requirement matching",
        description=(
            "Classifies every job requirement against the candidate's "
            "evidence as DIRECT/TRANSFERABLE/ADJACENT/WEAK/GAP with an "
            "explicit confidence score, and surfaces detected gaps. "
            "Inspired by the audited Varun resume-tailoring skill's "
            "matching/confidence/gap-detection ideas — reimplemented "
            "natively, no batch-tailoring runtime imported."
        ),
        use_evidence_matching=True,
        use_ats_keyword_planning=False,
        use_gap_narrative=True,
        use_company_strategy=False,
        use_car_bullets=False,
        use_anti_generic_rules=False,
        handle_special_cases=False,
        min_match_level_for_bullet="TRANSFERABLE",
    ),
    ZEYAD_WORKFLOW: SkillPack(
        id=ZEYAD_WORKFLOW,
        name="Application workflow planning",
        description=(
            "Adds ATS keyword-coverage planning, gap narratives, and a "
            "lightweight company-specific application strategy section. "
            "Inspired by the audited Zeyad job-application-assistant "
            "workflow structure (resume/letter/ATS/research/strategy) — "
            "reimplemented as planning metadata, not a multi-agent runtime."
        ),
        use_evidence_matching=True,
        use_ats_keyword_planning=True,
        use_gap_narrative=True,
        use_company_strategy=True,
        use_car_bullets=False,
        use_anti_generic_rules=False,
        handle_special_cases=False,
        min_match_level_for_bullet="TRANSFERABLE",
    ),
    JEZWEB_WRITER: SkillPack(
        id=JEZWEB_WRITER,
        name="Universal writing-quality rules",
        description=(
            "Applies CAR-style (Context-Action-Result) bullet shaping, "
            "ATS-friendly structure, anti-generic-phrase rules, and special "
            "case handling for career change / employment gaps / "
            "underqualification / overqualification. Inspired by the "
            "audited Jezweb resume-cover-letter universal writing-quality "
            "guidance — reimplemented as local planning rules."
        ),
        use_evidence_matching=False,
        use_ats_keyword_planning=False,
        use_gap_narrative=True,
        use_company_strategy=False,
        use_car_bullets=True,
        use_anti_generic_rules=True,
        handle_special_cases=True,
        min_match_level_for_bullet="ADJACENT",
    ),
    COMBINED_V1: SkillPack(
        id=COMBINED_V1,
        name="Combined v1 (matching + workflow + writing)",
        description=(
            "Combines varun_matching + zeyad_workflow + jezweb_writer: "
            "evidence matching with confidence and gap detection, ATS "
            "keyword and company-strategy planning, and CAR-style "
            "anti-generic writing with special-case handling. The candidate "
            "for product use once the A/B evaluation against baseline is "
            "validated on real usage data."
        ),
        use_evidence_matching=True,
        use_ats_keyword_planning=True,
        use_gap_narrative=True,
        use_company_strategy=True,
        use_car_bullets=True,
        use_anti_generic_rules=True,
        handle_special_cases=True,
        min_match_level_for_bullet="TRANSFERABLE",
    ),
}


class UnknownSkillPackError(ValueError):
    """Raised when an unknown ``skill_pack_id`` is requested."""


def get_skill_pack(skill_pack_id: str | None) -> SkillPack:
    """Look up a skill pack by id, defaulting to ``baseline`` when ``None``."""
    if skill_pack_id is None:
        return _PACKS[BASELINE]
    normalized = skill_pack_id.strip().lower()
    pack = _PACKS.get(normalized)
    if pack is None:
        raise UnknownSkillPackError(f"unknown skill_pack_id: {skill_pack_id!r}")
    return pack


def list_skill_packs() -> tuple[SkillPack, ...]:
    """Return all registered skill packs in stable declaration order."""
    return tuple(_PACKS[pack_id] for pack_id in SKILL_PACK_IDS)
