from __future__ import annotations

import shutil
import sqlite3
import unittest
from pathlib import Path

from app.db import bootstrap_database, connect_database
from app.sources import (
    CURATED_SOURCE_DEFINITIONS,
    SourceDefinition,
    SourceDefinitionConflictError,
    SourceRegistryRepository,
    seed_curated_sources,
    seed_source_definitions,
)


EXPECTED_AI_JOB_BOARD_LOOKUP_KEYS = (
    ("AIJobs.tech", "job_board", "https://www.aijobs.tech/fr/"),
    (
        "Remote Rocketship",
        "job_board",
        "https://www.remoterocketship.com/fr/emplois/ingenieur-ia/?page=1"
        "&sort=DateAdded&jobTitle=AI+Engineer&locations=France",
    ),
    ("AIJobs.com", "job_board", "https://www.aijobs.com/"),
    ("AIJobs.net", "job_board", "https://aijobs.net/"),
)

EXPECTED_AI_JOB_BOARD_CRAWL_PLANNING = {
    ("AIJobs.tech", "job_board", "https://www.aijobs.tech/fr/"): {
        "crawl_priority": "high",
        "target_page_type": "job_listings_index",
        "target_scope": "French AI jobs landing page",
        "parser_strategy": "aijobs_tech_listing_placeholder",
        "pagination_expectation": "unknown",
        "source_classification": "job_board",
    },
    (
        "Remote Rocketship",
        "job_board",
        "https://www.remoterocketship.com/fr/emplois/ingenieur-ia/?page=1"
        "&sort=DateAdded&jobTitle=AI+Engineer&locations=France",
    ): {
        "crawl_priority": "high",
        "target_page_type": "job_listings_search",
        "target_scope": "France-filtered AI Engineer search results",
        "parser_strategy": "remoterocketship_search_placeholder",
        "pagination_expectation": "numbered_pages",
        "source_classification": "job_board",
    },
    ("AIJobs.com", "job_board", "https://www.aijobs.com/"): {
        "status": "seed",
        "crawl_priority": "high",
        "target_page_type": "job_listings_index",
        "target_scope": "Global AI jobs board landing page",
        "parser_strategy": "aijobs_com_listing_parser",
        "pagination_expectation": "unknown",
        "source_classification": "job_board",
    },
    ("AIJobs.net", "job_board", "https://aijobs.net/"): {
        "status": "seed",
        "crawl_priority": "high",
        "target_page_type": "job_listings_index",
        "target_scope": "Global AI jobs board landing page",
        "parser_strategy": "aijobs_net_listing_parser",
        "pagination_expectation": "unknown",
        "source_classification": "job_board",
    },
}

