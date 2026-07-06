"""Interactive LLM-driven dialogue to enrich local skill profile.

EVO-0074 — Extraction compétences par dialogue interactif (LLM).
"""

from __future__ import annotations

import json
import re
import sqlite3
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Callable

LLMFn = Callable[[str], str]

# Skill categories recognised by the dialogue.
SKILL_CATEGORIES = [
    "programming_language",
    "framework",
    "devops",
    "cloud",
    "database",
    "soft_skill",
    "methodology",
    "sector",
    "language",
    "education",
    "tool",
    "other",
]

# Domains to probe when the profile is sparse.
_GAP_DOMAINS = [
    ("technical_skills", "Compétences techniques (langages, frameworks, outils)"),
    ("devops_cloud", "DevOps / Cloud / infrastructure"),
    ("soft_skills", "Soft skills et méthodes de travail"),
    ("sectors", "Secteurs et domaines métier"),
    ("education", "Diplômes et formations"),
    ("languages", "Langues parlées / écrites"),
]

_QUESTION_SYSTEM_PROMPT = (
    "You are a professional career coach conducting a brief skills-discovery interview. "
    "Ask one clear, focused, open-ended question in the same language as the user's existing profile context. "
    "Never ask multiple questions at once. Never list options. "
    "Be concise (1-2 sentences max). Do NOT add commentary, greetings, or preamble."
)

_PARSE_SYSTEM_PROMPT = (
    "You are a strict JSON extraction API. "
    "Given a question asked to a candidate and their answer, extract structured facts. "
    "Reply with exactly one valid JSON object. "
    "The object must have keys: "
    "  'skills' (array of strings — technical skills, tools, languages, frameworks), "
    "  'years_by_skill' (object mapping skill to integer years or null), "
    "  'soft_skills' (array of strings), "
    "  'sectors' (array of strings), "
    "  'education' (array of strings — degrees or training), "
    "  'languages' (array of strings — spoken/written human languages), "
    "  'context_notes' (string or null — brief free-text note). "
    "Return empty arrays for missing categories. "
    "First character must be { and last must be }."
)

_SKILLS_PROMPT_TEMPLATE = (
    "Question asked: {question}\n"
    "Candidate answer: {answer}\n\n"
    "Extract structured facts as described."
)

_QUESTION_PROMPT_TEMPLATE = (
    "The candidate's existing profile context:\n{context}\n\n"
    "Domain to explore: {domain_label}\n\n"
    "Ask one focused question to discover what this candidate knows about this domain."
)


@dataclass(frozen=True)
class SessionResult:
    skills_added: list[str] = field(default_factory=list)
    fields_updated: list[str] = field(default_factory=list)
    questions_asked: int = 0


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------


