"""LLM-powered interview simulation and coaching (INIT-0144-A).

Generates contextualised interview questions, response feedback, session
debrief, salary brief and company brief via a local Ollama instance.

Architecture mirrors motivation_writer.py:
- Bilingual prompts (FR/EN), language detection reused
- All calls go through ollama_client.generate()
- JSON-structured responses with text fallback if LLM doesn't comply
- Graceful fallback: returns empty/minimal structure on any failure

Usage::

    from app.llm.interview_coach import (
        generate_interview_questions,
        generate_response_feedback,
        generate_session_debrief,
        generate_salary_brief,
        generate_company_brief,
    )

    questions = generate_interview_questions(
        candidate_context="...",
        company_context="...",
        opening_context="...",
        interview_type="technical",
        n_questions=6,
        lang="fr",
    )
    # → [{"question_text": "...", "question_type": "technical", "hint": "..."}, ...]
"""

from __future__ import annotations

import json
import re
from typing import Any

_DEFAULT_BASE_URL = "http://localhost:11434"
_DEFAULT_MODEL = "qwen3:8b"
_DEFAULT_TIMEOUT = 120


# ---------------------------------------------------------------------------
# Language detection (reuses motivation_writer logic)
# ---------------------------------------------------------------------------

def _detect_language(
    company_context: str | None = None,
    opening_context: str | None = None,
) -> str:
    """Return 'fr' or 'en' based on context signals."""
    corpus = " ".join(filter(None, [company_context, opening_context])).lower()
    _FR_SIGNALS = {
        "france", "paris", "toulouse", "lyon", "bordeaux", "nantes", "lille",
        "marseille", "cdi", "cdd", "occitanie", "île-de-france", "fr",
    }
    for sig in _FR_SIGNALS:
        if sig in corpus:
            return "fr"
    return "en"


# ---------------------------------------------------------------------------
# LLM call helper
# ---------------------------------------------------------------------------

def _call_llm(
    prompt: str,
    system: str,
    model: str = _DEFAULT_MODEL,
    base_url: str = _DEFAULT_BASE_URL,
    timeout: int = _DEFAULT_TIMEOUT,
) -> str:
    from app.llm.ollama_client import generate
    return generate(
        prompt,
        model=model,
        system=system,
        base_url=base_url,
        timeout=timeout,
        temperature=0.3,
    )


def _parse_json(text: str | None, fallback: Any) -> Any:
    """Try to parse JSON from LLM output; return fallback on failure."""
    if not text:
        return fallback
    # Try direct parse
    try:
        return json.loads(text)
    except (json.JSONDecodeError, TypeError):
        pass
    # Try to extract first JSON array or object
    for pattern in (r'\[[\s\S]*\]', r'\{[\s\S]*\}'):
        match = re.search(pattern, text)
        if match:
            try:
                return json.loads(match.group())
            except (json.JSONDecodeError, TypeError):
                pass
    return fallback


# ---------------------------------------------------------------------------
# 1. Interview questions
# ---------------------------------------------------------------------------

_QUESTIONS_SYSTEM_FR = (
    "Tu es un expert en recrutement tech avec 15 ans d'expérience. "
    "Tu génères des questions d'entretien précises, contextualisées et révélatrices. "
    "Tu réponds toujours en JSON valide."
)

_QUESTIONS_SYSTEM_EN = (
    "You are a senior technical recruiter with 15 years of experience. "
    "You generate precise, context-specific and revealing interview questions. "
    "You always respond in valid JSON."
)

_QUESTIONS_PROMPT_FR = """\
Génère {n} questions d'entretien pour le contexte suivant.

## Profil candidat
{candidate_context}

## Entreprise ciblée
{company_context}

{opening_section}

## Type d'entretien : {interview_type}

## Format de réponse (JSON uniquement, pas d'autre texte)
[
  {{
    "question_text": "Question complète ici ?",
    "question_type": "behavioral|technical|culture|trap",
    "hint": "Ce que l'intervieweur cherche vraiment"
  }},
  ...
]

## Consignes
- Mix : 2-3 comportementales (méthode STAR), 2-3 techniques ciblées sur le poste, 1 culture fit, 1 piège fréquent
- Chaque question doit être spécifique à ce poste et cette entreprise
- Pas de questions génériques type "Parlez-moi de vous"
- Langue : français"""