EXPECTED_WORLDWIDE_SEED_LOOKUP_KEYS = (
    ("AIJobs.com", "job_board", "https://www.aijobs.com/"),
    ("AIJobs.net", "job_board", "https://aijobs.net/"),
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


class SourceSeedTests(unittest.TestCase):
    def test_seed_curated_sources_registers_multiple_sources_successfully(self) -> None:
        root_dir = make_root("source-seed-curated-success")

        try:
            connection = connect_database(
                bootstrap_database(root_dir / "foundation.sqlite3")
            )
            try:
                repository = SourceRegistryRepository(connection)

                report = seed_curated_sources(repository)

                self.assertEqual(
                    report.definition_count,
                    len(CURATED_SOURCE_DEFINITIONS),
                )
                self.assertEqual(report.created_count, len(CURATED_SOURCE_DEFINITIONS))
                self.assertEqual(report.existing_count, 0)
                self.assertEqual(
                    tuple(
                        registered.definition.lookup_key
                        for registered in report.registered_sources
                    ),
                    tuple(
                        definition.lookup_key
                        for definition in CURATED_SOURCE_DEFINITIONS
                    ),
                )
                self.assertEqual(
                    count_rows(connection, "sources_registry"),
                    len(CURATED_SOURCE_DEFINITIONS),
                )

                for definition in CURATED_SOURCE_DEFINITIONS:
                    self.assertIsNotNone(
                        repository.get_by_lookup_key(
                            source_name=definition.source_name,
                            source_type=definition.source_type,
                            root_url=definition.root_url,
                        )
                    )
            finally:
                connection.close()
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_seed_curated_sources_is_idempotent_on_reseed(self) -> None:
        root_dir = make_root("source-seed-curated-idempotent")

        try:
            connection = connect_database(
                bootstrap_database(root_dir / "foundation.sqlite3")
            )
            try:
                repository = SourceRegistryRepository(connection)

                first = seed_curated_sources(repository)
                second = seed_curated_sources(repository)

                self.assertEqual(first.created_count, len(CURATED_SOURCE_DEFINITIONS))
                self.assertEqual(first.existing_count, 0)
                self.assertEqual(second.created_count, 0)
                self.assertEqual(
                    second.existing_count,
                    len(CURATED_SOURCE_DEFINITIONS),
                )
                self.assertEqual(first.registered_sources, second.registered_sources)
                self.assertEqual(
                    count_rows(connection, "sources_registry"),
                    len(CURATED_SOURCE_DEFINITIONS),
                )
            finally:
                connection.close()
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_seed_curated_sources_includes_explicit_ai_job_board_sources(
        self,
    ) -> None:
        root_dir = make_root("source-seed-ai-job-boards")

        try:
            connection = connect_database(
                bootstrap_database(root_dir / "foundation.sqlite3")
            )
            try:
                repository = SourceRegistryRepository(connection)

                seed_curated_sources(repository)

                for lookup_key in EXPECTED_AI_JOB_BOARD_LOOKUP_KEYS:
                    registered = repository.get_by_lookup_key(
                        source_name=lookup_key[0],
                        source_type=lookup_key[1],
                        root_url=lookup_key[2],
                    )
                    self.assertIsNotNone(registered)
                    self.assertEqual(registered.definition.access_mode, "html")
                    self.assertEqual(
                        registered.definition.status,
                        EXPECTED_AI_JOB_BOARD_CRAWL_PLANNING[lookup_key].get(
                            "status",
                            "pending",
                        ),
                    )
                    self.assertEqual(
                        registered.crawl_planning.crawl_priority,
                        EXPECTED_AI_JOB_BOARD_CRAWL_PLANNING[lookup_key][
                            "crawl_priority"
                        ],
                    )
                    self.assertEqual(
                        registered.crawl_planning.target_page_type,
                        EXPECTED_AI_JOB_BOARD_CRAWL_PLANNING[lookup_key][
                            "target_page_type"
                        ],
                    )
                    self.assertEqual(
                        registered.crawl_planning.target_scope,
                        EXPECTED_AI_JOB_BOARD_CRAWL_PLANNING[lookup_key][
                            "target_scope"
                        ],
                    )
                    self.assertEqual(
                        registered.crawl_planning.parser_strategy,
                        EXPECTED_AI_JOB_BOARD_CRAWL_PLANNING[lookup_key][
                            "parser_strategy"
                        ],
                    )
                    self.assertEqual(
                        registered.crawl_planning.pagination_expectation,
                        EXPECTED_AI_JOB_BOARD_CRAWL_PLANNING[lookup_key][
                            "pagination_expectation"
                        ],
                    )
                    self.assertEqual(
                        registered.crawl_planning.source_classification,
                        EXPECTED_AI_JOB_BOARD_CRAWL_PLANNING[lookup_key][
                            "source_classification"
                        ],
                    )
                    self.assertTrue(registered.crawl_planning.todos)
            finally:
                connection.close()
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_seed_curated_sources_activates_first_worldwide_parser_batch(
        self,
    ) -> None:
        from app.parsers.registry import get_parser_for_source

        root_dir = make_root("source-seed-worldwide-parser-batch")

        try:
            connection = connect_database(
                bootstrap_database(root_dir / "foundation.sqlite3")
            )
            try:
                repository = SourceRegistryRepository(connection)

                seed_curated_sources(repository)

                for lookup_key in EXPECTED_WORLDWIDE_SEED_LOOKUP_KEYS:
                    registered = repository.get_by_lookup_key(
                        source_name=lookup_key[0],
                        source_type=lookup_key[1],
                        root_url=lookup_key[2],
                    )
                    self.assertIsNotNone(registered)
                    self.assertEqual(registered.definition.status, "seed")
                    self.assertIsNotNone(
                        get_parser_for_source(registered.definition.source_name),
                    )
                    self.assertEqual(
                        registered.crawl_planning.parser_strategy,
                        EXPECTED_AI_JOB_BOARD_CRAWL_PLANNING[lookup_key][
                            "parser_strategy"
                        ],
                    )
                    self.assertTrue(registered.crawl_planning.todos)
            finally:
                connection.close()
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_seed_source_definitions_deduplicates_equivalent_repeated_sources(
        self,
    ) -> None:
        root_dir = make_root("source-seed-deduplicates-repetition")

        try:
            connection = connect_database(
                bootstrap_database(root_dir / "foundation.sqlite3")
            )
            try:
                repository = SourceRegistryRepository(connection)
                definitions = (
                    SourceDefinition(
                        source_name="AIJobs.tech",
                        source_type="job_board",
                        root_url="https://www.aijobs.tech/fr/",
                        access_mode="html",
                        parser_name="aijobs_tech_fr_search",
                        status="pending",
                        notes="French AI jobs board registry entry.",
                    ),
                    SourceDefinition(
                        source_name=" AIJobs.tech ",
                        source_type=" job_board ",
                        root_url=" https://www.aijobs.tech/fr/ ",
                        access_mode=" html ",
                        parser_name=" aijobs_tech_fr_search ",
                        status=" pending ",
                        notes=" French AI jobs board registry entry. ",
                    ),
                    SourceDefinition(
                        source_name="AIJobs.com",
                        source_type="job_board",
                        root_url="https://www.aijobs.com/",
                        access_mode="html",
                        parser_name="aijobs_com_search",
                        status="pending",
                    ),
                )

                report = seed_source_definitions(repository, definitions)

                self.assertEqual(report.definition_count, 2)
                self.assertEqual(report.created_count, 2)
                self.assertEqual(report.existing_count, 0)
                self.assertEqual(count_rows(connection, "sources_registry"), 2)
                self.assertEqual(
                    tuple(
                        registered.definition.lookup_key
                        for registered in report.registered_sources
                    ),
                    (
                        ("AIJobs.tech", "job_board", "https://www.aijobs.tech/fr/"),
                        ("AIJobs.com", "job_board", "https://www.aijobs.com/"),
                    ),
                )
            finally:
                connection.close()
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_seed_source_definitions_rejects_conflicts_without_partial_writes(
        self,
    ) -> None:
        root_dir = make_root("source-seed-conflict-safe")

        try:
            connection = connect_database(
                bootstrap_database(root_dir / "foundation.sqlite3")
            )
            try:
                repository = SourceRegistryRepository(connection)
                repository.register(
                    SourceDefinition(
                        source_name="France Travail",
                        source_type="job_board",
                        root_url="https://candidat.francetravail.fr/offres/recherche",
                        access_mode="html",
                        parser_name="legacy_france_travail_parser",
                        status="pending",
                    )
                )
                definitions = (
                    SourceDefinition(
                        source_name="APEC",
                        source_type="job_board",
                        root_url=(
                            "https://www.apec.fr/candidat/recherche-emploi.html/emploi"
                        ),
                        access_mode="html",
                        parser_name="apec_search",
                        status="pending",
                    ),
                    SourceDefinition(
                        source_name="France Travail",
                        source_type="job_board",
                        root_url="https://candidat.francetravail.fr/offres/recherche",
                        access_mode="html",
                        parser_name="france_travail_search",
                        status="pending",
                    ),
                )

                with self.assertRaisesRegex(
                    SourceDefinitionConflictError,
                    "parser_name",
                ):
                    seed_source_definitions(repository, definitions)

                self.assertEqual(count_rows(connection, "sources_registry"), 1)
                self.assertIsNone(
                    repository.get_by_lookup_key(
                        source_name="APEC",
                        source_type="job_board",
                        root_url=(
                            "https://www.apec.fr/candidat/recherche-emploi.html/emploi"
                        ),
                    )
                )
            finally:
                connection.close()
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_seed_curated_sources_stays_separate_from_crawl_execution(self) -> None:
        root_dir = make_root("source-seed-metadata-only")

        try:
            connection = connect_database(
                bootstrap_database(root_dir / "foundation.sqlite3")
            )
            try:
                repository = SourceRegistryRepository(connection)

                seed_curated_sources(repository)

                self.assertEqual(
                    count_rows(connection, "sources_registry"),
                    len(CURATED_SOURCE_DEFINITIONS),
                )
                self.assertEqual(count_rows(connection, "job_openings"), 0)
                self.assertEqual(count_rows(connection, "execution_logs"), 0)
            finally:
                connection.close()
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_seed_curated_sources_includes_all_wwr_category_sources(self) -> None:
        """Verify all We Work Remotely category sources are seeded with status=seed."""
        from app.parsers.registry import get_parser_for_source

        root_dir = make_root("source-seed-wwr-categories")

        expected_wwr_urls = (
            "https://weworkremotely.com/categories/remote-programming-jobs",
            "https://weworkremotely.com/categories/remote-devops-sysadmin-jobs",
            "https://weworkremotely.com/categories/remote-data-jobs",
            "https://weworkremotely.com/categories/remote-product-jobs",
            "https://weworkremotely.com/remote-jobs",
        )

        try:
            connection = connect_database(
                bootstrap_database(root_dir / "foundation.sqlite3")
            )
            try:
                repository = SourceRegistryRepository(connection)
                seed_curated_sources(repository)

                for url in expected_wwr_urls:
                    registered = repository.get_by_lookup_key(
                        source_name="We Work Remotely",
                        source_type="job_board",
                        root_url=url,
                    )
                    self.assertIsNotNone(
                        registered,
                        f"WWR source not found for URL: {url}",
                    )
                    self.assertEqual(registered.definition.source_name, "We Work Remotely")
                    self.assertEqual(registered.definition.source_type, "job_board")
                    self.assertEqual(registered.definition.access_mode, "html")
                    self.assertEqual(registered.definition.status, "seed")
                    self.assertIsNotNone(
                        get_parser_for_source(registered.definition.source_name),
                        f"No parser found for WWR source: {url}",
                    )
            finally:
                connection.close()
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_wwr_seed_sources_are_eligible_for_crawl(self) -> None:
        """Verify all seeded WWR sources pass the crawl eligibility checks in run_crawl_sources."""
        from app.parsers.registry import get_parser_for_source

        wwr_definitions = [
            d for d in CURATED_SOURCE_DEFINITIONS
            if d.source_name == "We Work Remotely"
        ]
        self.assertEqual(len(wwr_definitions), 5, "Expected 5 WWR curated sources")

        for d in wwr_definitions:
            self.assertIsNotNone(d.root_url, f"WWR source missing root_url: {d.parser_name}")
            self.assertIsNotNone(
                get_parser_for_source(d.source_name),
                f"No parser for WWR source: {d.parser_name}",
            )
            self.assertIn(
                d.status,
                ("active", "seed", "discovered", "promoted"),
                f"WWR source {d.parser_name} has status={d.status}, not crawl-eligible",
            )

    def test_worldwide_seed_sources_are_eligible_for_crawl(self) -> None:
        from app.parsers.registry import get_parser_for_source

        definitions_by_lookup_key = {
            definition.lookup_key: definition
            for definition in CURATED_SOURCE_DEFINITIONS
        }

        for lookup_key in EXPECTED_WORLDWIDE_SEED_LOOKUP_KEYS:
            definition = definitions_by_lookup_key[lookup_key]
            self.assertEqual(definition.status, "seed")
            self.assertIsNotNone(definition.root_url)
            self.assertIsNotNone(get_parser_for_source(definition.source_name))

    def test_evo_0087_high_priority_sources_are_active_and_parseable(self) -> None:
        from app.parsers.registry import get_parser_for_source

        expected = {
            "Welcome to the Jungle": "welcometothejungle",
            "AI-Jobs.net": "ai_jobs_net",
            "RemoteOK": "remoteok",
            "Remotive": "remotive",
            "Indeed France": "indeed_fr",
        }
        definitions = {
            definition.source_name: definition
            for definition in CURATED_SOURCE_DEFINITIONS
        }

        for source_name, parser_name in expected.items():
            with self.subTest(source_name=source_name):
                definition = definitions[source_name]
                self.assertEqual(definition.status, "active")
                self.assertEqual(definition.parser_name, parser_name)
                self.assertIsNotNone(
                    get_parser_for_source(
                        definition.source_name,
                        parser_name=definition.parser_name,
                    )
                )


if __name__ == "__main__":
    unittest.main()
