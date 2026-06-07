"""Top-level application-materials interface and baseline-vs-skill-pack A/B evaluation.

This is the single entry point future UI/API/CLI surfaces should call:
``generate_application_materials``. It wires job analysis, evidence matching,
claim auditing, and the resume/cover-letter planners together under a chosen
mode, and returns a structured, inspectable result.

``compare_application_materials_runs`` then compares two such results (e.g. a
baseline run against a skill-pack run) on a fixed set of metrics so the
product can decide, on real usage data, whether a skill pack is worth
defaulting to.

Provider independence: nothing here makes a network or LLM call. ``llm_fn``,
when given, is invoked exactly once for a clearly-labeled tone note that is
*never* treated as a claim (kept out of bullets/paragraphs/claim audit) —
callers may wire it to any LLM provider, or leave it ``None`` for a fully
deterministic run (the default, and what every test uses).
"""

from __future__ import annotations

from typing import Any, Callable

from app.application_materials.claim_audit import claim_audit_to_dicts
from app.application_materials.cover_letter_planner import plan_cover_letter
from app.application_materials.evidence_store import EvidenceItem, evidence_items_from_list
from app.application_materials.job_analysis import analyze_job_offer
from app.application_materials.matching import coverage_ratio, gaps_in, match_all
from app.application_materials.resume_planner import plan_resume
from app.application_materials.skill_packs import BASELINE, SkillPack, get_skill_pack

MODE_BASELINE = "baseline"
MODE_SKILL_PACK = "skill_pack"
SUPPORTED_MODES = (MODE_BASELINE, MODE_SKILL_PACK)

LlmFn = Callable[[str], str]


class ApplicationMaterialsError(ValueError):
    """Base error for invalid application-materials generation requests."""


def _default_llm_fn(_prompt: str) -> str:
    """Deterministic no-op — keeps generation fully local when no provider is wired."""
    return ""


def _resolve_skill_pack(mode: str, skill_pack_id: str | None) -> SkillPack:
    if mode == MODE_BASELINE:
        return get_skill_pack(BASELINE)
    if mode == MODE_SKILL_PACK:
        if not skill_pack_id:
            raise ApplicationMaterialsError(
                "skill_pack_id is required when mode='skill_pack'"
            )
        return get_skill_pack(skill_pack_id)
    raise ApplicationMaterialsError(
        f"unsupported mode: {mode!r} (expected one of {SUPPORTED_MODES})"
    )


def _coerce_evidence(evidence_items: Any) -> tuple[EvidenceItem, ...]:
    if not evidence_items:
        return ()
    if isinstance(evidence_items, tuple) and all(isinstance(item, EvidenceItem) for item in evidence_items):
        return evidence_items
    if isinstance(evidence_items, list) and all(isinstance(item, EvidenceItem) for item in evidence_items):
        return tuple(evidence_items)
    return evidence_items_from_list(list(evidence_items))


def _text_corpus(resume_plan: dict[str, Any], cover_letter_plan: dict[str, Any]) -> str:
    parts: list[str] = [resume_plan.get("headline") or "", resume_plan.get("summary") or ""]
    parts.extend(bullet.get("text", "") for bullet in resume_plan.get("bullets", []))
    parts.append(cover_letter_plan.get("opening") or "")
    parts.extend(cover_letter_plan.get("body_paragraphs", []))
    parts.append(cover_letter_plan.get("closing") or "")
    return " ".join(parts).lower()


def _ats_keyword_coverage(ats_keywords: tuple[str, ...], corpus: str) -> float:
    if not ats_keywords:
        return 0.0
    hits = sum(1 for keyword in ats_keywords if keyword in corpus)
    return hits / len(ats_keywords)


def _evidence_coverage(evidence_items: tuple[EvidenceItem, ...], corpus: str) -> float:
    if not evidence_items:
        return 0.0
    cited = sum(1 for item in evidence_items if item.id in corpus or item.statement.lower() in corpus)
    return cited / len(evidence_items)


def _quality_scores(
    *,
    resume_plan: dict[str, Any],
    cover_letter_plan: dict[str, Any],
    matches: tuple[Any, ...],
    evidence_items: tuple[EvidenceItem, ...],
    ats_keywords: tuple[str, ...],
) -> dict[str, Any]:
    corpus = _text_corpus(resume_plan, cover_letter_plan)
    return {
        "requirement_coverage": round(coverage_ratio(matches), 4),
        "gap_count": len(gaps_in(matches)),
        "ats_keyword_coverage": round(_ats_keyword_coverage(ats_keywords, corpus), 4),
        "evidence_coverage": round(_evidence_coverage(evidence_items, corpus), 4),
        "generic_phrase_count": int(cover_letter_plan.get("generic_phrase_count") or 0),
        "resume_bullet_count": len(resume_plan.get("bullets", [])),
        "cover_letter_paragraph_count": len(cover_letter_plan.get("body_paragraphs", [])),
    }


