import unittest
import tempfile
import json
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from app.cli.crawl_run import handle_crawl_run
from app.db import connect_database, bootstrap_from_config
from app.config import load_config
from app.db.persistence import get_job_opening_by_company_and_url, get_company_by_canonical_name
from app.sources import SourceRegistryRepository, seed_curated_sources

class TestCrawlRunScoringIntegration(unittest.TestCase):
    def setUp(self):
        self._tmp_dir = tempfile.TemporaryDirectory()
        self.root_dir = Path(self._tmp_dir.name)
        config = load_config(self.root_dir)
        self.sqlite_path = bootstrap_from_config(config)
        connection = connect_database(self.sqlite_path)
        try:
            repository = SourceRegistryRepository(connection)
            seed_curated_sources(repository)
            connection.commit()
            all_sources = list(connection.execute("SELECT id, source_name, source_type FROM sources_registry").fetchall())
        finally:
            connection.close()
        self.fixture_html = "<html><body><div>Python Developer - Toulouse</div></body></html>"

    def tearDown(self):
        self._tmp_dir.cleanup()

    def test_scoring_fields_persisted(self):
        args = SimpleNamespace(
            root_dir=self.root_dir,
            source_id=None,
            source_name="AIJobs.tech",
            source_type="job_board",
            root_url="https://www.aijobs.tech/fr/",
            status=None,
            access_mode="html",
            crawl_priority=None,
            target_scope=None,
        )
        fixture_html = self.fixture_html
        def debug_fetch_url(*a, **kw):
            return {"success": True, "html": fixture_html}
        def debug_parser(html):
            return [{
                "company": "TestCo",
                "title": "Python Developer",
                "location": "Toulouse",
                "url": "https://testco.com/job/1",
                "salary": None,
                "published": "2024-01-01",
            }]
        with patch.object(
            __import__("app.crawlers.crawl4ai_adapter", fromlist=["Crawl4AIAdapter"]).Crawl4AIAdapter,
            "fetch_url",
            debug_fetch_url,
        ):
            with patch("app.cli.crawl_run.get_parser_for_source", return_value=debug_parser):
                handle_crawl_run(args)
        connection = connect_database(self.sqlite_path)
        try:
            company = get_company_by_canonical_name(connection, "testco")
            self.assertIsNotNone(company)
            opening = get_job_opening_by_company_and_url(connection, company_id=company.id, canonical_url="https://testco.com/job/1")
            self.assertIsNotNone(opening)
            self.assertEqual(opening.normalized_title, "Python Developer")
            self.assertEqual(opening.normalized_location, "Toulouse")
            self.assertEqual(opening.remote_type, "onsite")
            self.assertEqual(opening.seniority_hint, None)
            self.assertIsInstance(opening.relevance_score, float)
            self.assertTrue(opening.relevance_score > 0.5)
            self.assertIn("Python developer", json.loads(opening.relevance_reasons))
        finally:
            connection.close()

if __name__ == "__main__":
    unittest.main()
