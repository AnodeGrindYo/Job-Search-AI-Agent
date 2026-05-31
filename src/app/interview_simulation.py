"""Deterministic interview simulation and feedback engine.

The first interview coach foundation deliberately avoids live model calls. It
uses persisted local evidence only and records when context is partial so later
LLM-backed slices can improve realism without changing the storage contract.
"""

from __future__ import annotations

import re
import sqlite3
from dataclasses import asdict
from typing import Any

from app.cv_profile import get_cv_profile
from app.db.persistence import (
    ApplicationRecord,
    CompanyRecord,
    InterviewSessionRecord,
    SimulationResponseRecord,
    create_interview_session,
    create_simulation_response,
    finish_interview_session,
    get_application_by_id,
    get_company_by_id,
    get_interview_session_by_id,
    get_job_opening_by_id,
    list_simulation_responses,
    update_interview_session_simulation,
)
from app.db.persistence.job_openings import JobOpeningRecord


_WORD_RE = re.compile(r"[a-zA-Z][a-zA-Z0-9+#.-]{2,}")
_STOP_WORDS = {
    "and",
    "are",
    "avec",
    "dans",
    "des",
    "for",
    "from",
    "les",
    "pour",
    "role",
    "sur",
    "the",
    "this",
    "une",
    "with",
}
MIN_SIMULATION_QUESTIONS = 5


class InterviewSimulationError(ValueError):
    """Base exception for expected interview simulation failures."""


class InterviewSessionMissing(InterviewSimulationError):
    """Raised when the interview session does not exist."""


class InterviewContextMissing(InterviewSimulationError):
    """Raised when schedule payload cannot resolve a local context."""


class InterviewSimulationNotStarted(InterviewSimulationError):
    """Raised when a response or feedback is requested before simulation start."""


class InterviewSimulationCompleted(InterviewSimulationError):
    """Raised when all questions already have responses."""


def schedule_interview_session(
    connection: sqlite3.Connection,
    *,
    application_id: int | None = None,
    opening_id: int | None = None,
    company_id: int | None = None,
    scheduled_at: str | None = None,
    interview_type: str = "screening",
    notes: str | None = None,
) -> InterviewSessionRecord:
    resolved_company_id, resolved_opening_id = _resolve_schedule_context(
        connection,
        application_id=application_id,
        opening_id=opening_id,
        company_id=company_id,
    )
    session = create_interview_session(
        connection,
        application_id=application_id,
        company_id=resolved_company_id,
        opening_id=resolved_opening_id,
        scheduled_at=scheduled_at,
        interview_type=(interview_type or "screening").strip() or "screening",
        notes=notes,
    )
    connection.commit()
    return session


def start_interview_simulation(
    connection: sqlite3.Connection,
    interview_session_id: int,
    *,
    llm_base_url: str | None = None,
    llm_model: str | None = None,
) -> InterviewSessionRecord:
    """Start or return the interview simulation.

    INIT-0144-B: Tries LLM question generation first (Ollama) with graceful
    fallback to deterministic mode. The generation_mode is stored in the
    context_snapshot for transparency.
    """
    session = _require_session(connection, interview_session_id)
    if session.questions:
        return session
    context = _build_context_snapshot(connection, session)

    # Attempt LLM question generation (INIT-0144-B).
    # LLM mode only activates when llm_base_url is explicitly supplied —
    # callers that don't pass it get the deterministic path unchanged.
    if llm_base_url:
        questions, generation_mode = _generate_questions_with_llm(
            context,
            base_url=llm_base_url,
            model=llm_model or "qwen3:8b",
        )
    else:
        questions = _generate_questions(context)
        generation_mode = "deterministic"
    context["generation_mode"] = generation_mode

    updated = update_interview_session_simulation(
        connection,
        interview_session_id=session.id,
        status="in_progress",
        interviewer_persona="Recruiter then technical interviewer",
        context_snapshot=context,
        questions=questions,
    )
    connection.commit()
    return updated


