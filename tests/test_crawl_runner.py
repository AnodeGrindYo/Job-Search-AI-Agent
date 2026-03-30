from __future__ import annotations

import shutil
import sqlite3
import unittest
from pathlib import Path

from app.crawlers import materialize_crawl_run_intent, serialize_crawl_run_intent
from app.db import bootstrap_database, connect_database
from app.sources import (
    CrawlTargetSelection,
    SourceCrawlPlanningOverride,
    SourceRegistryRepository,
    prepare_crawl_run_input,
    seed_curated_sources,
)


FIXED_GENERATED_AT = "2026-03-30T06:45:00Z"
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


class CrawlRunIntentTests(unittest.TestCase):
    def test_materialize_crawl_run_intent_consumes_prepared_input_successfully(
        self,
    ) -> None:
        root_dir = make_root("crawl-runner-stub-consumes-input")

        try:
            connection = connect_database(
                bootstrap_database(root_dir / "foundation.sqlite3")
            )
            try:
                repository = SourceRegistryRepository(connection)
                seeded_report = seed_curated_sources(repository)
                selected_source = next(
                    registered
                    for registered in seeded_report.registered_sources
                    if registered.definition.source_name == "AIJobs.com"
                )
                repository.set_crawl_planning_override(
                    source_id=selected_source.source_id,
                    override=SourceCrawlPlanningOverride.from_mapping(
                        {
                            "target_scope": "Manual local runner stub review",
                            "notes": ["Stub still does not execute crawling."],
                            "todos": [],
                        }
                    ),
                )
                run_input = prepare_crawl_run_input(
                    repository,
                    CrawlTargetSelection(source_id=selected_source.source_id),
                    generated_at=f" {FIXED_GENERATED_AT} ",
                )
            finally:
                connection.close()

            payload = serialize_crawl_run_intent(
                materialize_crawl_run_intent(run_input)
            )
            source_payload = payload["sources"][0]

            self.assertEqual(payload["payload_kind"], "crawl_run_intent")
            self.assertEqual(payload["generated_at"], FIXED_GENERATED_AT)
            self.assertEqual(
                payload["selection"],
                {"source_id": selected_source.source_id},
            )
            self.assertEqual(payload["source_count"], 1)
            self.assertEqual(
                payload["run_metadata"],
                {
                    "execution_enabled": False,
                    "execution_mode": "stub",
                    "runner_kind": "local_stub",
                    "status": "planned",
                },
            )
            self.assertEqual(source_payload["source_id"], selected_source.source_id)
            self.assertEqual(source_payload["intended_action"], "crawl_source")
            self.assertEqual(source_payload["status"], "planned")
            self.assertEqual(
                source_payload["crawl_planning"]["target_scope"],
                "Manual local runner stub review",
            )
            self.assertEqual(
                source_payload["crawl_planning"]["notes"],
                ["Stub still does not execute crawling."],
            )
            self.assertEqual(source_payload["crawl_planning"]["todos"], [])
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_materialize_crawl_run_intent_keeps_deterministic_source_order(
        self,
    ) -> None:
        root_dir = make_root("crawl-runner-stub-order")

        try:
            connection = connect_database(
                bootstrap_database(root_dir / "foundation.sqlite3")
            )
            try:
                repository = SourceRegistryRepository(connection)
                seed_curated_sources(repository)

                payload = serialize_crawl_run_intent(
                    materialize_crawl_run_intent(
                        prepare_crawl_run_input(
                            repository,
                            CrawlTargetSelection(crawl_priority="high"),
                            generated_at=FIXED_GENERATED_AT,
                        )
                    )
                )

                self.assertEqual(payload["source_count"], 4)
                self.assertEqual(
                    tuple(source["source_name"] for source in payload["sources"]),
                    EXPECTED_HIGH_PRIORITY_CURATED_SOURCE_NAMES,
                )
                self.assertEqual(
                    tuple(source["run_order"] for source in payload["sources"]),
                    (1, 2, 3, 4),
                )
                self.assertTrue(
                    all(
                        source["intended_action"] == "crawl_source"
                        for source in payload["sources"]
                    )
                )
                self.assertTrue(
                    all(source["status"] == "planned" for source in payload["sources"])
                )
            finally:
                connection.close()
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_materialize_crawl_run_intent_handles_empty_run_input_safely(
        self,
    ) -> None:
        root_dir = make_root("crawl-runner-stub-empty")

        try:
            connection = connect_database(
                bootstrap_database(root_dir / "foundation.sqlite3")
            )
            try:
                repository = SourceRegistryRepository(connection)
                seed_curated_sources(repository)

                payload = serialize_crawl_run_intent(
                    materialize_crawl_run_intent(
                        prepare_crawl_run_input(
                            repository,
                            CrawlTargetSelection(source_type="watchlist"),
                            generated_at=FIXED_GENERATED_AT,
                        )
                    )
                )

                self.assertEqual(payload["selection"], {"source_type": "watchlist"})
                self.assertEqual(payload["source_count"], 0)
                self.assertEqual(payload["sources"], [])
            finally:
                connection.close()
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_materialize_crawl_run_intent_rejects_non_run_input_values(self) -> None:
        with self.assertRaisesRegex(ValueError, "run_input must be a CrawlRunInput"):
            materialize_crawl_run_intent(None)  # type: ignore[arg-type]

    def test_materialize_crawl_run_intent_stays_separate_from_crawl_execution(
        self,
    ) -> None:
        root_dir = make_root("crawl-runner-stub-metadata-only")

        try:
            connection = connect_database(
                bootstrap_database(root_dir / "foundation.sqlite3")
            )
            try:
                repository = SourceRegistryRepository(connection)
                seed_curated_sources(repository)

                payload = serialize_crawl_run_intent(
                    materialize_crawl_run_intent(
                        prepare_crawl_run_input(
                            repository,
                            CrawlTargetSelection(crawl_priority="high"),
                            generated_at=FIXED_GENERATED_AT,
                        )
                    )
                )

                self.assertEqual(payload["run_metadata"]["execution_enabled"], False)
                self.assertEqual(count_rows(connection, "job_openings"), 0)
                self.assertEqual(count_rows(connection, "execution_logs"), 0)
            finally:
                connection.close()
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
