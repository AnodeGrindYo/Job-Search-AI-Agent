from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Iterable


_ALLOWED_CRAWL_PRIORITIES = frozenset({"high", "normal", "low"})
_ALLOWED_SOURCE_CLASSIFICATIONS = frozenset(
    {"job_board", "company_careers", "aggregator", "watchlist", "other"}
)
_ALLOWED_TARGET_PAGE_TYPES = frozenset(
    {
        "job_listings_index",
        "job_listings_search",
        "company_careers_index",
        "reference_only",
    }
)
_ALLOWED_PAGINATION_EXPECTATIONS = frozenset(
    {"unknown", "none", "numbered_pages", "next_link"}
)
_OVERRIDE_FIELD_NAMES = frozenset(
    {
        "crawl_priority",
        "source_classification",
        "target_page_type",
        "target_scope",
        "parser_strategy",
        "pagination_expectation",
        "notes",
        "todos",
    }
)


def _normalize_required_text(value: str, *, field_name: str) -> str:
    if not isinstance(value, str):
        raise ValueError(f"{field_name} must be a non-empty string")

    normalized = value.strip()
    if not normalized:
        raise ValueError(f"{field_name} must be a non-empty string")

    return normalized


def _normalize_choice(
    value: str,
    *,
    field_name: str,
    allowed_values: frozenset[str],
) -> str:
    normalized = _normalize_required_text(value, field_name=field_name)
    if normalized not in allowed_values:
        allowed_list = ", ".join(sorted(allowed_values))
        raise ValueError(f"{field_name} must be one of: {allowed_list}")
    return normalized


def _normalize_text_items(
    values: Iterable[str] | None,
    *,
    field_name: str,
) -> tuple[str, ...]:
    if values is None:
        return ()

    normalized_values: list[str] = []
    for value in values:
        normalized = _normalize_required_text(value, field_name=field_name)
        normalized_values.append(normalized)

    return tuple(normalized_values)


def _normalize_optional_choice(
    value: str | None,
    *,
    field_name: str,
    allowed_values: frozenset[str],
) -> str | None:
    if value is None:
        return None
    return _normalize_choice(
        value,
        field_name=field_name,
        allowed_values=allowed_values,
    )


def _normalize_optional_required_text(
    value: str | None,
    *,
    field_name: str,
) -> str | None:
    if value is None:
        return None
    return _normalize_required_text(value, field_name=field_name)


def _normalize_optional_text_items(
    values: Iterable[str] | None,
    *,
    field_name: str,
) -> tuple[str, ...] | None:
    if values is None:
        return None
    return _normalize_text_items(values, field_name=field_name)


def _payload_text_items(
    payload: Mapping[str, object],
    *,
    field_name: str,
) -> Sequence[str] | None:
    if field_name not in payload:
        return None

    value = payload[field_name]
    if not isinstance(value, Sequence) or isinstance(value, str):
        raise ValueError(f"{field_name} must be a list of strings when provided")

    return value


@dataclass(frozen=True, slots=True)
class SourceCrawlPlanning:
    crawl_priority: str
    source_classification: str
    target_page_type: str
    target_scope: str
    parser_strategy: str
    pagination_expectation: str
    notes: tuple[str, ...] = ()
    todos: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "crawl_priority",
            _normalize_choice(
                self.crawl_priority,
                field_name="crawl_priority",
                allowed_values=_ALLOWED_CRAWL_PRIORITIES,
            ),
        )
        object.__setattr__(
            self,
            "source_classification",
            _normalize_choice(
                self.source_classification,
                field_name="source_classification",
                allowed_values=_ALLOWED_SOURCE_CLASSIFICATIONS,
            ),
        )
        object.__setattr__(
            self,
            "target_page_type",
            _normalize_choice(
                self.target_page_type,
                field_name="target_page_type",
                allowed_values=_ALLOWED_TARGET_PAGE_TYPES,
            ),
        )
        object.__setattr__(
            self,
            "target_scope",
            _normalize_required_text(self.target_scope, field_name="target_scope"),
        )
        object.__setattr__(
            self,
            "parser_strategy",
            _normalize_required_text(
                self.parser_strategy,
                field_name="parser_strategy",
            ),
        )
        object.__setattr__(
            self,
            "pagination_expectation",
            _normalize_choice(
                self.pagination_expectation,
                field_name="pagination_expectation",
                allowed_values=_ALLOWED_PAGINATION_EXPECTATIONS,
            ),
        )
        object.__setattr__(
            self,
            "notes",
            _normalize_text_items(self.notes, field_name="notes"),
        )
        object.__setattr__(
            self,
            "todos",
            _normalize_text_items(self.todos, field_name="todos"),
        )


