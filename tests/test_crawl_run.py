"""
Tests for the multi-source crawl run handler (crawl run command).

All tests are offline: no real network calls are made.
Crawl4AIAdapter.fetch_url is patched to return fixture HTML.
"""
from __future__ import annotations

import gc
import io
import json
import tempfile
import time
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from app.cli.crawl_run import handle_crawl_run
from app.config import load_config
from app.db import bootstrap_from_config, connect_database
from app.db.persistence import (
    get_company_by_canonical_name,
    get_job_opening_by_company_and_url,
)
from app.sources import SourceRegistryRepository, seed_curated_sources


_AIJOBS_TECH_FIXTURE = Path("tests/fixtures/aijobs_tech_sample.html")
_AIJOBS_NET_FIXTURE = Path("tests/fixtures/aijobs_net_sample.html")
_REMOTEROCKETSHIP_FIXTURE = Path("tests/fixtures/remoterocketship_sample.html")
_AIJOBS_COM_FIXTURE = Path("tests/fixtures/aijobs_com_sample.html")


def _make_fake_fetch(url_to_html: dict[str, str]):
    """
    Return a method-compatible fake for Crawl4AIAdapter.fetch_url.

    The fake is keyed by URL prefix so that sources with long or dynamic
    URLs (e.g. Remote Rocketship) can be matched by root_url prefix.
    """
    def _fake(_adapter, url: str, *, browser_config=None, run_config=None):
        # Exact match first
        if url in url_to_html:
            return {
                "url": url,
                "html": url_to_html[url],
                "markdown": "",
                "status_code": 200,
                "success": True,
                "error_message": "",
            }
        # Prefix match
        for key, html in url_to_html.items():
            if url.startswith(key):
                return {
                    "url": url,
                    "html": html,
                    "markdown": "",
                    "status_code": 200,
                    "success": True,
                    "error_message": "",
                }
        # Unknown URL: simulate fetch failure
        return {
            "url": url,
            "html": "",
            "markdown": "",
            "status_code": 404,
            "success": False,
            "error_message": f"no fixture for {url}",
        }

    return _fake


def _base_args(root_dir: Path, **overrides) -> SimpleNamespace:
    """Build a minimal args namespace for handle_crawl_run."""
    defaults = dict(
        root_dir=root_dir,
        source_id=None,
        source_name=None,
        source_type=None,
        root_url=None,
        status=None,
        access_mode=None,
        crawl_priority=None,
        target_scope=None,
    )
    defaults.update(overrides)
    return SimpleNamespace(**defaults)


