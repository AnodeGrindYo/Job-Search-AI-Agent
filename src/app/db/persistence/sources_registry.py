from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass

from ._common import fetch_optional_single


SOURCE_COLUMNS = (
    "id",
    "source_name",
    "root_url",
    "source_type",
    "access_mode",
    "query_template",
    "parser_name",
    "status",
    "success_rate",
    "last_checked_at",
    "next_check_at",
    "notes",
    "openings_extracted_count",
    "openings_relevant_count",
    "yield_score",
    "last_yield_computed_at",
    "consecutive_empty_crawls",
)

SOURCE_SELECT = ", ".join(SOURCE_COLUMNS)
SOURCE_CRAWL_PLANNING_OVERRIDE_COLUMNS = (
    "source_id",
    "crawl_priority",
    "source_classification",
    "target_page_type",
    "target_scope",
    "parser_strategy",
    "pagination_expectation",
    "notes_json",
    "todos_json",
)
SOURCE_CRAWL_PLANNING_OVERRIDE_SELECT = ", ".join(
    SOURCE_CRAWL_PLANNING_OVERRIDE_COLUMNS
)


@dataclass(frozen=True, slots=True)
class SourceRecord:
    id: int
    source_name: str
    root_url: str | None
    source_type: str
    access_mode: str | None
    query_template: str | None
    parser_name: str | None
    status: str
    success_rate: float | None
    last_checked_at: str | None
    next_check_at: str | None
    notes: str | None
    openings_extracted_count: int
    openings_relevant_count: int
    yield_score: float | None
    last_yield_computed_at: str | None
    consecutive_empty_crawls: int

    @classmethod
    def from_row(cls, row: tuple[object, ...]) -> "SourceRecord":
        return cls(
            id=row[0],
            source_name=row[1],
            root_url=row[2],
            source_type=row[3],
            access_mode=row[4],
            query_template=row[5],
            parser_name=row[6],
            status=row[7],
            success_rate=row[8],
            last_checked_at=row[9],
            next_check_at=row[10],
            notes=row[11],
            openings_extracted_count=row[12] if row[12] is not None else 0,
            openings_relevant_count=row[13] if row[13] is not None else 0,
            yield_score=row[14],
            last_yield_computed_at=row[15],
            consecutive_empty_crawls=row[16] if row[16] is not None else 0,
        )


def _decode_optional_json_text_items(
    value: str | None,
    *,
    field_name: str,
    source_id: int,
) -> tuple[str, ...] | None:
    if value is None:
        return None

    try:
        decoded = json.loads(value)
    except json.JSONDecodeError as exc:  # pragma: no cover - defensive guard
        raise RuntimeError(
            f"invalid {field_name} JSON stored for source_id={source_id}"
        ) from exc

    if not isinstance(decoded, list) or any(
        not isinstance(item, str) for item in decoded
    ):
        raise RuntimeError(  # pragma: no cover - defensive guard
            f"invalid {field_name} JSON stored for source_id={source_id}"
        )

    return tuple(decoded)


def _encode_optional_json_text_items(values: tuple[str, ...] | None) -> str | None:
    if values is None:
        return None
    return json.dumps(list(values))


@dataclass(frozen=True, slots=True)
class SourceCrawlPlanningOverrideRecord:
    source_id: int
    crawl_priority: str | None
    source_classification: str | None
    target_page_type: str | None
    target_scope: str | None
    parser_strategy: str | None
    pagination_expectation: str | None
    notes: tuple[str, ...] | None
    todos: tuple[str, ...] | None

    @classmethod
    def from_row(
        cls,
        row: tuple[object, ...],
    ) -> "SourceCrawlPlanningOverrideRecord":
        source_id = int(row[0])
        return cls(
            source_id=source_id,
            crawl_priority=row[1],
            source_classification=row[2],
            target_page_type=row[3],
            target_scope=row[4],
            parser_strategy=row[5],
            pagination_expectation=row[6],
            notes=_decode_optional_json_text_items(
                row[7],
                field_name="notes_json",
                source_id=source_id,
            ),
            todos=_decode_optional_json_text_items(
                row[8],
                field_name="todos_json",
                source_id=source_id,
            ),
        )


