"""Persistence helpers for generated CV documents."""

from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass, field
from typing import Any

from ._common import fetch_optional_single


CV_DOCUMENT_COLUMNS = (
    "id",
    "user_id",
    "opening_id",
    "template",
    "language",
    "profile_snapshot_json",
    "opening_snapshot_json",
    "content_json",
    "ats_score",
    "ats_keywords_json",
    "ats_missing_keywords_json",
    "generation_notes_json",
    "status",
    "created_at",
    "updated_at",
)

CV_DOCUMENT_SELECT = ", ".join(CV_DOCUMENT_COLUMNS)


def _loads_json_dict(value: str | None) -> dict[str, Any]:
    if not value:
        return {}
    try:
        parsed = json.loads(value)
    except (json.JSONDecodeError, TypeError):
        return {}
    return parsed if isinstance(parsed, dict) else {}


def _loads_json_list(value: str | None) -> list[Any]:
    if not value:
        return []
    try:
        parsed = json.loads(value)
    except (json.JSONDecodeError, TypeError):
        return []
    return parsed if isinstance(parsed, list) else []


def _dumps_json(value: Any) -> str | None:
    if value in (None, [], {}):
        return None
    return json.dumps(value, ensure_ascii=False, sort_keys=True)


@dataclass(frozen=True, slots=True)
class CVDocumentRecord:
    id: int
    opening_id: int
    template: str
    language: str
    profile_snapshot: dict[str, Any] = field(default_factory=dict)
    opening_snapshot: dict[str, Any] = field(default_factory=dict)
    content: dict[str, Any] = field(default_factory=dict)
    ats_score: float = 0.0
    ats_keywords: list[str] = field(default_factory=list)
    ats_missing_keywords: list[str] = field(default_factory=list)
    generation_notes: dict[str, Any] = field(default_factory=dict)
    status: str = "generated"
    created_at: str | None = None
    updated_at: str | None = None
    user_id: int = 1

    @classmethod
    def from_row(cls, row: tuple[Any, ...]) -> "CVDocumentRecord":
        return cls(
            id=int(row[0]),
            user_id=int(row[1]),
            opening_id=int(row[2]),
            template=str(row[3]),
            language=str(row[4]),
            profile_snapshot=_loads_json_dict(row[5]),
            opening_snapshot=_loads_json_dict(row[6]),
            content=_loads_json_dict(row[7]),
            ats_score=float(row[8]),
            ats_keywords=[str(item) for item in _loads_json_list(row[9])],
            ats_missing_keywords=[str(item) for item in _loads_json_list(row[10])],
            generation_notes=_loads_json_dict(row[11]),
            status=str(row[12]),
            created_at=row[13],
            updated_at=row[14],
        )


def create_cv_document(
    connection: sqlite3.Connection,
    *,
    user_id: int = 1,
    opening_id: int,
    template: str,
    language: str,
    profile_snapshot: dict[str, Any],
    opening_snapshot: dict[str, Any],
    content: dict[str, Any],
    ats_score: float,
    ats_keywords: list[str],
    ats_missing_keywords: list[str],
    generation_notes: dict[str, Any] | None = None,
    status: str = "generated",
) -> CVDocumentRecord:
    cursor = connection.execute(
        """
        INSERT INTO cv_documents (
            user_id,
            opening_id,
            template,
            language,
            profile_snapshot_json,
            opening_snapshot_json,
            content_json,
            ats_score,
            ats_keywords_json,
            ats_missing_keywords_json,
            generation_notes_json,
            status,
            updated_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP);
        """,
        (
            user_id,
            opening_id,
            template,
            language,
            _dumps_json(profile_snapshot),
            _dumps_json(opening_snapshot),
            _dumps_json(content) or "{}",
            ats_score,
            _dumps_json(ats_keywords),
            _dumps_json(ats_missing_keywords),
            _dumps_json(generation_notes or {}),
            status,
        ),
    )
    record = get_cv_document_by_id(connection, cursor.lastrowid)
    if record is None:  # pragma: no cover - defensive guard
        raise RuntimeError("failed to load generated CV document after insert")
    return record


def get_cv_document_by_id(
    connection: sqlite3.Connection,
    cv_document_id: int,
    *,
    user_id: int | None = None,
) -> CVDocumentRecord | None:
    filters = ["id = ?"]
    params: list[object] = [cv_document_id]
    lookup_description = f"id={cv_document_id}"
    if user_id is not None:
        filters.append("user_id = ?")
        params.append(user_id)
        lookup_description = f"id={cv_document_id}, user_id={user_id}"
    return fetch_optional_single(
        connection,
        f"SELECT {CV_DOCUMENT_SELECT} FROM cv_documents WHERE {' AND '.join(filters)};",
        params,
        CVDocumentRecord.from_row,
        entity_name="CV document",
        lookup_description=lookup_description,
    )


def get_latest_cv_document_for_opening(
    connection: sqlite3.Connection,
    *,
    opening_id: int,
    template: str,
    language: str,
    user_id: int = 1,
) -> CVDocumentRecord | None:
    return fetch_optional_single(
        connection,
        f"""
        SELECT {CV_DOCUMENT_SELECT}
        FROM cv_documents
        WHERE opening_id = ? AND template = ? AND language = ? AND user_id = ?
        ORDER BY id DESC
        LIMIT 1;
        """,
        (opening_id, template, language, user_id),
        CVDocumentRecord.from_row,
        entity_name="CV document",
        lookup_description=(
            f"opening_id={opening_id}, template={template!r}, "
            f"language={language!r}, user_id={user_id}"
        ),
    )


def list_cv_documents(
    connection: sqlite3.Connection,
    *,
    opening_id: int | None = None,
    template: str | None = None,
    language: str | None = None,
    user_id: int | None = None,
    limit: int = 50,
    offset: int = 0,
) -> tuple[list[CVDocumentRecord], int]:
    filters: list[str] = []
    params: list[object] = []

    if opening_id is not None:
        filters.append("opening_id = ?")
        params.append(opening_id)
    if template:
        filters.append("template = ?")
        params.append(template)
    if language:
        filters.append("language = ?")
        params.append(language)
    if user_id is not None:
        filters.append("user_id = ?")
        params.append(user_id)

    where_clause = f" WHERE {' AND '.join(filters)}" if filters else ""
    total_row = connection.execute(
        f"SELECT COUNT(*) FROM cv_documents{where_clause};",
        params,
    ).fetchone()
    total = int(total_row[0]) if total_row is not None else 0

    rows = connection.execute(
        f"""
        SELECT {CV_DOCUMENT_SELECT}
        FROM cv_documents
        {where_clause}
        ORDER BY id DESC
        LIMIT ? OFFSET ?;
        """,
        [*params, limit, offset],
    ).fetchall()
    return ([CVDocumentRecord.from_row(row) for row in rows], total)
