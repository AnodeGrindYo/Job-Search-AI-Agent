from __future__ import annotations

import sqlite3
from dataclasses import dataclass, fields
from typing import Iterable

from app.db.persistence import (
    SourceRecord,
    create_source,
    delete_source_crawl_planning_override,
    get_source_by_id,
    get_source_by_lookup_key,
    get_source_crawl_planning_override,
    list_sources as list_source_records,
    upsert_source_crawl_planning_override,
)
from .planning import (
    SourceCrawlPlanning,
    SourceCrawlPlanningOverride,
    derive_source_crawl_planning,
)


def _normalize_required_text(value: str, *, field_name: str) -> str:
    if not isinstance(value, str):
        raise ValueError(f"{field_name} must be a non-empty string")

    normalized = value.strip()
    if not normalized:
        raise ValueError(f"{field_name} must be a non-empty string")

    return normalized


def _normalize_optional_text(value: str | None) -> str | None:
    if value is None:
        return None

    if not isinstance(value, str):
        raise ValueError("optional text fields must be strings when provided")

    normalized = value.strip()
    return normalized or None


def _normalize_success_rate(value: float | None) -> float | None:
    if value is None:
        return None

    try:
        normalized = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError("success_rate must be between 0.0 and 1.0") from exc

    if not 0.0 <= normalized <= 1.0:
        raise ValueError("success_rate must be between 0.0 and 1.0")

    return normalized


@dataclass(frozen=True, slots=True)
class SourceDefinition:
    source_name: str
    source_type: str
    root_url: str | None = None
    access_mode: str | None = None
    query_template: str | None = None
    parser_name: str | None = None
    status: str = "pending"
    success_rate: float | None = None
    last_checked_at: str | None = None
    next_check_at: str | None = None
    notes: str | None = None

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "source_name",
            _normalize_required_text(self.source_name, field_name="source_name"),
        )
        object.__setattr__(
            self,
            "source_type",
            _normalize_required_text(self.source_type, field_name="source_type"),
        )
        object.__setattr__(self, "root_url", _normalize_optional_text(self.root_url))
        object.__setattr__(
            self,
            "access_mode",
            _normalize_optional_text(self.access_mode),
        )
        object.__setattr__(
            self,
            "query_template",
            _normalize_optional_text(self.query_template),
        )
        object.__setattr__(
            self,
            "parser_name",
            _normalize_optional_text(self.parser_name),
        )
        object.__setattr__(
            self,
            "status",
            _normalize_required_text(self.status, field_name="status"),
        )
        object.__setattr__(
            self,
            "success_rate",
            _normalize_success_rate(self.success_rate),
        )
        object.__setattr__(
            self,
            "last_checked_at",
            _normalize_optional_text(self.last_checked_at),
        )
        object.__setattr__(
            self,
            "next_check_at",
            _normalize_optional_text(self.next_check_at),
        )
        object.__setattr__(self, "notes", _normalize_optional_text(self.notes))

    @property
    def lookup_key(self) -> tuple[str, str, str | None]:
        return (self.source_name, self.source_type, self.root_url)

    def differing_fields(self, other: "SourceDefinition") -> tuple[str, ...]:
        return tuple(
            field.name
            for field in fields(SourceDefinition)
            if getattr(self, field.name) != getattr(other, field.name)
        )

    @property
    def crawl_planning(self) -> SourceCrawlPlanning:
        return derive_source_crawl_planning(
            lookup_key=self.lookup_key,
            source_name=self.source_name,
            source_type=self.source_type,
            root_url=self.root_url,
            parser_name=self.parser_name,
        )


@dataclass(frozen=True, slots=True)
class RegisteredSource:
    source_id: int
    definition: SourceDefinition
    crawl_planning_override: SourceCrawlPlanningOverride | None = None

    def __post_init__(self) -> None:
        if self.source_id <= 0:
            raise ValueError("source_id must be a positive integer")

    @classmethod
    def from_record(
        cls,
        record: SourceRecord,
        *,
        crawl_planning_override: SourceCrawlPlanningOverride | None = None,
    ) -> "RegisteredSource":
        return cls(
            source_id=record.id,
            definition=SourceDefinition(
                source_name=record.source_name,
                source_type=record.source_type,
                root_url=record.root_url,
                access_mode=record.access_mode,
                query_template=record.query_template,
                parser_name=record.parser_name,
                status=record.status,
                success_rate=record.success_rate,
                last_checked_at=record.last_checked_at,
                next_check_at=record.next_check_at,
                notes=record.notes,
            ),
            crawl_planning_override=crawl_planning_override,
        )

    @property
    def crawl_planning(self) -> SourceCrawlPlanning:
        return derive_source_crawl_planning(
            lookup_key=self.definition.lookup_key,
            source_name=self.definition.source_name,
            source_type=self.definition.source_type,
            root_url=self.definition.root_url,
            parser_name=self.definition.parser_name,
            override=self.crawl_planning_override,
        )


@dataclass(frozen=True, slots=True)
class SourceSelection:
    source_type: str | None = None
    status: str | None = None
    access_mode: str | None = None

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "source_type",
            _normalize_optional_text(self.source_type),
        )
        object.__setattr__(self, "status", _normalize_optional_text(self.status))
        object.__setattr__(
            self,
            "access_mode",
            _normalize_optional_text(self.access_mode),
        )


