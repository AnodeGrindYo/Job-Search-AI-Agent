"""Letter engine — DB-backed cover letter generation and persistence.

Reads user identity and CV profile from DB (user_profile + cv_profile tables),
generates a personalised cover letter via the local LLM, and persists the
result in the ``applications`` table (``cover_letter_body`` column, added by
INIT-0067).

This module is the core of EVO-0025 and replaces the file-based
``motivation_letters`` pipeline step.

Architecture notes
------------------
* No user-data JSON file is required — all context is read from DB.
* Portfolio evidence (FastJobCrawler) is always injected.
* LLM generation is delegated to ``app.llm.motivation_writer`` helpers so
  prompt templates and language detection stay in one place.
* Persistence is done via a simple INSERT-or-UPDATE against the existing
  ``applications`` table; no schema changes are needed here.
"""

from __future__ import annotations

import sqlite3
import json
import re
from datetime import datetime, timezone
from typing import Any

# ---------------------------------------------------------------------------
# Portfolio evidence — always injected in user context
# ---------------------------------------------------------------------------

_FASTJOBCRAWLER_EVIDENCE = (
    "Projet personnel: FastJobCrawler — "
    "système local AI-driven de prospection d'emploi (Python, SQLite, FastAPI, React, "
    "Crawl4AI, Ollama). Automatise la découverte d'offres, la qualification par LLM, "
    "la génération de CV et de lettres de motivation adaptés par offre. "
    "Démontre une maîtrise end-to-end de l'IA appliquée et du développement full-stack."
)


# ---------------------------------------------------------------------------
# DB-backed user context builder
# ---------------------------------------------------------------------------

def _json_object(value: Any) -> dict[str, Any]:
    if not value:
        return {}
    if isinstance(value, dict):
        return value
    try:
        parsed = json.loads(str(value))
    except (TypeError, ValueError):
        return {}
    return parsed if isinstance(parsed, dict) else {}


def _json_list(value: Any) -> list[Any]:
    if not value:
        return []
    if isinstance(value, list):
        return value
    try:
        parsed = json.loads(str(value))
    except (TypeError, ValueError):
        return []
    return parsed if isinstance(parsed, list) else []


def _repo_primary_language(repo: dict[str, Any]) -> str | None:
    languages = _json_object(repo.get("languages_json"))
    if not languages:
        return None
    return max(languages.items(), key=lambda item: item[1])[0]


def _repo_relevance_score(repo: dict[str, Any], target_text: str | None) -> tuple[int, int]:
    stars = int(repo.get("stars") or 0)
    if not target_text:
        return (0, stars)

    normalized_text = target_text.lower()
    topics = [str(topic).lower() for topic in _json_list(repo.get("topics_json"))]
    skills = [str(skill).lower() for skill in _json_list(repo.get("skills_json"))]
    language = (_repo_primary_language(repo) or "").lower()
    terms = [term for term in [*topics, *skills, language] if term]

    matches = 0
    for term in terms:
        pattern = r"(?<![a-z0-9])" + re.escape(term) + r"(?![a-z0-9])"
        if re.search(pattern, normalized_text):
            matches += 1
    return (matches, stars)


def _github_repo_context_lines(
    connection: sqlite3.Connection,
    target_text: str | None = None,
    *,
    limit: int = 3,
) -> list[str]:
    from app.github_skills.persistence import get_github_repos

    repos = get_github_repos(connection)
    if not repos:
        return []

    ordered = sorted(
        repos,
        key=lambda repo: _repo_relevance_score(repo, target_text),
        reverse=True,
    )
    lines = ["Projets GitHub notables:"]
    for repo in ordered[:limit]:
        name = repo.get("repo_name") or repo.get("full_name") or "repo"
        description = str(repo.get("summary") or repo.get("description") or "").strip()
        if len(description) > 150:
            description = description[:147].rstrip() + "..."
        language = _repo_primary_language(repo) or "langage non detecte"
        if description:
            lines.append(f"- {name}: {description} (langage principal: {language})")
        else:
            lines.append(f"- {name}: langage principal {language}")
    return lines


