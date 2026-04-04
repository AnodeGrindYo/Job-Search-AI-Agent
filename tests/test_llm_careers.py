"""Tests for LLM-based careers page parser and HTML simplification.

All tests are offline — Ollama calls are mocked.
"""
from __future__ import annotations

import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch


class ParseLlmJsonTests(unittest.TestCase):
    """Tests for _parse_llm_json — best-effort JSON extraction from LLM output."""

    def _parse(self, text: str):
        from app.parsers.llm_careers import _parse_llm_json
        return _parse_llm_json(text)

    def test_clean_json_array(self):
        raw = json.dumps([{"title": "Dev Python"}, {"title": "DevOps"}])
        result = self._parse(raw)
        self.assertEqual(len(result), 2)
        self.assertEqual(result[0]["title"], "Dev Python")

    def test_single_dict(self):
        raw = json.dumps({"title": "Dev Java"})
        result = self._parse(raw)
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["title"], "Dev Java")

    def test_json_with_markdown_fences(self):
        raw = "```json\n" + json.dumps([{"title": "Dev"}]) + "\n```"
        result = self._parse(raw)
        self.assertEqual(len(result), 1)

    def test_json_with_thinking_tags(self):
        raw = (
            "<think>I need to extract jobs from this page...</think>\n"
            + json.dumps([{"title": "Backend Engineer"}])
        )
        result = self._parse(raw)
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["title"], "Backend Engineer")

    def test_json_embedded_in_text(self):
        raw = (
            "Here are the jobs I found:\n"
            + json.dumps([{"title": "SRE"}, {"title": "QA"}])
            + "\nThat's all."
        )
        result = self._parse(raw)
        self.assertEqual(len(result), 2)

    def test_empty_array(self):
        result = self._parse("[]")
        self.assertEqual(result, [])

    def test_invalid_json(self):
        result = self._parse("this is not json at all")
        self.assertEqual(result, [])

    def test_malformed_json_partial(self):
        result = self._parse("[{title: bad}]")
        self.assertEqual(result, [])

    def test_filters_non_dict_items(self):
        raw = json.dumps([{"title": "OK"}, "not a dict", 42, {"title": "Also OK"}])
        result = self._parse(raw)
        self.assertEqual(len(result), 2)


class SimplifyHtmlTests(unittest.TestCase):
    """Tests for simplify_html_for_llm — HTML to LLM-friendly text."""

    def _simplify(self, html: str) -> str:
        from app.parsers.llm_careers import simplify_html_for_llm
        return simplify_html_for_llm(html)

    def test_strips_script_and_style(self):
        html = (
            "<html><head><style>body{color:red}</style></head>"
            "<body><script>alert(1)</script><p>Hello</p></body></html>"
        )
        result = self._simplify(html)
        self.assertIn("Hello", result)
        self.assertNotIn("alert", result)
        self.assertNotIn("color:red", result)

    def test_preserves_link_urls(self):
        html = '<a href="https://example.com/jobs/123">Apply here</a>'
        result = self._simplify(html)
        self.assertIn("Apply here", result)
        self.assertIn("https://example.com/jobs/123", result)

    def test_skips_javascript_links(self):
        html = '<a href="javascript:void(0)">Click</a>'
        result = self._simplify(html)
        self.assertIn("Click", result)
        self.assertNotIn("javascript", result)

    def test_block_tags_produce_newlines(self):
        html = "<div>First</div><div>Second</div>"
        result = self._simplify(html)
        self.assertIn("First", result)
        self.assertIn("Second", result)
        # They should be on separate lines
        lines = [l.strip() for l in result.split("\n") if l.strip()]
        first_line = next(i for i, l in enumerate(lines) if "First" in l)
        second_line = next(i for i, l in enumerate(lines) if "Second" in l)
        self.assertNotEqual(first_line, second_line)

    def test_empty_html(self):
        self.assertEqual(self._simplify(""), "")

    def test_plain_text_passthrough(self):
        result = self._simplify("Just plain text")
        self.assertEqual(result, "Just plain text")

    def test_careers_page_structure(self):
        html = """
        <html>
        <head><title>Careers</title><style>.x{}</style></head>
        <body>
          <nav>Menu stuff</nav>
          <div class="job">
            <h2><a href="/jobs/dev-python">Développeur Python</a></h2>
            <p>Toulouse - CDI</p>
          </div>
          <div class="job">
            <h2><a href="/jobs/devops">Ingénieur DevOps</a></h2>
            <p>Remote - CDI</p>
          </div>
          <script>tracking()</script>
        </body>
        </html>
        """
        result = self._simplify(html)
        self.assertIn("Développeur Python", result)
        self.assertIn("/jobs/dev-python", result)
        self.assertIn("Ingénieur DevOps", result)
        self.assertIn("Toulouse", result)
        self.assertNotIn("tracking", result)
        self.assertNotIn(".x{}", result)