def _generate_questions_with_llm(
    context: dict[str, Any],
    base_url: str,
    model: str,
) -> tuple[list[dict[str, Any]], str]:
    """Try LLM question generation, fall back to deterministic.

    Returns (questions, generation_mode) where generation_mode is "llm"
    or "deterministic".
    """
    try:
        from app.llm.interview_coach import generate_interview_questions

        # Build context strings for the coach
        candidate_parts: list[str] = []
        company_parts: list[str] = []
        opening_parts: list[str] = []

        if context.get("opening"):
            op = context["opening"]
            opening_parts.append(f"Titre: {op.get('title', '')}")
            opening_parts.append(f"Localisation: {op.get('location', '')}")

        if context.get("company"):
            co = context["company"]
            company_parts.append(f"Entreprise: {co.get('name', '')}")
            if co.get("sector"):
                company_parts.append(f"Secteur: {co['sector']}")

        cv = context.get("cv_profile", {})
        if cv:
            if cv.get("headline"):
                candidate_parts.append(cv["headline"])
            if cv.get("target_roles"):
                candidate_parts.append(f"Cibles: {cv['target_roles']}")

        candidate_context = "\n".join(candidate_parts) or "Profil non renseigné"
        company_context = "\n".join(company_parts) or "Entreprise non renseignée"
        opening_context = "\n".join(opening_parts) or None

        llm_questions = generate_interview_questions(
            candidate_context=candidate_context,
            company_context=company_context,
            opening_context=opening_context,
            interview_type="mixed",
            n_questions=MIN_SIMULATION_QUESTIONS,
            base_url=base_url,
            model=model,
        )

        if llm_questions:
            # Normalize to the existing {"text": ..., "keywords": []} format
            normalized = [
                {
                    "text": q["question_text"],
                    "keywords": [q["question_type"], q.get("hint", "")],
                    "question_type": q["question_type"],
                    "hint": q.get("hint", ""),
                    "source": "llm",
                }
                for q in llm_questions
            ]
            return normalized, "llm"

    except Exception:
        pass  # LLM unavailable or failed — fall through to deterministic

    return _generate_questions(context), "deterministic"


def submit_simulation_response(
    connection: sqlite3.Connection,
    interview_session_id: int,
    *,
    answer_text: str,
) -> tuple[SimulationResponseRecord, InterviewSessionRecord, dict[str, Any]]:
    session = _require_session(connection, interview_session_id)
    if not session.questions:
        raise InterviewSimulationNotStarted("interview simulation has not started")

    responses = list_simulation_responses(connection, session.id)
    question_order = len(responses)
    if question_order >= len(session.questions):
        raise InterviewSimulationCompleted("all simulation questions have responses")

    question = session.questions[question_order]
    question_text = str(question.get("text") or "")
    keywords = [str(item) for item in question.get("keywords", [])]
    feedback, score = _score_answer(
        answer_text=answer_text,
        question_text=question_text,
        keywords=keywords,
        context=session.context_snapshot,
    )
    response = create_simulation_response(
        connection,
        interview_session_id=session.id,
        question_order=question_order,
        question_text=question_text,
        answer_text=answer_text,
        feedback=feedback,
        score=score,
    )

    refreshed = get_interview_session_by_id(connection, session.id)
    if refreshed is None:  # pragma: no cover - defensive guard
        raise RuntimeError("failed to reload interview session after response")

    next_state: dict[str, Any] = {
        "completed": False,
        "next_question": None,
        "answered": question_order + 1,
        "total_questions": len(session.questions),
    }
    if question_order + 1 >= len(session.questions):
        summary = build_simulation_feedback(connection, session.id)
        refreshed = finish_interview_session(
            connection,
            interview_session_id=session.id,
            overall_score=summary["overall_score"],
            summary_feedback=summary,
        )
        next_state["completed"] = True
    else:
        next_state["next_question"] = session.questions[question_order + 1]

    connection.commit()
    return response, refreshed, next_state


