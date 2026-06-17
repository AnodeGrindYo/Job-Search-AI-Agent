"""Skill-pack based CV generation and ATS scoring.

This module creates structured CV content from the persisted CV profile and
the evidence already stored about the user, the job opening, and the target
company. It is intentionally local and deterministic so the pipeline remains
inspectable and testable without network or model availability.
"""

from __future__ import annotations

import re
import sqlite3
from dataclasses import asdict
from typing import Any

from app.application_materials.db_context import generate_skill_pack_materials_for_opening
from app.application_materials.job_analysis import analyze_job_offer
from app.cv_profile import CVProfileRecord, get_cv_profile
from app.db.persistence.cv_documents import (
    CVDocumentRecord,
    create_cv_document,
    get_latest_cv_document_for_opening,
)
from app.db.persistence.job_openings import JobOpeningRecord, get_job_opening_by_id


SUPPORTED_CV_TEMPLATES = frozenset({"modern", "classic", "minimal"})
SUPPORTED_CV_LANGUAGES = frozenset({"fr", "en", "es"})

_WORD_RE = re.compile(r"[a-zA-Z][a-zA-Z0-9+#.-]{1,}")
class CVGenerationError(ValueError):
    """Base exception for expected CV generation failures."""


class CVGenerationProfileMissing(CVGenerationError):
    """Raised when no CV profile exists yet."""


class CVGenerationOpeningMissing(CVGenerationError):
    """Raised when the target opening does not exist."""


class CVGenerationInvalidOption(CVGenerationError):
    """Raised when template or language is unsupported."""


def _validate_generation_options(template: str, language: str) -> tuple[str, str]:
    normalized_template = (template or "modern").strip().lower()
    normalized_language = (language or "fr").strip().lower()
    if normalized_template not in SUPPORTED_CV_TEMPLATES:
        raise CVGenerationInvalidOption(f"unsupported CV template: {template}")
    if normalized_language not in SUPPORTED_CV_LANGUAGES:
        raise CVGenerationInvalidOption(f"unsupported CV language: {language}")
    return normalized_template, normalized_language


def _unique(items: list[str]) -> list[str]:
    seen: set[str] = set()
    result: list[str] = []
    for item in items:
        normalized = item.strip().lower()
        if not normalized or normalized in seen:
            continue
        seen.add(normalized)
        result.append(item.strip())
    return result


def _text_from_profile(profile: CVProfileRecord) -> str:
    parts: list[str] = [
        profile.headline or "",
        profile.summary or "",
        " ".join(profile.target_roles),
        " ".join(profile.core_skills),
    ]
    for section in (
        profile.experiences,
        profile.education_entries,
        profile.certifications,
        profile.projects,
    ):
        for item in section:
            parts.extend(str(value) for value in item.values() if value is not None)
    return " ".join(parts)


def _opening_text(opening: JobOpeningRecord) -> str:
    return " ".join(
        value or ""
        for value in (
            opening.raw_title,
            opening.normalized_title,
            opening.raw_location,
            opening.normalized_location,
            opening.contract_type,
            opening.description_text,
            opening.relevance_reasons,
            opening.seniority_hint,
        )
    )


def extract_ats_keywords(opening: JobOpeningRecord, *, limit: int = 12) -> list[str]:
    analysis = analyze_job_offer(
        {
            "title": opening.normalized_title or opening.raw_title,
            "description": _opening_text(opening),
            "requirements": [
                value
                for value in (
                    opening.raw_title,
                    opening.normalized_title,
                    opening.seniority_hint,
                    opening.relevance_reasons,
                )
                if value
            ],
        }
    )
    return list(analysis.ats_keywords[:limit])


def _skill_matches_keywords(skill: str, keywords: list[str]) -> bool:
    normalized = skill.lower()
    return any(keyword in normalized or normalized in keyword for keyword in keywords)