class ParseCareersPageTests(unittest.TestCase):
    """Tests for parse_careers_page with mocked Ollama."""

    def _mock_generate(self, return_value: str):
        return patch("app.llm.ollama_client.generate", return_value=return_value)

    def test_basic_extraction(self):
        llm_output = json.dumps([
            {
                "title": "Développeur Python",
                "url": "https://esn.fr/jobs/1",
                "location": "Toulouse",
                "remote": "hybrid",
                "salary": None,
                "published": None,
                "snippet": "Mission en Python/Django",
            },
        ])
        with self._mock_generate(llm_output):
            from app.parsers.llm_careers import parse_careers_page
            result = parse_careers_page("some content", "Mon ESN")

        self.assertEqual(len(result), 1)
        job = result[0]
        self.assertEqual(job["title"], "Développeur Python")
        self.assertEqual(job["company"], "Mon ESN")
        self.assertEqual(job["location"], "Toulouse")
        self.assertEqual(job["url"], "https://esn.fr/jobs/1")

    def test_empty_content_returns_empty(self):
        from app.parsers.llm_careers import parse_careers_page
        result = parse_careers_page("", "SomeCompany")
        self.assertEqual(result, [])

    def test_whitespace_content_returns_empty(self):
        from app.parsers.llm_careers import parse_careers_page
        result = parse_careers_page("   \n  ", "SomeCompany")
        self.assertEqual(result, [])

    def test_ollama_error_returns_empty(self):
        with patch(
            "app.llm.ollama_client.generate",
            side_effect=ConnectionError("Ollama not running"),
        ):
            from app.parsers.llm_careers import parse_careers_page
            result = parse_careers_page("some content", "SomeCompany")

        self.assertEqual(result, [])

    def test_llm_returns_empty_array(self):
        with self._mock_generate("[]"):
            from app.parsers.llm_careers import parse_careers_page
            result = parse_careers_page("page with no jobs", "SomeCompany")

        self.assertEqual(result, [])

    def test_skips_jobs_without_title(self):
        llm_output = json.dumps([
            {"title": "", "url": "https://x.com/1"},
            {"title": "Valid Job", "url": "https://x.com/2"},
        ])
        with self._mock_generate(llm_output):
            from app.parsers.llm_careers import parse_careers_page
            result = parse_careers_page("content", "Corp")

        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["title"], "Valid Job")

    def test_company_name_injected(self):
        llm_output = json.dumps([{"title": "Dev Java"}])
        with self._mock_generate(llm_output):
            from app.parsers.llm_careers import parse_careers_page
            result = parse_careers_page("content", "Capgemini")

        self.assertEqual(result[0]["company"], "Capgemini")

    def test_multiple_jobs(self):
        llm_output = json.dumps([
            {"title": "Dev Python", "location": "Toulouse"},
            {"title": "Dev Java", "location": "Paris"},
            {"title": "DevOps", "location": "Remote"},
        ])
        with self._mock_generate(llm_output):
            from app.parsers.llm_careers import parse_careers_page
            result = parse_careers_page("content", "Sopra")

        self.assertEqual(len(result), 3)
        titles = {j["title"] for j in result}
        self.assertEqual(titles, {"Dev Python", "Dev Java", "DevOps"})

    def test_content_truncation(self):
        """Long content should be truncated before sending to LLM."""
        long_content = "x" * 20_000
        captured_prompt = {}

        def fake_generate(prompt, **kwargs):
            captured_prompt["prompt"] = prompt
            return "[]"

        with patch("app.llm.ollama_client.generate", side_effect=fake_generate):
            from app.parsers.llm_careers import parse_careers_page
            parse_careers_page(long_content, "Corp")

        # The prompt should contain truncated content, not the full 20k
        self.assertIn("[... page truncated ...]", captured_prompt["prompt"])
        self.assertLess(len(captured_prompt["prompt"]), 15_000)

    def test_llm_output_with_thinking_tags(self):
        llm_output = (
            "<think>Let me analyze this careers page...</think>\n"
            + json.dumps([{"title": "Ingénieur Cloud"}])
        )
        with self._mock_generate(llm_output):
            from app.parsers.llm_careers import parse_careers_page
            result = parse_careers_page("content", "OVH")

        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["title"], "Ingénieur Cloud")