def build_simulation_feedback(
    connection: sqlite3.Connection,
    interview_session_id: int,
) -> dict[str, Any]:
    session = _require_session(connection, interview_session_id)
    if not session.questions:
        raise InterviewSimulationNotStarted("interview simulation has not started")
    responses = list_simulation_responses(connection, session.id)
    answered = len(responses)
    total_questions = len(session.questions)
    if not responses:
        return {
            "interview_session_id": session.id,
            "overall_score": 0.0,
            "answered": 0,
            "total_questions": total_questions,
            "strengths": [],
            "improvements": ["Answer the first simulation question."],
            "question_feedback": [],
            "context_warnings": session.context_snapshot.get("warnings", []),
            "llm_used": False,
        }

    average_score = round(sum(response.score for response in responses) / answered, 1)
    strengths: list[str] = []
    improvements: list[str] = []
    for response in responses:
        strengths.extend(str(item) for item in response.feedback.get("strengths", []))
        improvements.extend(
            str(item) for item in response.feedback.get("improvements", [])
        )

    return {
        "interview_session_id": session.id,
        "overall_score": average_score,
        "answered": answered,
        "total_questions": total_questions,
        "strengths": _unique(strengths)[:5],
        "improvements": _unique(improvements)[:5],
        "question_feedback": [
            {
                "question_order": response.question_order,
                "question": response.question_text,
                "score": response.score,
                "feedback": response.feedback,
            }
            for response in responses
        ],
        "context_warnings": session.context_snapshot.get("warnings", []),
        "llm_used": False,
    }


def _resolve_schedule_context(
    connection: sqlite3.Connection,
    *,
    application_id: int | None,
    opening_id: int | None,
    company_id: int | None,
) -> tuple[int, int | None]:
    provided = [
        application_id is not None,
        opening_id is not None,
        company_id is not None,
    ]
    if provided.count(True) != 1:
        raise InterviewContextMissing(
            "exactly one of application_id, opening_id, or company_id is required"
        )

    if application_id is not None:
        application = get_application_by_id(connection, application_id)
        if application is None:
            raise InterviewContextMissing(f"application not found: {application_id}")
        return application.company_id, application.job_opening_id

    if opening_id is not None:
        opening = get_job_opening_by_id(connection, opening_id)
        if opening is None:
            raise InterviewContextMissing(f"opening not found: {opening_id}")
        return opening.company_id, opening.id

    assert company_id is not None
    company = get_company_by_id(connection, company_id)
    if company is None:
        raise InterviewContextMissing(f"company not found: {company_id}")
    return company.id, None


def _require_session(
    connection: sqlite3.Connection,
    interview_session_id: int,
) -> InterviewSessionRecord:
    session = get_interview_session_by_id(connection, interview_session_id)
    if session is None:
        raise InterviewSessionMissing(
            f"interview session not found: {interview_session_id}"
        )
    return session


def _build_context_snapshot(
    connection: sqlite3.Connection,
    session: InterviewSessionRecord,
) -> dict[str, Any]:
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
    profile = get_cv_profile(connection)

    warnings: list[str] = []
    if opening is None:
        warnings.append("opening_context_missing")
    elif not opening.description_text:
        warnings.append("opening_description_partial")
    if profile is None:
        warnings.append("cv_profile_missing")

    return {
        "company": _company_snapshot(company),
        "opening": _opening_snapshot(opening),
        "application": _application_snapshot(application),
        "cv_profile": asdict(profile) if profile is not None else {},
        "keywords": _context_keywords(company=company, opening=opening, profile=profile),
        "warnings": warnings,
        "evidence_level": "stored_local_fields",
        "llm_used": False,
    }


def _company_snapshot(company: CompanyRecord | None) -> dict[str, Any]:
    if company is None:
        return {}
    return {
        "id": company.id,
        "name": company.name,
        "canonical_name": company.canonical_name,
        "domain": company.domain,
        "company_type": company.company_type,
        "sector": company.sector,
        "careers_url": company.careers_url,
        "notes": company.notes,
    }


def _opening_snapshot(opening: JobOpeningRecord | None) -> dict[str, Any]:
    if opening is None:
        return {}
    return {
        "id": opening.id,
        "company_id": opening.company_id,
        "raw_title": opening.raw_title,
        "normalized_title": opening.normalized_title,
        "raw_location": opening.raw_location,
        "normalized_location": opening.normalized_location,
        "remote_type": opening.remote_type,
        "contract_type": opening.contract_type,
        "description_text": opening.description_text,
        "description_source": opening.description_source,
        "seniority_hint": opening.seniority_hint,
        "relevance_reasons": opening.relevance_reasons,
        "status": opening.status,
    }


