from __future__ import annotations

import shutil
import sqlite3
import unittest
from pathlib import Path

from app.crawlers import (
    materialize_crawl_run_intent,
    materialize_crawl_task_requests,
    materialize_dispatch_decisions,
    serialize_dispatch_decision,
)
from app.db import bootstrap_database, connect_database
from app.sources import (
    CrawlTargetSelection,
    SourceRegistryRepository,
    prepare_crawl_run_input,
    seed_curated_sources,
)


def make_root(name: str) -> Path:
    root_dir = Path(".test-work") / name
    if root_dir.exists():
        shutil.rmtree(root_dir, ignore_errors=True)
    root_dir.mkdir(parents=True, exist_ok=True)
    return root_dir.resolve()


class DispatchStubTests(unittest.TestCase):
    def test_dispatch_stub_accepts_all_tasks_in_order(self) -> None:
        root_dir = make_root("dispatch-stub-accepts-all")
        try:
            connection = connect_database(
                bootstrap_database(root_dir / "foundation.sqlite3")
            )
            try:
                repository = SourceRegistryRepository(connection)
                seed_curated_sources(repository)
                selection = CrawlTargetSelection()
                run_input = prepare_crawl_run_input(repository, selection)
                run_intent = materialize_crawl_run_intent(run_input)
                task_requests = materialize_crawl_task_requests(run_intent)
                dispatch_decisions = materialize_dispatch_decisions(task_requests)
                self.assertEqual(len(dispatch_decisions), len(task_requests))
                for i, (decision, task) in enumerate(zip(dispatch_decisions, task_requests), start=1):
                    self.assertEqual(decision.dispatch_order, i)
                    self.assertEqual(decision.task_request, task)
                    self.assertEqual(decision.dispatch_status, "accepted")
            finally:
                connection.close()
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_dispatch_stub_empty_input(self) -> None:
        dispatch_decisions = materialize_dispatch_decisions([])
        self.assertEqual(dispatch_decisions, ())

    def test_dispatch_stub_includes_task_metadata(self) -> None:
        # Minimal stub: just check serialization includes expected fields
        root_dir = make_root("dispatch-stub-metadata")
        try:
            connection = connect_database(
                bootstrap_database(root_dir / "foundation.sqlite3")
            )
            try:
                repository = SourceRegistryRepository(connection)
                seed_curated_sources(repository)
                selection = CrawlTargetSelection()
                run_input = prepare_crawl_run_input(repository, selection)
                run_intent = materialize_crawl_run_intent(run_input)
                task_requests = materialize_crawl_task_requests(run_intent)
                dispatch_decisions = materialize_dispatch_decisions(task_requests)
                for decision in dispatch_decisions:
                    payload = serialize_dispatch_decision(decision)
                    self.assertIn("dispatch_order", payload)
                    self.assertIn("dispatch_status", payload)
                    self.assertIn("intended_executor", payload)
                    self.assertIn("task_request", payload)
            finally:
                connection.close()
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_dispatch_stub_separation_from_execution(self) -> None:
        # The stub must not perform any crawling, fetching, or execution
        # This is a smoke test: just ensure no exception and no side effects
        dispatch_decisions = materialize_dispatch_decisions([])
        self.assertIsInstance(dispatch_decisions, tuple)

if __name__ == "__main__":
    unittest.main()