def get_source_by_id(
    connection: sqlite3.Connection,
    source_id: int,
) -> SourceRecord | None:
    return fetch_optional_single(
        connection,
        f"SELECT {SOURCE_SELECT} FROM sources_registry WHERE id = ?;",
        (source_id,),
        SourceRecord.from_row,
        entity_name="source registry",
        lookup_description=f"id={source_id}",
    )


def get_source_by_lookup_key(
    connection: sqlite3.Connection,
    *,
    source_name: str,
    source_type: str,
    root_url: str | None,
) -> SourceRecord | None:
    if root_url is None:
        query = (
            f"SELECT {SOURCE_SELECT} FROM sources_registry "
            "WHERE source_name = ? AND source_type = ? AND root_url IS NULL;"
        )
        parameters: tuple[object, ...] = (source_name, source_type)
        lookup_description = (
            f"source_name={source_name!r}, source_type={source_type!r}, root_url=None"
        )
    else:
        query = (
            f"SELECT {SOURCE_SELECT} FROM sources_registry "
            "WHERE source_name = ? AND source_type = ? AND root_url = ?;"
        )
        parameters = (source_name, source_type, root_url)
        lookup_description = (
            f"source_name={source_name!r}, source_type={source_type!r}, "
            f"root_url={root_url!r}"
        )

    return fetch_optional_single(
        connection,
        query,
        parameters,
        SourceRecord.from_row,
        entity_name="source registry",
        lookup_description=lookup_description,
    )


def list_sources(
    connection: sqlite3.Connection,
    *,
    source_type: str | None = None,
    status: str | None = None,
    access_mode: str | None = None,
) -> tuple[SourceRecord, ...]:
    filters: list[str] = []
    parameters: list[object] = []

    if source_type is not None:
        filters.append("source_type = ?")
        parameters.append(source_type)

    if status is not None:
        filters.append("status = ?")
        parameters.append(status)

    if access_mode is not None:
        filters.append("access_mode = ?")
        parameters.append(access_mode)

    where_clause = ""
    if filters:
        where_clause = "WHERE " + " AND ".join(filters)

    rows = connection.execute(
        f"""
        SELECT {SOURCE_SELECT}
        FROM sources_registry
        {where_clause}
        ORDER BY source_name, source_type, COALESCE(root_url, ''), id;
        """,
        tuple(parameters),
    ).fetchall()
    return tuple(SourceRecord.from_row(row) for row in rows)


def get_source_crawl_planning_override(
    connection: sqlite3.Connection,
    *,
    source_id: int,
) -> SourceCrawlPlanningOverrideRecord | None:
    return fetch_optional_single(
        connection,
        (
            "SELECT "
            f"{SOURCE_CRAWL_PLANNING_OVERRIDE_SELECT} "
            "FROM source_crawl_planning_overrides WHERE source_id = ?;"
        ),
        (source_id,),
        SourceCrawlPlanningOverrideRecord.from_row,
        entity_name="source crawl planning override",
        lookup_description=f"source_id={source_id}",
    )


def create_source(
    connection: sqlite3.Connection,
    *,
    source_name: str,
    source_type: str,
    root_url: str | None = None,
    access_mode: str | None = None,
    query_template: str | None = None,
    parser_name: str | None = None,
    status: str = "pending",
    success_rate: float | None = None,
    last_checked_at: str | None = None,
    next_check_at: str | None = None,
    notes: str | None = None,
) -> SourceRecord:
    cursor = connection.execute(
        """
        INSERT INTO sources_registry (
            source_name,
            root_url,
            source_type,
            access_mode,
            query_template,
            parser_name,
            status,
            success_rate,
            last_checked_at,
            next_check_at,
            notes
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?);
        """,
        (
            source_name,
            root_url,
            source_type,
            access_mode,
            query_template,
            parser_name,
            status,
            success_rate,
            last_checked_at,
            next_check_at,
            notes,
        ),
    )
    source = get_source_by_id(connection, cursor.lastrowid)
    if source is None:  # pragma: no cover - defensive guard
        raise RuntimeError("failed to load source after insert")
    return source