def _ordered_skills(profile: CVProfileRecord, keywords: list[str]) -> list[str]:
    matching = [
        skill for skill in profile.core_skills if _skill_matches_keywords(skill, keywords)
    ]
    remaining = [skill for skill in profile.core_skills if skill not in matching]
    return [*matching, *remaining]


def _score_profile_against_keywords(
    profile: CVProfileRecord,
    keywords: list[str],
) -> tuple[float, list[str], list[str]]:
    if not keywords:
        return (75.0 if profile.core_skills else 50.0, [], [])

    profile_text = _text_from_profile(profile).lower()
    matched = [keyword for keyword in keywords if keyword.lower() in profile_text]
    missing = [keyword for keyword in keywords if keyword not in matched]
    coverage = len(matched) / len(keywords)
    score = min(100.0, 60.0 + coverage * 40.0)
    return (round(score, 1), matched, missing)


def _profile_snapshot(profile: CVProfileRecord) -> dict[str, Any]:
    return asdict(profile)


def _opening_snapshot(opening: JobOpeningRecord) -> dict[str, Any]:
    return {
        "id": opening.id,
        "company_id": opening.company_id,
        "raw_title": opening.raw_title,
        "normalized_title": opening.normalized_title,
        "raw_location": opening.raw_location,
        "normalized_location": opening.normalized_location,
        "remote_type": opening.remote_type,
        "contract_type": opening.contract_type,
        "canonical_url": opening.canonical_url,
        "posting_url": opening.posting_url,
        "description_text": opening.description_text,
        "description_source": opening.description_source,
        "relevance_score": opening.relevance_score,
        "status": opening.status,
    }


def _tailored_summary(
    profile: CVProfileRecord,
    opening: JobOpeningRecord,
    keywords: list[str],
) -> str:
    base = profile.summary or profile.headline or "Profil professionnel expérimenté."
    target = opening.normalized_title or opening.raw_title
    keyword_part = ", ".join(keywords[:5])
    if keyword_part:
        return f"{base} Adapté pour {target} avec un accent sur {keyword_part}."
    return f"{base} Adapté pour {target}."


def _fetch_company_context(
    connection: sqlite3.Connection,
    company_id: int,
) -> tuple[dict[str, Any], dict[str, Any] | None]:
    row = connection.execute(
        """
        SELECT
            c.id, c.name, c.sector, c.company_type, c.headquarters_city,
            c.careers_url, c.best_positioning_angle,
            ci.summary_short, ci.summary_long, ci.products_or_services,
            ci.technical_signals, ci.ai_signals, ci.why_relevant_for_user
        FROM companies c
        LEFT JOIN company_intelligence ci ON ci.company_id = c.id
        WHERE c.id = ?;
        """,
        (company_id,),
    ).fetchone()
    if row is None:
        return ({"id": company_id}, None)
    company = {
        "id": row[0],
        "name": row[1],
        "sector": row[2],
        "company_type": row[3],
        "headquarters_city": row[4],
        "careers_url": row[5],
        "best_positioning_angle": row[6],
    }
    intelligence = (
        {
            "summary_short": row[7],
            "summary_long": row[8],
            "products_or_services": row[9],
            "technical_signals": row[10],
            "ai_signals": row[11],
            "why_relevant_for_user": row[12],
        }
        if row[7] is not None
        else None
    )
    return company, intelligence


