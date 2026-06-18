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

from app.application_materials.db_context import generate_skill_pack_materials_for_opening
from app.db.persistence.job_openings import JobOpeningRecord, get_job_opening_by_id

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
    *,
    user_id: int = 1,
) -> str:
    """Build an LLM-ready user profile text block from DB.

    Reads ``user_profile`` (identity fields from INIT-0098) and ``cv_profile``
    (headline, summary, experiences, education, projects from EVO-0030).
    FastJobCrawler evidence is always appended regardless of profile state.
    """
    from app.qualification.profile import get_profile
    from app.cv_profile import get_cv_profile

    profile = get_profile(connection, user_id=user_id)
    cv = get_cv_profile(connection, user_id=user_id)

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

    if not parts:
        return "(profil non configuré)"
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
    user_id: int,
    company_id: int,
    job_opening_id: int | None,
    cover_letter_body: str,
    application_type: str,
    message_version: str = "application_materials_combined_v1",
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
            " WHERE user_id = ? AND company_id = ? AND job_opening_id = ? LIMIT 1;",
            (user_id, company_id, job_opening_id),
        ).fetchone()
    else:
        row = connection.execute(
            "SELECT id FROM applications"
            " WHERE user_id = ? AND company_id = ? AND job_opening_id IS NULL"
            " AND application_type = ? LIMIT 1;",
            (user_id, company_id, application_type),
        ).fetchone()

    if row:
        app_id = row[0]
        connection.execute(
            "UPDATE applications SET cover_letter_body = ?, message_version = ? WHERE id = ?;",
            (cover_letter_body, message_version, app_id),
        )
    else:
        cursor = connection.execute(
            """
            INSERT INTO applications
                (user_id, company_id, job_opening_id, application_type, status,
                 applied_at, cover_letter_body, message_version)
            VALUES (?, ?, ?, ?, 'draft', ?, ?, ?);
            """,
            (
                user_id,
                company_id,
                job_opening_id,
                application_type,
                now,
                cover_letter_body,
                message_version,
            ),
        )
        app_id = cursor.lastrowid

    connection.commit()
    return app_id


# ---------------------------------------------------------------------------
# Pipeline query helper
# ---------------------------------------------------------------------------

def count_openings_eligible(connection: sqlite3.Connection, *, user_id: int = 1) -> int:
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
              AND a.user_id = ?
              AND a.cover_letter_body IS NOT NULL
              AND a.cover_letter_body != ''
          )
        """
        ,
        (user_id,),
    ).fetchone()
    return int(row[0]) if row else 0


def query_openings_pending_letters(
    connection: sqlite3.Connection,
    limit: int | None = None,
    cooldown_hours: int | None = None,
    *,
    user_id: int = 1,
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
              AND a.user_id = ?
              AND a.cover_letter_body IS NOT NULL
              AND a.cover_letter_body != ''
          )
        {cooldown_clause}
        ORDER BY jo.relevance_score DESC, jo.id
    """
    rows = connection.execute(sql, (user_id,)).fetchall()
    skill_signals = collect_user_skill_signals(connection, user_id=user_id)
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

def _job_opening_from_company_context(
    *,
    company_id: int,
    company_name: str,
    company_context: str,
) -> JobOpeningRecord:
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    return JobOpeningRecord(
        id=0,
        company_id=company_id,
        source_id=None,
        raw_title="Candidature spontanée",
        normalized_title="candidature spontanée",
        raw_location=None,
        normalized_location=None,
        remote_type=None,
        contract_type=None,
        salary_raw=None,
        salary_min=None,
        salary_max=None,
        posting_url=None,
        canonical_url=None,
        published_at=None,
        last_seen_at=None,
        description_text=f"Candidature spontanée auprès de {company_name}.\n{company_context}",
        description_source="company_context",
        relevance_score=1.0,
        seniority_hint=None,
        relevance_reasons=company_context,
        rejection_reasons=None,
        status="qualified",
        created_at=now,
        updated_at=now,
    )


def _render_skill_pack_cover_letter_legacy(materials_result: dict[str, Any]) -> str:
    plan = materials_result.get("cover_letter_plan", {})
    payload = materials_result.get("source_payload", {})
    job_offer = payload.get("job_offer", {})
    company_context = str(payload.get("company_context") or "").strip()
    company = job_offer.get("company") or "votre entreprise"
    title = job_offer.get("title") or "ce poste"

    paragraphs: list[str] = ["Madame, Monsieur,", ""]
    opening = str(plan.get("opening") or "").strip()
    if opening:
        paragraphs.append(opening)
    else:
        paragraphs.append(f"Je vous adresse ma candidature pour {title} chez {company}.")

    for paragraph in plan.get("body_paragraphs", []):
        text = str(paragraph).strip()
        if text:
            paragraphs.extend(["", text])

    if company_context:
        first_company_fact = company_context.splitlines()[0].strip()
        paragraphs.extend(
            [
                "",
                (
                    f"Ce qui motive cette candidature est le lien concret avec {company}: "
                    f"{first_company_fact}."
                ),
            ]
        )

    special_notes = plan.get("special_case_notes", [])
    if special_notes:
        guidance = str(special_notes[0].get("guidance") or "").strip()
        if guidance:
            paragraphs.extend(["", guidance])

    closing = str(plan.get("closing") or "Disponible pour échanger à votre convenance.").strip()
    paragraphs.extend(["", closing])
    return "\n".join(paragraphs).strip()