def analyse_profile_gaps(
    connection: sqlite3.Connection,
    *,
    user_id: int = 1,
    require_profile_signal: bool = False,
) -> list[str]:
    """Return a list of domain keys where the local profile is sparse.

    The order of the returned list reflects recommended question priority.

    ``user_id`` selects whose profile and CV are inspected.  Defaults to 1 to
    preserve existing CLI / internal caller behaviour.

    ``require_profile_signal`` is for product UI/API paths: when true, a
    completely empty profile returns no gaps instead of inventing missing
    domains before the user has provided any information.
    """
    existing_skills: set[str] = set()
    for row in connection.execute("SELECT skill FROM user_skills;").fetchall():
        existing_skills.add(row[0].lower())
    has_profile_signal = False

    profile = connection.execute(
        """
        SELECT skills_required, skills_nice_to_have, first_name, last_name,
               onsite_zones
        FROM user_profile WHERE user_id = ?;
        """,
        (user_id,),
    ).fetchone()
    if profile:
        for blob in profile[:2]:
            if blob:
                has_profile_signal = True
                for s in re.split(r"[,;\n]+", blob):
                    s = s.strip()
                    if s:
                        existing_skills.add(s.lower())
        if any(profile[index] for index in range(2, len(profile))):
            has_profile_signal = True

    cv = connection.execute(
        "SELECT core_skills, education_entries, languages FROM cv_profile WHERE user_id = ?;",
        (user_id,),
    ).fetchone()
    cv_skills: set[str] = set()
    cv_education: list[str] = []
    cv_languages: list[str] = []
    if cv:
        if cv[0]:
            has_profile_signal = True
            for s in re.split(r"[,;\n]+", cv[0]):
                s = s.strip()
                if s:
                    cv_skills.add(s.lower())
        if cv[1]:
            try:
                cv_education = json.loads(cv[1]) or []
                has_profile_signal = has_profile_signal or bool(cv_education)
            except (json.JSONDecodeError, TypeError):
                cv_education = []
        if cv[2]:
            try:
                cv_languages = json.loads(cv[2]) or []
                has_profile_signal = has_profile_signal or bool(cv_languages)
            except (json.JSONDecodeError, TypeError):
                cv_languages = []

    if require_profile_signal and not has_profile_signal:
        return []

    gaps: list[str] = []
    # Always include technical skills if fewer than 5 known skills
    all_skills = existing_skills | cv_skills
    if len(all_skills) < 5:
        gaps.append("technical_skills")
    if len(all_skills) < 10:
        gaps.append("devops_cloud")
    if not any(kw in s for s in all_skills for kw in ("soft", "communic", "leadership", "team")):
        gaps.append("soft_skills")

    gaps.append("sectors")

    if not cv_education:
        gaps.append("education")
    if not cv_languages:
        gaps.append("languages")

    # Deduplicate while preserving order
    seen: set[str] = set()
    ordered: list[str] = []
    for g in gaps:
        if g not in seen:
            seen.add(g)
            ordered.append(g)
    return ordered


def generate_question(gap: str, context: dict, llm_fn: LLMFn) -> str:
    """Generate a single focused question for the given skill gap domain.

    ``context`` is a dict with string values describing what is already known.
    ``llm_fn`` is a callable(prompt: str) -> str.
    """
    domain_label = dict(_GAP_DOMAINS).get(gap, gap)
    context_text = "\n".join(
        f"- {k}: {v}" for k, v in context.items() if v
    ) or "No context available."
    prompt = _QUESTION_PROMPT_TEMPLATE.format(
        context=context_text,
        domain_label=domain_label,
    )
    full_prompt = f"{_QUESTION_SYSTEM_PROMPT}\n\n{prompt}"
    return llm_fn(full_prompt).strip()


def parse_answer(question: str, answer: str, llm_fn: LLMFn) -> dict:
    """Extract structured facts from a raw answer using the LLM.

    Returns a dict with keys: skills, years_by_skill, soft_skills, sectors,
    education, languages, context_notes.
    """
    prompt = _SKILLS_PROMPT_TEMPLATE.format(question=question, answer=answer)
    full_prompt = f"{_PARSE_SYSTEM_PROMPT}\n\n{prompt}"
    raw = llm_fn(full_prompt).strip()
    parsed = _safe_parse_json(raw)
    return _normalize_facts(parsed)