def _build_cv_content(
    profile: CVProfileRecord,
    opening: JobOpeningRecord,
    *,
    template: str,
    language: str,
    keywords: list[str],
    ats_score: float,
    matched_keywords: list[str],
    missing_keywords: list[str],
    materials_result: dict[str, Any] | None = None,
) -> dict[str, Any]:
    ordered_skills = _ordered_skills(profile, keywords)
    resume_plan = (materials_result or {}).get("resume_plan", {})
    source_payload = (materials_result or {}).get("source_payload", {})
    candidate_profile = source_payload.get("candidate_profile", {})
    if candidate_profile.get("skills"):
        ordered_skills = _unique([*ordered_skills, *candidate_profile["skills"]])
    headline = profile.headline or opening.normalized_title or opening.raw_title
    summary = resume_plan.get("summary") or _tailored_summary(profile, opening, keywords)
    bullets = resume_plan.get("bullets", [])
    highlights = [
        f"Target opening: {opening.normalized_title or opening.raw_title}",
        f"ATS matched keywords: {', '.join(matched_keywords[:6]) or 'none'}",
        f"Template: {template}",
    ]
    if materials_result:
        highlights.append(f"Skill pack: {materials_result.get('skill_pack_id')}")
    return {
        "template": template,
        "language": language,
        "headline": resume_plan.get("headline") or headline,
        "summary": summary,
        "target_role": opening.normalized_title or opening.raw_title,
        "skills": ordered_skills,
        "tailored_bullets": bullets,
        "experiences": profile.experiences,
        "education_entries": profile.education_entries,
        "languages": profile.languages,
        "certifications": profile.certifications,
        "projects": profile.projects,
        "highlights": highlights,
        "ats": {
            "score": ats_score,
            "keywords": keywords,
            "matched_keywords": matched_keywords,
            "missing_keywords": missing_keywords,
        },
        "application_materials": {
            "mode": (materials_result or {}).get("mode"),
            "skill_pack_id": (materials_result or {}).get("skill_pack_id"),
            "claim_audit": (materials_result or {}).get("claim_audit", []),
            "quality_scores": (materials_result or {}).get("quality_scores", {}),
            "blocked_claims": (materials_result or {}).get("blocked_claims", []),
            "warnings": (materials_result or {}).get("warnings", []),
        },
    }


def build_reference_cv_preview(
    profile: CVProfileRecord,
    *,
    template: str = "modern",
    language: str = "fr",
) -> CVDocumentRecord:
    """Build an in-memory reference CV document from the persisted profile.

    Unlike offer-specific CV generation, this preview is not tailored to a job
    opening and is never persisted. It exists only so the UI can immediately
    show the user what FastJob currently understands about their CV.
    """
    template, language = _validate_generation_options(template, language)
    headline = profile.headline or (profile.target_roles[0] if profile.target_roles else "")
    headline = headline or "Curriculum Vitae"
    target_role = profile.target_roles[0] if profile.target_roles else ""
    highlights = []
    if profile.target_roles:
        highlights.append(f"Postes vises: {', '.join(profile.target_roles[:3])}")
    if profile.core_skills:
        highlights.append(
            f"Competences cles: {', '.join(profile.core_skills[:8])}"
        )
    return CVDocumentRecord(
        id=0,
        user_id=profile.user_id,
        opening_id=0,
        template=template,
        language=language,
        profile_snapshot=_profile_snapshot(profile),
        opening_snapshot={
            "normalized_title": target_role or headline,
            "raw_title": target_role or headline,
        },
        content={
            "template": template,
            "language": language,
            "headline": headline,
            "summary": profile.summary or "",
            "target_role": target_role,
            "skills": list(profile.core_skills),
            "experiences": list(profile.experiences),
            "education_entries": list(profile.education_entries),
            "languages": list(profile.languages),
            "certifications": list(profile.certifications),
            "projects": list(profile.projects),
            "highlights": highlights,
        },
        ats_score=0.0,
        ats_keywords=[],
        ats_missing_keywords=[],
        generation_notes={
            "generator": "reference_cv_preview_v1",
            "llm_used": False,
            "preview_kind": "reference_profile",
        },
        status="preview",
    )


