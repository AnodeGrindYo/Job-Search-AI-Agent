from __future__ import annotations

import shutil
import sqlite3
import unittest
from pathlib import Path

from app.db import bootstrap_database, connect_database
from app.sources import (
    CrawlTargetSelection,
    SourceCrawlPlanningOverride,
    SourceRegistryRepository,
    prepare_crawl_run_input,
    seed_curated_sources,
    serialize_crawl_run_input,
)


FIXED_GENERATED_AT = "2026-03-30T05:15:00Z"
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


class CrawlRunInputTests(unittest.TestCase):
    def test_prepare_crawl_run_input_from_seeded_selected_sources(self) -> None:
        root_dir = make_root("crawl-run-input-seeded-selection")

        try:
            connection = connect_database(
                bootstrap_database(root_dir / "foundation.sqlite3")
            )
            try:
                repository = SourceRegistryRepository(connection)
                seed_curated_sources(repository)

                run_input = prepare_crawl_run_input(
                    repository,
                    CrawlTargetSelection(crawl_priority=" high "),
                    generated_at=f" {FIXED_GENERATED_AT} ",
                )
                payload = serialize_crawl_run_input(run_input)

                self.assertEqual(payload["payload_kind"], "crawl_run_input")
                self.assertEqual(payload["generated_at"], FIXED_GENERATED_AT)
                self.assertEqual(payload["selection"], {"crawl_priority": "high"})
                self.assertEqual(payload["source_count"], 4)
                self.assertEqual(
                    tuple(source["source_name"] for source in payload["sources"]),
                    EXPECTED_HIGH_PRIORITY_CURATED_SOURCE_NAMES,
                )
                self.assertEqual(
                    tuple(source["run_order"] for source in payload["sources"]),
                    (1, 2, 3, 4),
                )
            finally:
                connection.close()
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_prepare_crawl_run_input_keeps_deterministic_order_for_all_sources(
        self,
    ) -> None:
        root_dir = make_root("crawl-run-input-deterministic-order")

        try:
            connection = connect_database(
                bootstrap_database(root_dir / "foundation.sqlite3")
            )
            try:
                repository = SourceRegistryRepository(connection)
                seed_curated_sources(repository)

                payload = serialize_crawl_run_input(
                    prepare_crawl_run_input(
                        repository,
                        generated_at=FIXED_GENERATED_AT,
                    )
                )

                self.assertEqual(payload["source_count"], 59)
                self.assertEqual(
                    tuple(source["source_name"] for source in payload["sources"]),
                    EXPECTED_CURATED_SOURCE_NAMES_IN_LIST_ORDER,
                )
                self.assertEqual(
                    tuple(source["run_order"] for source in payload["sources"]),
                    tuple(range(1, 60)),
                )
            finally:
                connection.close()
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_prepare_crawl_run_input_includes_effective_planning_and_override(
        self,
    ) -> None:
        root_dir = make_root("crawl-run-input-override")

        try:
            connection = connect_database(
                bootstrap_database(root_dir / "foundation.sqlite3")
            )
            try:
                repository = SourceRegistryRepository(connection)
                seeded_report = seed_curated_sources(repository)
                source = next(
                    registered
                    for registered in seeded_report.registered_sources
                    if registered.definition.source_name == "AIJobs.com"
                )
                repository.set_crawl_planning_override(
                    source_id=source.source_id,
                    override=SourceCrawlPlanningOverride.from_mapping(
                        {
                            "crawl_priority": "low",
                            "target_scope": "Manual France-only run review",
                            "notes": ["Override stays metadata-only."],
                            "todos": [],
                        }
                    ),
                )

                payload = serialize_crawl_run_input(
                    prepare_crawl_run_input(
                        repository,
                        CrawlTargetSelection(source_id=source.source_id),
                        generated_at=FIXED_GENERATED_AT,
                    )
                )
                selected_source = payload["sources"][0]

                self.assertEqual(payload["source_count"], 1)
                self.assertEqual(selected_source["source_id"], source.source_id)
                self.assertEqual(
                    selected_source["crawl_planning"]["crawl_priority"],
                    "low",
                )
                self.assertEqual(
                    selected_source["crawl_planning"]["target_scope"],
                    "Manual France-only run review",
                )
                self.assertEqual(
                    selected_source["crawl_planning"]["notes"],
                    ["Override stays metadata-only."],
                )
                self.assertEqual(selected_source["crawl_planning"]["todos"], [])
                self.assertEqual(
                    selected_source["crawl_planning_override"],
                    {
                        "crawl_priority": "low",
                        "notes": ["Override stays metadata-only."],
                        "target_scope": "Manual France-only run review",
                        "todos": [],
                    },
                )
            finally:
                connection.close()
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_prepare_crawl_run_input_handles_empty_selection_and_invalid_input(
        self,
    ) -> None:
        root_dir = make_root("crawl-run-input-empty-selection")

        try:
            connection = connect_database(
                bootstrap_database(root_dir / "foundation.sqlite3")
            )
            try:
                repository = SourceRegistryRepository(connection)
                seed_curated_sources(repository)

                empty_payload = serialize_crawl_run_input(
                    prepare_crawl_run_input(
                        repository,
                        CrawlTargetSelection(source_type="watchlist"),
                        generated_at=FIXED_GENERATED_AT,
                    )
                )

                self.assertEqual(
                    empty_payload["selection"],
                    {"source_type": "watchlist"},
                )
                self.assertEqual(empty_payload["source_count"], 0)
                self.assertEqual(empty_payload["sources"], [])

                with self.assertRaisesRegex(ValueError, "generated_at"):
                    prepare_crawl_run_input(
                        repository,
                        generated_at="   ",
                    )
            finally:
                connection.close()
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_prepare_crawl_run_input_stays_separate_from_crawl_execution(self) -> None:
        root_dir = make_root("crawl-run-input-metadata-only")

        try:
            connection = connect_database(
                bootstrap_database(root_dir / "foundation.sqlite3")
            )
            try:
                repository = SourceRegistryRepository(connection)
                seed_curated_sources(repository)

                payload = serialize_crawl_run_input(
                    prepare_crawl_run_input(
                        repository,
                        CrawlTargetSelection(crawl_priority="high"),
                        generated_at=FIXED_GENERATED_AT,
                    )
                )

                self.assertEqual(payload["source_count"], 4)
                self.assertEqual(count_rows(connection, "job_openings"), 0)
                self.assertEqual(count_rows(connection, "execution_logs"), 0)
            finally:
                connection.close()
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
