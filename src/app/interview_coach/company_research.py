"""Deterministic company brief generation from local interview evidence."""

from __future__ import annotations

import re
import sqlite3
from dataclasses import asdict
from typing import Any

from app.cv_profile import get_cv_profile
from app.db.persistence import (
    CompanyIntelligenceRecord,
    CompanyRecord,
    JobOpeningRecord,
    get_application_by_id,
    get_company_by_id,
    get_company_intelligence_by_company_id,
    get_interview_session_by_id,
    get_job_opening_by_id,
)
from app.interview_simulation import InterviewSessionMissing


_WORD_RE = re.compile(r"[a-zA-Z][a-zA-Z0-9+#.-]{2,}")
_STOP_WORDS = {
    "and",
    "avec",
    "dans",
    "des",
    "for",
    "from",
    "les",
    "pour",
    "sur",
    "the",
    "une",
    "with",
}


def build_company_brief(
    connection: sqlite3.Connection,
    interview_session_id: int,
    *,
    user_id: int = 1,
) -> dict[str, Any]:
    """Build an inspectable company brief without external lookups."""

    session = get_interview_session_by_id(
        connection,
        interview_session_id,
        user_id=user_id,
    )
    if session is None:
        raise InterviewSessionMissing(
            f"interview session not found: {interview_session_id}"
        )

    company = get_company_by_id(connection, session.company_id)
    opening = (
        get_job_opening_by_id(connection, session.opening_id)
        if session.opening_id is not None
        else None
    )
    application = (
        get_application_by_id(connection, session.application_id)
        if session.application_id is not None
        else None
    )
    intelligence = (
        get_company_intelligence_by_company_id(connection, session.company_id)
        if company is not None
        else None
    )
    profile = get_cv_profile(connection, user_id=user_id)

    warnings = _context_warnings(
        company=company,
        opening=opening,
        intelligence=intelligence,
        profile=profile,
        snapshot=session.context_snapshot,
    )
    keywords = _keywords(
        company=company,
        opening=opening,
        intelligence=intelligence,
        profile=profile,
        snapshot=session.context_snapshot,
    )
    matched_skills = [
        skill
        for skill in (profile.core_skills if profile is not None else [])
        if _contains_any(
            " ".join(_evidence_texts(company, opening, intelligence)),
            [skill],
        )
    ]

    return {
        "interview_session_id": session.id,
        "company": _company_payload(company),
        "role": _role_payload(opening),
        "application": asdict(application) if application is not None else {},
        "summary": _summary(company=company, opening=opening, intelligence=intelligence),
        "culture_notes": _culture_notes(company=company, intelligence=intelligence),
        "positioning": {
            "primary_angle": _first_present(
                company.best_positioning_angle if company is not None else None,
                intelligence.why_relevant_for_user if intelligence is not None else None,
                profile.headline if profile is not None else None,
            ),
            "secondary_angle": _first_present(
                company.secondary_positioning_angle if company is not None else None,
                opening.seniority_hint if opening is not None else None,
            ),
            "matched_skills": matched_skills,
            "keywords": keywords,
        },
        "likely_questions": _likely_questions(
            company=company,
            opening=opening,
            keywords=keywords,
        ),
        "preparation_checklist": _preparation_checklist(
            company=company,
            opening=opening,
            intelligence=intelligence,
            matched_skills=matched_skills,
        ),
        "evidence": {
            "level": "stored_local_fields",
            "warnings": warnings,
            "sources": _evidence_sources(company, opening, intelligence, profile),
            "llm_used": False,
            "external_research_used": False,
        },
        "llm_used": False,
    }


def _company_payload(company: CompanyRecord | None) -> dict[str, Any]:
    if company is None:
        return {}
    return {
        "id": company.id,
        "name": company.name,
        "canonical_name": company.canonical_name,
        "domain": company.domain,
        "company_type": company.company_type,
        "sector": company.sector,
        "size_band": company.size_band,
        "headquarters_city": company.headquarters_city,
        "has_toulouse_presence": company.has_toulouse_presence,
        "careers_url": company.careers_url,
        "fit_score": company.fit_score,
        "priority_score": company.priority_score,
    }


def _role_payload(opening: JobOpeningRecord | None) -> dict[str, Any]:
    if opening is None:
        return {}
    return {
        "id": opening.id,
        "title": opening.normalized_title or opening.raw_title,
        "raw_title": opening.raw_title,
        "location": opening.normalized_location or opening.raw_location,
        "remote_type": opening.remote_type,
        "contract_type": opening.contract_type,
        "salary_raw": opening.salary_raw,
        "posting_url": opening.posting_url,
        "description_source": opening.description_source,
        "seniority_hint": opening.seniority_hint,
        "relevance_score": opening.relevance_score,
        "status": opening.status,
    }


def _summary(
    *,
    company: CompanyRecord | None,
    opening: JobOpeningRecord | None,
    intelligence: CompanyIntelligenceRecord | None,
) -> str:
    if intelligence is not None and intelligence.summary_short:
        return intelligence.summary_short

    company_name = company.name if company is not None else "the company"
    role = (
        opening.normalized_title or opening.raw_title
        if opening is not None
        else "the target role"
    )
    sector = company.sector if company is not None and company.sector else "its market"
    return f"{company_name} should be prepared through its stored {sector} evidence for {role}."


