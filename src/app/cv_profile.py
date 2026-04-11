"""Persistence helpers for the singleton CV profile."""

from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass, field
from typing import Any


def _loads_json_list(value: str | None) -> list[Any]:
    if not value:
        return []
    try:
        parsed = json.loads(value)
    except (json.JSONDecodeError, TypeError):
        return []
    return parsed if isinstance(parsed, list) else []


def _loads_json_dict(value: str | None) -> dict[str, Any]:
    if not value:
        return {}
    try:
        parsed = json.loads(value)
    except (json.JSONDecodeError, TypeError):
        return {}
    return parsed if isinstance(parsed, dict) else {}


def _dumps_json(value: Any) -> str | None:
    if value in (None, [], {}):
        return None
    return json.dumps(value, ensure_ascii=False, sort_keys=True)


@dataclass
class CVProfileRecord:
    id: int = 1
    headline: str | None = None
    summary: str | None = None
    target_roles: list[str] = field(default_factory=list)
    core_skills: list[str] = field(default_factory=list)
    experiences: list[dict[str, Any]] = field(default_factory=list)
    education_entries: list[dict[str, Any]] = field(default_factory=list)
    languages: list[dict[str, Any]] = field(default_factory=list)
    certifications: list[dict[str, Any]] = field(default_factory=list)
    projects: list[dict[str, Any]] = field(default_factory=list)
    guided_answers: dict[str, Any] = field(default_factory=dict)


def _row_to_record(row: tuple[Any, ...]) -> CVProfileRecord:
    return CVProfileRecord(
        id=int(row[0]),
        headline=row[1],
        summary=row[2],
        target_roles=[str(item) for item in _loads_json_list(row[3])],
        core_skills=[str(item) for item in _loads_json_list(row[4])],
        experiences=[
            dict(item) for item in _loads_json_list(row[5]) if isinstance(item, dict)
        ],
        education_entries=[
            dict(item) for item in _loads_json_list(row[6]) if isinstance(item, dict)
        ],
        languages=[
            dict(item) for item in _loads_json_list(row[7]) if isinstance(item, dict)
        ],
        certifications=[
            dict(item) for item in _loads_json_list(row[8]) if isinstance(item, dict)
        ],
        projects=[
            dict(item) for item in _loads_json_list(row[9]) if isinstance(item, dict)
        ],
        guided_answers=_loads_json_dict(row[10]),
    )


def get_cv_profile(connection: sqlite3.Connection) -> CVProfileRecord | None:
    row = connection.execute(
        """
        SELECT
            id,
            headline,
            summary,
            target_roles,
            core_skills,
            experiences,
            education_entries,
            languages,
            certifications,
            projects,
            guided_answers
        FROM cv_profile
        WHERE id = 1;
        """
    ).fetchone()
    if row is None:
        return None
    return _row_to_record(row)


def upsert_cv_profile(
    connection: sqlite3.Connection,
    *,
    headline: str | None = None,
    summary: str | None = None,
    target_roles: list[str] | None = None,
    core_skills: list[str] | None = None,
    experiences: list[dict[str, Any]] | None = None,
    education_entries: list[dict[str, Any]] | None = None,
    languages: list[dict[str, Any]] | None = None,
    certifications: list[dict[str, Any]] | None = None,
    projects: list[dict[str, Any]] | None = None,
    guided_answers: dict[str, Any] | None = None,
) -> CVProfileRecord:
    current = get_cv_profile(connection) or CVProfileRecord()
    record = CVProfileRecord(
        id=1,
        headline=headline if headline is not None else current.headline,
        summary=summary if summary is not None else current.summary,
        target_roles=target_roles if target_roles is not None else current.target_roles,
        core_skills=core_skills if core_skills is not None else current.core_skills,
        experiences=experiences if experiences is not None else current.experiences,
        education_entries=(
            education_entries
            if education_entries is not None
            else current.education_entries
        ),
        languages=languages if languages is not None else current.languages,
        certifications=(
            certifications if certifications is not None else current.certifications
        ),
        projects=projects if projects is not None else current.projects,
        guided_answers=(
            guided_answers if guided_answers is not None else current.guided_answers
        ),
    )

    connection.execute(
        """
        INSERT INTO cv_profile (
            id,
            headline,
            summary,
            target_roles,
            core_skills,
            experiences,
            education_entries,
            languages,
            certifications,
            projects,
            guided_answers,
            updated_at
        ) VALUES (1, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
        ON CONFLICT(id) DO UPDATE SET
            headline = excluded.headline,
            summary = excluded.summary,
            target_roles = excluded.target_roles,
            core_skills = excluded.core_skills,
            experiences = excluded.experiences,
            education_entries = excluded.education_entries,
            languages = excluded.languages,
            certifications = excluded.certifications,
            projects = excluded.projects,
            guided_answers = excluded.guided_answers,
            updated_at = CURRENT_TIMESTAMP;
        """,
        (
            record.headline,
            record.summary,
            _dumps_json(record.target_roles),
            _dumps_json(record.core_skills),
            _dumps_json(record.experiences),
            _dumps_json(record.education_entries),
            _dumps_json(record.languages),
            _dumps_json(record.certifications),
            _dumps_json(record.projects),
            _dumps_json(record.guided_answers),
        ),
    )
    connection.commit()
    return record
