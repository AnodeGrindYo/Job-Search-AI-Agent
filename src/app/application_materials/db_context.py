"""DB adapters for skill-pack based application-material generation."""

from __future__ import annotations

import json
import re
import sqlite3
from dataclasses import asdict
from typing import Any

from app.application_materials import generate_application_materials
from app.application_materials.skill_packs import COMBINED_V1
from app.cv_profile import CVProfileRecord, get_cv_profile
from app.db.persistence.job_openings import JobOpeningRecord
from app.github_skills.persistence import get_github_repos, get_github_skills
from app.qualification.profile import UserProfileRecord, get_profile


_WORD_RE = re.compile(r"[a-zA-ZÀ-ÖØ-öø-ÿ][a-zA-ZÀ-ÖØ-öø-ÿ0-9+#.-]{2,}")


def _clean(value: Any) -> str:
    return str(value or "").strip()


def _first_text(raw: dict[str, Any], keys: tuple[str, ...]) -> str:
    for key in keys:
        value = _clean(raw.get(key))
        if value:
            return value
    return ""


def _as_list(value: Any) -> list[str]:
    if value is None:
        return []
    if isinstance(value, str):
        return [value] if value.strip() else []
    if isinstance(value, (list, tuple)):
        return [str(item).strip() for item in value if str(item).strip()]
    return []


def _loads_json_list(value: Any) -> list[Any]:
    if not value:
        return []
    if isinstance(value, list):
        return value
    try:
        parsed = json.loads(str(value))
    except (TypeError, ValueError):
        return []
    return parsed if isinstance(parsed, list) else []


def _unique(items: list[str], *, limit: int | None = None) -> list[str]:
    seen: set[str] = set()
    result: list[str] = []
    for item in items:
        text = item.strip()
        key = text.lower()
        if not text or key in seen:
            continue
        seen.add(key)
        result.append(text)
        if limit is not None and len(result) >= limit:
            break
    return result


def _skills_from_text(text: str, known_skills: list[str]) -> list[str]:
    lowered = text.lower()
    found = [skill for skill in known_skills if skill.lower() in lowered]
    words = [match.group(0).lower() for match in _WORD_RE.finditer(text)]
    return _unique([*found, *words], limit=16)


def _repo_relevance_score(repo: dict[str, Any], target_text: str) -> tuple[int, int, int, int, int, str]:
    target_lower = target_text.lower()
    desired_terms: set[str] = set()
    if any(token in target_lower for token in ("front-end", "frontend", "angular", "react", "vue", "typescript")):
        desired_terms.update({"javascript", "typescript", "css", "html", "angular", "react", "vue"})
    if any(token in target_lower for token in ("full stack", "full-stack", "fullstack")):
        desired_terms.update({"javascript", "typescript", "css", "html", "node", "node.js", "angular", "react", "python", "api", "fastapi"})
    if "python" in target_lower:
        desired_terms.update({"python", "fastapi", "pytest"})
    if any(token in target_lower for token in ("api", "backend", "back-end")):
        desired_terms.update({"api", "fastapi", "python", "node", "node.js"})
    if any(token in target_lower for token in ("ci/cd", "pipeline", "devops")):
        desired_terms.update({"github actions", "ci/cd", "docker", "pytest"})
    haystack = " ".join(
        str(value or "")
        for value in (
            repo.get("repo_name"),
            repo.get("full_name"),
            repo.get("description"),
            repo.get("summary"),
            " ".join(str(item) for item in _loads_json_list(repo.get("skills_json"))),
            " ".join(str(item) for item in _loads_json_list(repo.get("topics_json"))),
            " ".join(str(item) for item in _loads_json_dict(repo.get("languages_json")).keys()),
        )
    ).lower()
    languages = {str(item).lower() for item in _loads_json_dict(repo.get("languages_json")).keys()}
    skills = {
        str(item).lower()
        for item in [
            *_loads_json_list(repo.get("skills_json")),
            *_loads_json_list(repo.get("topics_json")),
        ]
    }
    target_words = {
        match.group(0).lower()
        for match in _WORD_RE.finditer(target_text)
        if len(match.group(0)) >= 3
    }
    target_words.difference_update(
        {
            "entreprise",
            "localisation",
            "remote",
            "onsite",
            "toulouse",
            "occitanie",
            "france",
            "location",
            "applicant",
            "early",
            "careers",
        }
    )
    desired_matches = sum(1 for term in desired_terms if term in haystack)
    matches = sum(1 for word in target_words if word in haystack)
    breadth = len(languages | skills)
    product_signal = int(any(token in haystack for token in ("app", "webapp", "api", "tool", "service", "application")))
    stars = int(repo.get("stars") or 0)
    pushed = str(repo.get("last_pushed_at") or "")
    return (desired_matches, matches, breadth, product_signal, stars, pushed)