def _culture_notes(
    *,
    company: CompanyRecord | None,
    intelligence: CompanyIntelligenceRecord | None,
) -> list[str]:
    notes = [
        value
        for value in (
            intelligence.summary_long if intelligence is not None else None,
            intelligence.products_or_services if intelligence is not None else None,
            intelligence.local_presence_details if intelligence is not None else None,
            company.inclusion_reason if company is not None else None,
            company.notes if company is not None else None,
        )
        if value
    ]
    if notes:
        return [_shorten(item) for item in notes[:5]]
    return ["No dedicated culture evidence is stored yet; keep claims conservative."]


def _likely_questions(
    *,
    company: CompanyRecord | None,
    opening: JobOpeningRecord | None,
    keywords: list[str],
) -> list[dict[str, Any]]:
    company_name = company.name if company is not None else "the company"
    role = (
        opening.normalized_title or opening.raw_title
        if opening is not None
        else "this role"
    )
    primary_keywords = ", ".join(keywords[:3]) or "the stored role evidence"
    return [
        {
            "category": "motivation",
            "question": f"Why are you interested in {company_name} for {role}?",
            "preparation_hint": "Use only stored company and role evidence.",
        },
        {
            "category": "technical_fit",
            "question": f"Which project proves your fit for {primary_keywords}?",
            "preparation_hint": "Prepare a concrete context-action-result story.",
        },
        {
            "category": "company_understanding",
            "question": f"What do you understand about {company_name}'s activity and priorities?",
            "preparation_hint": "Separate known evidence from assumptions.",
        },
        {
            "category": "risk",
            "question": "What concern could the interviewer have, and how will you address it?",
            "preparation_hint": "Answer with evidence instead of generic reassurance.",
        },
    ]


def _preparation_checklist(
    *,
    company: CompanyRecord | None,
    opening: JobOpeningRecord | None,
    intelligence: CompanyIntelligenceRecord | None,
    matched_skills: list[str],
) -> list[str]:
    checklist = [
        "Prepare a two-minute introduction tied to the stored role evidence.",
        "Prepare one STAR answer with measurable impact.",
        "Mark unsupported company-culture claims as assumptions.",
    ]
    if intelligence is not None and intelligence.why_relevant_for_user:
        checklist.append("Use the stored relevance rationale as the motivation anchor.")
    if opening is not None and opening.description_text:
        checklist.append("Extract two concrete requirements from the stored opening description.")
    if matched_skills:
        checklist.append("Map matched skills to one proof point each.")
    if company is not None and company.has_toulouse_presence:
        checklist.append("Prepare a Toulouse/local-presence angle if relevant.")
    return checklist


def _context_warnings(
    *,
    company: CompanyRecord | None,
    opening: JobOpeningRecord | None,
    intelligence: CompanyIntelligenceRecord | None,
    profile: Any,
    snapshot: dict[str, Any],
) -> list[str]:
    warnings = [str(item) for item in snapshot.get("warnings", [])]
    if company is None:
        warnings.append("company_context_missing")
    if opening is None:
        warnings.append("opening_context_missing")
    elif not opening.description_text:
        warnings.append("opening_description_partial")
    if intelligence is None:
        warnings.append("company_intelligence_missing")
    if profile is None:
        warnings.append("cv_profile_missing")
    return _unique(warnings)


def _keywords(
    *,
    company: CompanyRecord | None,
    opening: JobOpeningRecord | None,
    intelligence: CompanyIntelligenceRecord | None,
    profile: Any,
    snapshot: dict[str, Any],
) -> list[str]:
    words: list[str] = [str(item) for item in snapshot.get("keywords", [])]
    source_text = " ".join(_evidence_texts(company, opening, intelligence))
    words.extend(
        word.lower()
        for word in _WORD_RE.findall(source_text)
        if word.lower() not in _STOP_WORDS
    )
    if profile is not None:
        words.extend(profile.core_skills)
        words.extend(profile.target_roles)
    return _unique([word for word in words if len(word.strip()) >= 3])[:12]


def _evidence_sources(
    company: CompanyRecord | None,
    opening: JobOpeningRecord | None,
    intelligence: CompanyIntelligenceRecord | None,
    profile: Any,
) -> list[str]:
    sources: list[str] = []
    if company is not None:
        sources.append("companies")
    if opening is not None:
        sources.append("job_openings")
    if intelligence is not None:
        sources.append("company_intelligence")
    if profile is not None:
        sources.append("cv_profile")
    return sources


def _evidence_texts(
    company: CompanyRecord | None,
    opening: JobOpeningRecord | None,
    intelligence: CompanyIntelligenceRecord | None,
) -> list[str]:
    values = [
        company.name if company is not None else None,
        company.company_type if company is not None else None,
        company.sector if company is not None else None,
        company.notes if company is not None else None,
        company.inclusion_reason if company is not None else None,
        opening.raw_title if opening is not None else None,
        opening.normalized_title if opening is not None else None,
        opening.description_text if opening is not None else None,
        opening.relevance_reasons if opening is not None else None,
        intelligence.summary_short if intelligence is not None else None,
        intelligence.summary_long if intelligence is not None else None,
        intelligence.products_or_services if intelligence is not None else None,
        intelligence.technical_signals if intelligence is not None else None,
        intelligence.ai_signals if intelligence is not None else None,
        intelligence.why_relevant_for_user if intelligence is not None else None,
    ]
    return [str(value) for value in values if value]


def _contains_any(text: str, needles: list[str]) -> bool:
    normalized = text.lower()
    return any(needle and needle.lower() in normalized for needle in needles)


def _first_present(*values: str | None) -> str | None:
    for value in values:
        if value:
            return value
    return None


def _shorten(value: str, *, limit: int = 240) -> str:
    normalized = " ".join(value.split())
    if len(normalized) <= limit:
        return normalized
    return normalized[: limit - 3].rstrip() + "..."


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
