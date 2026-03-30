from __future__ import annotations

import shutil
import sqlite3
import unittest
from pathlib import Path

from app.crawlers import materialize_crawl_run_intent, materialize_crawl_task_requests
from app.crawlers import serialize_crawl_task_request, serialize_crawl_task_requests
from app.db import bootstrap_database, connect_database
from app.sources import (
    CrawlTargetSelection,
    SourceCrawlPlanningOverride,
    SourceRegistryRepository,
    prepare_crawl_run_input,
    seed_curated_sources,
)


FIXED_GENERATED_AT = "2026-03-30T07:30:00Z"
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


class CrawlTaskRequestTests(unittest.TestCase):
    def test_materialize_crawl_task_requests_from_run_intent_successfully(
        self,
    ) -> None:
        root_dir = make_root("crawl-task-requests-success")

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
                            "target_scope": "Future executor handoff review",
                            "notes": ["Task requests remain metadata-only."],
                            "todos": [],
                        }
                    ),
                )
                run_intent = materialize_crawl_run_intent(
                    prepare_crawl_run_input(
                        repository,
                        CrawlTargetSelection(source_id=selected_source.source_id),
                        generated_at=f" {FIXED_GENERATED_AT} ",
                    )
                )
            finally:
                connection.close()

            task_requests = materialize_crawl_task_requests(run_intent)
            payload = serialize_crawl_task_requests(run_intent)
            task_payload = serialize_crawl_task_request(task_requests[0])

            self.assertEqual(len(task_requests), 1)
            self.assertEqual(payload["payload_kind"], "crawl_task_requests")
            self.assertEqual(payload["generated_at"], FIXED_GENERATED_AT)
            self.assertEqual(
                payload["selection"],
                {"source_id": selected_source.source_id},
            )
            self.assertEqual(payload["source_count"], 1)
            self.assertEqual(payload["task_count"], 1)
            self.assertEqual(
                payload["run_metadata"],
                {
                    "execution_enabled": False,
                    "execution_mode": "stub",
                    "runner_kind": "local_stub",
                    "status": "planned",
                },
            )
            self.assertEqual(task_payload["task_order"], 1)
            self.assertEqual(task_payload["task_status"], "pending")
            self.assertEqual(
                task_payload["intended_execution_mode"],
                "crawl_executor_placeholder",
            )
            self.assertEqual(
                task_payload["run_identity"],
                {
                    "generated_at": FIXED_GENERATED_AT,
                    "runner_kind": "local_stub",
                },
            )
            self.assertEqual(
                task_payload["run_metadata"],
                {
                    "execution_enabled": False,
                    "execution_mode": "stub",
                    "runner_kind": "local_stub",
                    "source_count": 1,
                    "status": "planned",
                },
            )
            self.assertEqual(
                task_payload["source"]["source_id"],
                selected_source.source_id,
            )
            self.assertEqual(
                task_payload["source"]["crawl_planning"]["target_scope"],
                "Future executor handoff review",
            )
            self.assertEqual(
                task_payload["source"]["crawl_planning"]["notes"],
                ["Task requests remain metadata-only."],
            )
            self.assertEqual(task_payload["source"]["crawl_planning"]["todos"], [])
            self.assertEqual(
                task_payload["source"]["crawl_planning_override"],
                {
                    "notes": ["Task requests remain metadata-only."],
                    "target_scope": "Future executor handoff review",
                    "todos": [],
                },
            )
            self.assertEqual(
                task_payload["source_intent"],
                {
                    "intended_action": "crawl_source",
                    "run_order": 1,
                    "status": "planned",
                },
            )
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_materialize_crawl_task_requests_keeps_deterministic_order(
        self,
    ) -> None:
        root_dir = make_root("crawl-task-requests-order")

        try:
            connection = connect_database(
                bootstrap_database(root_dir / "foundation.sqlite3")
            )
            try:
                repository = SourceRegistryRepository(connection)
                seed_curated_sources(repository)

                run_intent = materialize_crawl_run_intent(
                    prepare_crawl_run_input(
                        repository,
                        CrawlTargetSelection(crawl_priority="high"),
                        generated_at=FIXED_GENERATED_AT,
                    )
                )
                payload = serialize_crawl_task_requests(run_intent)

                self.assertEqual(payload["task_count"], 4)
                self.assertEqual(
                    tuple(
                        task["source"]["source_name"] for task in payload["tasks"]
                    ),
                    EXPECTED_HIGH_PRIORITY_CURATED_SOURCE_NAMES,
                )
                self.assertEqual(
                    tuple(task["task_order"] for task in payload["tasks"]),
                    (1, 2, 3, 4),
                )
                self.assertEqual(
                    tuple(
                        task["source_intent"]["run_order"]
                        for task in payload["tasks"]
                    ),
                    (1, 2, 3, 4),
                )
                self.assertTrue(
                    all(task["task_status"] == "pending" for task in payload["tasks"])
                )
                self.assertTrue(
                    all(
                        task["source_intent"]["status"] == "planned"
                        for task in payload["tasks"]
                    )
                )
            finally:
                connection.close()
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_materialize_crawl_task_requests_handles_empty_run_intent_safely(
        self,
    ) -> None:
        root_dir = make_root("crawl-task-requests-empty")

        try:
            connection = connect_database(
                bootstrap_database(root_dir / "foundation.sqlite3")
            )
            try:
                repository = SourceRegistryRepository(connection)
                seed_curated_sources(repository)

                payload = serialize_crawl_task_requests(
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
                self.assertEqual(payload["task_count"], 0)
                self.assertEqual(payload["tasks"], [])
            finally:
                connection.close()
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_materialize_crawl_task_requests_rejects_non_run_intent_values(
        self,
    ) -> None:
        with self.assertRaisesRegex(ValueError, "run_intent must be a CrawlRunIntent"):
            materialize_crawl_task_requests(None)  # type: ignore[arg-type]

    def test_materialize_crawl_task_requests_stays_separate_from_crawl_execution(
        self,
    ) -> None:
        root_dir = make_root("crawl-task-requests-metadata-only")

        try:
            connection = connect_database(
                bootstrap_database(root_dir / "foundation.sqlite3")
            )
            try:
                repository = SourceRegistryRepository(connection)
                seed_curated_sources(repository)

                payload = serialize_crawl_task_requests(
                    materialize_crawl_run_intent(
                        prepare_crawl_run_input(
                            repository,
                            CrawlTargetSelection(crawl_priority="high"),
                            generated_at=FIXED_GENERATED_AT,
                        )
                    )
                )

                self.assertEqual(payload["task_count"], 4)
                self.assertEqual(count_rows(connection, "job_openings"), 0)
                self.assertEqual(count_rows(connection, "execution_logs"), 0)
            finally:
                connection.close()
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
