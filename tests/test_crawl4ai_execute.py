from __future__ import annotations

import gc
import io
import sqlite3
import tempfile
import time
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from app.cli.execute_crawl4ai import handle_crawl_execute_crawl4ai
from app.config import load_config
from app.db import bootstrap_from_config, connect_database
from app.db.persistence import (
    get_company_by_canonical_name,
    get_job_opening_by_company_and_url,
)
from app.sources import SourceRegistryRepository, seed_curated_sources


class Crawl4AIExecutionTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp_dir = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.root_dir = Path(self._tmp_dir.name)

        config = load_config(self.root_dir)
        self.sqlite_path = bootstrap_from_config(config)

        connection = connect_database(self.sqlite_path)
        try:
            repository = SourceRegistryRepository(connection)
            seed_curated_sources(repository)
            connection.commit()
        finally:
            connection.close()

        fixture_path = Path("tests/fixtures/aijobs_tech_sample.html")
        self.fixture_html = fixture_path.read_text(encoding="utf-8")

    def tearDown(self) -> None:
        gc.collect()

        last_error: Exception | None = None
        for _ in range(10):
            try:
                self._tmp_dir.cleanup()
                return
            except PermissionError as exc:
                last_error = exc
                gc.collect()
                time.sleep(0.2)

        if last_error is not None:
            raise last_error

    def test_execute_crawl4ai_end_to_end_for_aijobs_tech(self) -> None:
        args = SimpleNamespace(
            root_dir=self.root_dir,
            source_id=None,
            source_name="AIJobs.tech",
            source_type="job_board",
            root_url=None,
            generated_at=None,
        )

        fixture_html = self.fixture_html

        def fake_fetch_url(_adapter, url: str, *, browser_config=None, run_config=None):
            return {
                "url": url,
                "html": fixture_html,
                "markdown": None,
                "status_code": 200,
                "success": True,
            }

        stdout_buffer = io.StringIO()
        with patch(
            "app.crawlers.crawl4ai_adapter.Crawl4AIAdapter.fetch_url",
            new=fake_fetch_url,
        ):
            with redirect_stdout(stdout_buffer):
                exit_code = handle_crawl_execute_crawl4ai(args)

        self.assertEqual(exit_code, 0)

        connection = connect_database(self.sqlite_path)
        try:
            company = get_company_by_canonical_name(connection, "aijobs inc")
            self.assertIsNotNone(company)

            job = get_job_opening_by_company_and_url(
                connection,
                company_id=company.id,
                posting_url="https://aijobs.tech/job/123",
            )
            self.assertIsNotNone(job)
            self.assertEqual(job.raw_title, "AI Engineer")
        finally:
            connection.close()

    def test_execute_crawl4ai_returns_non_zero_for_missing_source(self) -> None:
        args = SimpleNamespace(
            root_dir=self.root_dir,
            source_id=None,
            source_name="DOES_NOT_EXIST",
            source_type="job_board",
            root_url=None,
            generated_at=None,
        )

        stdout_buffer = io.StringIO()
        with redirect_stdout(stdout_buffer):
            exit_code = handle_crawl_execute_crawl4ai(args)

        self.assertNotEqual(exit_code, 0)
        self.assertIn("No matching source found", stdout_buffer.getvalue())


if __name__ == "__main__":
    unittest.main(verbosity=2)