def generate_cv_for_opening(
    connection: sqlite3.Connection,
    *,
    opening_id: int,
    template: str = "modern",
    language: str = "fr",
    user_id: int = 1,
) -> CVDocumentRecord:
    template, language = _validate_generation_options(template, language)

    opening = get_job_opening_by_id(connection, opening_id)
    if opening is None:
        raise CVGenerationOpeningMissing(f"opening not found: {opening_id}")

    profile = get_cv_profile(connection, user_id=user_id)
    if profile is None:
        raise CVGenerationProfileMissing("CV profile is missing")

    company, intelligence = _fetch_company_context(connection, opening.company_id)
    materials_result = generate_skill_pack_materials_for_opening(
        connection,
        opening,
        company=company,
        intelligence=intelligence,
        user_id=user_id,
    )
    keywords = list(
        materials_result.get("resume_plan", {}).get("ats_keywords")
        or extract_ats_keywords(opening)
    )
    ats_score, matched_keywords, missing_keywords = _score_profile_against_keywords(
        profile,
        keywords,
    )
    quality_scores = materials_result.get("quality_scores", {})
    if quality_scores:
        ats_score = round(
            60.0 + float(quality_scores.get("ats_keyword_coverage", 0.0)) * 40.0,
            1,
        )
        corpus = " ".join(
            [
                materials_result.get("resume_plan", {}).get("summary", ""),
                *[
                    str(bullet.get("text", ""))
                    for bullet in materials_result.get("resume_plan", {}).get("bullets", [])
                ],
                materials_result.get("cover_letter_plan", {}).get("opening", ""),
                *materials_result.get("cover_letter_plan", {}).get("body_paragraphs", []),
            ]
        ).lower()
        matched_keywords = [keyword for keyword in keywords if keyword.lower() in corpus]
        missing_keywords = [keyword for keyword in keywords if keyword not in matched_keywords]
    content = _build_cv_content(
        profile,
        opening,
        template=template,
        language=language,
        keywords=keywords,
        ats_score=ats_score,
        matched_keywords=matched_keywords,
        missing_keywords=missing_keywords,
        materials_result=materials_result,
    )
    document = create_cv_document(
        connection,
        user_id=user_id,
        opening_id=opening.id,
        template=template,
        language=language,
        profile_snapshot=_profile_snapshot(profile),
        opening_snapshot=_opening_snapshot(opening),
        content=content,
        ats_score=ats_score,
        ats_keywords=keywords,
        ats_missing_keywords=missing_keywords,
        generation_notes={
            "generator": "application_materials_combined_v1",
            "opening_evidence": opening.description_source or "stored_opening_fields",
            "llm_used": False,
            "mode": materials_result.get("mode"),
            "skill_pack_id": materials_result.get("skill_pack_id"),
        },
    )
    connection.commit()
    return document


def run_cv_generation(
    connection: sqlite3.Connection,
    *,
    limit: int | None = None,
    dry_run: bool = False,
    status_filter: str = "qualified",
    template: str = "modern",
    language: str = "fr",
    user_id: int = 1,
) -> dict[str, Any]:
    template, language = _validate_generation_options(template, language)
    if get_cv_profile(connection, user_id=user_id) is None:
        return {
            "status": "skipped",
            "reason": "cv_profile_missing",
            "selected": 0,
            "generated": 0,
            "dry_run": dry_run,
        }

    params: list[object] = [status_filter]
    limit_clause = ""
    if limit is not None:
        limit_clause = " LIMIT ?"
        params.append(limit)

    rows = connection.execute(
        f"""
        SELECT id
        FROM job_openings
        WHERE status = ?
        ORDER BY COALESCE(relevance_score, 0) DESC, id ASC
        {limit_clause};
        """,
        params,
    ).fetchall()
    opening_ids = [int(row[0]) for row in rows]

    generated_ids: list[int] = []
    skipped_existing = 0
    for opening_id in opening_ids:
        existing = get_latest_cv_document_for_opening(
            connection,
            opening_id=opening_id,
            template=template,
            language=language,
            user_id=user_id,
        )
        if existing is not None:
            skipped_existing += 1
            continue
        if dry_run:
            continue
        document = generate_cv_for_opening(
            connection,
            opening_id=opening_id,
            template=template,
            language=language,
            user_id=user_id,
        )
        generated_ids.append(document.id)

    return {
        "status": "ok",
        "selected": len(opening_ids),
        "generated": len(generated_ids),
        "generated_ids": generated_ids,
        "skipped_existing": skipped_existing,
        "dry_run": dry_run,
        "template": template,
        "language": language,
    }