def _opening_target_text(opening: dict[str, Any] | None) -> str | None:
    if not opening:
        return None
    values = [
        opening.get("raw_title"),
        opening.get("normalized_title"),
        opening.get("description_text"),
        opening.get("relevance_reasons"),
    ]
    return " ".join(str(value) for value in values if value)


def build_user_context_from_db(
    connection: sqlite3.Connection,
    target_text: str | None = None,
) -> str:
    """Build an LLM-ready user profile text block from DB.

    Reads ``user_profile`` (identity fields from INIT-0098) and ``cv_profile``
    (headline, summary, experiences, education, projects from EVO-0030).
    FastJobCrawler evidence is always appended regardless of profile state.
    """
    from app.qualification.profile import get_profile
    from app.cv_profile import get_cv_profile

    profile = get_profile(connection)
    cv = get_cv_profile(connection)

    parts: list[str] = []

    if profile:
        name_parts = [p for p in [profile.first_name, profile.last_name] if p]
        if name_parts:
            parts.append(f"Nom: {' '.join(name_parts)}")
        if profile.email:
            parts.append(f"Email: {profile.email}")
        if profile.skills_required:
            parts.append(f"Compétences: {', '.join(profile.skills_required)}")
        if profile.onsite_zones:
            parts.append(f"Zones préférées: {', '.join(profile.onsite_zones)}")

    if cv:
        if cv.headline:
            parts.append(f"Titre: {cv.headline}")
        if cv.summary:
            parts.append(f"Bio: {cv.summary}")
        if cv.target_roles:
            parts.append(f"Rôles ciblés: {', '.join(cv.target_roles)}")
        if cv.core_skills:
            parts.append(f"Compétences clés: {', '.join(cv.core_skills)}")
        for exp in cv.experiences[:5]:
            role = exp.get("role") or exp.get("title", "?")
            company = exp.get("company", "?")
            start = exp.get("start_date", "?")
            end = exp.get("end_date", "?")
            desc = str(exp.get("description", ""))[:200]
            parts.append(
                f"Expérience: {role} chez {company} ({start}-{end}): {desc}"
            )
        for edu in cv.education_entries[:3]:
            degree = edu.get("degree", "?")
            institution = edu.get("institution", "?")
            year = edu.get("year", "?")
            parts.append(f"Formation: {degree} à {institution} ({year})")
        for proj in cv.projects[:3]:
            name = proj.get("name", "?")
            desc = str(proj.get("description", ""))[:150]
            parts.append(f"Projet: {name}: {desc}")

    parts.extend(_github_repo_context_lines(connection, target_text))

    # Portfolio evidence is always injected
    parts.append(_FASTJOBCRAWLER_EVIDENCE)

    if not parts or parts == [_FASTJOBCRAWLER_EVIDENCE]:
        return f"(profil non configuré)\n{_FASTJOBCRAWLER_EVIDENCE}"
    return "\n".join(parts)


# ---------------------------------------------------------------------------
# DB fetch helpers
# ---------------------------------------------------------------------------

def _fetch_opening_data(
    connection: sqlite3.Connection,
    opening_id: int,
) -> dict[str, Any] | None:
    """Return opening + company + intelligence dicts for *opening_id*, or None."""
    row = connection.execute(
        """
        SELECT
            jo.id, jo.raw_title, jo.normalized_title, jo.raw_location,
            jo.remote_type, jo.contract_type, jo.salary_raw,
            jo.description_text, jo.posting_url, jo.relevance_reasons,
            c.id, c.name, c.sector, c.company_type, c.headquarters_city,
            c.careers_url, c.best_positioning_angle,
            ci.summary_short, ci.summary_long, ci.products_or_services,
            ci.technical_signals, ci.ai_signals, ci.why_relevant_for_user
        FROM job_openings jo
        JOIN companies c ON c.id = jo.company_id
        LEFT JOIN company_intelligence ci ON ci.company_id = c.id
        WHERE jo.id = ?
        """,
        (opening_id,),
    ).fetchone()
    if row is None:
        return None
    return {
        "opening": {
            "id": row[0], "raw_title": row[1], "normalized_title": row[2],
            "raw_location": row[3], "remote_type": row[4],
            "contract_type": row[5], "salary_raw": row[6],
            "description_text": row[7], "posting_url": row[8],
            "relevance_reasons": row[9],
        },
        "company": {
            "id": row[10], "name": row[11], "sector": row[12],
            "company_type": row[13], "headquarters_city": row[14],
            "careers_url": row[15], "best_positioning_angle": row[16],
        },
        "intelligence": (
            {
                "summary_short": row[17], "summary_long": row[18],
                "products_or_services": row[19], "technical_signals": row[20],
                "ai_signals": row[21], "why_relevant_for_user": row[22],
            }
            if row[17] is not None
            else None
        ),
    }


