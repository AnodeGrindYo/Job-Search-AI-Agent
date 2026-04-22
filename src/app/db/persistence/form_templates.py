"""Persistence helpers for learned application form templates."""

from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass, field
from typing import Any

from ._common import as_sqlite_bool, fetch_optional_single


FORM_TEMPLATE_COLUMNS = (
    "id",
    "platform",
    "source_url",
    "form_signature",
    "form_name",
    "learned",
    "confidence_score",
    "fields_json",
    "mapping_json",
    "failure_notes",
    "created_at",
    "updated_at",
)

FORM_TEMPLATE_SELECT = ", ".join(FORM_TEMPLATE_COLUMNS)

SECRET_FIELD_MARKERS = frozenset(
    {"password", "passwd", "token", "cookie", "session", "secret", "captcha"}
)


class FormTemplateValidationError(ValueError):
    """Raised when a form template cannot be stored safely."""


def _loads_json_dict(value: str | None) -> dict[str, Any]:
    if not value:
        return {}
    try:
        parsed = json.loads(value)
    except (TypeError, json.JSONDecodeError):
        return {}
    return parsed if isinstance(parsed, dict) else {}


def _loads_json_list(value: str | None) -> list[Any]:
    if not value:
        return []
    try:
        parsed = json.loads(value)
    except (TypeError, json.JSONDecodeError):
        return []
    return parsed if isinstance(parsed, list) else []


def _dumps_json(value: Any) -> str | None:
    if value in (None, {}, []):
        return None
    return json.dumps(value, ensure_ascii=False, sort_keys=True)


def _require_non_empty(value: str, *, field_name: str) -> str:
    normalized = value.strip()
    if not normalized:
        raise FormTemplateValidationError(f"{field_name} must not be empty")
    return normalized


def _validate_confidence_score(confidence_score: float) -> None:
    if not 0.0 <= confidence_score <= 1.0:
        raise FormTemplateValidationError("confidence_score must be between 0 and 1")


def _validate_json_list(value: list[dict[str, Any]], *, field_name: str) -> None:
    if not isinstance(value, list) or any(not isinstance(item, dict) for item in value):
        raise FormTemplateValidationError(f"{field_name} must be a list of objects")


def _validate_json_dict(value: dict[str, Any], *, field_name: str) -> None:
    if not isinstance(value, dict):
        raise FormTemplateValidationError(f"{field_name} must be an object")


def _contains_secret_marker(value: Any) -> bool:
    if isinstance(value, dict):
        for key, nested in value.items():
            lowered_key = str(key).lower()
            if any(marker in lowered_key for marker in SECRET_FIELD_MARKERS):
                return True
            if _contains_secret_marker(nested):
                return True
        return False
    if isinstance(value, list):
        return any(_contains_secret_marker(item) for item in value)
    if isinstance(value, str):
        lowered = value.lower()
        return any(marker in lowered for marker in SECRET_FIELD_MARKERS)
    return False


def _validate_no_secret_fields(*, fields: list[dict[str, Any]], mapping: dict[str, Any]) -> None:
    if _contains_secret_marker(fields) or _contains_secret_marker(mapping):
        raise FormTemplateValidationError(
            "form templates must not store password, token, cookie, session, "
            "secret, or captcha fields"
        )


@dataclass(frozen=True, slots=True)
class FormTemplateRecord:
    id: int
    platform: str
    source_url: str
    form_signature: str
    form_name: str | None
    learned: bool
    confidence_score: float
    fields: list[dict[str, Any]] = field(default_factory=list)
    mapping: dict[str, Any] = field(default_factory=dict)
    failure_notes: str | None = None
    created_at: str | None = None
    updated_at: str | None = None

    @classmethod
    def from_row(cls, row: tuple[Any, ...]) -> "FormTemplateRecord":
        return cls(
            id=int(row[0]),
            platform=str(row[1]),
            source_url=str(row[2]),
            form_signature=str(row[3]),
            form_name=row[4],
            learned=bool(row[5]),
            confidence_score=float(row[6]),
            fields=[
                item for item in _loads_json_list(row[7]) if isinstance(item, dict)
            ],
            mapping=_loads_json_dict(row[8]),
            failure_notes=row[9],
            created_at=row[10],
            updated_at=row[11],
        )