def generate_application_materials(
    candidate_profile: dict[str, Any],
    job_offer: dict[str, Any],
    evidence_items: Any,
    *,
    mode: str = MODE_BASELINE,
    skill_pack_id: str | None = None,
    llm_fn: LlmFn | None = None,
) -> dict[str, Any]:
    """Generate a structured resume/cover-letter plan with full claim audit trail.

    ``evidence_items`` may be a tuple/list of :class:`EvidenceItem` or raw
    dicts (the latter are normalized via ``evidence_items_from_list``).

    Returns a dict shaped as::

        {
          "mode": ...,
          "skill_pack_id": ...,
          "resume_plan": {...},
          "cover_letter_plan": {...},
          "claim_audit": [...],
          "quality_scores": {...},
          "blocked_claims": [...],
          "warnings": [...],
        }
    """
    skill_pack = _resolve_skill_pack(mode, skill_pack_id)
    resolved_evidence = _coerce_evidence(evidence_items)
    job_analysis = analyze_job_offer(job_offer)
    matches = match_all(job_analysis.requirements, resolved_evidence)

    resume_plan = plan_resume(candidate_profile, job_analysis, resolved_evidence, matches, skill_pack)
    cover_letter_plan = plan_cover_letter(candidate_profile, job_analysis, resolved_evidence, matches, skill_pack)

    resolved_llm_fn = llm_fn or _default_llm_fn
    tone_note = resolved_llm_fn(
        "One-line tone guidance only (not a factual claim) for a "
        f"{job_analysis.title or 'role'} application."
    )

    warnings: list[str] = []
    if not resolved_evidence:
        warnings.append("no evidence items supplied — generation is severely constrained")
    if not job_analysis.requirements:
        warnings.append("no requirements extracted from job offer — matching is empty")
    if not job_analysis.title:
        warnings.append("job offer has no title")

    proposed_resume_claims = resume_plan.pop("proposed_claims", [])
    proposed_letter_claims = cover_letter_plan.pop("proposed_claims", [])

    # Re-derive the full Claim objects for the structured audit trail by
    # re-auditing the proposed text against the same evidence — keeps a
    # single source of truth (the audit function) for status classification.
    from app.application_materials.claim_audit import audit_claims  # local import avoids a cycle at module load

    all_claim_texts = [*proposed_resume_claims, *proposed_letter_claims]
    audited_claims = audit_claims(all_claim_texts, resolved_evidence)

    blocked_claims = [
        {"text": claim.text, "status": claim.status}
        for claim in audited_claims
        if claim.status == "UNSUPPORTED"
    ]
    blocked_claims.extend(resume_plan.get("blocked_claims", []))
    blocked_claims.extend(cover_letter_plan.get("blocked_claims", []))

    quality_scores = _quality_scores(
        resume_plan=resume_plan,
        cover_letter_plan=cover_letter_plan,
        matches=matches,
        evidence_items=resolved_evidence,
        ats_keywords=job_analysis.ats_keywords,
    )

    return {
        "mode": mode,
        "skill_pack_id": skill_pack.id,
        "resume_plan": resume_plan,
        "cover_letter_plan": cover_letter_plan,
        "claim_audit": claim_audit_to_dicts(audited_claims),
        "quality_scores": quality_scores,
        "blocked_claims": blocked_claims,
        "warnings": warnings,
        "tone_note": tone_note,
    }


def compare_application_materials_runs(
    baseline_result: dict[str, Any],
    skill_result: dict[str, Any],
) -> dict[str, Any]:
    """Compare two ``generate_application_materials`` results.

    Returns the metric deltas (``skill - baseline``) plus the raw scores from
    each side, so the caller can decide whether the skill pack materially
    improved the output on this fixture.
    """
    baseline_scores = baseline_result.get("quality_scores", {})
    skill_scores = skill_result.get("quality_scores", {})

    def _claims_by_status(result: dict[str, Any], status: str) -> int:
        return sum(1 for claim in result.get("claim_audit", []) if claim.get("status") == status)

    metrics: dict[str, dict[str, Any]] = {}
    numeric_keys = (
        "requirement_coverage",
        "gap_count",
        "ats_keyword_coverage",
        "evidence_coverage",
        "generic_phrase_count",
        "resume_bullet_count",
        "cover_letter_paragraph_count",
    )
    for key in numeric_keys:
        baseline_value = baseline_scores.get(key, 0)
        skill_value = skill_scores.get(key, 0)
        metrics[key] = {
            "baseline": baseline_value,
            "skill_pack": skill_value,
            "delta": _round_if_float(skill_value - baseline_value),
        }

    for status in ("SUPPORTED", "INFERRED", "WEAK_INFERENCE", "UNSUPPORTED"):
        baseline_value = _claims_by_status(baseline_result, status)
        skill_value = _claims_by_status(skill_result, status)
        metrics[f"claims_{status.lower()}"] = {
            "baseline": baseline_value,
            "skill_pack": skill_value,
            "delta": skill_value - baseline_value,
        }

    baseline_blocked = len(baseline_result.get("blocked_claims", []))
    skill_blocked = len(skill_result.get("blocked_claims", []))
    metrics["blocked_claim_count"] = {
        "baseline": baseline_blocked,
        "skill_pack": skill_blocked,
        "delta": skill_blocked - baseline_blocked,
    }

    return {
        "baseline_mode": baseline_result.get("mode"),
        "baseline_skill_pack_id": baseline_result.get("skill_pack_id"),
        "skill_mode": skill_result.get("mode"),
        "skill_pack_id": skill_result.get("skill_pack_id"),
        "metrics": metrics,
    }


def _round_if_float(value: Any) -> Any:
    if isinstance(value, float):
        return round(value, 4)
    return value