_QUESTIONS_PROMPT_EN = """\
Generate {n} interview questions for the following context.

## Candidate profile
{candidate_context}

## Target company
{company_context}

{opening_section}

## Interview type: {interview_type}

## Response format (JSON only, no other text)
[
  {{
    "question_text": "Full question here?",
    "question_type": "behavioral|technical|culture|trap",
    "hint": "What the interviewer is really looking for"
  }},
  ...
]

## Instructions
- Mix: 2-3 behavioral (STAR method), 2-3 technical specific to the role, 1 culture fit, 1 common trap
- Each question must be specific to this role and company
- No generic questions like "Tell me about yourself"
- Language: English"""


def generate_interview_questions(
    candidate_context: str,
    company_context: str,
    opening_context: str | None = None,
    *,
    interview_type: str = "technical",
    n_questions: int = 6,
    lang: str | None = None,
    model: str = _DEFAULT_MODEL,
    base_url: str = _DEFAULT_BASE_URL,
) -> list[dict[str, str]]:
    """Generate LLM interview questions contextualised to the role and company."""
    detected = lang or _detect_language(company_context, opening_context)
    opening_section = (
        f"## Poste ciblé\n{opening_context}" if detected == "fr"
        else f"## Target position\n{opening_context}"
    ) if opening_context else ""

    prompt_tpl = _QUESTIONS_PROMPT_FR if detected == "fr" else _QUESTIONS_PROMPT_EN
    system = _QUESTIONS_SYSTEM_FR if detected == "fr" else _QUESTIONS_SYSTEM_EN

    prompt = prompt_tpl.format(
        n=n_questions,
        candidate_context=candidate_context,
        company_context=company_context,
        opening_section=opening_section,
        interview_type=interview_type,
    )

    try:
        raw = _call_llm(prompt, system, model=model, base_url=base_url)
        result = _parse_json(raw, fallback=[])
        if isinstance(result, list) and result:
            # Normalize each item
            return [
                {
                    "question_text": str(q.get("question_text", q.get("question", "?"))),
                    "question_type": str(q.get("question_type", "behavioral")),
                    "hint": str(q.get("hint", "")),
                }
                for q in result
                if isinstance(q, dict)
            ]
    except Exception:
        pass
    return []


# ---------------------------------------------------------------------------
# 2. Response feedback
# ---------------------------------------------------------------------------

_FEEDBACK_SYSTEM_FR = (
    "Tu es un coach entretien expert. "
    "Tu donnes des feedbacks précis, bienveillants et actionnables sur les réponses d'entretien. "
    "Tu réponds en JSON valide."
)

_FEEDBACK_SYSTEM_EN = (
    "You are an expert interview coach. "
    "You give precise, supportive and actionable feedback on interview answers. "
    "You always respond in valid JSON."
)

_FEEDBACK_PROMPT_FR = """\
Évalue cette réponse d'entretien.

## Question posée
{question}

## Réponse du candidat
{answer}

## Contexte candidat
{candidate_context}

## Format JSON attendu
{{
  "strengths": ["point fort 1", "point fort 2"],
  "gaps": ["lacune 1", "lacune 2"],
  "suggestion": "Comment améliorer cette réponse en 1-2 phrases",
  "score": 3
}}

Score de 1 (très faible) à 5 (excellent). Sois honnête et constructif."""

_FEEDBACK_PROMPT_EN = """\
Evaluate this interview answer.

## Question asked
{question}

## Candidate's answer
{answer}

## Candidate context
{candidate_context}

## Expected JSON format
{{
  "strengths": ["strength 1", "strength 2"],
  "gaps": ["gap 1", "gap 2"],
  "suggestion": "How to improve this answer in 1-2 sentences",
  "score": 3
}}

Score from 1 (very weak) to 5 (excellent). Be honest and constructive."""


def generate_response_feedback(
    question: str,
    answer: str,
    candidate_context: str,
    *,
    lang: str = "fr",
    model: str = _DEFAULT_MODEL,
    base_url: str = _DEFAULT_BASE_URL,
) -> dict[str, Any]:
    """Generate qualitative LLM feedback for a single interview answer."""
    system = _FEEDBACK_SYSTEM_FR if lang == "fr" else _FEEDBACK_SYSTEM_EN
    prompt_tpl = _FEEDBACK_PROMPT_FR if lang == "fr" else _FEEDBACK_PROMPT_EN
    prompt = prompt_tpl.format(
        question=question, answer=answer, candidate_context=candidate_context,
    )

    fallback = {"strengths": [], "gaps": [], "suggestion": "", "score": 0}
    try:
        raw = _call_llm(prompt, system, model=model, base_url=base_url)
        result = _parse_json(raw, fallback)
        if isinstance(result, dict):
            return {
                "strengths": result.get("strengths", []),
                "gaps": result.get("gaps", []),
                "suggestion": str(result.get("suggestion", "")),
                "score": int(result.get("score", 0)),
            }
    except Exception:
        pass
    return fallback