class CrawlRunMultiSourceTests(unittest.TestCase):
    """Tests for the multi-source crawl run handler."""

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

        self.fixture_aijobs_tech = _AIJOBS_TECH_FIXTURE.read_text(encoding="utf-8")
        self.fixture_aijobs_net = _AIJOBS_NET_FIXTURE.read_text(encoding="utf-8")
        self.fixture_remoterocketship = _REMOTEROCKETSHIP_FIXTURE.read_text(encoding="utf-8")
        self.fixture_aijobs_com = _AIJOBS_COM_FIXTURE.read_text(encoding="utf-8")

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

    def test_multi_source_run_persists_openings_from_two_supported_sources(self) -> None:
        """
        Running crawl run without a source filter should process all seeded sources.
        Sources that have a registered parser and return valid HTML produce job
        openings.  AIJobs.tech and AIJobs.net both have parsers; the test
        verifies that both sources produce persisted openings in the same run.
        """
        url_to_html = {
            "https://www.aijobs.tech/fr/": self.fixture_aijobs_tech,
            "https://aijobs.net/": self.fixture_aijobs_net,
        }
        fake_fetch = _make_fake_fetch(url_to_html)

        args = _base_args(self.root_dir)

        stdout_buffer = io.StringIO()
        with patch(
            "app.crawlers.crawl4ai_adapter.Crawl4AIAdapter.fetch_url",
            new=fake_fetch,
        ):
            with redirect_stdout(stdout_buffer):
                exit_code = handle_crawl_run(args)

        # The run must exit cleanly (exit code 0 or at most partial-mode 0)
        self.assertEqual(exit_code, 0)

        summary = json.loads(stdout_buffer.getvalue())
        self.assertIn(summary["status"], ("ok", "partial"))

        # Both supported sources (AIJobs.tech and AIJobs.net) must appear in
        # per-source summaries with status "ok"
        ok_sources = [
            s["source_name"]
            for s in summary["sources"]
            if s["status"] == "ok"
        ]
        self.assertIn("AIJobs.tech", ok_sources)
        self.assertIn("AIJobs.net", ok_sources)

        # DB must contain openings from both sources
        connection = connect_database(self.sqlite_path)
        try:
            # AIJobs.tech opening
            tech_company = get_company_by_canonical_name(connection, "aijobs inc")
            self.assertIsNotNone(tech_company)
            tech_job = get_job_opening_by_company_and_url(
                connection,
                company_id=tech_company.id,
                canonical_url="https://aijobs.tech/job/123",
            )
            self.assertIsNotNone(tech_job)

            # AIJobs.net opening
            net_company = get_company_by_canonical_name(connection, "net ai corp")
            self.assertIsNotNone(net_company)
            net_job = get_job_opening_by_company_and_url(
                connection,
                company_id=net_company.id,
                canonical_url="https://aijobs.net/job/789",
            )
            self.assertIsNotNone(net_job)
        finally:
            connection.close()

    def test_repeated_run_does_not_duplicate_openings_for_unchanged_url(self) -> None:
        """
        Running crawl run twice against the same source with the same fixture
        must not produce duplicate job_openings rows.
        Deduplication is enforced by upsert_job_opening keyed on
        (company_id, canonical_url).
        """
        url_to_html = {
            "https://www.aijobs.tech/fr/": self.fixture_aijobs_tech,
        }
        fake_fetch = _make_fake_fetch(url_to_html)
        args = _base_args(
            self.root_dir,
            source_id=None,
            source_name="AIJobs.tech",
            source_type="job_board",
        )

        with patch(
            "app.crawlers.crawl4ai_adapter.Crawl4AIAdapter.fetch_url",
            new=fake_fetch,
        ):
            for _ in range(2):
                handle_crawl_run(args)

        connection = connect_database(self.sqlite_path)
        try:
            company = get_company_by_canonical_name(connection, "aijobs inc")
            self.assertIsNotNone(company)
            # Count rows for this company's opening
            row_count = connection.execute(
                "SELECT COUNT(*) FROM job_openings WHERE company_id = ? AND canonical_url = ?;",
                (company.id, "https://aijobs.tech/job/123"),
            ).fetchone()[0]
            self.assertEqual(row_count, 1)
        finally:
            connection.close()

    def test_one_source_failing_does_not_prevent_another_source_from_succeeding(self) -> None:
        """
        When one source's fetch raises an error, the run must continue and
        produce successful results for other sources that work.
        The failed source must appear in the summary with status "error".
        The run exit code must be 0 (partial success is acceptable).
        """
        aijobs_tech_url = "https://www.aijobs.tech/fr/"
        aijobs_net_url = "https://aijobs.net/"

        def fake_fetch(_adapter, url: str, *, browser_config=None, run_config=None):
            if url == aijobs_net_url:
                raise RuntimeError("simulated network failure for AIJobs.net")
            return {
                "url": url,
                "html": self.fixture_aijobs_tech,
                "markdown": "",
                "status_code": 200,
                "success": True,
                "error_message": "",
            }

        args = _base_args(self.root_dir)
        stdout_buffer = io.StringIO()
        with patch(
            "app.crawlers.crawl4ai_adapter.Crawl4AIAdapter.fetch_url",
            new=fake_fetch,
        ):
            with redirect_stdout(stdout_buffer):
                exit_code = handle_crawl_run(args)

        # Exit code 0 — at least one source succeeded
        self.assertEqual(exit_code, 0)

        summary = json.loads(stdout_buffer.getvalue())
        source_statuses = {s["source_name"]: s["status"] for s in summary["sources"]}

        # AIJobs.tech must have succeeded
        self.assertEqual(source_statuses.get("AIJobs.tech"), "ok")

        # AIJobs.net must have failed without aborting the run
        self.assertEqual(source_statuses.get("AIJobs.net"), "error")

        # At least one job was persisted
        self.assertGreater(summary["total_persisted"], 0)

    def test_summary_shape_is_stable_and_machine_readable(self) -> None:
        """
        The JSON summary printed to stdout must contain exactly the required
        top-level keys and per-source entry keys, regardless of whether sources
        succeed or fail.  This ensures downstream consumers can rely on the
        contract.
        """
        url_to_html = {
            "https://www.aijobs.tech/fr/": self.fixture_aijobs_tech,
        }
        fake_fetch = _make_fake_fetch(url_to_html)
        args = _base_args(self.root_dir)

        stdout_buffer = io.StringIO()
        with patch(
            "app.crawlers.crawl4ai_adapter.Crawl4AIAdapter.fetch_url",
            new=fake_fetch,
        ):
            with redirect_stdout(stdout_buffer):
                handle_crawl_run(args)

        # Must be valid JSON
        raw_output = stdout_buffer.getvalue().strip()
        summary = json.loads(raw_output)

        # Required top-level keys
        required_keys = {
            "status",
            "total_selected",
            "total_crawled",
            "total_failed",
            "total_parsed",
            "total_persisted",
            "sources",
        }
        self.assertEqual(required_keys, set(summary.keys()))

        # status must be a string
        self.assertIsInstance(summary["status"], str)

        # numeric fields must be integers
        for key in ("total_selected", "total_crawled", "total_failed", "total_parsed", "total_persisted"):
            self.assertIsInstance(summary[key], int, msg=f"{key} must be int")

        # sources must be a list
        self.assertIsInstance(summary["sources"], list)

        # Each per-source entry must have required keys
        required_source_keys = {"source_id", "source_name", "status", "parsed", "persisted"}
        for entry in summary["sources"]:
            present_keys = set(entry.keys())
            self.assertTrue(
                required_source_keys.issubset(present_keys),
                msg=f"source entry missing keys: {required_source_keys - present_keys}",
            )


    def test_remote_rocketship_run_persists_openings(self) -> None:
        """
        Crawl run filtered to Remote Rocketship must persist job openings
        extracted by the remoterocketship parser.
        """
        url_to_html = {
            "https://www.remoterocketship.com": self.fixture_remoterocketship,
        }
        fake_fetch = _make_fake_fetch(url_to_html)
        args = _base_args(
            self.root_dir,
            source_name="Remote Rocketship",
            source_type="job_board",
        )
        stdout_buffer = io.StringIO()
        with patch(
            "app.crawlers.crawl4ai_adapter.Crawl4AIAdapter.fetch_url",
            new=fake_fetch,
        ):
            with redirect_stdout(stdout_buffer):
                exit_code = handle_crawl_run(args)

        self.assertEqual(exit_code, 0)

        summary = json.loads(stdout_buffer.getvalue())
        ok_sources = [s["source_name"] for s in summary["sources"] if s["status"] == "ok"]
        self.assertIn("Remote Rocketship", ok_sources)

        connection = connect_database(self.sqlite_path)
        try:
            company = get_company_by_canonical_name(connection, "acme ai")
            self.assertIsNotNone(company)
            job = get_job_opening_by_company_and_url(
                connection,
                company_id=company.id,
                canonical_url="https://www.remoterocketship.com/fr/entreprise/acme-ai/emplois/ai-engineer-123",
            )
            self.assertIsNotNone(job)
        finally:
            connection.close()

    def test_aijobs_com_run_persists_openings(self) -> None:
        """
        Crawl run filtered to AIJobs.com must persist job openings
        extracted by the aijobs_com parser.
        """
        url_to_html = {
            "https://www.aijobs.com": self.fixture_aijobs_com,
        }
        fake_fetch = _make_fake_fetch(url_to_html)
        args = _base_args(
            self.root_dir,
            source_name="AIJobs.com",
            source_type="job_board",
        )
        stdout_buffer = io.StringIO()
        with patch(
            "app.crawlers.crawl4ai_adapter.Crawl4AIAdapter.fetch_url",
            new=fake_fetch,
        ):
            with redirect_stdout(stdout_buffer):
                exit_code = handle_crawl_run(args)

        self.assertEqual(exit_code, 0)

        summary = json.loads(stdout_buffer.getvalue())
        ok_sources = [s["source_name"] for s in summary["sources"] if s["status"] == "ok"]
        self.assertIn("AIJobs.com", ok_sources)

        connection = connect_database(self.sqlite_path)
        try:
            company = get_company_by_canonical_name(connection, "quantum minds")
            self.assertIsNotNone(company)
            job = get_job_opening_by_company_and_url(
                connection,
                company_id=company.id,
                canonical_url="https://www.aijobs.com/job/789",
            )
            self.assertIsNotNone(job)
        finally:
            connection.close()


if __name__ == "__main__":
    unittest.main(verbosity=2)
