"""Source registry adapters and structured source definitions."""

from .discovery import (
    DISCOVERY_SEEDS,
    BulkPromotionResult,
    DiscoveryReport,
    ExtractedCandidate,
    build_catalog_summary,
    bulk_promote_candidates,
    classify_candidate_url,
    extract_candidates_from_html,
    is_promotable,
    map_candidate_type_to_source_type,
    promote_candidate_to_source,
    run_discovery,
    score_candidate,
)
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
    "BulkPromotionResult",
    "DISCOVERY_SEEDS",
    "DiscoveryReport",
    "ExtractedCandidate",
    "RegisteredSource",
    "SourceCrawlPlanning",
    "SourceCrawlPlanningOverride",
    "SourceDefinition",
    "SourceDefinitionConflictError",
    "SourceSeedReport",
    "SourceRegistryRepository",
    "SourceSelection",
    "apply_source_crawl_planning_override",
    "build_catalog_summary",
    "bulk_promote_candidates",
    "classify_candidate_url",
    "derive_source_crawl_planning",
    "extract_candidates_from_html",
    "inspect_source",
    "is_promotable",
    "map_candidate_type_to_source_type",
    "prepare_crawl_run_input",
    "promote_candidate_to_source",
    "run_discovery",
    "score_candidate",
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