# ---------------------------------------------------------------------------
# 3. Session debrief
# ---------------------------------------------------------------------------

_DEBRIEF_SYSTEM_FR = (
    "Tu es un coach entretien senior. Tu fournis un bilan structuré et actionnable "
    "après une simulation d'entretien. Tu réponds en JSON valide."
)
_DEBRIEF_SYSTEM_EN = (
    "You are a senior interview coach. You provide a structured and actionable "
    "debrief after an interview simulation. You respond in valid JSON."
)

_DEBRIEF_PROMPT_FR = """\
Génère un bilan de simulation d'entretien.

## Questions et réponses
{qa_summary}

## Profil candidat
{candidate_context}

{opening_section}

## Format JSON
{{
  "strengths": ["point fort global 1", ...],
  "watch_points": ["point de vigilance 1", ...],
  "top_questions": ["meilleure réponse sur...", ...],
  "preparation_tips": ["conseil 1", "conseil 2", ...]
}}"""

_DEBRIEF_PROMPT_EN = """\
Generate an interview simulation debrief.

## Questions and answers
{qa_summary}

## Candidate profile
{candidate_context}

{opening_section}

## JSON format
{{
  "strengths": ["overall strength 1", ...],
  "watch_points": ["watch point 1", ...],
  "top_questions": ["best answer on...", ...],
  "preparation_tips": ["tip 1", "tip 2", ...]
}}"""


def generate_session_debrief(
    questions_and_answers: list[dict[str, str]],
    candidate_context: str,
    opening_context: str | None = None,
    *,
    lang: str = "fr",
    model: str = _DEFAULT_MODEL,
    base_url: str = _DEFAULT_BASE_URL,
) -> dict[str, Any]:
    """Generate an end-of-session debrief from all Q&A pairs."""
    qa_lines = []
    for i, qa in enumerate(questions_and_answers[:10], 1):
        q = qa.get("question", qa.get("question_text", "?"))
        a = qa.get("answer", qa.get("answer_text", "(no answer)"))
        score = qa.get("score", "")
        score_str = f" [score: {score}/5]" if score else ""
        qa_lines.append(f"Q{i}: {q}\nR{i}: {a}{score_str}")
    qa_summary = "\n\n".join(qa_lines)

    opening_section = (
        f"## Poste\n{opening_context}" if lang == "fr"
        else f"## Position\n{opening_context}"
    ) if opening_context else ""

    system = _DEBRIEF_SYSTEM_FR if lang == "fr" else _DEBRIEF_SYSTEM_EN
    prompt_tpl = _DEBRIEF_PROMPT_FR if lang == "fr" else _DEBRIEF_PROMPT_EN
    prompt = prompt_tpl.format(
        qa_summary=qa_summary,
        candidate_context=candidate_context,
        opening_section=opening_section,
    )

    fallback = {"strengths": [], "watch_points": [], "top_questions": [], "preparation_tips": []}
    try:
        raw = _call_llm(prompt, system, model=model, base_url=base_url)
        result = _parse_json(raw, fallback)
        if isinstance(result, dict):
            return {k: result.get(k, []) for k in fallback}
    except Exception:
        pass
    return fallback


# ---------------------------------------------------------------------------
# 4. Salary brief
# ---------------------------------------------------------------------------

_SALARY_SYSTEM_FR = (
    "Tu es un expert en négociation salariale tech. "
    "Tu fournis des conseils pratiques basés sur les signaux disponibles. "
    "Tu réponds en JSON valide."
)
_SALARY_SYSTEM_EN = (
    "You are an expert in tech salary negotiation. "
    "You provide practical advice based on available signals. "
    "You respond in valid JSON."
)

_SALARY_PROMPT_FR = """\
Génère un brief de négociation salariale pour ce contexte.

## Profil candidat
{candidate_context}

## Entreprise ciblée
{company_context}

{opening_section}

## Format JSON
{{
  "range_estimate": "fourchette estimée ex: 45k-55k EUR/an",
  "candidate_arguments": ["argument 1", "argument 2"],
  "employer_counterarguments": ["contre-argument fréquent 1 et réponse suggérée"]
}}"""

