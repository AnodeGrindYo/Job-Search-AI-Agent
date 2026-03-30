from __future__ import annotations

from .planning import (
    serialize_source_crawl_planning,
    serialize_source_crawl_planning_override,
)
from .registry import RegisteredSource, SourceDefinition, SourceRegistryRepository


def serialize_registered_source(registered_source: RegisteredSource) -> dict[str, object]:
    definition = registered_source.definition
    return {
        "access_mode": definition.access_mode,
        "crawl_planning": serialize_source_crawl_planning(
            registered_source.crawl_planning
        ),
        "crawl_planning_override": serialize_source_crawl_planning_override(
            registered_source.crawl_planning_override
        ),
        "last_checked_at": definition.last_checked_at,
        "next_check_at": definition.next_check_at,
        "notes": definition.notes,
        "parser_name": definition.parser_name,
        "query_template": definition.query_template,
        "root_url": definition.root_url,
        "source_id": registered_source.source_id,
        "source_name": definition.source_name,
        "source_type": definition.source_type,
        "status": definition.status,
        "success_rate": definition.success_rate,
    }


def inspect_source(
    repository: SourceRegistryRepository,
    *,
    source_id: int | None = None,
    source_name: str | None = None,
    source_type: str | None = None,
    root_url: str | None = None,
) -> RegisteredSource | None:
    lookup_by_id = source_id is not None
    lookup_by_key = any(
        value is not None for value in (source_name, source_type, root_url)
    )

    if lookup_by_id and lookup_by_key:
        raise ValueError(
            "use either source_id or source_name/source_type/root_url, not both"
        )

    if not lookup_by_id and not lookup_by_key:
        raise ValueError(
            "source inspection requires source_id or source_name/source_type lookup fields"
        )

    if lookup_by_id:
        if not isinstance(source_id, int) or isinstance(source_id, bool) or source_id <= 0:
            raise ValueError("source_id must be a positive integer")
        return repository.get_by_id(source_id)

    if source_name is None or source_type is None:
        raise ValueError(
            "source_name and source_type are required when inspecting by lookup key"
        )

    lookup_definition = SourceDefinition(
        source_name=source_name,
        source_type=source_type,
        root_url=root_url,
    )
    return repository.get_by_lookup_key(
        source_name=lookup_definition.source_name,
        source_type=lookup_definition.source_type,
        root_url=lookup_definition.root_url,
    )
