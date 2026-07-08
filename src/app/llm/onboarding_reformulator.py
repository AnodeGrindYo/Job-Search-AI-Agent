"""Onboarding answer reformulation through the local model layer."""

from __future__ import annotations

import json
import logging
import re
from typing import Any, Callable

from app.llm.ollama_client import generate

logger = logging.getLogger(__name__)

SUPPORTED_LANGUAGES = {"fr", "en", "es"}
DEFAULT_ONBOARDING_MODEL = "qwen3.5"
FALLBACK_ONBOARDING_MODELS = ("qwen3:8b",)

_SYSTEM_PROMPT = (
    "You are a career onboarding assistant for a local-first job prospecting tool. "
    "Convert raw user answers into the requested JSON object only. "
    "Do not invent facts that are not supported by the answers."
)

_STEP_PROMPTS: dict[int, str] = {
    1: (
        "The user is describing their professional background.\n"
        "Language: {language}\n"
        "Raw answers:\n{answers}\n\n"
        "Return JSON with these keys only: headline, summary, experiences, "
        "education_entries."
    ),
    2: (
        "The user is describing skills and tools.\n"
        "Language: {language}\n"
        "Raw answers:\n{answers}\n\n"
        "Return JSON with these keys only: skills_required, skills_nice_to_have, "
        "core_skills."
    ),
    3: (
        "The user is describing target roles, geography, remote work, and salary.\n"
        "Language: {language}\n"
        "Raw answers:\n{answers}\n\n"
        "Return JSON with these keys only: target_roles, remote_level, min_salary, "
        "max_salary, salary_currency, onsite_zones."
    ),
    4: (
        "The user is describing motivation, sectors to seek or avoid, and portfolio.\n"
        "Language: {language}\n"
        "Raw answers:\n{answers}\n\n"
        "Return JSON with these keys only: motivation, preferred_industries, "
        "blacklisted_sectors, blacklisted_companies, blacklisted_keywords, portfolio_url."
    ),
    5: (
        "The user is reviewing their complete onboarding profile.\n"
        "Language: {language}\n"
        "Raw answers:\n{answers}\n"
        "Accumulated structured profile:\n{accumulated}\n\n"
        "Return JSON with these keys only: headline, summary, review_notes."
    ),
}


def _strip_thinking_tags(text: str) -> str:
    return re.sub(r"<thinking>.*?</thinking>", "", text, flags=re.DOTALL)


def _strip_markdown_fences(text: str) -> str:
    stripped = text.strip()
    if not stripped.startswith("```"):
        return stripped

    lines = stripped.splitlines()
    if len(lines) >= 3 and lines[-1].strip() == "```":
        return "\n".join(lines[1:-1]).strip()
    return stripped.strip("`").strip()


def _extract_first_json_object(text: str) -> str | None:
    start = text.find("{")
    if start < 0:
        return None

    depth = 0
    in_string = False
    escaped = False
    for index in range(start, len(text)):
        char = text[index]
        if in_string:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == '"':
                in_string = False
            continue

        if char == '"':
            in_string = True
        elif char == "{":
            depth += 1
        elif char == "}":
            depth -= 1
            if depth == 0:
                return text[start : index + 1]
    return None


def _parse_json_response(text: str) -> dict[str, Any] | None:
    cleaned = _strip_markdown_fences(_strip_thinking_tags(text)).strip()

    for candidate in (cleaned, _extract_first_json_object(cleaned)):
        if candidate is None:
            continue
        try:
            parsed = json.loads(candidate)
        except (json.JSONDecodeError, TypeError, ValueError):
            continue
        if isinstance(parsed, dict):
            return parsed

    logger.debug("Failed to parse onboarding LLM response as JSON")
    return None


def _format_answers(answers: dict[str, str]) -> str:
    return "\n".join(
        f"- {key}: {value}" for key, value in sorted(answers.items()) if value.strip()
    )


def _split_terms(text: str) -> list[str]:
    terms: list[str] = []
    for raw in re.split(r"[,;\n]+|\bet\b|\bou\b", text, flags=re.IGNORECASE):
        item = raw.strip(" .:-")
        if len(item) >= 3 and item.lower() not in {"non", "oui", "rien"}:
            terms.append(item)
    return terms[:10]


def _clean_skill_term(value: str) -> str:
    item = value.strip(" .:-")
    item = re.sub(r"^(je\s+suis|je\s+sais\s+faire|je\s+sais|je\s+peux|j[' ]?ai|un\s+peu)\s+", "", item, flags=re.IGNORECASE)
    item = re.sub(r"^(des?|les?|la|le)\s+", "", item, flags=re.IGNORECASE)
    item = re.sub(r"\s+", " ", item).strip(" .:-")
    return item


def _split_skill_terms(text: str) -> list[str]:
    prepared = re.sub(r"\bje\s+sais\s+faire\b", ",", text, flags=re.IGNORECASE)
    prepared = re.sub(r"\bje\s+suis\b", ",", prepared, flags=re.IGNORECASE)
    prepared = re.sub(r"\bj[' ]?apprends\b", ",j'apprends", prepared, flags=re.IGNORECASE)
    prepared = re.sub(r"\bmais\b", ",", prepared, flags=re.IGNORECASE)
    terms: list[str] = []
    for raw in re.split(r"[,;\n.]+|\bet\b|\bou\b", prepared, flags=re.IGNORECASE):
        item = _clean_skill_term(raw)
        normalized = item.lower()
        if len(item) < 3 or normalized in {"non", "oui", "rien", "pas les tableaux compliques"}:
            continue
        if item not in terms:
            terms.append(item)
    return terms[:12]