def _fetch_company_data(
    connection: sqlite3.Connection,
    company_id: int,
) -> dict[str, Any] | None:
    """Return company + intelligence dicts for *company_id*, or None."""
    row = connection.execute(
        """
        SELECT
            c.id, c.name, c.sector, c.company_type, c.headquarters_city,
            c.careers_url, c.best_positioning_angle,
            ci.summary_short, ci.summary_long, ci.products_or_services,
            ci.technical_signals, ci.ai_signals, ci.why_relevant_for_user
        FROM companies c
        LEFT JOIN company_intelligence ci ON ci.company_id = c.id
        WHERE c.id = ?
        """,
        (company_id,),
    ).fetchone()
    if row is None:
        return None
    return {
        "opening": None,
        "company": {
            "id": row[0], "name": row[1], "sector": row[2],
            "company_type": row[3], "headquarters_city": row[4],
            "careers_url": row[5], "best_positioning_angle": row[6],
        },
        "intelligence": (
            {
                "summary_short": row[7], "summary_long": row[8],
                "products_or_services": row[9], "technical_signals": row[10],
                "ai_signals": row[11], "why_relevant_for_user": row[12],
            }
            if row[7] is not None
            else None
        ),
    }


# ---------------------------------------------------------------------------
# Application persistence
# ---------------------------------------------------------------------------

def _upsert_application_letter(
    connection: sqlite3.Connection,
    *,
    company_id: int,
    job_opening_id: int | None,
    cover_letter_body: str,
    application_type: str,
) -> int:
    """Create or update an application row with the generated letter body.

    Looks for an existing row matching ``company_id`` + ``job_opening_id``
    (or company_id + NULL + application_type for spontaneous). If found,
    updates ``cover_letter_body`` in place. Otherwise inserts a new draft.

    Returns the application id.
    """
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    if job_opening_id is not None:
        row = connection.execute(
            "SELECT id FROM applications"
            " WHERE company_id = ? AND job_opening_id = ? LIMIT 1;",
            (company_id, job_opening_id),
        ).fetchone()
    else:
        row = connection.execute(
            "SELECT id FROM applications"
            " WHERE company_id = ? AND job_opening_id IS NULL"
            " AND application_type = ? LIMIT 1;",
            (company_id, application_type),
        ).fetchone()

    if row:
        app_id = row[0]
        connection.execute(
            "UPDATE applications SET cover_letter_body = ? WHERE id = ?;",
            (cover_letter_body, app_id),
        )
    else:
        cursor = connection.execute(
            """
            INSERT INTO applications
                (company_id, job_opening_id, application_type, status,
                 applied_at, cover_letter_body)
            VALUES (?, ?, ?, 'draft', ?, ?);
            """,
            (company_id, job_opening_id, application_type, now, cover_letter_body),
        )
        app_id = cursor.lastrowid

    connection.commit()
    return app_id


# ---------------------------------------------------------------------------
# Pipeline query helper
# ---------------------------------------------------------------------------

def count_openings_eligible(connection: sqlite3.Connection) -> int:
    """Return the count of openings eligible for letter generation.

    Criteria (same as :func:`query_openings_pending_letters` without cooldown):
    - ``relevance_score > 0``
    - No existing ``cover_letter_body`` in ``applications`` for this opening
    """
    row = connection.execute(
        """
        SELECT COUNT(*) FROM job_openings jo
        WHERE jo.relevance_score > 0
          AND NOT EXISTS (
            SELECT 1 FROM applications a
            WHERE a.job_opening_id = jo.id
              AND a.cover_letter_body IS NOT NULL
              AND a.cover_letter_body != ''
          )
        """
    ).fetchone()
    return int(row[0]) if row else 0


