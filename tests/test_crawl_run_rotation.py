"""Tests for source rotation ordering in run_crawl_sources."""
from __future__ import annotations

import os
import shutil
import tempfile
import unittest
from pathlib import Path

from app.config import load_config
from app.crawlers.run_sources import run_crawl_sources
from app.db import bootstrap_from_config, connect_database
from app.db.persistence.sources_registry import create_source


def _job_parser(html: str) -> list[dict]:
    return [
        {
            "company": f"Company {html}",
            "title": "Python Developer",
            "location": "Toulouse",
            "url": f"https://example.test/jobs/{html}",
        }
    ]


class CrawlRunRotationTests(unittest.TestCase):
    def setUp(self) -> None:
        self._saved_db = os.environ.pop("FASTJOBCRAWLER_DB_PATH", None)
        self.root_dir = Path(tempfile.mkdtemp(prefix="fjc_test_rotation_")).resolve()
        config = load_config(self.root_dir)
        bootstrap_from_config(config)
        self.connection = connect_database(config.database.sqlite_path)

    def tearDown(self) -> None:
        self.connection.close()
        shutil.rmtree(self.root_dir, ignore_errors=True)
        if self._saved_db is not None:
            os.environ["FASTJOBCRAWLER_DB_PATH"] = self._saved_db

    def _create_source(
        self,
        name: str,
        *,
        last_checked_at: str | None = None,
        yield_score: float | None = None,
    ) -> int:
        source = create_source(
            self.connection,
            source_name=name,
            source_type="job_board",
            root_url=f"https://{name.lower()}.example.test/jobs",
            access_mode="html",
            parser_name="test_parser",
            status="active",
            last_checked_at=last_checked_at,
        )
        self.connection.execute(
            "UPDATE sources_registry SET yield_score = ? WHERE id = ?;",
            (yield_score, source.id),
        )
        self.connection.commit()
        return source.id

    def test_never_crawled_sources_are_selected_before_recent_high_yield_sources(self) -> None:
        self._create_source(
            "OldHighYield",
            last_checked_at="2026-05-18T00:00:00+00:00",
            yield_score=1.0,
        )
        never_checked_id = self._create_source("NeverChecked", yield_score=0.0)
        fetched_urls: list[str] = []

        def fetch_fn(url: str) -> str | None:
            fetched_urls.append(url)
            return "never"

        result = run_crawl_sources(
            self.connection,
            fetch_fn=fetch_fn,
            max_sources=1,
            parser_lookup=lambda _name: _job_parser,
        )

        self.assertEqual(result["total_selected"], 1)
        self.assertEqual(fetched_urls, ["https://neverchecked.example.test/jobs"])
        self.assertEqual(result["sources"][0]["source_id"], never_checked_id)

    def test_max_sources_is_applied_after_rotation_sort(self) -> None:
        self._create_source("LowYield", last_checked_at="2026-05-18T00:00:00+00:00", yield_score=0.1)
        high_id = self._create_source("HighYield", last_checked_at="2026-05-18T00:00:00+00:00", yield_score=0.9)
        self._create_source("MidYield", last_checked_at="2026-05-18T00:00:00+00:00", yield_score=0.5)

        result = run_crawl_sources(
            self.connection,
            fetch_fn=lambda _url: "high",
            max_sources=1,
            parser_lookup=lambda _name: _job_parser,
        )

        self.assertEqual(result["total_selected"], 1)
        self.assertEqual(result["sources"][0]["source_id"], high_id)

    def test_sources_with_no_yield_keep_source_id_order_when_all_were_checked(self) -> None:
        first_id = self._create_source("First", last_checked_at="2026-05-18T00:00:00+00:00")
        self._create_source("Second", last_checked_at="2026-05-18T00:00:00+00:00")

        result = run_crawl_sources(
            self.connection,
            fetch_fn=lambda _url: "first",
            max_sources=1,
            parser_lookup=lambda _name: _job_parser,
        )

        self.assertEqual(result["sources"][0]["source_id"], first_id)


if __name__ == "__main__":
    unittest.main()