def _combined_answers(answers: dict[str, str]) -> str:
    return " ".join(value.strip() for value in answers.values() if value.strip())


def _remote_level(text: str) -> str | None:
    normalized = text.lower()
    if "full remote" in normalized or "100%" in normalized or "teletravail complet" in normalized:
        return "full_remote"
    if "hybride" in normalized or "hybrid" in normalized:
        return "hybrid"
    if "sur site" in normalized or "presentiel" in normalized:
        return "onsite"
    return None


def _onsite_zones(text: str) -> list[str]:
    zones: list[str] = []
    for token in re.split(r"[,;/\n]+", text):
        candidate = token.strip(" .")
        if not candidate:
            continue
        words = candidate.split()
        if 1 <= len(words) <= 3 and any(word[:1].isupper() for word in words):
            zones.append(candidate)
    return zones[:6]


def _deterministic_reformulate_step(
    step: int,
    answers: dict[str, str],
    accumulated: dict[str, Any] | None,
) -> dict[str, Any] | None:
    del accumulated
    text = _combined_answers(answers)
    if not text:
        return None

    if step == 1:
        return {
            "headline": next(iter(answers.values()), "").strip()[:120],
            "summary": text[:600],
            "experiences": [
                {"raw_text": value.strip()}
                for value in answers.values()
                if value.strip()
            ],
            "education_entries": [],
        }
    if step == 2:
        skills = _split_skill_terms(text)
        return {
            "skills_required": skills[:8],
            "skills_nice_to_have": [],
            "core_skills": skills,
        }
    if step == 3:
        role_text = " ".join(
            value for key, value in answers.items() if key in {"postes", "roles", "target_roles"}
        )
        geography_text = " ".join(
            value
            for key, value in answers.items()
            if key in {"geographie", "geography", "zones", "location", "location_constraints"}
        )
        if role_text or geography_text:
            target_roles = _split_terms(role_text)
        else:
            target_roles = _split_terms(text)[:3]
            geography_text = text
        return {
            "target_roles": target_roles,
            "remote_level": _remote_level(text),
            "min_salary": None,
            "max_salary": None,
            "salary_currency": "EUR",
            "onsite_zones": _onsite_zones(geography_text),
        }
    if step == 4:
        deal_breaker_text = " ".join(
            value
            for key, value in answers.items()
            if key in {"secteurs", "avoid", "limites", "deal_breakers"}
        )
        return {
            "motivation": text[:500],
            "preferred_industries": [],
            "blacklisted_sectors": _split_terms(deal_breaker_text),
            "blacklisted_companies": [],
            "blacklisted_keywords": _split_terms(deal_breaker_text)[:8],
            "portfolio_url": None,
        }
    if step == 5:
        return {
            "review_notes": text[:600],
        }
    return None


def reformulate_step(
    step: int,
    answers: dict[str, str],
    *,
    language: str = "fr",
    accumulated: dict[str, Any] | None = None,
    model: str | None = None,
    generate_fn: Callable[..., str] | None = None,
) -> dict[str, Any] | None:
    """Return structured profile fields for one onboarding step."""
    if step not in _STEP_PROMPTS:
        logger.debug("Unknown onboarding step: %d", step)
        return None
    if language not in SUPPORTED_LANGUAGES:
        logger.debug("Unsupported onboarding language: %s", language)
        return None

    if generate_fn is None:
        deterministic = _deterministic_reformulate_step(step, answers, accumulated)
        if deterministic is not None:
            return deterministic

    prompt = _STEP_PROMPTS[step].format(
        language=language,
        answers=_format_answers(answers),
        accumulated=json.dumps(accumulated or {}, ensure_ascii=False, sort_keys=True),
    )
    call_generate = generate_fn or generate

    models_to_try = []
    for candidate in (model, DEFAULT_ONBOARDING_MODEL, *FALLBACK_ONBOARDING_MODELS):
        if not candidate:
            continue
        normalized = str(candidate).strip()
        if normalized and normalized not in models_to_try:
            models_to_try.append(normalized)

    for candidate_model in models_to_try:
        try:
            response = call_generate(
                prompt,
                model=candidate_model,
                system=_SYSTEM_PROMPT,
                temperature=0.1,
            )
        except Exception as exc:
            logger.debug(
                "Onboarding LLM generation failed for step %d with model %s: %s",
                step,
                candidate_model,
                exc,
            )
            continue

        parsed = _parse_json_response(response)
        if parsed is not None:
            return parsed

        logger.debug(
            "Onboarding LLM returned non-JSON response for step %d with model %s",
            step,
            candidate_model,
        )

    return None


def build_accumulated_profile(step_results: dict[int | str, dict[str, Any]]) -> dict[str, Any]:
    """Merge completed onboarding step outputs into one profile snapshot."""
    accumulated: dict[str, Any] = {}
    for step_number in sorted(step_results, key=lambda value: int(value)):
        result = step_results[step_number]
        if isinstance(result, dict):
            accumulated.update(result)
    return accumulated
