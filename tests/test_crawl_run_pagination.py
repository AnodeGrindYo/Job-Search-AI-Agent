"""Tests for bounded crawl pagination in run_crawl_sources."""

from __future__ import annotations

import os
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from app.config import load_config
from app.crawlers.run_sources import run_crawl_sources
from app.db import bootstrap_from_config, connect_database
from app.db.persistence.sources_registry import create_source


def _jobs_for_html(html: str) -> list[dict]:
    page_marker = html.strip() or "page-unknown"
    return [
        {
            "company": f"Company {page_marker}",
            "title": f"Python Developer {page_marker}",
            "location": "Toulouse",
            "url": f"https://example.test/jobs/{page_marker}",
            "published": "2026-05-18",
        }
    ]


def _two_jobs_for_html(html: str) -> list[dict]:
    page_marker = html.strip() or "page-unknown"
    return [
        {
            "company": f"Company {page_marker} A",
            "title": f"Python Developer {page_marker} A",
            "location": "Toulouse",
            "url": f"https://example.test/jobs/{page_marker}-a",
        },
        {
            "company": f"Company {page_marker} B",
            "title": f"Python Developer {page_marker} B",
            "location": "Toulouse",
            "url": f"https://example.test/jobs/{page_marker}-b",
        },
    ]


class CrawlRunPaginationTests(unittest.TestCase):
    def setUp(self) -> None:
        self._saved_db = os.environ.pop("FASTJOBCRAWLER_DB_PATH", None)
        self.root_dir = Path(tempfile.mkdtemp(prefix="fjc_test_crawl_pages_")).resolve()
        config = load_config(self.root_dir)
        bootstrap_from_config(config)
        self.connection = connect_database(config.database.sqlite_path)

    def tearDown(self) -> None:
        self.connection.close()
        shutil.rmtree(self.root_dir, ignore_errors=True)
        if self._saved_db is not None:
            os.environ["FASTJOBCRAWLER_DB_PATH"] = self._saved_db

    def _seed_source(self, root_url: str) -> int:
        source = create_source(
            self.connection,
            source_name="Paged Jobs",
            source_type="job_board",
            root_url=root_url,
            access_mode="html",
            parser_name="paged_jobs",
            status="active",
        )
        self.connection.commit()
        return source.id

    def test_numbered_pages_fetches_bounded_urls_and_persists_all_jobs(self) -> None:
        source_id = self._seed_source("https://example.test/search?page=1&sort=date")
        fetched_urls: list[str] = []

        def fetch_fn(url: str) -> str | None:
            fetched_urls.append(url)
            return f"page-{len(fetched_urls)}"

        with patch("app.parsers.registry.get_parser_for_source", return_value=_jobs_for_html):
            result = run_crawl_sources(
                self.connection,
                fetch_fn=fetch_fn,
                source_ids=[source_id],
                page_limit=3,
            )

        self.assertEqual(
            fetched_urls,
            [
                "https://example.test/search?page=1&sort=date",
                "https://example.test/search?page=2&sort=date",
                "https://example.test/search?page=3&sort=date",
            ],
        )
        self.assertEqual(result["total_crawled"], 3)
        self.assertEqual(result["total_parsed"], 3)
        self.assertEqual(result["total_persisted"], 3)
        self.assertEqual(result["sources"][0]["pages_attempted"], 3)
        self.assertEqual(result["sources"][0]["pages_succeeded"], 3)
        self.assertEqual(result["sources"][0]["pages_failed"], 0)

    def test_links_per_page_limit_caps_parsed_jobs_per_page(self) -> None:
        source_id = self._seed_source("https://example.test/search?page=1")

        def fetch_fn(url: str) -> str | None:
            if "page=2" in url:
                return "page-2"
            return "page-1"

        with patch("app.parsers.registry.get_parser_for_source", return_value=_two_jobs_for_html):
            result = run_crawl_sources(
                self.connection,
                fetch_fn=fetch_fn,
                source_ids=[source_id],
                page_limit=2,
                links_per_page_limit=1,
            )

        self.assertEqual(result["total_crawled"], 2)
        self.assertEqual(result["total_parsed"], 2)
        self.assertEqual(result["total_persisted"], 2)

    def test_page_fetch_failure_is_audited_without_aborting_source(self) -> None:
        source_id = self._seed_source("https://example.test/search?page=1")

        def fetch_fn(url: str) -> str | None:
            if "page=2" in url:
                return None
            return "page-1"

        with patch("app.parsers.registry.get_parser_for_source", return_value=_jobs_for_html):
            result = run_crawl_sources(
                self.connection,
                fetch_fn=fetch_fn,
                source_ids=[source_id],
                page_limit=2,
            )

        source_summary = result["sources"][0]
        self.assertEqual(source_summary["status"], "partial")
        self.assertEqual(source_summary["pages_attempted"], 2)
        self.assertEqual(source_summary["pages_succeeded"], 1)
        self.assertEqual(source_summary["pages_failed"], 1)
        self.assertIn("fetch_failed: https://example.test/search?page=2", source_summary["errors"])
        self.assertEqual(result["total_persisted"], 1)

    def test_unknown_pagination_keeps_single_page_behavior_even_with_page_limit(self) -> None:
        source_id = self._seed_source("https://example.test/jobs")
        fetched_urls: list[str] = []

        def fetch_fn(url: str) -> str | None:
            fetched_urls.append(url)
            return "page-1"

        with patch("app.parsers.registry.get_parser_for_source", return_value=_jobs_for_html):
            result = run_crawl_sources(
                self.connection,
                fetch_fn=fetch_fn,
                source_ids=[source_id],
                page_limit=3,
            )

        self.assertEqual(fetched_urls, ["https://example.test/jobs"])
        self.assertEqual(result["total_crawled"], 1)
        self.assertEqual(result["sources"][0]["pages_attempted"], 1)


if __name__ == "__main__":
    unittest.main()
