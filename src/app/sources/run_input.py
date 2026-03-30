from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone

from .inspection import serialize_registered_source
from .registry import RegisteredSource, SourceRegistryRepository
from .selection import CrawlTargetSelection, select_crawl_targets


def _normalize_generated_at(value: str | None) -> str:
    if value is None:
        return (
            datetime.now(timezone.utc)
            .replace(microsecond=0)
            .isoformat()
            .replace("+00:00", "Z")
        )

    if not isinstance(value, str):
        raise ValueError("generated_at must be a non-empty string when provided")

    normalized = value.strip()
    if not normalized:
        raise ValueError("generated_at must be a non-empty string when provided")

    return normalized


@dataclass(frozen=True, slots=True)
class CrawlRunSourceInput:
    run_order: int
    source: RegisteredSource

    def __post_init__(self) -> None:
        if not isinstance(self.run_order, int) or isinstance(self.run_order, bool):
            raise ValueError("run_order must be a positive integer")
        if self.run_order <= 0:
            raise ValueError("run_order must be a positive integer")


@dataclass(frozen=True, slots=True)
class CrawlRunInput:
    generated_at: str
    selection: CrawlTargetSelection
    sources: tuple[CrawlRunSourceInput, ...]

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "generated_at",
            _normalize_generated_at(self.generated_at),
        )

        if not isinstance(self.selection, CrawlTargetSelection):
            raise ValueError("selection must be a CrawlTargetSelection instance")

        expected_run_order = tuple(range(1, len(self.sources) + 1))
        actual_run_order = tuple(source.run_order for source in self.sources)
        if actual_run_order != expected_run_order:
            raise ValueError(
                "crawl run sources must use contiguous run_order values starting at 1"
            )

    @property
    def source_count(self) -> int:
        return len(self.sources)


def serialize_crawl_target_selection(
    selection: CrawlTargetSelection,
) -> dict[str, object]:
    payload: dict[str, object] = {}
    for field_name in (
        "source_id",
        "source_name",
        "source_type",
        "root_url",
        "status",
        "access_mode",
        "crawl_priority",
        "target_scope",
    ):
        value = getattr(selection, field_name)
        if value is not None:
            payload[field_name] = value
    return payload


def serialize_crawl_run_source_input(
    run_source: CrawlRunSourceInput,
) -> dict[str, object]:
    payload = serialize_registered_source(run_source.source)
    return {
        "run_order": run_source.run_order,
        **payload,
    }


def serialize_crawl_run_input(
    run_input: CrawlRunInput,
) -> dict[str, object]:
    return {
        "payload_kind": "crawl_run_input",
        "generated_at": run_input.generated_at,
        "selection": serialize_crawl_target_selection(run_input.selection),
        "source_count": run_input.source_count,
        "sources": [
            serialize_crawl_run_source_input(run_source)
            for run_source in run_input.sources
        ],
    }


def prepare_crawl_run_input(
    repository: SourceRegistryRepository,
    selection: CrawlTargetSelection | None = None,
    *,
    generated_at: str | None = None,
) -> CrawlRunInput:
    normalized_selection = selection or CrawlTargetSelection()
    selected_sources = select_crawl_targets(repository, normalized_selection)
    return CrawlRunInput(
        generated_at=_normalize_generated_at(generated_at),
        selection=normalized_selection,
        sources=tuple(
            CrawlRunSourceInput(run_order=index, source=source)
            for index, source in enumerate(selected_sources, start=1)
        ),
    )
