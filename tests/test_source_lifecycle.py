"""Tests for source empty-crawl lifecycle updates."""
from __future__ import annotations

import os
import shutil
import tempfile
import unittest
from pathlib import Path

from app.config import load_config
from app.crawlers.run_sources import run_crawl_sources
from app.db import bootstrap_from_config, connect_database
from app.db.persistence.sources_registry import create_source, get_source_by_id


def _empty_parser(_html: str) -> list[dict]:
    return []


def _one_job_parser(_html: str) -> list[dict]:
    return [
        {
            "company": "Lifecycle Co",
            "title": "Backend Engineer",
            "location": "Remote",
            "url": "https://lifecycle.example.test/jobs/1",
        }
    ]


class SourceLifecycleTests(unittest.TestCase):
    def setUp(self) -> None:
        self._saved_db = os.environ.pop("FASTJOBCRAWLER_DB_PATH", None)
        self.root_dir = Path(tempfile.mkdtemp(prefix="fjc_test_lifecycle_")).resolve()
        config = load_config(self.root_dir)
        bootstrap_from_config(config)
        self.connection = connect_database(config.database.sqlite_path)

    def tearDown(self) -> None:
        self.connection.close()
        shutil.rmtree(self.root_dir, ignore_errors=True)
        if self._saved_db is not None:
            os.environ["FASTJOBCRAWLER_DB_PATH"] = self._saved_db

    def _create_source(self, *, status: str = "active", source_type: str = "job_board") -> int:
        source = create_source(
            self.connection,
            source_name=f"Lifecycle {status} {source_type}",
            source_type=source_type,
            root_url=f"https://{status}-{source_type}.example.test/jobs",
            access_mode="html",
            parser_name="lifecycle_parser",
            status=status,
        )
        self.connection.commit()
        return source.id

    def test_three_empty_crawls_inactivate_non_seed_source(self) -> None:
        source_id = self._create_source()
        self.connection.execute(
            "UPDATE sources_registry SET consecutive_empty_crawls = 2 WHERE id = ?;",
            (source_id,),
        )
        self.connection.commit()

        result = run_crawl_sources(
            self.connection,
            fetch_fn=lambda _url: "<html></html>",
            source_ids=[source_id],
            parser_lookup=lambda _name: _empty_parser,
        )

        source = get_source_by_id(self.connection, source_id)
        self.assertEqual(source.consecutive_empty_crawls, 3)
        self.assertEqual(source.status, "inactive")
        self.assertTrue(result["sources"][0]["auto_inactivated"])

    def test_successful_crawl_resets_empty_count(self) -> None:
        source_id = self._create_source()
        self.connection.execute(
            "UPDATE sources_registry SET consecutive_empty_crawls = 2 WHERE id = ?;",
            (source_id,),
        )
        self.connection.commit()

        run_crawl_sources(
            self.connection,
            fetch_fn=lambda _url: "<html></html>",
            source_ids=[source_id],
            parser_lookup=lambda _name: _one_job_parser,
        )

        source = get_source_by_id(self.connection, source_id)
        self.assertEqual(source.consecutive_empty_crawls, 0)
        self.assertEqual(source.status, "active")

    def test_seed_source_is_not_inactivated_automatically(self) -> None:
        source_id = self._create_source(status="seed", source_type="job_board")
        self.connection.execute(
            "UPDATE sources_registry SET consecutive_empty_crawls = 2 WHERE id = ?;",
            (source_id,),
        )
        self.connection.commit()

        run_crawl_sources(
            self.connection,
            fetch_fn=lambda _url: "<html></html>",
            source_ids=[source_id],
            parser_lookup=lambda _name: _empty_parser,
        )

        source = get_source_by_id(self.connection, source_id)
        self.assertEqual(source.consecutive_empty_crawls, 3)
        self.assertEqual(source.status, "seed")

    def test_fetch_failure_does_not_count_as_empty_crawl(self) -> None:
        source_id = self._create_source()
        self.connection.execute(
            "UPDATE sources_registry SET consecutive_empty_crawls = 2 WHERE id = ?;",
            (source_id,),
        )
        self.connection.commit()

        result = run_crawl_sources(
            self.connection,
            fetch_fn=lambda _url: None,
            source_ids=[source_id],
            parser_lookup=lambda _name: _empty_parser,
        )

        source = get_source_by_id(self.connection, source_id)
        self.assertEqual(source.consecutive_empty_crawls, 2)
        self.assertEqual(source.status, "active")
        self.assertIsNone(result["sources"][0]["consecutive_empty_crawls"])
        self.assertFalse(result["sources"][0]["auto_inactivated"])


if __name__ == "__main__":
    unittest.main()
