from __future__ import annotations

import shutil
import sqlite3
import unittest
from pathlib import Path

from app.db import bootstrap_database, connect_database
from app.sources import (
    CURATED_SOURCE_DEFINITIONS,
    SourceCrawlPlanning,
    SourceCrawlPlanningOverride,
    SourceDefinition,
    SourceDefinitionConflictError,
    SourceRegistryRepository,
    SourceSelection,
    inspect_source,
    seed_curated_sources,
    serialize_registered_source,
)


EXPECTED_CURATED_SOURCE_NAMES_IN_LIST_ORDER = (
    "AI-Jobs.net",
    "AIJobs.com",
    "AIJobs.net",
    "AIJobs.tech",
    "APEC",
    "Airbus Careers",
    "AngelList / Wellfound",
    "Apside",
    "Atos / Eviden",
    "BuiltIn",
    "CGI",
    "Cadremploi",
    "Capgemini",
    "ChooseYourBoss",
    "Continental Automotive",
    "Cord",
    "DataJobs.com",
    "EuroRemote",
    "FlexJobs",
    "France Travail",
    "Free-Work",
    "French Tech Toulouse",
    "Glassdoor France",
    "Hacker News Who Is Hiring",
    "HelloWork",
    "Hired",
    "Hugging Face Jobs",
    "Indeed France",
    "Jobgether",
    "Jobijoba",
    "Jooble France",
    "JustRemote",
    "La French Tech",
    "LesJeudis",
    "LinkedIn Jobs",
    "ML Jobs List",
    "Monster France",
    "Otta",
    "Remote Rocketship",
    "Remote.co",
    "RemoteOK",
    "Remotive",
    "SimplyHired France",
    "Sopra Steria",
    "StackOverflow Jobs",
    "Station F Jobs",
    "Talent.com France",
    "Talent.io",
    "Thales Careers",
    "TopTal",
    "Triplebyte / Karat",
    "We Work Remotely",
    "We Work Remotely",
    "We Work Remotely",
    "We Work Remotely",
    "We Work Remotely",
    "Welcome to the Jungle",
    "Working Nomads",
    "Y Combinator Work at a Startup",
)


def make_root(name: str) -> Path:
    root_dir = Path(".test-work") / name
    if root_dir.exists():
        shutil.rmtree(root_dir, ignore_errors=True)
    root_dir.mkdir(parents=True, exist_ok=True)
    return root_dir.resolve()


def count_rows(connection: sqlite3.Connection, table_name: str) -> int:
    row = connection.execute(f"SELECT COUNT(*) FROM {table_name};").fetchone()
    return int(row[0])