def create_form_template(
    connection: sqlite3.Connection,
    *,
    platform: str,
    source_url: str,
    form_signature: str,
    form_name: str | None = None,
    learned: bool = False,
    confidence_score: float = 0.0,
    fields: list[dict[str, Any]] | None = None,
    mapping: dict[str, Any] | None = None,
    failure_notes: str | None = None,
) -> FormTemplateRecord:
    normalized_platform = _require_non_empty(platform, field_name="platform")
    normalized_source_url = _require_non_empty(source_url, field_name="source_url")
    normalized_signature = _require_non_empty(
        form_signature, field_name="form_signature"
    )
    normalized_fields = fields or []
    normalized_mapping = mapping or {}

    _validate_confidence_score(confidence_score)
    _validate_json_list(normalized_fields, field_name="fields")
    _validate_json_dict(normalized_mapping, field_name="mapping")
    _validate_no_secret_fields(fields=normalized_fields, mapping=normalized_mapping)

    cursor = connection.execute(
        """
        INSERT INTO form_templates (
            platform,
            source_url,
            form_signature,
            form_name,
            learned,
            confidence_score,
            fields_json,
            mapping_json,
            failure_notes,
            updated_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, CURRENT_TIMESTAMP);
        """,
        (
            normalized_platform,
            normalized_source_url,
            normalized_signature,
            form_name.strip() if form_name and form_name.strip() else None,
            as_sqlite_bool(learned),
            confidence_score,
            _dumps_json(normalized_fields) or "[]",
            _dumps_json(normalized_mapping),
            failure_notes,
        ),
    )
    record = get_form_template_by_id(connection, cursor.lastrowid)
    if record is None:  # pragma: no cover - defensive guard
        raise RuntimeError("failed to load form template after insert")
    return record


def update_form_template(
    connection: sqlite3.Connection,
    *,
    template_id: int,
    learned: bool | None = None,
    confidence_score: float | None = None,
    fields: list[dict[str, Any]] | None = None,
    mapping: dict[str, Any] | None = None,
    failure_notes: str | None = None,
) -> FormTemplateRecord:
    current = get_form_template_by_id(connection, template_id)
    if current is None:
        raise FormTemplateValidationError(f"form template not found: {template_id}")

    next_learned = current.learned if learned is None else learned
    next_confidence = (
        current.confidence_score if confidence_score is None else confidence_score
    )
    next_fields = current.fields if fields is None else fields
    next_mapping = current.mapping if mapping is None else mapping

    _validate_confidence_score(next_confidence)
    _validate_json_list(next_fields, field_name="fields")
    _validate_json_dict(next_mapping, field_name="mapping")
    _validate_no_secret_fields(fields=next_fields, mapping=next_mapping)

    connection.execute(
        """
        UPDATE form_templates
        SET learned = ?,
            confidence_score = ?,
            fields_json = ?,
            mapping_json = ?,
            failure_notes = ?,
            updated_at = CURRENT_TIMESTAMP
        WHERE id = ?;
        """,
        (
            as_sqlite_bool(next_learned),
            next_confidence,
            _dumps_json(next_fields) or "[]",
            _dumps_json(next_mapping),
            failure_notes,
            template_id,
        ),
    )
    updated = get_form_template_by_id(connection, template_id)
    if updated is None:  # pragma: no cover - defensive guard
        raise RuntimeError("failed to load form template after update")
    return updated


def get_form_template_by_id(
    connection: sqlite3.Connection,
    template_id: int,
) -> FormTemplateRecord | None:
    return fetch_optional_single(
        connection,
        f"SELECT {FORM_TEMPLATE_SELECT} FROM form_templates WHERE id = ?;",
        (template_id,),
        FormTemplateRecord.from_row,
        entity_name="form template",
        lookup_description=f"id={template_id}",
    )


def get_form_template_by_signature(
    connection: sqlite3.Connection,
    form_signature: str,
) -> FormTemplateRecord | None:
    return fetch_optional_single(
        connection,
        f"SELECT {FORM_TEMPLATE_SELECT} FROM form_templates WHERE form_signature = ?;",
        (form_signature,),
        FormTemplateRecord.from_row,
        entity_name="form template",
        lookup_description=f"form_signature={form_signature!r}",
    )


def list_form_templates(
    connection: sqlite3.Connection,
    *,
    platform: str | None = None,
    learned: bool | None = None,
    limit: int = 50,
    offset: int = 0,
) -> tuple[list[FormTemplateRecord], int]:
    filters: list[str] = []
    params: list[object] = []

    if platform:
        filters.append("platform = ?")
        params.append(platform)
    if learned is not None:
        filters.append("learned = ?")
        params.append(as_sqlite_bool(learned))

    where_clause = f" WHERE {' AND '.join(filters)}" if filters else ""
    total_row = connection.execute(
        f"SELECT COUNT(*) FROM form_templates{where_clause};",
        params,
    ).fetchone()
    total = int(total_row[0]) if total_row is not None else 0

    rows = connection.execute(
        f"""
        SELECT {FORM_TEMPLATE_SELECT}
        FROM form_templates
        {where_clause}
        ORDER BY updated_at DESC, id DESC
        LIMIT ? OFFSET ?;
        """,
        [*params, limit, offset],
    ).fetchall()
    return ([FormTemplateRecord.from_row(row) for row in rows], total)