class RegistryLlmParseableTests(unittest.TestCase):
    """Tests for is_llm_parseable_source."""

    def test_company_careers_is_parseable(self):
        from app.parsers.registry import is_llm_parseable_source
        self.assertTrue(is_llm_parseable_source("company_careers"))

    def test_job_board_is_not_parseable(self):
        from app.parsers.registry import is_llm_parseable_source
        self.assertFalse(is_llm_parseable_source("job_board"))

    def test_case_insensitive(self):
        from app.parsers.registry import is_llm_parseable_source
        self.assertTrue(is_llm_parseable_source("Company_Careers"))

    def test_empty_string(self):
        from app.parsers.registry import is_llm_parseable_source
        self.assertFalse(is_llm_parseable_source(""))


class RunCrawlSourcesLlmTests(unittest.TestCase):
    """Integration test: run_crawl_sources with LLM extraction enabled."""

    def setUp(self):
        from app.config import load_config
        from app.db import bootstrap_from_config, connect_database

        self.root_dir = Path(tempfile.mkdtemp(prefix="fjc_test_llm_")).resolve()
        self._saved_db_path = os.environ.pop("FASTJOBCRAWLER_DB_PATH", None)
        config = load_config(self.root_dir)
        self.sqlite_path = config.database.sqlite_path
        bootstrap_from_config(config)

    def tearDown(self):
        if self._saved_db_path is not None:
            os.environ["FASTJOBCRAWLER_DB_PATH"] = self._saved_db_path
        elif "FASTJOBCRAWLER_DB_PATH" in os.environ:
            del os.environ["FASTJOBCRAWLER_DB_PATH"]

    def test_llm_extraction_disabled_skips_company_careers(self):
        """With enable_llm_extraction=False, company_careers sources are ignored."""
        from app.crawlers.run_sources import run_crawl_sources
        from app.db import connect_database
        from app.db.persistence.sources_registry import create_source

        conn = connect_database(self.sqlite_path)
        try:
            create_source(
                conn,
                source_name="Capgemini Careers",
                root_url="https://capgemini.com/careers",
                source_type="company_careers",
                access_mode="html",
                status="active",
            )
            conn.commit()

            result = run_crawl_sources(
                conn,
                fetch_fn=lambda url: "<html>jobs</html>",
                enable_llm_extraction=False,
                dry_run=True,
            )
        finally:
            conn.close()

        self.assertEqual(result["total_selected"], 0)

    def test_llm_extraction_enabled_selects_company_careers(self):
        """With enable_llm_extraction=True, company_careers sources are eligible."""
        from app.crawlers.run_sources import run_crawl_sources
        from app.db import connect_database
        from app.db.persistence.sources_registry import create_source

        llm_output = json.dumps([
            {"title": "Dev Python", "location": "Toulouse", "url": "https://cap.com/1"},
        ])

        conn = connect_database(self.sqlite_path)
        try:
            create_source(
                conn,
                source_name="Capgemini Careers",
                root_url="https://capgemini.com/careers",
                source_type="company_careers",
                access_mode="html",
                status="active",
            )
            conn.commit()

            with patch("app.llm.ollama_client.generate", return_value=llm_output):
                result = run_crawl_sources(
                    conn,
                    fetch_fn=lambda url: "<html><p>Dev Python Toulouse</p></html>",
                    enable_llm_extraction=True,
                    dry_run=False,
                )
        finally:
            conn.close()

        self.assertEqual(result["total_selected"], 1)
        self.assertEqual(result["total_crawled"], 1)
        self.assertGreaterEqual(result["total_parsed"], 1)

    def test_llm_extraction_persists_opening(self):
        """LLM-extracted job gets persisted to job_openings table."""
        from app.crawlers.run_sources import run_crawl_sources
        from app.db import connect_database
        from app.db.persistence.sources_registry import create_source

        llm_output = json.dumps([
            {
                "title": "Développeur Java",
                "location": "Toulouse",
                "url": "https://sopra.com/jobs/java",
                "remote": "hybrid",
                "salary": None,
                "published": None,
                "snippet": "Mission Java/Spring",
            },
        ])

        conn = connect_database(self.sqlite_path)
        try:
            create_source(
                conn,
                source_name="Sopra Steria Careers",
                root_url="https://sopra.com/careers",
                source_type="company_careers",
                access_mode="html",
                status="active",
            )
            conn.commit()

            with patch("app.llm.ollama_client.generate", return_value=llm_output):
                result = run_crawl_sources(
                    conn,
                    fetch_fn=lambda url: "<html><p>Développeur Java</p></html>",
                    enable_llm_extraction=True,
                    dry_run=False,
                )

            self.assertEqual(result["total_persisted"], 1)

            # Verify the opening was actually written
            row = conn.execute(
                "SELECT raw_title, canonical_url FROM job_openings "
                "WHERE canonical_url = ?",
                ("https://sopra.com/jobs/java",),
            ).fetchone()
            self.assertIsNotNone(row)
            self.assertEqual(row[0], "Développeur Java")
        finally:
            conn.close()

    def test_llm_fetch_failure_graceful(self):
        """If fetch returns None for an LLM source, it's recorded as fetch_failed."""
        from app.crawlers.run_sources import run_crawl_sources
        from app.db import connect_database
        from app.db.persistence.sources_registry import create_source

        conn = connect_database(self.sqlite_path)
        try:
            create_source(
                conn,
                source_name="MyESN Careers",
                root_url="https://myesn.com/careers",
                source_type="company_careers",
                access_mode="html",
                status="active",
            )
            conn.commit()

            result = run_crawl_sources(
                conn,
                fetch_fn=lambda url: None,
                enable_llm_extraction=True,
                dry_run=False,
            )
        finally:
            conn.close()

        self.assertEqual(result["total_selected"], 1)
        self.assertEqual(result["total_failed"], 1)
        self.assertEqual(result["sources"][0]["status"], "fetch_failed")

    def test_llm_extraction_coexists_with_css_parsers(self):
        """CSS-parsed sources and LLM sources can coexist in the same run."""
        from app.crawlers.run_sources import run_crawl_sources
        from app.db import connect_database
        from app.db.persistence.sources_registry import create_source
        from app.sources import SourceRegistryRepository, seed_curated_sources

        llm_output = json.dumps([
            {"title": "DevOps Engineer", "url": "https://esn.fr/devops"},
        ])

        conn = connect_database(self.sqlite_path)
        try:
            # Seed job-board sources (CSS parsers)
            repository = SourceRegistryRepository(conn)
            seed_curated_sources(repository)

            # Add a company_careers source (LLM parser)
            create_source(
                conn,
                source_name="French ESN Careers",
                root_url="https://esn.fr/careers",
                source_type="company_careers",
                access_mode="html",
                status="active",
            )
            conn.commit()

            with patch("app.llm.ollama_client.generate", return_value=llm_output):
                result = run_crawl_sources(
                    conn,
                    fetch_fn=lambda url: "<html><p>DevOps</p></html>",
                    enable_llm_extraction=True,
                    dry_run=True,
                )
        finally:
            conn.close()

        # Both CSS and LLM sources should be selected
        self.assertGreater(result["total_selected"], 1)


if __name__ == "__main__":
    unittest.main()
