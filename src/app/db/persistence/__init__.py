from .applications_management import (
    list_applications,
    inspect_application,
    update_application_partial,
)
"""Thin persistence operations for the current core SQLite entities."""

from .application_targets import (
    ApplicationTargetRecord,
    create_application_target,
    get_application_target_by_id,
    get_application_target_by_lookup_key,
    upsert_application_target,
)
from .applications import (
    ApplicationRecord,
    create_application,
    get_application_by_id,
    list_applications_for_company,
    list_applications_for_target,
    update_application,
)
from .companies import (
    CompanyRecord,
    create_company,
    get_company_by_canonical_name,
    get_company_by_id,
    upsert_company,
    COMPANY_COLUMNS,
)
from .company_intelligence import (
    CompanyIntelligenceRecord,
    create_company_intelligence,
    get_company_intelligence_by_company_id,
    get_company_intelligence_by_id,
    upsert_company_intelligence,
)
from .job_openings import (
    JobOpeningRecord,
    create_job_opening,
    get_job_opening_by_company_and_url,
    get_job_opening_by_id,
    update_job_opening_scores,
    upsert_job_opening,
)
from .sources_registry import (
    SourceCrawlPlanningOverrideRecord,
    SourceRecord,
    create_source,
    delete_source_crawl_planning_override,
    get_source_by_id,
    get_source_by_lookup_key,
    get_source_crawl_planning_override,
    list_sources,
    upsert_source_crawl_planning_override,
    upsert_source,
)

__all__ = [
    "ApplicationRecord",
    "ApplicationTargetRecord",
    "CompanyRecord",
    "CompanyIntelligenceRecord",
    "JobOpeningRecord",
    "SourceCrawlPlanningOverrideRecord",
    "SourceRecord",
    "create_application",
    "create_application_target",
    "create_company",
    "create_company_intelligence",
    "create_job_opening",
    "create_source",
    "delete_source_crawl_planning_override",
    "get_application_by_id",
    "get_application_target_by_id",
    "get_application_target_by_lookup_key",
    "get_company_by_canonical_name",
    "get_company_by_id",
    "get_company_intelligence_by_company_id",
    "get_company_intelligence_by_id",
    "get_job_opening_by_company_and_url",
    "get_job_opening_by_id",
    "get_source_by_id",
    "get_source_by_lookup_key",
    "get_source_crawl_planning_override",
    "list_sources",
    "list_applications_for_company",
    "list_applications_for_target",
    "update_application",
    "upsert_application_target",
    "update_job_opening_scores",
    "upsert_company",
    "upsert_company_intelligence",
    "upsert_job_opening",
    "upsert_source_crawl_planning_override",
    "upsert_source",
]