def _profile_display_name(profile: UserProfileRecord | None) -> str:
    if profile is None:
        return ""
    return " ".join(part for part in (profile.first_name, profile.last_name) if part).strip()


def _candidate_profile_dict(
    user_profile: UserProfileRecord | None,
    cv_profile: CVProfileRecord,
    github_skills: list[dict[str, Any]],
) -> dict[str, Any]:
    skills = _unique(
        [
            *cv_profile.core_skills,
            *(user_profile.skills_required if user_profile else []),
            *(user_profile.skills_nice_to_have if user_profile else []),
            *[str(row.get("skill") or "") for row in github_skills],
        ]
    )
    constraints: list[str] = []
    if user_profile:
        constraints.extend(user_profile.blacklisted_companies)
        constraints.extend(user_profile.blacklisted_sectors)
        constraints.extend(user_profile.blacklisted_keywords)
    return {
        "display_name": _profile_display_name(user_profile),
        "headline": cv_profile.headline or (cv_profile.target_roles[0] if cv_profile.target_roles else ""),
        "summary": cv_profile.summary or "",
        "skills": skills,
        "experiences": list(cv_profile.experiences),
        "education_entries": list(cv_profile.education_entries),
        "projects": list(cv_profile.projects),
        "constraints": constraints,
    }


def _append_evidence(
    evidence: list[dict[str, Any]],
    *,
    evidence_id: str,
    statement: str,
    skills: list[str],
    category: str,
    source: str,
) -> None:
    statement = statement.strip()
    if not statement:
        return
    evidence.append(
        {
            "id": evidence_id,
            "statement": statement,
            "skills": _unique(skills, limit=20),
            "category": category,
            "source": source,
        }
    )


def _evidence_from_structured_items(
    items: list[dict[str, Any]],
    *,
    prefix: str,
    category: str,
    source: str,
    known_skills: list[str],
) -> list[dict[str, Any]]:
    evidence: list[dict[str, Any]] = []
    for index, item in enumerate(items, 1):
        if not isinstance(item, dict):
            continue
        title = _first_text(item, ("title", "role", "name", "degree", "certification"))
        org = _first_text(item, ("company", "employer", "institution", "school", "issuer"))
        description = _first_text(
            item,
            ("description", "raw_notes", "notes", "summary", "details", "highlights"),
        )
        skills = _as_list(item.get("skills")) + _skills_from_text(description, known_skills)
        parts = [part for part in (title, org, description) if part]
        _append_evidence(
            evidence,
            evidence_id=f"{prefix}-{index}",
            statement=" - ".join(parts),
            skills=skills,
            category=category,
            source=source,
        )
    return evidence