def upsert_source_crawl_planning_override(
    connection: sqlite3.Connection,
    *,
    source_id: int,
    crawl_priority: str | None = None,
    source_classification: str | None = None,
    target_page_type: str | None = None,
    target_scope: str | None = None,
    parser_strategy: str | None = None,
    pagination_expectation: str | None = None,
    notes: tuple[str, ...] | None = None,
    todos: tuple[str, ...] | None = None,
) -> SourceCrawlPlanningOverrideRecord:
    connection.execute(
        """
        INSERT INTO source_crawl_planning_overrides (
            source_id,
            crawl_priority,
            source_classification,
            target_page_type,
            target_scope,
            parser_strategy,
            pagination_expectation,
            notes_json,
            todos_json
        )
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(source_id) DO UPDATE SET
            crawl_priority = excluded.crawl_priority,
            source_classification = excluded.source_classification,
            target_page_type = excluded.target_page_type,
            target_scope = excluded.target_scope,
            parser_strategy = excluded.parser_strategy,
            pagination_expectation = excluded.pagination_expectation,
            notes_json = excluded.notes_json,
            todos_json = excluded.todos_json;
        """,
        (
            source_id,
            crawl_priority,
            source_classification,
            target_page_type,
            target_scope,
            parser_strategy,
            pagination_expectation,
            _encode_optional_json_text_items(notes),
            _encode_optional_json_text_items(todos),
        ),
    )
    override = get_source_crawl_planning_override(connection, source_id=source_id)
    if override is None:  # pragma: no cover - defensive guard
        raise RuntimeError("failed to load source crawl planning override after upsert")
    return override


def delete_source_crawl_planning_override(
    connection: sqlite3.Connection,
    *,
    source_id: int,
) -> None:
    connection.execute(
        "DELETE FROM source_crawl_planning_overrides WHERE source_id = ?;",
        (source_id,),
    )


def upsert_source(
    connection: sqlite3.Connection,
    *,
    source_name: str,
    source_type: str,
    root_url: str | None = None,
    access_mode: str | None = None,
    query_template: str | None = None,
    parser_name: str | None = None,
    status: str = "pending",
    success_rate: float | None = None,
    last_checked_at: str | None = None,
    next_check_at: str | None = None,
    notes: str | None = None,
) -> SourceRecord:
    existing = get_source_by_lookup_key(
        connection,
        source_name=source_name,
        source_type=source_type,
        root_url=root_url,
    )
    if existing is None:
        return create_source(
            connection,
            source_name=source_name,
            source_type=source_type,
            root_url=root_url,
            access_mode=access_mode,
            query_template=query_template,
            parser_name=parser_name,
            status=status,
            success_rate=success_rate,
            last_checked_at=last_checked_at,
            next_check_at=next_check_at,
            notes=notes,
        )

    connection.execute(
        """
        UPDATE sources_registry
        SET
            access_mode = ?,
            query_template = ?,
            parser_name = ?,
            status = ?,
            success_rate = ?,
            last_checked_at = ?,
            next_check_at = ?,
            notes = ?
        WHERE id = ?;
        """,
        (
            access_mode,
            query_template,
            parser_name,
            status,
            success_rate,
            last_checked_at,
            next_check_at,
            notes,
            existing.id,
        ),
    )
    refreshed = get_source_by_id(connection, existing.id)
    if refreshed is None:  # pragma: no cover - defensive guard
        raise RuntimeError("failed to load source after upsert")
    return refreshed