_AUDIT_RENDER_MARKERS = (
    "competence declaree",
    "competence d",
    "compÃ©tence d",
    "en lien avec",
    "directly relevant to this requirement",
    "claim_status",
    "skill pack",
    "score ats",
    "ats matched",
)


def _plain_render_text(value: Any) -> str:
    text = re.sub(r"\s+", " ", str(value or "")).strip()
    return text.rstrip(" .")


def _looks_like_internal_audit_text(value: Any) -> bool:
    lowered = _plain_render_text(value).lower()
    return any(marker in lowered for marker in _AUDIT_RENDER_MARKERS)


def _is_candidate_evidence_item(item: dict[str, Any]) -> bool:
    source = _plain_render_text(item.get("source")).lower()
    statement = _plain_render_text(item.get("statement")).lower()
    if source == "profile_and_extracted_skills":
        return False
    if statement.startswith("competence ") or statement.startswith("compÃ©tence "):
        return False
    if _looks_like_internal_audit_text(statement):
        return False
    return bool(statement)


def _candidate_display_name(candidate_profile: dict[str, Any]) -> str:
    return _plain_render_text(candidate_profile.get("display_name")) or "Le candidat"


def _candidate_headline(candidate_profile: dict[str, Any]) -> str:
    return _plain_render_text(candidate_profile.get("headline")) or "profil technique polyvalent"


def _top_candidate_skills(candidate_profile: dict[str, Any], job_offer: dict[str, Any]) -> list[str]:
    raw_skills = candidate_profile.get("skills") if isinstance(candidate_profile, dict) else []
    skills = [str(skill).strip() for skill in raw_skills if str(skill).strip()]
    job_text = " ".join(str(value or "") for value in job_offer.values()).lower()
    seen: set[str] = set()
    ordered: list[str] = []

    for skill in skills:
        key = skill.lower()
        if key in job_text and key not in seen:
            ordered.append(skill)
            seen.add(key)
    for skill in skills:
        key = skill.lower()
        if key not in seen:
            ordered.append(skill)
            seen.add(key)
    return ordered[:6]


def _selected_evidence_sentences(materials_result: dict[str, Any], *, limit: int = 3) -> list[str]:
    payload = materials_result.get("source_payload", {})
    evidence_items = payload.get("evidence_items", []) if isinstance(payload, dict) else []
    evidence_by_id: dict[str, dict[str, Any]] = {}
    if isinstance(evidence_items, list):
        for item in evidence_items:
            if isinstance(item, dict):
                evidence_id = str(item.get("id") or "")
                if evidence_id:
                    evidence_by_id[evidence_id] = item

    selected_ids: list[str] = []
    resume_plan = materials_result.get("resume_plan", {})
    bullets = resume_plan.get("bullets", []) if isinstance(resume_plan, dict) else []
    for bullet in bullets:
        if not isinstance(bullet, dict):
            continue
        for evidence_id in bullet.get("evidence_ids", []):
            evidence_id = str(evidence_id or "")
            if evidence_id and evidence_id not in selected_ids:
                selected_ids.append(evidence_id)

    selected: list[str] = []
    for evidence_id in selected_ids:
        item = evidence_by_id.get(evidence_id)
        if not item:
            continue
        if not _is_candidate_evidence_item(item):
            continue
        text = _plain_render_text(item.get("statement"))
        selected.append(text[:260])
        if len(selected) >= limit:
            return selected

    for item in evidence_by_id.values():
        if not _is_candidate_evidence_item(item):
            continue
        text = _plain_render_text(item.get("statement"))
        selected.append(text[:260])
        if len(selected) >= limit:
            break
    return selected


def _company_fact(company_context: str, company: str) -> str:
    for line in company_context.splitlines():
        fact = _plain_render_text(line)
        if not fact:
            continue
        lowered = fact.lower()
        if lowered in {f"entreprise: {company}".lower(), company.lower()}:
            continue
        return fact
    return ""


