from __future__ import annotations

import shutil
import sqlite3
import unittest
from pathlib import Path

from app.db import bootstrap_database, connect_database
from app.sources import (
    CrawlTargetSelection,
    SourceCrawlPlanningOverride,
    SourceDefinition,
    SourceRegistryRepository,
    seed_curated_sources,
    select_crawl_targets,
)


EXPECTED_PENDING_HIGH_PRIORITY_CURATED_SOURCE_NAMES = (
    "AIJobs.tech",
    "Remote Rocketship",
)
EXPECTED_HIGH_PRIORITY_CURATED_SOURCE_NAMES = (
    "AIJobs.com",
    "AIJobs.net",
    "AIJobs.tech",
    "Remote Rocketship",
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


class CrawlTargetSelectionTests(unittest.TestCase):
    def test_select_crawl_targets_returns_seeded_sources_in_deterministic_order(
        self,
    ) -> None:
        root_dir = make_root("source-selection-list-order")

        try:
            connection = connect_database(
                bootstrap_database(root_dir / "foundation.sqlite3")
            )
            try:
                repository = SourceRegistryRepository(connection)
                seed_curated_sources(repository)

                selected = select_crawl_targets(repository)

                self.assertEqual(
                    tuple(
                        registered.definition.source_name
                        for registered in selected
                    ),
                    (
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
                    ),
                )
            finally:
                connection.close()
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_select_crawl_targets_filters_by_registry_and_planning_metadata(
        self,
    ) -> None:
        root_dir = make_root("source-selection-filters")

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
                        parser_name="remote_api_placeholder",
                    )
                )

                high_priority_boards = select_crawl_targets(
                    repository,
                    CrawlTargetSelection(
                        source_type=" job_board ",
                        status=" pending ",
                        access_mode=" html ",
                        crawl_priority=" high ",
                    ),
                )
                exact_scope = select_crawl_targets(
                    repository,
                    CrawlTargetSelection(
                        source_type="job_board",
                        target_scope=" France-filtered AI Engineer search results ",
                    ),
                )

                self.assertEqual(
                    tuple(
                        registered.definition.source_name
                        for registered in high_priority_boards
                    ),
                    EXPECTED_PENDING_HIGH_PRIORITY_CURATED_SOURCE_NAMES,
                )
                self.assertEqual(
                    tuple(
                        registered.definition.lookup_key
                        for registered in exact_scope
                    ),
                    (
                        (
                            "Remote Rocketship",
                            "job_board",
                            "https://www.remoterocketship.com/fr/emplois/ingenieur-ia/?page=1"
                            "&sort=DateAdded&jobTitle=AI+Engineer&locations=France",
                        ),
                    ),
                )
            finally:
                connection.close()
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_select_crawl_targets_supports_source_id_and_lookup_key_filters(self) -> None:
        root_dir = make_root("source-selection-lookups")

        try:
            connection = connect_database(
                bootstrap_database(root_dir / "foundation.sqlite3")
            )
            try:
                repository = SourceRegistryRepository(connection)
                report = seed_curated_sources(repository)
                selected_source = next(
                    registered
                    for registered in report.registered_sources
                    if registered.definition.source_name == "AIJobs.tech"
                )
                repository.set_crawl_planning_override(
                    source_id=selected_source.source_id,
                    override=SourceCrawlPlanningOverride.from_mapping(
                        {
                            "target_scope": "Focused French AI board dry run",
                            "todos": [],
                        }
                    ),
                )

                selected_by_id = select_crawl_targets(
                    repository,
                    CrawlTargetSelection(
                        source_id=selected_source.source_id,
                        crawl_priority="high",
                    ),
                )
                selected_by_lookup_key = select_crawl_targets(
                    repository,
                    CrawlTargetSelection(
                        source_name=" AIJobs.tech ",
                        source_type=" job_board ",
                        root_url=" https://www.aijobs.tech/fr/ ",
                        target_scope=" Focused French AI board dry run ",
                    ),
                )

                self.assertEqual(selected_by_id, (repository.get_by_id(selected_source.source_id),))
                self.assertEqual(selected_by_lookup_key, selected_by_id)
            finally:
                connection.close()
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_select_crawl_targets_handles_invalid_or_incompatible_filters_safely(
        self,
    ) -> None:
        root_dir = make_root("source-selection-invalid")

        try:
            connection = connect_database(
                bootstrap_database(root_dir / "foundation.sqlite3")
            )
            try:
                repository = SourceRegistryRepository(connection)
                seed_curated_sources(repository)

                with self.assertRaisesRegex(ValueError, "source_id must be a positive integer"):
                    CrawlTargetSelection(source_id=0)

                with self.assertRaisesRegex(ValueError, "source_name and source_type"):
                    CrawlTargetSelection(source_name="AIJobs.tech")

                with self.assertRaisesRegex(ValueError, "root_url requires"):
                    CrawlTargetSelection(root_url="https://www.aijobs.tech/fr/")

                with self.assertRaisesRegex(ValueError, "not both"):
                    CrawlTargetSelection(
                        source_id=1,
                        source_name="AIJobs.tech",
                        source_type="job_board",
                    )

                selected = select_crawl_targets(
                    repository,
                    CrawlTargetSelection(
                        source_type="job_board",
                        crawl_priority="urgent",
                    ),
                )

                self.assertEqual(selected, ())
            finally:
                connection.close()
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_select_crawl_targets_stays_separate_from_crawl_execution(self) -> None:
        root_dir = make_root("source-selection-metadata-only")

        try:
            connection = connect_database(
                bootstrap_database(root_dir / "foundation.sqlite3")
            )
            try:
                repository = SourceRegistryRepository(connection)
                seed_curated_sources(repository)

                selected = select_crawl_targets(
                    repository,
                    CrawlTargetSelection(crawl_priority="high"),
                )

                self.assertEqual(
                    tuple(
                        registered.definition.source_name
                        for registered in selected
                    ),
                    EXPECTED_HIGH_PRIORITY_CURATED_SOURCE_NAMES,
                )
                self.assertEqual(count_rows(connection, "job_openings"), 0)
                self.assertEqual(count_rows(connection, "execution_logs"), 0)
            finally:
                connection.close()
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