def run_skills_session(
    connection: sqlite3.Connection,
    llm_fn: LLMFn,
    max_questions: int = 10,
    *,
    input_fn: Callable[..., str] | None = None,
    print_fn: Callable[[str], None] | None = None,
) -> SessionResult:
    """Run the interactive skills enrichment dialogue in the terminal.

    ``input_fn`` and ``print_fn`` are injectable for testing (default: built-ins).
    Returns a ``SessionResult`` with aggregate counts.
    """
    _input = input_fn or input
    _print = print_fn or print

    session_id = str(uuid.uuid4())
    gaps = analyse_profile_gaps(connection)
    context = _build_context(connection)

    skills_added: list[str] = []
    fields_updated: list[str] = []
    questions_asked = 0
    asked_gaps: list[str] = []

    _print("\n=== Enrichissement du profil de compétences ===")
    _print("Tapez 'stop' pour terminer, 'skip' pour sauter une question.\n")

    for gap in gaps:
        if questions_asked >= max_questions:
            break

        question = generate_question(gap, context, llm_fn)
        _print(f"Q: {question}")

        raw_answer = _input("> ").strip()

        if raw_answer.lower() == "stop":
            _print("Session interrompue.")
            break
        if raw_answer.lower() == "skip":
            _print("Question ignorée.")
            questions_asked += 1
            asked_gaps.append(gap)
            _log_dialogue(connection, session_id, question, "(skipped)", None)
            continue

        # --- attempt to parse, with one reformulation on ambiguity ---
        facts = parse_answer(question, raw_answer, llm_fn)
        if _is_ambiguous_answer(facts) and questions_asked < max_questions - 1:
            _print("Je n'ai pas bien compris. Pourriez-vous préciser ?")
            raw_answer2 = _input("> ").strip()
            if raw_answer2.lower() not in {"stop", "skip"}:
                facts2 = parse_answer(question, raw_answer2, llm_fn)
                facts = _merge_facts(facts, facts2)
                raw_answer = f"{raw_answer} | {raw_answer2}"
            elif raw_answer2.lower() == "stop":
                _log_dialogue(connection, session_id, question, raw_answer, None)
                questions_asked += 1
                _print("Session interrompue.")
                break

        _log_dialogue(connection, session_id, question, raw_answer, facts)
        new_skills = _persist_facts(connection, facts, gap)
        skills_added.extend(new_skills)
        if new_skills:
            fields_updated.append(gap)
            context = _build_context(connection)  # refresh after persist

        questions_asked += 1
        asked_gaps.append(gap)

    _print(f"\n=== Résumé ===")
    _print(f"Questions posées : {questions_asked}")
    _print(f"Compétences ajoutées : {len(skills_added)}")
    if skills_added:
        _print("  " + ", ".join(skills_added))

    connection.commit()
    return SessionResult(
        skills_added=skills_added,
        fields_updated=list(dict.fromkeys(fields_updated)),
        questions_asked=questions_asked,
    )


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------


def _build_context(connection: sqlite3.Connection) -> dict:
    context: dict = {}
    profile = connection.execute(
        "SELECT first_name, last_name, skills_required FROM user_profile WHERE id = 1;"
    ).fetchone()
    if profile:
        if profile[0] or profile[1]:
            context["name"] = " ".join(filter(None, [profile[0], profile[1]]))
        if profile[2]:
            context["known_skills"] = profile[2]

    cv = connection.execute(
        "SELECT core_skills, target_roles FROM cv_profile WHERE id = 1;"
    ).fetchone()
    if cv:
        if cv[0]:
            context["core_skills"] = cv[0]
        if cv[1]:
            context["target_roles"] = cv[1]

    skills_rows = connection.execute(
        "SELECT skill FROM user_skills ORDER BY updated_at DESC LIMIT 20;"
    ).fetchall()
    if skills_rows:
        context["enriched_skills"] = ", ".join(r[0] for r in skills_rows)

    return context


def _log_dialogue(
    connection: sqlite3.Connection,
    session_id: str,
    question: str,
    raw_answer: str,
    facts: dict | None,
) -> None:
    facts_json = json.dumps(facts, ensure_ascii=False) if facts else None
    connection.execute(
        """
        INSERT INTO profile_dialogue_log (session_id, asked_at, question, raw_answer, facts_extracted)
        VALUES (?, ?, ?, ?, ?);
        """,
        (
            session_id,
            datetime.now(timezone.utc).isoformat(),
            question,
            raw_answer,
            facts_json,
        ),
    )