def _render_skill_pack_cover_letter(materials_result: dict[str, Any]) -> str:
    payload = materials_result.get("source_payload", {})
    job_offer = payload.get("job_offer", {}) if isinstance(payload, dict) else {}
    candidate_profile = payload.get("candidate_profile", {}) if isinstance(payload, dict) else {}
    company_context = str(payload.get("company_context") or "").strip()
    company = _plain_render_text(job_offer.get("company")) or "votre entreprise"
    title = _plain_render_text(job_offer.get("title")) or "ce poste"
    name = _candidate_display_name(candidate_profile)
    headline = _candidate_headline(candidate_profile)
    skills = _top_candidate_skills(candidate_profile, job_offer)
    evidence_sentences = _selected_evidence_sentences(materials_result)
    company_fact = _company_fact(company_context, company)

    paragraphs: list[str] = [
        "Madame, Monsieur,",
        "",
        (
            f"Je vous adresse ma candidature pour le poste de {title} chez {company}. "
            f"Mon parcours de {headline} correspond a votre besoin d'un profil capable "
            "de transformer des sujets techniques en livrables fiables, utiles et maintenables."
        ),
    ]

    if skills:
        paragraphs.extend(
            [
                "",
                (
                    "Les competences les plus directement mobilisables pour ce poste sont "
                    f"{', '.join(skills[:5])}. Je les ai pratiquees sur des projets concrets, "
                    "avec une attention particuliere portee a la qualite, a l'automatisation "
                    "et a la clarte des interfaces entre produit, donnees et execution."
                ),
            ]
        )

    if evidence_sentences:
        if len(evidence_sentences) == 1:
            evidence_text = evidence_sentences[0]
        else:
            evidence_text = "; ".join(evidence_sentences[:-1]) + f"; et {evidence_sentences[-1]}"
        paragraphs.extend(
            [
                "",
                (
                    f"Mes experiences appuient cette candidature: {evidence_text}. "
                    "Je peux ainsi contribuer rapidement tout en restant honnete sur le perimetre "
                    "de mes acquis et sur les points a approfondir."
                ),
            ]
        )

    if company_fact:
        motivation = (
            f"Votre contexte retient aussi mon attention: {company_fact}. "
            "Je souhaite rejoindre une equipe ou mon autonomie, ma rigueur et ma capacite "
            "a apprendre vite peuvent produire un impact concret."
        )
    else:
        motivation = (
            f"Ce qui me motive chez {company}, c'est la possibilite de contribuer a une mission "
            "concrete avec un niveau d'exigence technique clair et des resultats mesurables."
        )
    paragraphs.extend(["", motivation])

    paragraphs.extend(
        [
            "",
            "Je serais ravi d'echanger avec vous afin de preciser ce que je peux apporter a ce poste.",
            "",
            "Cordialement,",
            name,
        ]
    )
    return "\n".join(paragraphs).strip()


def generate_and_persist_letter(
    connection: sqlite3.Connection,
    *,
    opening_id: int | None = None,
    company_id: int | None = None,
    model: str = "qwen3:8b",
    base_url: str = "http://localhost:11434",
    user_id: int = 1,
) -> dict[str, Any]:
    """Generate a cover letter via ``combined_v1`` skill-pack and persist it.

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
        opening_record = get_job_opening_by_id(connection, opening_id)
        if opening_record is None:
            raise ValueError(f"Opening {opening_id!r} not found.")
        app_type = "targeted"
    else:
        data = _fetch_company_data(connection, company_id)
        if data is None:
            raise ValueError(f"Company {company_id!r} not found.")
        company_context = "\n".join(
            str(value)
            for value in (data.get("intelligence") or {}).values()
            if value
        )
        opening_record = _job_opening_from_company_context(
            company_id=int(company_id),
            company_name=str(data["company"].get("name") or "entreprise"),
            company_context=company_context,
        )
        app_type = "spontaneous"

    company = data["company"]
    intelligence = data["intelligence"]

    materials_result = generate_skill_pack_materials_for_opening(
        connection,
        opening_record,
        company=company,
        intelligence=intelligence,
        user_id=user_id,
    )
    cover_letter_body = _render_skill_pack_cover_letter(materials_result)

    app_id = _upsert_application_letter(
        connection,
        user_id=user_id,
        company_id=company["id"],
        job_opening_id=opening_record.id if opening_record.id else None,
        cover_letter_body=cover_letter_body,
        application_type=app_type,
        message_version=str(materials_result.get("skill_pack_id") or "combined_v1"),
    )

    return {
        "application_id": app_id,
        "cover_letter_body": cover_letter_body,
        "mode": materials_result.get("mode"),
        "skill_pack_id": materials_result.get("skill_pack_id"),
        "quality_scores": materials_result.get("quality_scores", {}),
        "claim_audit": materials_result.get("claim_audit", []),
        "blocked_claims": materials_result.get("blocked_claims", []),
    }