class SourceRegistryFoundationTests(unittest.TestCase):
    def test_register_source_definition_round_trips_consistently(self) -> None:
        root_dir = make_root("source-registry-round-trip")

        try:
            connection = connect_database(
                bootstrap_database(root_dir / "foundation.sqlite3")
            )
            try:
                repository = SourceRegistryRepository(connection)
                definition = SourceDefinition(
                    source_name="  France Travail  ",
                    source_type="  job_board ",
                    root_url=" https://francetravail.test/jobs ",
                    access_mode=" html ",
                    query_template=" /search?q={keyword} ",
                    parser_name=" france_travail_jobs ",
                    status=" active ",
                    success_rate=0.84,
                    last_checked_at=" 2026-03-29T19:30:00Z ",
                    next_check_at=" 2026-03-30T08:00:00Z ",
                    notes=" Primary manual registry entry. ",
                )

                registered = repository.register(definition)
                fetched_by_id = repository.get_by_id(registered.source_id)
                fetched_by_key = repository.get_by_lookup_key(
                    source_name=" France Travail ",
                    source_type=" job_board ",
                    root_url=" https://francetravail.test/jobs ",
                )

                self.assertEqual(definition.source_name, "France Travail")
                self.assertEqual(definition.source_type, "job_board")
                self.assertEqual(definition.root_url, "https://francetravail.test/jobs")
                self.assertEqual(definition.access_mode, "html")
                self.assertEqual(definition.query_template, "/search?q={keyword}")
                self.assertEqual(definition.parser_name, "france_travail_jobs")
                self.assertEqual(definition.status, "active")
                self.assertEqual(definition.notes, "Primary manual registry entry.")
                self.assertEqual(registered.definition, definition)
                self.assertEqual(fetched_by_id, registered)
                self.assertEqual(fetched_by_key, registered)
                self.assertEqual(count_rows(connection, "sources_registry"), 1)
            finally:
                connection.close()
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_register_source_definition_is_idempotent_for_equivalent_duplicates(
        self,
    ) -> None:
        root_dir = make_root("source-registry-idempotent")

        try:
            connection = connect_database(
                bootstrap_database(root_dir / "foundation.sqlite3")
            )
            try:
                repository = SourceRegistryRepository(connection)
                first = repository.register(
                    SourceDefinition(
                        source_name="Welcome to the Jungle",
                        source_type="careers_site",
                        root_url="https://example.test/jobs",
                        access_mode="html",
                        parser_name="wtj_jobs",
                    )
                )
                second = repository.register(
                    SourceDefinition(
                        source_name="  Welcome to the Jungle ",
                        source_type=" careers_site ",
                        root_url=" https://example.test/jobs ",
                        access_mode=" html ",
                        parser_name=" wtj_jobs ",
                    )
                )

                self.assertEqual(first, second)
                self.assertEqual(count_rows(connection, "sources_registry"), 1)
            finally:
                connection.close()
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_register_source_definition_rejects_conflicting_duplicates(self) -> None:
        root_dir = make_root("source-registry-conflict")

        try:
            connection = connect_database(
                bootstrap_database(root_dir / "foundation.sqlite3")
            )
            try:
                repository = SourceRegistryRepository(connection)
                original = SourceDefinition(
                    source_name="France Travail",
                    source_type="job_board",
                    root_url="https://francetravail.test/jobs",
                    access_mode="html",
                    parser_name="france_travail_html",
                )
                repository.register(original)

                with self.assertRaisesRegex(
                    SourceDefinitionConflictError,
                    "access_mode, parser_name",
                ):
                    repository.register(
                        SourceDefinition(
                            source_name="France Travail",
                            source_type="job_board",
                            root_url="https://francetravail.test/jobs",
                            access_mode="api",
                            parser_name="france_travail_api",
                        )
                    )

                fetched = repository.get_by_lookup_key(
                    source_name="France Travail",
                    source_type="job_board",
                    root_url="https://francetravail.test/jobs",
                )

                self.assertIsNotNone(fetched)
                self.assertEqual(fetched.definition, original)
                self.assertEqual(count_rows(connection, "sources_registry"), 1)
            finally:
                connection.close()
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_register_keeps_execution_metadata_as_plain_registry_data(self) -> None:
        root_dir = make_root("source-registry-metadata-only")

        try:
            connection = connect_database(
                bootstrap_database(root_dir / "foundation.sqlite3")
            )
            try:
                repository = SourceRegistryRepository(connection)
                definition = SourceDefinition(
                    source_name="Future Browser Flow",
                    source_type="careers_site",
                    root_url="https://future.test/jobs",
                    access_mode="browser",
                    query_template="/jobs?keyword={keyword}",
                    parser_name="not_yet_implemented_parser",
                    status="pending",
                    notes="Execution components are intentionally out of scope here.",
                )

                registered = repository.register(definition)

                self.assertEqual(registered.definition, definition)
                self.assertEqual(
                    registered.definition.parser_name,
                    "not_yet_implemented_parser",
                )
                self.assertEqual(registered.definition.access_mode, "browser")
                self.assertEqual(count_rows(connection, "sources_registry"), 1)
            finally:
                connection.close()
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_registered_source_exposes_deterministic_crawl_planning_metadata(
        self,
    ) -> None:
        root_dir = make_root("source-registry-crawl-planning")

        try:
            connection = connect_database(
                bootstrap_database(root_dir / "foundation.sqlite3")
            )
            try:
                repository = SourceRegistryRepository(connection)
                registered = repository.register(
                    SourceDefinition(
                        source_name=" Example Careers ",
                        source_type=" careers_site ",
                        root_url=" https://example.test/careers ",
                        parser_name=" example_careers_parser ",
                        notes=" Planning only. ",
                    )
                )
                fetched = repository.get_by_id(registered.source_id)

                self.assertIsNotNone(fetched)
                self.assertEqual(registered.crawl_planning, fetched.crawl_planning)
                self.assertIsNone(registered.crawl_planning_override)
                self.assertEqual(
                    registered.crawl_planning.source_classification,
                    "company_careers",
                )
                self.assertEqual(
                    registered.crawl_planning.target_page_type,
                    "company_careers_index",
                )
                self.assertEqual(
                    registered.crawl_planning.target_scope,
                    "https://example.test/careers",
                )
                self.assertEqual(
                    registered.crawl_planning.parser_strategy,
                    "example_careers_parser",
                )
                self.assertEqual(
                    registered.crawl_planning.pagination_expectation,
                    "unknown",
                )
                self.assertEqual(registered.crawl_planning.crawl_priority, "low")
                self.assertEqual(
                    registered.crawl_planning.todos,
                    (
                        "Inspect the source manually and define extraction selectors before enabling crawl execution.",
                    ),
                )
                self.assertEqual(count_rows(connection, "job_openings"), 0)
                self.assertEqual(count_rows(connection, "execution_logs"), 0)
            finally:
                connection.close()
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_set_crawl_planning_override_applies_to_registered_source_and_listing(
        self,
    ) -> None:
        root_dir = make_root("source-registry-crawl-planning-override")

        try:
            connection = connect_database(
                bootstrap_database(root_dir / "foundation.sqlite3")
            )
            try:
                repository = SourceRegistryRepository(connection)
                registered = repository.register(
                    SourceDefinition(
                        source_name="Example Board",
                        source_type="job_board",
                        root_url="https://example.test/jobs",
                        parser_name="example_jobs_parser",
                        notes="Planning only.",
                    )
                )
                override = SourceCrawlPlanningOverride.from_mapping(
                    {
                        "crawl_priority": "high",
                        "source_classification": "aggregator",
                        "target_page_type": "job_listings_search",
                        "target_scope": "Focused manual review scope",
                        "parser_strategy": "manual_override_placeholder",
                        "pagination_expectation": "next_link",
                        "notes": ["Local planning override note."],
                        "todos": [],
                    }
                )

                updated = repository.set_crawl_planning_override(
                    source_id=registered.source_id,
                    override=override,
                )
                fetched = repository.get_by_id(registered.source_id)
                listed = repository.list_sources()

                self.assertIsNotNone(fetched)
                self.assertEqual(updated.crawl_planning_override, override)
                self.assertEqual(fetched.crawl_planning_override, override)
                self.assertEqual(len(listed), 1)
                self.assertEqual(listed[0].crawl_planning_override, override)
                self.assertEqual(updated.crawl_planning.crawl_priority, "high")
                self.assertEqual(
                    updated.crawl_planning.source_classification,
                    "aggregator",
                )
                self.assertEqual(
                    updated.crawl_planning.target_page_type,
                    "job_listings_search",
                )
                self.assertEqual(
                    updated.crawl_planning.target_scope,
                    "Focused manual review scope",
                )
                self.assertEqual(
                    updated.crawl_planning.parser_strategy,
                    "manual_override_placeholder",
                )
                self.assertEqual(
                    updated.crawl_planning.pagination_expectation,
                    "next_link",
                )
                self.assertEqual(
                    updated.crawl_planning.notes,
                    ("Local planning override note.",),
                )
                self.assertEqual(updated.crawl_planning.todos, ())
                self.assertEqual(
                    count_rows(connection, "source_crawl_planning_overrides"),
                    1,
                )
                self.assertEqual(count_rows(connection, "job_openings"), 0)
                self.assertEqual(count_rows(connection, "execution_logs"), 0)
            finally:
                connection.close()
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_list_sources_keeps_default_planning_for_sources_without_overrides(
        self,
    ) -> None:
        root_dir = make_root("source-registry-crawl-planning-defaults")

        try:
            connection = connect_database(
                bootstrap_database(root_dir / "foundation.sqlite3")
            )
            try:
                repository = SourceRegistryRepository(connection)
                default_source = repository.register(
                    SourceDefinition(
                        source_name="Default Board",
                        source_type="job_board",
                        root_url="https://default.example.test/jobs",
                        parser_name="default_jobs_parser",
                    )
                )
                overridden_source = repository.register(
                    SourceDefinition(
                        source_name="Override Board",
                        source_type="job_board",
                        root_url="https://override.example.test/jobs",
                        parser_name="override_jobs_parser",
                    )
                )
                repository.set_crawl_planning_override(
                    source_id=overridden_source.source_id,
                    override=SourceCrawlPlanningOverride.from_mapping(
                        {
                            "crawl_priority": "low",
                            "target_scope": "Override-only scope",
                            "todos": [],
                        }
                    ),
                )

                listed_by_name = {
                    registered.definition.source_name: registered
                    for registered in repository.list_sources()
                }

                self.assertEqual(set(listed_by_name), {"Default Board", "Override Board"})
                self.assertIsNone(
                    listed_by_name["Default Board"].crawl_planning_override
                )
                self.assertEqual(
                    listed_by_name["Default Board"].crawl_planning.crawl_priority,
                    "normal",
                )
                self.assertEqual(
                    listed_by_name["Default Board"].crawl_planning.target_page_type,
                    "job_listings_index",
                )
                self.assertEqual(
                    listed_by_name["Default Board"].crawl_planning.target_scope,
                    "https://default.example.test/jobs",
                )
                self.assertEqual(
                    listed_by_name["Default Board"].crawl_planning.parser_strategy,
                    "default_jobs_parser",
                )
                self.assertEqual(
                    listed_by_name["Default Board"].crawl_planning.todos,
                    (
                        "Inspect the source manually and define extraction selectors before enabling crawl execution.",
                    ),
                )
                self.assertIsNotNone(
                    listed_by_name["Override Board"].crawl_planning_override
                )
                self.assertEqual(
                    count_rows(connection, "source_crawl_planning_overrides"),
                    1,
                )
            finally:
                connection.close()
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_inspect_source_by_id_serializes_seeded_source_for_export(self) -> None:
        root_dir = make_root("source-registry-inspect-by-id")

        try:
            connection = connect_database(
                bootstrap_database(root_dir / "foundation.sqlite3")
            )
            try:
                repository = SourceRegistryRepository(connection)
                seeded_report = seed_curated_sources(repository)
                seeded_source = next(
                    registered
                    for registered in seeded_report.registered_sources
                    if registered.definition.source_name == "AIJobs.tech"
                )

                inspected = inspect_source(repository, source_id=seeded_source.source_id)

                self.assertEqual(inspected, seeded_source)
                self.assertEqual(
                    serialize_registered_source(inspected),
                    {
                        "access_mode": "html",
                        "crawl_planning": {
                            "crawl_priority": "high",
                            "notes": [
                                "Localized French entrypoint should stay explicit before crawl work begins.",
                            ],
                            "pagination_expectation": "unknown",
                            "parser_strategy": "aijobs_tech_listing_placeholder",
                            "source_classification": "job_board",
                            "target_page_type": "job_listings_index",
                            "target_scope": "French AI jobs landing page",
                            "todos": [
                                "Confirm listing-card selectors and detail-page links before enabling crawl execution.",
                                "Verify whether locale switching changes the crawl frontier or pagination shape.",
                            ],
                        },
                        "crawl_planning_override": None,
                        "last_checked_at": None,
                        "next_check_at": None,
                        "notes": (
                            "AI-focused board, French locale."
                        ),
                        "parser_name": "aijobs_tech_fr_search",
                        "query_template": None,
                        "root_url": "https://www.aijobs.tech/fr/",
                        "source_id": seeded_source.source_id,
                        "source_name": "AIJobs.tech",
                        "source_type": "job_board",
                        "status": "pending",
                        "success_rate": None,
                    },
                )
                self.assertEqual(count_rows(connection, "job_openings"), 0)
                self.assertEqual(count_rows(connection, "execution_logs"), 0)
            finally:
                connection.close()
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_inspect_source_by_lookup_key_includes_effective_and_override_planning(
        self,
    ) -> None:
        root_dir = make_root("source-registry-inspect-by-lookup-key")

        try:
            connection = connect_database(
                bootstrap_database(root_dir / "foundation.sqlite3")
            )
            try:
                repository = SourceRegistryRepository(connection)
                registered = repository.register(
                    SourceDefinition(
                        source_name="Lookup Board",
                        source_type="job_board",
                        root_url="https://lookup.example.test/jobs",
                        parser_name="lookup_jobs_parser",
                    )
                )
                override = SourceCrawlPlanningOverride.from_mapping(
                    {
                        "crawl_priority": "high",
                        "target_scope": "Lookup-key manual review scope",
                        "notes": ["Inspect only; no crawl execution."],
                        "todos": [],
                    }
                )
                repository.set_crawl_planning_override(
                    source_id=registered.source_id,
                    override=override,
                )

                inspected = inspect_source(
                    repository,
                    source_name=" Lookup Board ",
                    source_type=" job_board ",
                    root_url=" https://lookup.example.test/jobs ",
                )

                self.assertIsNotNone(inspected)
                serialized = serialize_registered_source(inspected)
                self.assertEqual(serialized["source_name"], "Lookup Board")
                self.assertEqual(
                    serialized["crawl_planning"]["crawl_priority"],
                    "high",
                )
                self.assertEqual(
                    serialized["crawl_planning"]["target_scope"],
                    "Lookup-key manual review scope",
                )
                self.assertEqual(
                    serialized["crawl_planning"]["notes"],
                    ["Inspect only; no crawl execution."],
                )
                self.assertEqual(serialized["crawl_planning"]["todos"], [])
                self.assertEqual(
                    serialized["crawl_planning_override"],
                    {
                        "crawl_priority": "high",
                        "notes": ["Inspect only; no crawl execution."],
                        "target_scope": "Lookup-key manual review scope",
                        "todos": [],
                    },
                )
                self.assertEqual(
                    count_rows(connection, "source_crawl_planning_overrides"),
                    1,
                )
                self.assertEqual(count_rows(connection, "job_openings"), 0)
                self.assertEqual(count_rows(connection, "execution_logs"), 0)
            finally:
                connection.close()
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_inspect_source_handles_invalid_and_missing_lookups_safely(self) -> None:
        root_dir = make_root("source-registry-inspect-invalid")

        try:
            connection = connect_database(
                bootstrap_database(root_dir / "foundation.sqlite3")
            )
            try:
                repository = SourceRegistryRepository(connection)
                repository.register(
                    SourceDefinition(
                        source_name="Validation Board",
                        source_type="job_board",
                        root_url="https://validation.example.test/jobs",
                    )
                )

                with self.assertRaisesRegex(ValueError, "source inspection requires"):
                    inspect_source(repository)

                with self.assertRaisesRegex(ValueError, "source_name and source_type"):
                    inspect_source(repository, source_name="Validation Board")

                with self.assertRaisesRegex(ValueError, "not both"):
                    inspect_source(
                        repository,
                        source_id=1,
                        source_name="Validation Board",
                        source_type="job_board",
                    )

                missing = inspect_source(repository, source_id=999999)

                self.assertIsNone(missing)
                self.assertEqual(
                    count_rows(connection, "source_crawl_planning_overrides"),
                    0,
                )
                self.assertEqual(count_rows(connection, "job_openings"), 0)
                self.assertEqual(count_rows(connection, "execution_logs"), 0)
            finally:
                connection.close()
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_invalid_crawl_planning_override_payloads_are_rejected_without_writes(
        self,
    ) -> None:
        root_dir = make_root("source-registry-crawl-planning-override-invalid")

        try:
            connection = connect_database(
                bootstrap_database(root_dir / "foundation.sqlite3")
            )
            try:
                repository = SourceRegistryRepository(connection)
                registered = repository.register(
                    SourceDefinition(
                        source_name="Validation Board",
                        source_type="job_board",
                        root_url="https://validation.example.test/jobs",
                    )
                )

                with self.assertRaisesRegex(ValueError, "unsupported"):
                    SourceCrawlPlanningOverride.from_mapping(
                        {"unexpected_field": "value"}
                    )

                with self.assertRaisesRegex(ValueError, "crawl_priority"):
                    SourceCrawlPlanningOverride.from_mapping(
                        {"crawl_priority": "urgent"}
                    )

                with self.assertRaisesRegex(
                    ValueError,
                    "at least one overridden field",
                ):
                    repository.set_crawl_planning_override(
                        source_id=registered.source_id,
                        override=SourceCrawlPlanningOverride(),
                    )

                self.assertEqual(
                    count_rows(connection, "source_crawl_planning_overrides"),
                    0,
                )
                self.assertEqual(count_rows(connection, "job_openings"), 0)
                self.assertEqual(count_rows(connection, "execution_logs"), 0)
            finally:
                connection.close()
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_list_sources_returns_seeded_sources_in_stable_name_order(self) -> None:
        root_dir = make_root("source-registry-list-order")

        try:
            connection = connect_database(
                bootstrap_database(root_dir / "foundation.sqlite3")
            )
            try:
                repository = SourceRegistryRepository(connection)

                seed_curated_sources(repository)

                listed_sources = repository.list_sources()

                self.assertEqual(
                    tuple(
                        registered.definition.source_name
                        for registered in listed_sources
                    ),
                    EXPECTED_CURATED_SOURCE_NAMES_IN_LIST_ORDER,
                )
                self.assertEqual(
                    count_rows(connection, "job_openings"),
                    0,
                )
                self.assertEqual(
                    count_rows(connection, "execution_logs"),
                    0,
                )
            finally:
                connection.close()
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_list_sources_supports_metadata_filters(self) -> None:
        root_dir = make_root("source-registry-list-filters")

        try:
            connection = connect_database(
                bootstrap_database(root_dir / "foundation.sqlite3")
            )
            try:
                repository = SourceRegistryRepository(connection)
                seed_curated_sources(repository)
                repository.register(
                    SourceDefinition(
                        source_name="Remote API Feed",
                        source_type="aggregator",
                        root_url="https://remote.example.test/api/jobs",
                        access_mode="api",
                        status="active",
                    )
                )
                repository.register(
                    SourceDefinition(
                        source_name="Manual Watchlist",
                        source_type="watchlist",
                        root_url=None,
                        access_mode="manual",
                        status="paused",
                    )
                )

                filtered = repository.list_sources(
                    SourceSelection(
                        source_type=" aggregator ",
                        status=" active ",
                        access_mode=" api ",
                    )
                )
                pending_html_sources = repository.list_sources(
                    SourceSelection(status="pending", access_mode="html")
                )

                self.assertEqual(len(filtered), 1)
                self.assertEqual(
                    filtered[0].definition.lookup_key,
                    (
                        "Remote API Feed",
                        "aggregator",
                        "https://remote.example.test/api/jobs",
                    ),
                )
                self.assertEqual(
                    tuple(
                        registered.definition.lookup_key
                        for registered in pending_html_sources
                    ),
                    tuple(
                        definition.lookup_key
                        for definition in sorted(
                            (
                                d
                                for d in CURATED_SOURCE_DEFINITIONS
                                if d.status == "pending"
                                and (d.access_mode or "html") == "html"
                            ),
                            key=lambda definition: (
                                definition.source_name,
                                definition.source_type,
                                definition.root_url or "",
                            ),
                        )
                    ),
                )
            finally:
                connection.close()
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_source_definition_normalizes_optional_text_and_validates_inputs(
        self,
    ) -> None:
        normalized = SourceDefinition(
            source_name="  Apec  ",
            source_type=" job_board ",
            root_url="   ",
            notes="   ",
            success_rate=1,
        )

        self.assertEqual(normalized.source_name, "Apec")
        self.assertEqual(normalized.source_type, "job_board")
        self.assertIsNone(normalized.root_url)
        self.assertIsNone(normalized.notes)
        self.assertEqual(normalized.success_rate, 1.0)

        with self.assertRaisesRegex(ValueError, "source_name"):
            SourceDefinition(source_name="   ", source_type="job_board")

        with self.assertRaisesRegex(ValueError, "success_rate"):
            SourceDefinition(
                source_name="Apec",
                source_type="job_board",
                success_rate=1.2,
            )

        selection = SourceSelection(
            source_type=" job_board ",
            status=" pending ",
            access_mode=" html ",
        )
        self.assertEqual(selection.source_type, "job_board")
        self.assertEqual(selection.status, "pending")
        self.assertEqual(selection.access_mode, "html")

    def test_source_crawl_planning_normalizes_and_validates_inputs(self) -> None:
        planning = SourceCrawlPlanning(
            crawl_priority=" high ",
            source_classification=" company_careers ",
            target_page_type=" company_careers_index ",
            target_scope=" https://example.test/careers ",
            parser_strategy=" example_parser ",
            pagination_expectation=" unknown ",
            notes=[" first note ", " second note "],
            todos=[" first todo "],
        )

        self.assertEqual(planning.crawl_priority, "high")
        self.assertEqual(planning.source_classification, "company_careers")
        self.assertEqual(planning.target_page_type, "company_careers_index")
        self.assertEqual(planning.target_scope, "https://example.test/careers")
        self.assertEqual(planning.parser_strategy, "example_parser")
        self.assertEqual(planning.pagination_expectation, "unknown")
        self.assertEqual(planning.notes, ("first note", "second note"))
        self.assertEqual(planning.todos, ("first todo",))

        with self.assertRaisesRegex(ValueError, "crawl_priority"):
            SourceCrawlPlanning(
                crawl_priority="urgent",
                source_classification="job_board",
                target_page_type="job_listings_index",
                target_scope="scope",
                parser_strategy="parser_placeholder",
                pagination_expectation="unknown",
            )

        override = SourceCrawlPlanningOverride.from_mapping(
            {
                "crawl_priority": " low ",
                "target_scope": " https://example.test/custom ",
                "notes": [" local note "],
                "todos": [],
            }
        )

        self.assertEqual(override.crawl_priority, "low")
        self.assertEqual(override.target_scope, "https://example.test/custom")
        self.assertEqual(override.notes, ("local note",))
        self.assertEqual(override.todos, ())


if __name__ == "__main__":
    unittest.main()