def _application_snapshot(application: ApplicationRecord | None) -> dict[str, Any]:
    if application is None:
        return {}
    return {
        "id": application.id,
        "status": application.status,
        "application_type": application.application_type,
        "applied_at": application.applied_at,
        "notes": application.notes,
        "cv_version": application.cv_version,
    }


def _context_keywords(
    *,
    company: CompanyRecord | None,
    opening: JobOpeningRecord | None,
    profile: Any,
) -> list[str]:
    parts: list[str] = []
    if company is not None:
        parts.extend(
            str(value)
            for value in (company.name, company.sector, company.company_type, company.notes)
            if value
        )
    if opening is not None:
        parts.extend(
            str(value)
            for value in (
                opening.raw_title,
                opening.normalized_title,
                opening.description_text,
                opening.relevance_reasons,
                opening.seniority_hint,
            )
            if value
        )
    if profile is not None:
        parts.extend(profile.core_skills)
        parts.extend(profile.target_roles)

    words = [
        word.lower()
        for word in _WORD_RE.findall(" ".join(parts))
        if word.lower() not in _STOP_WORDS and len(word) >= 4
    ]
    return _unique(words)[:10]


def _generate_questions(context: dict[str, Any]) -> list[dict[str, Any]]:
    company_name = context.get("company", {}).get("name") or "the company"
    opening_title = (
        context.get("opening", {}).get("normalized_title")
        or context.get("opening", {}).get("raw_title")
        or "this role"
    )
    keywords = [str(item) for item in context.get("keywords", [])]
    primary_keywords = ", ".join(keywords[:4]) or "the role requirements"

    questions = [
        {
            "order": 0,
            "category": "intro",
            "text": f"Give a two-minute introduction tailored to {opening_title} at {company_name}.",
            "keywords": keywords[:4],
        },
        {
            "order": 1,
            "category": "motivation",
            "text": f"Why are you interested in {company_name} and this opportunity?",
            "keywords": [company_name, *keywords[:3]],
        },
        {
            "order": 2,
            "category": "technical",
            "text": f"Walk through a technical decision or project that proves your fit for {primary_keywords}.",
            "keywords": keywords[:5],
        },
        {
            "order": 3,
            "category": "behavioral",
            "text": "Describe a difficult delivery situation using a clear situation-action-result structure.",
            "keywords": ["situation", "action", "result"],
        },
        {
            "order": 4,
            "category": "risk",
            "text": "What concern might the recruiter have about your profile, and how would you address it?",
            "keywords": ["concern", "risk", "evidence"],
        },
    ]
    return questions[: max(MIN_SIMULATION_QUESTIONS, len(questions))]


def _score_answer(
    *,
    answer_text: str,
    question_text: str,
    keywords: list[str],
    context: dict[str, Any],
) -> tuple[dict[str, Any], float]:
    answer = (answer_text or "").strip()
    normalized = answer.lower()
    words = _WORD_RE.findall(normalized)
    keyword_hits = [
        keyword
        for keyword in keywords
        if keyword and str(keyword).lower() in normalized
    ]
    company_name = str(context.get("company", {}).get("name") or "").lower()
    company_hit = bool(company_name and company_name in normalized)

    score = 35.0
    if len(words) >= 20:
        score += 20.0
    elif len(words) >= 8:
        score += 10.0
    if keyword_hits:
        score += min(25.0, 8.0 * len(keyword_hits))
    if company_hit:
        score += 10.0
    if any(marker in normalized for marker in ("because", "example", "result", "impact")):
        score += 10.0
    score = round(min(score, 100.0), 1)

    strengths: list[str] = []
    improvements: list[str] = []
    if len(words) >= 20:
        strengths.append("Answer has enough detail for evaluation.")
    else:
        improvements.append("Add concrete details, context, and outcome.")
    if keyword_hits:
        strengths.append("Answer reuses relevant role evidence.")
    else:
        improvements.append("Tie the answer back to stored role or company evidence.")
    if company_hit:
        strengths.append("Answer is tailored to the target company.")
    if not any(marker in normalized for marker in ("result", "impact", "outcome")):
        improvements.append("End with measurable result or impact.")

    return (
        {
            "question": question_text,
            "strengths": strengths,
            "improvements": _unique(improvements),
            "matched_keywords": _unique(keyword_hits),
            "llm_used": False,
        },
        score,
    )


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
