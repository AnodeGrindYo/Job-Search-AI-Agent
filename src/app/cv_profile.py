"""Persistence helpers for CV profiles scoped by owner user_id."""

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
    user_id: int = 1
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
        user_id=int(row[1]),
        headline=row[2],
        summary=row[3],
        target_roles=[str(item) for item in _loads_json_list(row[4])],
        core_skills=[str(item) for item in _loads_json_list(row[5])],
        experiences=[
            dict(item) for item in _loads_json_list(row[6]) if isinstance(item, dict)
        ],
        education_entries=[
            dict(item) for item in _loads_json_list(row[7]) if isinstance(item, dict)
        ],
        languages=[
            dict(item) for item in _loads_json_list(row[8]) if isinstance(item, dict)
        ],
        certifications=[
            dict(item) for item in _loads_json_list(row[9]) if isinstance(item, dict)
        ],
        projects=[
            dict(item) for item in _loads_json_list(row[10]) if isinstance(item, dict)
        ],
        guided_answers=_loads_json_dict(row[11]),
    )


def _ensure_owner_column(connection: sqlite3.Connection) -> None:
    """Upgrade small legacy/local cv_profile tables that skipped bootstrap."""
    columns = {
        str(column[1])
        for column in connection.execute("PRAGMA table_info(cv_profile);").fetchall()
    }
    if "user_id" not in columns:
        connection.execute("ALTER TABLE cv_profile ADD COLUMN user_id INTEGER;")
        connection.execute("UPDATE cv_profile SET user_id = 1 WHERE user_id IS NULL;")
    connection.execute(
        "CREATE UNIQUE INDEX IF NOT EXISTS idx_cv_profile_user_id ON cv_profile(user_id);"
    )


def get_cv_profile(
    connection: sqlite3.Connection,
    *,
    user_id: int = 1,
) -> CVProfileRecord | None:
    _ensure_owner_column(connection)
    row = connection.execute(
        """
        SELECT
            id,
            user_id,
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
        WHERE user_id = ?;
        """,
        (user_id,),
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
    user_id: int = 1,
) -> CVProfileRecord:
    _ensure_owner_column(connection)
    current = get_cv_profile(connection, user_id=user_id) or CVProfileRecord(user_id=user_id)
    record = CVProfileRecord(
        id=current.id,
        user_id=user_id,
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
            user_id,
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
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
        ON CONFLICT(user_id) DO UPDATE SET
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
            record.user_id,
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
    return get_cv_profile(connection, user_id=user_id) or record