def query_openings_pending_letters(
    connection: sqlite3.Connection,
    limit: int | None = None,
    cooldown_hours: int | None = None,
) -> list[int]:
    """Return opening IDs that need a letter generated.

    Criteria:
    - ``relevance_score > 0`` (targeted by qualification step)
    - No existing ``cover_letter_body`` in ``applications`` for this opening
    - If *cooldown_hours* is given, openings with a recent failed attempt
      (``letter_generation_attempted_at`` within the last *cooldown_hours* hours)
      are excluded.

    Results are ordered by skill priority first, then ``relevance_score DESC``.
    Skill priority is non-blocking: it never changes which openings are eligible.
    """
    from app.applier.skill_priority import (
        collect_user_skill_signals,
        score_opening_skill_priority,
    )

    cooldown_clause = ""
    if cooldown_hours is not None:
        cooldown_clause = (
            f"  AND (jo.letter_generation_attempted_at IS NULL"
            f"   OR jo.letter_generation_attempted_at < datetime('now', '-{int(cooldown_hours)} hours'))"
        )

    sql = f"""
        SELECT
            jo.id,
            jo.raw_title,
            jo.normalized_title,
            jo.raw_location,
            jo.normalized_location,
            jo.description_text,
            jo.seniority_hint,
            jo.relevance_reasons,
            jo.relevance_score
        FROM job_openings jo
        WHERE jo.relevance_score > 0
          AND NOT EXISTS (
            SELECT 1 FROM applications a
            WHERE a.job_opening_id = jo.id
              AND a.cover_letter_body IS NOT NULL
              AND a.cover_letter_body != ''
          )
        {cooldown_clause}
        ORDER BY jo.relevance_score DESC, jo.id
    """
    rows = connection.execute(sql).fetchall()
    skill_signals = collect_user_skill_signals(connection)
    ordered = sorted(
        rows,
        key=lambda row: (
            score_opening_skill_priority(
                " ".join(str(value) for value in row[1:8] if value is not None),
                skill_signals,
            ).score,
            float(row[8] or 0.0),
            -int(row[0]),
        ),
        reverse=True,
    )
    if limit is not None and limit > 0:
        ordered = ordered[: int(limit)]
    return [int(row[0]) for row in ordered]


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

def generate_and_persist_letter(
    connection: sqlite3.Connection,
    *,
    opening_id: int | None = None,
    company_id: int | None = None,
    model: str = "qwen3:8b",
    base_url: str = "http://localhost:11434",
) -> dict[str, Any]:
    """Generate a cover letter via local LLM and persist it to the DB.

    Provide either *opening_id* (targeted application) or *company_id*
    (spontaneous application). Both together defaults to the opening path.

    Returns a dict with:
    * ``application_id`` — the applications row id (created or updated)
    * ``cover_letter_body`` — the raw generated text
    """
    if opening_id is None and company_id is None:
        raise ValueError("Either opening_id or company_id must be provided.")

    if opening_id is not None:
        data = _fetch_opening_data(connection, opening_id)
        if data is None:
            raise ValueError(f"Opening {opening_id!r} not found.")
        app_type = "targeted"
    else:
        data = _fetch_company_data(connection, company_id)
        if data is None:
            raise ValueError(f"Company {company_id!r} not found.")
        app_type = "spontaneous"

    from app.llm.motivation_writer import (
        build_company_context,
        build_opening_context,
        detect_language,
        generate_cover_letter,
    )

    company = data["company"]
    opening = data["opening"]
    intelligence = data["intelligence"]

    user_context = build_user_context_from_db(
        connection,
        target_text=_opening_target_text(opening),
    )
    company_context = build_company_context(company, intelligence)
    opening_context = build_opening_context(opening) if opening else None
    lang = detect_language(company, opening)

    cover_letter_body = generate_cover_letter(
        user_context,
        company_context,
        opening_context,
        lang=lang,
        model=model,
        base_url=base_url,
    )

    app_id = _upsert_application_letter(
        connection,
        company_id=company["id"],
        job_opening_id=opening["id"] if opening else None,
        cover_letter_body=cover_letter_body,
        application_type=app_type,
    )

    return {"application_id": app_id, "cover_letter_body": cover_letter_body}