def update_source_partial(
    connection: sqlite3.Connection,
    *,
    source_id: int,
    updates: dict[str, object],
) -> SourceRecord | None:
    source = get_source_by_id(connection, source_id)
    if source is None:
        return None

    if not updates:
        raise ValueError("Empty update payload")

    allowed_fields = {
        "source_name",
        "root_url",
        "source_type",
        "access_mode",
        "query_template",
        "parser_name",
        "status",
        "success_rate",
        "last_checked_at",
        "next_check_at",
        "notes",
        "consecutive_empty_crawls",
    }
    unknown_fields = sorted(set(updates) - allowed_fields)
    if unknown_fields:
        raise ValueError(
            "Unsupported source update fields: " + ", ".join(unknown_fields)
        )

    normalized = {
        "source_name": source.source_name,
        "root_url": source.root_url,
        "source_type": source.source_type,
        "access_mode": source.access_mode,
        "query_template": source.query_template,
        "parser_name": source.parser_name,
        "status": source.status,
        "success_rate": source.success_rate,
        "last_checked_at": source.last_checked_at,
        "next_check_at": source.next_check_at,
        "notes": source.notes,
        "consecutive_empty_crawls": source.consecutive_empty_crawls,
    }
    normalized.update(updates)

    for field_name in ("source_name", "source_type", "status"):
        value = normalized[field_name]
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{field_name} must be a non-empty string")
        normalized[field_name] = value.strip()

    for field_name in (
        "root_url",
        "access_mode",
        "query_template",
        "parser_name",
        "last_checked_at",
        "next_check_at",
        "notes",
    ):
        value = normalized[field_name]
        if value is None:
            continue
        if not isinstance(value, str):
            raise ValueError(f"{field_name} must be a string when provided")
        trimmed = value.strip()
        normalized[field_name] = trimmed or None

    if normalized["success_rate"] is not None:
        try:
            normalized["success_rate"] = float(normalized["success_rate"])
        except (TypeError, ValueError) as exc:
            raise ValueError("success_rate must be between 0.0 and 1.0") from exc
        if not 0.0 <= normalized["success_rate"] <= 1.0:
            raise ValueError("success_rate must be between 0.0 and 1.0")

    if normalized["consecutive_empty_crawls"] is not None:
        try:
            normalized["consecutive_empty_crawls"] = int(
                normalized["consecutive_empty_crawls"]
            )
        except (TypeError, ValueError) as exc:
            raise ValueError("consecutive_empty_crawls must be non-negative") from exc
        if normalized["consecutive_empty_crawls"] < 0:
            raise ValueError("consecutive_empty_crawls must be non-negative")

    connection.execute(
        """
        UPDATE sources_registry
        SET
            source_name = ?,
            root_url = ?,
            source_type = ?,
            access_mode = ?,
            query_template = ?,
            parser_name = ?,
            status = ?,
            success_rate = ?,
            last_checked_at = ?,
            next_check_at = ?,
            notes = ?,
            consecutive_empty_crawls = ?
        WHERE id = ?;
        """,
        (
            normalized["source_name"],
            normalized["root_url"],
            normalized["source_type"],
            normalized["access_mode"],
            normalized["query_template"],
            normalized["parser_name"],
            normalized["status"],
            normalized["success_rate"],
            normalized["last_checked_at"],
            normalized["next_check_at"],
            normalized["notes"],
            normalized["consecutive_empty_crawls"],
            source_id,
        ),
    )
    refreshed = get_source_by_id(connection, source_id)
    if refreshed is None:  # pragma: no cover - defensive guard
        raise RuntimeError("failed to load source after partial update")
    return refreshed


def update_source_yield(
    connection: sqlite3.Connection,
    source_id: int,
    *,
    openings_extracted_count: int,
    openings_relevant_count: int,
    yield_score: float | None,
    last_yield_computed_at: str,
) -> None:
    """Update the yield tracking columns for a source."""
    connection.execute(
        """
        UPDATE sources_registry
        SET openings_extracted_count = ?,
            openings_relevant_count = ?,
            yield_score = ?,
            last_yield_computed_at = ?
        WHERE id = ?;
        """,
        (
            openings_extracted_count,
            openings_relevant_count,
            yield_score,
            last_yield_computed_at,
            source_id,
        ),
    )


def update_source_crawl_lifecycle(
    connection: sqlite3.Connection,
    source_id: int,
    *,
    parsed_count: int,
    checked_at: str,
    inactive_threshold: int = 3,
) -> SourceRecord | None:
    """Update freshness and empty-crawl lifecycle metadata for one source."""
    source = get_source_by_id(connection, source_id)
    if source is None:
        return None

    if parsed_count > 0:
        empty_count = 0
    else:
        empty_count = source.consecutive_empty_crawls + 1

    status = source.status
    seed_protected = source.status == "seed" or source.source_type == "seed"
    if empty_count >= inactive_threshold and not seed_protected:
        status = "inactive"

    connection.execute(
        """
        UPDATE sources_registry
        SET last_checked_at = ?,
            consecutive_empty_crawls = ?,
            status = ?
        WHERE id = ?;
        """,
        (checked_at, empty_count, status, source_id),
    )
    return get_source_by_id(connection, source_id)