@dataclass(frozen=True, slots=True)
class SourceCrawlPlanningOverride:
    crawl_priority: str | None = None
    source_classification: str | None = None
    target_page_type: str | None = None
    target_scope: str | None = None
    parser_strategy: str | None = None
    pagination_expectation: str | None = None
    notes: tuple[str, ...] | None = None
    todos: tuple[str, ...] | None = None

    def __post_init__(self) -> None:
        object.__setattr__(
            self,
            "crawl_priority",
            _normalize_optional_choice(
                self.crawl_priority,
                field_name="crawl_priority",
                allowed_values=_ALLOWED_CRAWL_PRIORITIES,
            ),
        )
        object.__setattr__(
            self,
            "source_classification",
            _normalize_optional_choice(
                self.source_classification,
                field_name="source_classification",
                allowed_values=_ALLOWED_SOURCE_CLASSIFICATIONS,
            ),
        )
        object.__setattr__(
            self,
            "target_page_type",
            _normalize_optional_choice(
                self.target_page_type,
                field_name="target_page_type",
                allowed_values=_ALLOWED_TARGET_PAGE_TYPES,
            ),
        )
        object.__setattr__(
            self,
            "target_scope",
            _normalize_optional_required_text(
                self.target_scope,
                field_name="target_scope",
            ),
        )
        object.__setattr__(
            self,
            "parser_strategy",
            _normalize_optional_required_text(
                self.parser_strategy,
                field_name="parser_strategy",
            ),
        )
        object.__setattr__(
            self,
            "pagination_expectation",
            _normalize_optional_choice(
                self.pagination_expectation,
                field_name="pagination_expectation",
                allowed_values=_ALLOWED_PAGINATION_EXPECTATIONS,
            ),
        )
        object.__setattr__(
            self,
            "notes",
            _normalize_optional_text_items(self.notes, field_name="notes"),
        )
        object.__setattr__(
            self,
            "todos",
            _normalize_optional_text_items(self.todos, field_name="todos"),
        )

    @property
    def has_values(self) -> bool:
        return any(
            getattr(self, field_name) is not None for field_name in _OVERRIDE_FIELD_NAMES
        )

    @classmethod
    def from_mapping(
        cls,
        payload: Mapping[str, object],
    ) -> "SourceCrawlPlanningOverride":
        if not isinstance(payload, Mapping):
            raise ValueError("source crawl planning override payload must be a JSON object")

        unknown_fields = sorted(set(payload) - _OVERRIDE_FIELD_NAMES)
        if unknown_fields:
            raise ValueError(
                "unsupported source crawl planning override fields: "
                + ", ".join(unknown_fields)
            )

        override = cls(
            crawl_priority=payload.get("crawl_priority"),
            source_classification=payload.get("source_classification"),
            target_page_type=payload.get("target_page_type"),
            target_scope=payload.get("target_scope"),
            parser_strategy=payload.get("parser_strategy"),
            pagination_expectation=payload.get("pagination_expectation"),
            notes=_payload_text_items(payload, field_name="notes"),
            todos=_payload_text_items(payload, field_name="todos"),
        )
        if not override.has_values:
            raise ValueError(
                "source crawl planning override payload must include at least one supported field"
            )

        return override


_CURATED_CRAWL_PLANNING_BY_LOOKUP_KEY: dict[
    tuple[str, str, str | None], SourceCrawlPlanning
] = {
    ("AIJobs.tech", "job_board", "https://www.aijobs.tech/fr/"): SourceCrawlPlanning(
        crawl_priority="high",
        source_classification="job_board",
        target_page_type="job_listings_index",
        target_scope="French AI jobs landing page",
        parser_strategy="aijobs_tech_listing_placeholder",
        pagination_expectation="unknown",
        notes=(
            "Localized French entrypoint should stay explicit before crawl work begins.",
        ),
        todos=(
            "Confirm listing-card selectors and detail-page links before enabling crawl execution.",
            "Verify whether locale switching changes the crawl frontier or pagination shape.",
        ),
    ),
    (
        "Remote Rocketship",
        "job_board",
        "https://www.remoterocketship.com/fr/emplois/ingenieur-ia/?page=1"
        "&sort=DateAdded&jobTitle=AI+Engineer&locations=France",
    ): SourceCrawlPlanning(
        crawl_priority="high",
        source_classification="job_board",
        target_page_type="job_listings_search",
        target_scope="France-filtered AI Engineer search results",
        parser_strategy="remoterocketship_search_placeholder",
        pagination_expectation="numbered_pages",
        notes=(
            "The curated URL already narrows the future crawl scope to French AI engineer searches.",
        ),
        todos=(
            "Confirm how the page query parameter advances through later result pages.",
            "Identify which filters are encoded in the URL versus rendered dynamically in the page.",
        ),
    ),
    ("AIJobs.com", "job_board", "https://www.aijobs.com/"): SourceCrawlPlanning(
        crawl_priority="high",
        source_classification="job_board",
        target_page_type="job_listings_index",
        target_scope="Global AI jobs board landing page",
        parser_strategy="aijobs_com_listing_placeholder",
        pagination_expectation="unknown",
        notes=(
            "Treat this as a broad AI jobs board frontier until selectors and geography handling are inspected.",
        ),
        todos=(
            "Inspect listing-card structure and outbound job-link handling before crawl execution.",
            "Decide whether geography narrowing belongs in crawl planning or later filtering.",
        ),
    ),
    ("AIJobs.net", "job_board", "https://aijobs.net/"): SourceCrawlPlanning(
        crawl_priority="high",
        source_classification="job_board",
        target_page_type="job_listings_index",
        target_scope="Global AI jobs board landing page",
        parser_strategy="aijobs_net_listing_placeholder",
        pagination_expectation="unknown",
        notes=(
            "Keep the board entrypoint explicit so later crawl work can inspect category and location surfaces separately.",
        ),
        todos=(
            "Confirm listing selectors and detail-page URLs before crawl execution.",
            "Determine whether pagination uses numbered pages, next links, or category partitions.",
        ),
    ),
}