class SourceDefinitionConflictError(RuntimeError):
    """Raised when a registration attempt clashes with an existing definition."""


class SourceRegistryRepository:
    def __init__(self, connection: sqlite3.Connection) -> None:
        self._connection = connection

    def _load_crawl_planning_override(
        self,
        source_id: int,
    ) -> SourceCrawlPlanningOverride | None:
        override_record = get_source_crawl_planning_override(
            self._connection,
            source_id=source_id,
        )
        if override_record is None:
            return None

        return SourceCrawlPlanningOverride(
            crawl_priority=override_record.crawl_priority,
            source_classification=override_record.source_classification,
            target_page_type=override_record.target_page_type,
            target_scope=override_record.target_scope,
            parser_strategy=override_record.parser_strategy,
            pagination_expectation=override_record.pagination_expectation,
            notes=override_record.notes,
            todos=override_record.todos,
        )

    def _to_registered_source(self, record: SourceRecord) -> RegisteredSource:
        return RegisteredSource.from_record(
            record,
            crawl_planning_override=self._load_crawl_planning_override(record.id),
        )

    def get_by_id(self, source_id: int) -> RegisteredSource | None:
        record = get_source_by_id(self._connection, source_id)
        if record is None:
            return None

        return self._to_registered_source(record)

    def get_by_lookup_key(
        self,
        *,
        source_name: str,
        source_type: str,
        root_url: str | None = None,
    ) -> RegisteredSource | None:
        lookup_definition = SourceDefinition(
            source_name=source_name,
            source_type=source_type,
            root_url=root_url,
        )
        record = get_source_by_lookup_key(
            self._connection,
            source_name=lookup_definition.source_name,
            source_type=lookup_definition.source_type,
            root_url=lookup_definition.root_url,
        )
        if record is None:
            return None

        return self._to_registered_source(record)

    def list_sources(
        self,
        selection: SourceSelection | None = None,
    ) -> tuple[RegisteredSource, ...]:
        normalized_selection = selection or SourceSelection()
        records = list_source_records(
            self._connection,
            source_type=normalized_selection.source_type,
            status=normalized_selection.status,
            access_mode=normalized_selection.access_mode,
        )
        return tuple(self._to_registered_source(record) for record in records)

    def register(self, definition: SourceDefinition) -> RegisteredSource:
        existing = self.get_by_lookup_key(
            source_name=definition.source_name,
            source_type=definition.source_type,
            root_url=definition.root_url,
        )
        if existing is None:
            return RegisteredSource.from_record(
                create_source(
                    self._connection,
                    source_name=definition.source_name,
                    source_type=definition.source_type,
                    root_url=definition.root_url,
                    access_mode=definition.access_mode,
                    query_template=definition.query_template,
                    parser_name=definition.parser_name,
                    status=definition.status,
                    success_rate=definition.success_rate,
                    last_checked_at=definition.last_checked_at,
                    next_check_at=definition.next_check_at,
                    notes=definition.notes,
                )
            )

        differing_fields = existing.definition.differing_fields(definition)
        if differing_fields:
            field_list = ", ".join(differing_fields)
            raise SourceDefinitionConflictError(
                "conflicting source definition for "
                f"{definition.lookup_key!r}: differing fields {field_list}"
            )

        return existing

    def register_many(
        self,
        definitions: Iterable[SourceDefinition],
    ) -> tuple[RegisteredSource, ...]:
        return tuple(self.register(definition) for definition in definitions)

    def set_crawl_planning_override(
        self,
        *,
        source_id: int,
        override: SourceCrawlPlanningOverride,
    ) -> RegisteredSource:
        existing = self.get_by_id(source_id)
        if existing is None:
            raise ValueError(f"registered source {source_id} was not found")

        if not override.has_values:
            raise ValueError(
                "source crawl planning override must include at least one overridden field"
            )

        upsert_source_crawl_planning_override(
            self._connection,
            source_id=source_id,
            crawl_priority=override.crawl_priority,
            source_classification=override.source_classification,
            target_page_type=override.target_page_type,
            target_scope=override.target_scope,
            parser_strategy=override.parser_strategy,
            pagination_expectation=override.pagination_expectation,
            notes=override.notes,
            todos=override.todos,
        )
        refreshed = self.get_by_id(source_id)
        if refreshed is None:  # pragma: no cover - defensive guard
            raise RuntimeError("failed to reload source after setting crawl planning override")
        return refreshed

    def clear_crawl_planning_override(
        self,
        *,
        source_id: int,
    ) -> RegisteredSource:
        existing = self.get_by_id(source_id)
        if existing is None:
            raise ValueError(f"registered source {source_id} was not found")

        delete_source_crawl_planning_override(
            self._connection,
            source_id=source_id,
        )
        refreshed = self.get_by_id(source_id)
        if refreshed is None:  # pragma: no cover - defensive guard
            raise RuntimeError(
                "failed to reload source after clearing crawl planning override"
            )
        return refreshed
