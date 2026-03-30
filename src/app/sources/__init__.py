"""Source registry adapters and structured source definitions."""

from .inspection import inspect_source, serialize_registered_source
from .planning import (
    SourceCrawlPlanning,
    SourceCrawlPlanningOverride,
    apply_source_crawl_planning_override,
    derive_source_crawl_planning,
    serialize_source_crawl_planning,
    serialize_source_crawl_planning_override,
)
from .registry import (
    RegisteredSource,
    SourceDefinition,
    SourceDefinitionConflictError,
    SourceRegistryRepository,
    SourceSelection,
)
from .run_input import (
    CrawlRunInput,
    CrawlRunSourceInput,
    prepare_crawl_run_input,
    serialize_crawl_run_input,
    serialize_crawl_run_source_input,
    serialize_crawl_target_selection,
)
from .selection import CrawlTargetSelection, select_crawl_targets
from .seed import (
    CURATED_SOURCE_DEFINITIONS,
    SourceSeedReport,
    seed_curated_sources,
    seed_source_definitions,
)

__all__ = [
    "CURATED_SOURCE_DEFINITIONS",
    "CrawlTargetSelection",
    "CrawlRunInput",
    "CrawlRunSourceInput",
    "RegisteredSource",
    "SourceCrawlPlanning",
    "SourceCrawlPlanningOverride",
    "SourceDefinition",
    "SourceDefinitionConflictError",
    "SourceSeedReport",
    "SourceRegistryRepository",
    "SourceSelection",
    "apply_source_crawl_planning_override",
    "derive_source_crawl_planning",
    "inspect_source",
    "prepare_crawl_run_input",
    "select_crawl_targets",
    "seed_curated_sources",
    "seed_source_definitions",
    "serialize_crawl_run_input",
    "serialize_crawl_run_source_input",
    "serialize_crawl_target_selection",
    "serialize_registered_source",
    "serialize_source_crawl_planning",
    "serialize_source_crawl_planning_override",
]