_SALARY_PROMPT_EN = """\
Generate a salary negotiation brief for this context.

## Candidate profile
{candidate_context}

## Target company
{company_context}

{opening_section}

## JSON format
{{
  "range_estimate": "estimated range e.g.: 55k-75k USD/year",
  "candidate_arguments": ["argument 1", "argument 2"],
  "employer_counterarguments": ["common counter-argument 1 and suggested response"]
}}"""


def generate_salary_brief(
    candidate_context: str,
    opening_context: str | None,
    company_context: str,
    *,
    lang: str = "fr",
    model: str = _DEFAULT_MODEL,
    base_url: str = _DEFAULT_BASE_URL,
) -> dict[str, Any]:
    """Generate a salary negotiation brief."""
    opening_section = (
        f"## Poste\n{opening_context}" if lang == "fr"
        else f"## Position\n{opening_context}"
    ) if opening_context else ""

    system = _SALARY_SYSTEM_FR if lang == "fr" else _SALARY_SYSTEM_EN
    prompt_tpl = _SALARY_PROMPT_FR if lang == "fr" else _SALARY_PROMPT_EN
    prompt = prompt_tpl.format(
        candidate_context=candidate_context,
        company_context=company_context,
        opening_section=opening_section,
    )

    fallback = {"range_estimate": "unknown", "candidate_arguments": [], "employer_counterarguments": []}
    try:
        raw = _call_llm(prompt, system, model=model, base_url=base_url)
        result = _parse_json(raw, fallback)
        if isinstance(result, dict):
            return {k: result.get(k, v) for k, v in fallback.items()}
    except Exception:
        pass
    return fallback


# ---------------------------------------------------------------------------
# 5. Company brief for interview
# ---------------------------------------------------------------------------

_COMPANY_BRIEF_SYSTEM_FR = (
    "Tu es un coach entretien expert. Tu prépares les candidats à leurs entretiens "
    "avec des briefs entreprise concis et actionnables. Tu réponds en JSON valide."
)
_COMPANY_BRIEF_SYSTEM_EN = (
    "You are an expert interview coach. You prepare candidates for their interviews "
    "with concise, actionable company briefs. You respond in valid JSON."
)

_COMPANY_BRIEF_PROMPT_FR = """\
Génère un brief entreprise pour préparer un entretien.

## Entreprise
{company_context}

## Profil candidat
{candidate_context}

## Format JSON
{{
  "key_facts": ["fait clé 1", "fait clé 2", "fait clé 3"],
  "tech_signals": ["signal technique 1 à mentionner"],
  "questions_to_ask": ["question pertinente à poser à l'intervieweur 1"],
  "positioning_angle": "Angle de positionnement recommandé en 1 phrase"
}}"""

_COMPANY_BRIEF_PROMPT_EN = """\
Generate a company brief to prepare for an interview.

## Company
{company_context}

## Candidate profile
{candidate_context}

## JSON format
{{
  "key_facts": ["key fact 1", "key fact 2", "key fact 3"],
  "tech_signals": ["tech signal 1 to mention"],
  "questions_to_ask": ["relevant question to ask the interviewer 1"],
  "positioning_angle": "Recommended positioning angle in 1 sentence"
}}"""


def generate_company_brief(
    company_context: str,
    candidate_context: str,
    *,
    lang: str = "fr",
    model: str = _DEFAULT_MODEL,
    base_url: str = _DEFAULT_BASE_URL,
) -> dict[str, Any]:
    """Generate a company brief for interview preparation."""
    system = _COMPANY_BRIEF_SYSTEM_FR if lang == "fr" else _COMPANY_BRIEF_SYSTEM_EN
    prompt_tpl = _COMPANY_BRIEF_PROMPT_FR if lang == "fr" else _COMPANY_BRIEF_PROMPT_EN
    prompt = prompt_tpl.format(
        company_context=company_context,
        candidate_context=candidate_context,
    )

    fallback = {"key_facts": [], "tech_signals": [], "questions_to_ask": [], "positioning_angle": ""}
    try:
        raw = _call_llm(prompt, system, model=model, base_url=base_url)
        result = _parse_json(raw, fallback)
        if isinstance(result, dict):
            return {k: result.get(k, v) for k, v in fallback.items()}
    except Exception:
        pass
    return fallback
