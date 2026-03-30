from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass

from .registry import (
    RegisteredSource,
    SourceDefinition,
    SourceDefinitionConflictError,
    SourceRegistryRepository,
)


CURATED_SOURCE_DEFINITIONS = (
    SourceDefinition(
        source_name="France Travail",
        source_type="job_board",
        root_url="https://candidat.francetravail.fr/offres/recherche",
        access_mode="html",
        parser_name="france_travail_search",
        status="pending",
        notes=(
            "Curated starter source for broad developer-role coverage in France "
            "without enabling crawl execution yet."
        ),
    ),
    SourceDefinition(
        source_name="APEC",
        source_type="job_board",
        root_url="https://www.apec.fr/candidat/recherche-emploi.html/emploi",
        access_mode="html",
        parser_name="apec_search",
        status="pending",
        notes=(
            "Curated starter source for cadre and technical role discovery in the "
            "Toulouse scope."
        ),
    ),
    SourceDefinition(
        source_name="Welcome to the Jungle",
        source_type="job_board",
        root_url="https://www.welcometothejungle.com/fr/jobs",
        access_mode="html",
        parser_name="wttj_jobs",
        status="pending",
        notes=(
            "Curated starter source for modern tech-company listings; registry "
            "metadata only at this stage."
        ),
    ),
    SourceDefinition(
        source_name="AIJobs.tech",
        source_type="job_board",
        root_url="https://www.aijobs.tech/fr/",
        access_mode="html",
        parser_name="aijobs_tech_fr_search",
        status="pending",
        notes=(
            "Curated AI-focused board entrypoint for the French locale; kept as "
            "explicit source metadata until crawl planning exists."
        ),
    ),
    SourceDefinition(
        source_name="Remote Rocketship",
        source_type="job_board",
        root_url=(
            "https://www.remoterocketship.com/fr/emplois/ingenieur-ia/?page=1"
            "&sort=DateAdded&jobTitle=AI+Engineer&locations=France"
        ),
        access_mode="html",
        parser_name="remoterocketship_ai_engineer_france_search",
        status="pending",
        notes=(
            "Curated Remote Rocketship listing for AI Engineer roles in France; "
            "metadata only for later crawl planning."
        ),
    ),
    SourceDefinition(
        source_name="AIJobs.com",
        source_type="job_board",
        root_url="https://www.aijobs.com/",
        access_mode="html",
        parser_name="aijobs_com_search",
        status="pending",
        notes=(
            "Curated AI-focused global board entrypoint kept local and explicit "
            "without enabling fetching yet."
        ),
    ),
    SourceDefinition(
        source_name="AIJobs.net",
        source_type="job_board",
        root_url="https://aijobs.net/",
        access_mode="html",
        parser_name="aijobs_net_search",
        status="pending",
        notes=(
            "Curated AI-focused board entrypoint with explicit registry metadata "
            "only at this stage."
        ),
    ),
)


@dataclass(frozen=True, slots=True)
class SourceSeedReport:
    definition_count: int
    created_count: int
    existing_count: int
    registered_sources: tuple[RegisteredSource, ...]

    def __post_init__(self) -> None:
        if self.definition_count < 0:
            raise ValueError("definition_count must be non-negative")
        if self.created_count < 0:
            raise ValueError("created_count must be non-negative")
        if self.existing_count < 0:
            raise ValueError("existing_count must be non-negative")
        if len(self.registered_sources) != self.definition_count:
            raise ValueError(
                "registered_sources length must match definition_count"
            )
        if self.created_count + self.existing_count != self.definition_count:
            raise ValueError(
                "created_count plus existing_count must match definition_count"
            )


def _deduplicate_definitions(
    definitions: Iterable[SourceDefinition],
) -> tuple[SourceDefinition, ...]:
    unique_by_lookup_key: dict[tuple[str, str, str | None], SourceDefinition] = {}
    ordered_definitions: list[SourceDefinition] = []

    for definition in definitions:
        existing = unique_by_lookup_key.get(definition.lookup_key)
        if existing is None:
            unique_by_lookup_key[definition.lookup_key] = definition
            ordered_definitions.append(definition)
            continue

        differing_fields = existing.differing_fields(definition)
        if differing_fields:
            field_list = ", ".join(differing_fields)
            raise SourceDefinitionConflictError(
                "conflicting source seed definition for "
                f"{definition.lookup_key!r}: differing fields {field_list}"
            )

    return tuple(ordered_definitions)


def _preflight_existing_conflicts(
    repository: SourceRegistryRepository,
    definitions: tuple[SourceDefinition, ...],
) -> dict[tuple[str, str, str | None], RegisteredSource]:
    existing_by_lookup_key: dict[
        tuple[str, str, str | None], RegisteredSource
    ] = {}

    for definition in definitions:
        existing = repository.get_by_lookup_key(
            source_name=definition.source_name,
            source_type=definition.source_type,
            root_url=definition.root_url,
        )
        if existing is None:
            continue

        differing_fields = existing.definition.differing_fields(definition)
        if differing_fields:
            field_list = ", ".join(differing_fields)
            raise SourceDefinitionConflictError(
                "conflicting existing source definition for "
                f"{definition.lookup_key!r}: differing fields {field_list}"
            )

        existing_by_lookup_key[definition.lookup_key] = existing

    return existing_by_lookup_key


def seed_source_definitions(
    repository: SourceRegistryRepository,
    definitions: Iterable[SourceDefinition],
) -> SourceSeedReport:
    unique_definitions = _deduplicate_definitions(definitions)
    existing_by_lookup_key = _preflight_existing_conflicts(
        repository,
        unique_definitions,
    )
    registered_sources = repository.register_many(unique_definitions)
    created_count = sum(
        1
        for registered_source in registered_sources
        if registered_source.definition.lookup_key not in existing_by_lookup_key
    )

    return SourceSeedReport(
        definition_count=len(unique_definitions),
        created_count=created_count,
        existing_count=len(unique_definitions) - created_count,
        registered_sources=registered_sources,
    )


def seed_curated_sources(
    repository: SourceRegistryRepository,
) -> SourceSeedReport:
    return seed_source_definitions(repository, CURATED_SOURCE_DEFINITIONS)
