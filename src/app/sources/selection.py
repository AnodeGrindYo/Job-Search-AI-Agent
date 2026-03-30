from __future__ import annotations

from dataclasses import dataclass

from .registry import RegisteredSource, SourceRegistryRepository, SourceSelection


def _normalize_optional_text(value: str | None) -> str | None:
    if value is None:
        return None

    if not isinstance(value, str):
        raise ValueError("optional text filters must be strings when provided")

    normalized = value.strip()
    return normalized or None


def _normalize_optional_source_id(value: int | None) -> int | None:
    if value is None:
        return None

    if not isinstance(value, int) or isinstance(value, bool) or value <= 0:
        raise ValueError("source_id must be a positive integer")

    return value


@dataclass(frozen=True, slots=True)
class CrawlTargetSelection:
    source_id: int | None = None
    source_name: str | None = None
    source_type: str | None = None
    root_url: str | None = None
    status: str | None = None
    access_mode: str | None = None
    crawl_priority: str | None = None
    target_scope: str | None = None

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "source_id",
            _normalize_optional_source_id(self.source_id),
        )
        object.__setattr__(
            self,
            "source_name",
            _normalize_optional_text(self.source_name),
        )
        object.__setattr__(
            self,
            "source_type",
            _normalize_optional_text(self.source_type),
        )
        object.__setattr__(self, "root_url", _normalize_optional_text(self.root_url))
        object.__setattr__(self, "status", _normalize_optional_text(self.status))
        object.__setattr__(
            self,
            "access_mode",
            _normalize_optional_text(self.access_mode),
        )
        object.__setattr__(
            self,
            "crawl_priority",
            _normalize_optional_text(self.crawl_priority),
        )
        object.__setattr__(
            self,
            "target_scope",
            _normalize_optional_text(self.target_scope),
        )

        if self.source_id is not None and (
            self.source_name is not None or self.root_url is not None
        ):
            raise ValueError(
                "use either source_id or source_name/source_type/root_url, not both"
            )

        if self.source_name is not None and self.source_type is None:
            raise ValueError(
                "source_name and source_type are required when selecting by lookup key"
            )

        if self.root_url is not None and (
            self.source_name is None or self.source_type is None
        ):
            raise ValueError(
                "root_url requires source_name and source_type for lookup-key selection"
            )


def _matches_crawl_target_selection(
    registered_source: RegisteredSource,
    selection: CrawlTargetSelection,
) -> bool:
    definition = registered_source.definition
    if selection.source_id is not None and registered_source.source_id != selection.source_id:
        return False
    if selection.source_name is not None and definition.source_name != selection.source_name:
        return False
    if selection.root_url is not None and definition.root_url != selection.root_url:
        return False
    if selection.crawl_priority is not None:
        if registered_source.crawl_planning.crawl_priority != selection.crawl_priority:
            return False
    if selection.target_scope is not None:
        if registered_source.crawl_planning.target_scope != selection.target_scope:
            return False
    return True


def select_crawl_targets(
    repository: SourceRegistryRepository,
    selection: CrawlTargetSelection | None = None,
) -> tuple[RegisteredSource, ...]:
    normalized_selection = selection or CrawlTargetSelection()
    listed_sources = repository.list_sources(
        SourceSelection(
            source_type=normalized_selection.source_type,
            status=normalized_selection.status,
            access_mode=normalized_selection.access_mode,
        )
    )
    return tuple(
        registered_source
        for registered_source in listed_sources
        if _matches_crawl_target_selection(registered_source, normalized_selection)
    )