def _persist_facts(
    connection: sqlite3.Connection,
    facts: dict,
    source_domain: str,
) -> list[str]:
    """Upsert extracted facts into user_skills. Returns list of new skill names."""
    added: list[str] = []
    now = datetime.now(timezone.utc).isoformat()

    category_map: dict[str, str] = {
        "technical_skills": "programming_language",
        "devops_cloud": "devops",
        "soft_skills": "soft_skill",
        "sectors": "sector",
        "education": "education",
        "languages": "language",
    }
    default_category = category_map.get(source_domain, "other")

    for skill in facts.get("skills", []):
        skill = skill.strip()
        if not skill:
            continue
        years = facts.get("years_by_skill", {}).get(skill)
        notes = facts.get("context_notes") or None
        existing = connection.execute(
            "SELECT id FROM user_skills WHERE skill = ?;", (skill,)
        ).fetchone()
        if existing:
            connection.execute(
                """
                UPDATE user_skills
                SET years_experience = COALESCE(?, years_experience),
                    context_notes = COALESCE(?, context_notes),
                    updated_at = ?
                WHERE skill = ?;
                """,
                (years, notes, now, skill),
            )
        else:
            connection.execute(
                """
                INSERT INTO user_skills (skill, category, source, years_experience, context_notes, confidence, created_at, updated_at)
                VALUES (?, ?, 'dialogue', ?, ?, 1.0, ?, ?);
                """,
                (skill, default_category, years, notes, now, now),
            )
            added.append(skill)

    for skill in facts.get("soft_skills", []):
        skill = skill.strip()
        if not skill:
            continue
        existing = connection.execute(
            "SELECT id FROM user_skills WHERE skill = ?;", (skill,)
        ).fetchone()
        if not existing:
            connection.execute(
                """
                INSERT INTO user_skills (skill, category, source, confidence, created_at, updated_at)
                VALUES (?, 'soft_skill', 'dialogue', 0.9, ?, ?);
                """,
                (skill, now, now),
            )
            added.append(skill)

    for lang in facts.get("languages", []):
        lang = lang.strip()
        if not lang:
            continue
        existing = connection.execute(
            "SELECT id FROM user_skills WHERE skill = ?;", (lang,)
        ).fetchone()
        if not existing:
            connection.execute(
                """
                INSERT INTO user_skills (skill, category, source, confidence, created_at, updated_at)
                VALUES (?, 'language', 'dialogue', 1.0, ?, ?);
                """,
                (lang, now, now),
            )
            added.append(lang)

    return added


def _is_ambiguous_answer(facts: dict) -> bool:
    """Return True when the parsed facts are essentially empty."""
    total = (
        len(facts.get("skills", []))
        + len(facts.get("soft_skills", []))
        + len(facts.get("sectors", []))
        + len(facts.get("education", []))
        + len(facts.get("languages", []))
    )
    return total == 0 and not facts.get("context_notes")


def _merge_facts(a: dict, b: dict) -> dict:
    merged: dict = {}
    for key in ("skills", "soft_skills", "sectors", "education", "languages"):
        merged[key] = list(dict.fromkeys(a.get(key, []) + b.get(key, [])))
    ybs: dict = dict(a.get("years_by_skill", {}))
    ybs.update(b.get("years_by_skill", {}))
    merged["years_by_skill"] = ybs
    notes_a = a.get("context_notes") or ""
    notes_b = b.get("context_notes") or ""
    merged["context_notes"] = (
        " ".join(filter(None, [notes_a, notes_b])) or None
    )
    return merged


def _safe_parse_json(text: str) -> dict:
    text = text.strip()
    # Strip <think>...</think> blocks emitted by reasoning models (e.g. qwen3)
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL).strip()
    # Strip markdown code fences if any
    text = re.sub(r"^```(?:json)?\s*", "", text)
    text = re.sub(r"\s*```$", "", text)
    # Find first { ... } block
    m = re.search(r"\{.*\}", text, re.DOTALL)
    if m:
        try:
            return json.loads(m.group(0))
        except json.JSONDecodeError:
            pass
    return {}


def _normalize_facts(raw: dict) -> dict:
    def _to_str_list(val) -> list[str]:
        if isinstance(val, list):
            return [str(v).strip() for v in val if v and str(v).strip()]
        if isinstance(val, str) and val.strip():
            return [v.strip() for v in re.split(r"[,;\n]+", val) if v.strip()]
        return []

    def _to_dict(val) -> dict:
        if isinstance(val, dict):
            return {str(k): v for k, v in val.items()}
        return {}

    return {
        "skills": _to_str_list(raw.get("skills")),
        "years_by_skill": _to_dict(raw.get("years_by_skill")),
        "soft_skills": _to_str_list(raw.get("soft_skills")),
        "sectors": _to_str_list(raw.get("sectors")),
        "education": _to_str_list(raw.get("education")),
        "languages": _to_str_list(raw.get("languages")),
        "context_notes": raw.get("context_notes") or None,
    }