def build_application_materials_input(
    connection: sqlite3.Connection,
    opening: JobOpeningRecord,
    *,
    company: dict[str, Any],
    intelligence: dict[str, Any] | None = None,
    user_id: int = 1,
) -> dict[str, Any]:
    """Build candidate, job-offer and evidence payloads for ``combined_v1``."""
    cv_profile = get_cv_profile(connection, user_id=user_id)
    if cv_profile is None:
        raise ValueError("CV profile is missing")
    user_profile = get_profile(connection, user_id=user_id)
    github_skills = get_github_skills(connection, user_id=user_id)
    github_repos = get_github_repos(connection, user_id=user_id)
    known_skills = _unique(
        [
            *cv_profile.core_skills,
            *(user_profile.skills_required if user_profile else []),
            *(user_profile.skills_nice_to_have if user_profile else []),
            *[str(row.get("skill") or "") for row in github_skills],
        ]
    )
    company_context = _company_context_text(company, intelligence)
    opening_description = "\n".join(
        part
        for part in (
            opening.description_text,
            opening.relevance_reasons,
            f"Localisation: {opening.raw_location}" if opening.raw_location else "",
            f"Contrat: {opening.contract_type}" if opening.contract_type else "",
            f"Remote: {opening.remote_type}" if opening.remote_type else "",
            company_context,
        )
        if part
    )

    evidence: list[dict[str, Any]] = []
    evidence.extend(
        _evidence_from_structured_items(
            cv_profile.experiences,
            prefix="experience",
            category="experience",
            source="cv_profile.experiences",
            known_skills=known_skills,
        )
    )
    evidence.extend(
        _evidence_from_structured_items(
            cv_profile.education_entries,
            prefix="education",
            category="education",
            source="cv_profile.education_entries",
            known_skills=known_skills,
        )
    )
    evidence.extend(
        _evidence_from_structured_items(
            cv_profile.certifications,
            prefix="certification",
            category="training",
            source="cv_profile.certifications",
            known_skills=known_skills,
        )
    )
    evidence.extend(
        _evidence_from_structured_items(
            cv_profile.projects,
            prefix="project",
            category="project",
            source="cv_profile.projects",
            known_skills=known_skills,
        )
    )

    for index, skill in enumerate(known_skills, 1):
        _append_evidence(
            evidence,
            evidence_id=f"skill-{index}",
            statement=f"Compétence déclarée ou extraite du profil: {skill}",
            skills=[skill],
            category="training",
            source="profile_and_extracted_skills",
        )

    ranked_github_repos = sorted(
        github_repos,
        key=lambda repo: _repo_relevance_score(repo, opening_description),
        reverse=True,
    )
    for index, repo in enumerate(ranked_github_repos[:8], 1):
        repo_skills = _as_list(_loads_json_list(repo.get("skills_json")))
        repo_skills.extend(_as_list(_loads_json_list(repo.get("topics_json"))))
        repo_skills.extend(_as_list(list((_loads_json_dict(repo.get("languages_json"))).keys())))
        statement = " - ".join(
            part
            for part in (
                _clean(repo.get("repo_name") or repo.get("full_name")),
                _clean(repo.get("summary") or repo.get("description")),
            )
            if part
        )
        _append_evidence(
            evidence,
            evidence_id=f"github-repo-{index}",
            statement=statement,
            skills=repo_skills,
            category="project",
            source="github_repos",
        )

    job_offer = {
        "title": opening.normalized_title or opening.raw_title,
        "company": company.get("name"),
        "description": opening_description,
        "requirements": [
            text
            for text in (
                opening.raw_title,
                opening.normalized_title,
                opening.seniority_hint,
                opening.relevance_reasons,
            )
            if text
        ],
        "company_context": company_context,
    }
    return {
        "candidate_profile": _candidate_profile_dict(user_profile, cv_profile, github_skills),
        "job_offer": job_offer,
        "evidence_items": evidence,
        "profile_snapshot": asdict(cv_profile),
        "company_context": company_context,
    }


def generate_skill_pack_materials_for_opening(
    connection: sqlite3.Connection,
    opening: JobOpeningRecord,
    *,
    company: dict[str, Any],
    intelligence: dict[str, Any] | None = None,
    user_id: int = 1,
) -> dict[str, Any]:
    payload = build_application_materials_input(
        connection,
        opening,
        company=company,
        intelligence=intelligence,
        user_id=user_id,
    )
    result = generate_application_materials(
        payload["candidate_profile"],
        payload["job_offer"],
        payload["evidence_items"],
        mode="skill_pack",
        skill_pack_id=COMBINED_V1,
    )
    result["source_payload"] = payload
    return result


def _loads_json_dict(value: Any) -> dict[str, Any]:
    if not value:
        return {}
    if isinstance(value, dict):
        return value
    try:
        parsed = json.loads(str(value))
    except (TypeError, ValueError):
        return {}
    return parsed if isinstance(parsed, dict) else {}


def _company_context_text(
    company: dict[str, Any],
    intelligence: dict[str, Any] | None,
) -> str:
    parts = [
        f"Entreprise: {company.get('name')}" if company.get("name") else "",
        f"Secteur: {company.get('sector')}" if company.get("sector") else "",
        f"Type: {company.get('company_type')}" if company.get("company_type") else "",
        f"Siège: {company.get('headquarters_city')}" if company.get("headquarters_city") else "",
        f"Angle de positionnement: {company.get('best_positioning_angle')}"
        if company.get("best_positioning_angle")
        else "",
    ]
    if intelligence:
        parts.extend(
            str(value)
            for key in (
                "summary_short",
                "summary_long",
                "products_or_services",
                "technical_signals",
                "ai_signals",
                "why_relevant_for_user",
            )
            if (value := intelligence.get(key))
        )
    return "\n".join(part for part in parts if part)