def _classify_source_type(source_type: str) -> str:
    if source_type == "job_board":
        return "job_board"
    if source_type == "careers_site":
        return "company_careers"
    if source_type == "aggregator":
        return "aggregator"
    if source_type == "watchlist":
        return "watchlist"
    return "other"


def _derive_target_page_type(source_type: str, root_url: str | None) -> str:
    if source_type == "careers_site":
        return "company_careers_index"
    if source_type == "watchlist":
        return "reference_only"
    if root_url is not None and "?" in root_url:
        return "job_listings_search"
    return "job_listings_index"


def _derive_target_scope(source_name: str, root_url: str | None) -> str:
    if root_url:
        return root_url
    return f"{source_name} registry entry"


def _derive_parser_strategy(parser_name: str | None) -> str:
    if parser_name:
        return parser_name
    return "parser_placeholder"


def _derive_pagination_expectation(
    *,
    source_type: str,
    root_url: str | None,
) -> str:
    if source_type == "watchlist":
        return "none"
    if root_url is not None and "page=" in root_url.lower():
        return "numbered_pages"
    return "unknown"


def _derive_crawl_priority(source_type: str) -> str:
    if source_type in {"job_board", "aggregator"}:
        return "normal"
    return "low"


def apply_source_crawl_planning_override(
    planning: SourceCrawlPlanning,
    override: SourceCrawlPlanningOverride | None,
) -> SourceCrawlPlanning:
    if override is None:
        return planning

    if not override.has_values:
        raise ValueError(
            "source crawl planning override must include at least one overridden field"
        )

    return SourceCrawlPlanning(
        crawl_priority=override.crawl_priority or planning.crawl_priority,
        source_classification=(
            override.source_classification or planning.source_classification
        ),
        target_page_type=override.target_page_type or planning.target_page_type,
        target_scope=override.target_scope or planning.target_scope,
        parser_strategy=override.parser_strategy or planning.parser_strategy,
        pagination_expectation=(
            override.pagination_expectation or planning.pagination_expectation
        ),
        notes=planning.notes if override.notes is None else override.notes,
        todos=planning.todos if override.todos is None else override.todos,
    )


def derive_source_crawl_planning(
    *,
    lookup_key: tuple[str, str, str | None],
    source_name: str,
    source_type: str,
    root_url: str | None,
    parser_name: str | None,
    override: SourceCrawlPlanningOverride | None = None,
) -> SourceCrawlPlanning:
    curated_planning = _CURATED_CRAWL_PLANNING_BY_LOOKUP_KEY.get(lookup_key)
    if curated_planning is None:
        curated_planning = SourceCrawlPlanning(
            crawl_priority=_derive_crawl_priority(source_type),
            source_classification=_classify_source_type(source_type),
            target_page_type=_derive_target_page_type(source_type, root_url),
            target_scope=_derive_target_scope(source_name, root_url),
            parser_strategy=_derive_parser_strategy(parser_name),
            pagination_expectation=_derive_pagination_expectation(
                source_type=source_type,
                root_url=root_url,
            ),
            todos=(
                "Inspect the source manually and define extraction selectors before enabling crawl execution.",
            ),
        )

    return apply_source_crawl_planning_override(curated_planning, override)


def serialize_source_crawl_planning(
    planning: SourceCrawlPlanning,
) -> dict[str, object]:
    return {
        "crawl_priority": planning.crawl_priority,
        "notes": list(planning.notes),
        "pagination_expectation": planning.pagination_expectation,
        "parser_strategy": planning.parser_strategy,
        "source_classification": planning.source_classification,
        "target_page_type": planning.target_page_type,
        "target_scope": planning.target_scope,
        "todos": list(planning.todos),
    }


def serialize_source_crawl_planning_override(
    override: SourceCrawlPlanningOverride | None,
) -> dict[str, object] | None:
    if override is None:
        return None

    payload: dict[str, object] = {}
    if override.crawl_priority is not None:
        payload["crawl_priority"] = override.crawl_priority
    if override.source_classification is not None:
        payload["source_classification"] = override.source_classification
    if override.target_page_type is not None:
        payload["target_page_type"] = override.target_page_type
    if override.target_scope is not None:
        payload["target_scope"] = override.target_scope
    if override.parser_strategy is not None:
        payload["parser_strategy"] = override.parser_strategy
    if override.pagination_expectation is not None:
        payload["pagination_expectation"] = override.pagination_expectation
    if override.notes is not None:
        payload["notes"] = list(override.notes)
    if override.todos is not None:
        payload["todos"] = list(override.todos)

    return payload
