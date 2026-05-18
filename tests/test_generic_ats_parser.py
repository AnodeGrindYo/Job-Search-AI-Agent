"""Tests for the generic ATS/careers page parser.

Validates heuristic extraction, graceful handling of edge cases, and the
full public API (parse_generic_ats and parse_generic_ats_full).
"""
from __future__ import annotations

import unittest

from app.parsers.generic_ats_parser import (
    parse_generic_ats,
    parse_generic_ats_full,
)


class TestParseGenericAtsBasic(unittest.TestCase):

    def test_returns_error_on_empty_html(self):
        results = parse_generic_ats("")
        self.assertEqual(results, [])
        full = parse_generic_ats_full("")
        self.assertIsNotNone(full.reason)
        self.assertIn("empty", full.reason.lower())

    def test_returns_error_on_whitespace_only(self):
        full = parse_generic_ats_full("   \n\t  ")
        self.assertIsNotNone(full.reason)

    def test_does_not_crash_on_malformed_html(self):
        malformed = "<div><<< broken & tags > unclosed"
        try:
            result = parse_generic_ats(malformed)
            self.assertIsInstance(result, list)
        except Exception as exc:
            self.fail(f"parse_generic_ats raised {exc} on malformed HTML")

    def test_returns_empty_list_when_no_jobs_found(self):
        html = "<html><body><p>No jobs here. We are not hiring.</p></body></html>"
        result = parse_generic_ats(html)
        self.assertIsInstance(result, list)
        full = parse_generic_ats_full(html)
        self.assertIsNotNone(full.reason)

    def test_reason_is_none_when_jobs_found(self):
        html = """
        <html><body>
          <div class="opening">
            <h3>Backend Engineer</h3>
            <a href="/jobs/backend-123">Apply</a>
            <span class="location">Toulouse</span>
          </div>
        </body></html>
        """
        full = parse_generic_ats_full(html)
        self.assertGreater(len(full.jobs), 0)
        self.assertIsNone(full.reason)


class TestParseGenericAtsStructuredSelectors(unittest.TestCase):
    """Tests for structured-container CSS selector extraction."""

    def _make_html_greenhouse(self, jobs: list[tuple[str, str, str]]) -> str:
        """Create a minimal Greenhouse-style board HTML."""
        items = "\n".join(
            f'<div class="opening"><a href="{url}"><span class="job-title">{title}</span></a>'
            f'<span class="location">{loc}</span></div>'
            for title, url, loc in jobs
        )
        return f"<html><body><div id='app_body'>{items}</div></body></html>"

    def test_extracts_jobs_from_greenhouse_style_page(self):
        html = self._make_html_greenhouse([
            ("Backend Engineer", "/jobs/backend-456", "Toulouse"),
            ("Data Scientist", "/jobs/data-scientist-789", "Remote"),
        ])
        results = parse_generic_ats(html)
        self.assertGreaterEqual(len(results), 2)
        titles = [r["title"] for r in results]
        urls = [r["url"] for r in results]
        self.assertTrue(any("Backend" in t for t in titles))
        self.assertTrue(any("Data" in t for t in titles))
        self.assertTrue(any("/jobs/backend" in u for u in urls))

    def test_extracts_location_when_present(self):
        html = self._make_html_greenhouse([
            ("DevOps Engineer", "/jobs/devops-101", "Paris"),
        ])
        results = parse_generic_ats(html)
        self.assertGreater(len(results), 0)
        location = results[0].get("location")
        self.assertEqual(location, "Paris")

    def test_extracts_lever_style_page(self):
        html = """
        <html><body>
          <div class="posting">
            <h5>Machine Learning Engineer</h5>
            <a href="https://jobs.lever.co/acme/ml-engineer-001">Apply</a>
            <span class="location">Toulouse, France</span>
          </div>
          <div class="posting">
            <h5>Frontend Developer</h5>
            <a href="https://jobs.lever.co/acme/frontend-002">Apply</a>
            <span class="location">Full Remote</span>
          </div>
        </body></html>
        """
        results = parse_generic_ats(html)
        self.assertGreaterEqual(len(results), 2)

    def test_no_duplicate_urls(self):
        html = """
        <html><body>
          <div class="posting"><h5>Engineer</h5><a href="/jobs/eng-1">Apply</a></div>
          <div class="posting"><h5>Engineer</h5><a href="/jobs/eng-1">Apply</a></div>
        </body></html>
        """
        results = parse_generic_ats(html)
        urls = [r["url"] for r in results]
        self.assertEqual(len(urls), len(set(urls)))


class TestParseGenericAtsLinkFallback(unittest.TestCase):
    """Tests for the anchor-tag heuristic fallback."""

    def test_fallback_detects_career_links_by_href(self):
        html = """
        <html><body>
          <p>
            <a href="/careers/senior-python-developer">Senior Python Developer</a>
            <a href="/careers/product-manager">Product Manager</a>
          </p>
        </body></html>
        """
        results = parse_generic_ats(html)
        self.assertGreaterEqual(len(results), 2)
        titles = [r["title"] for r in results]
        self.assertTrue(any("Python" in t for t in titles))

    def test_fallback_detects_job_keyword_text(self):
        html = """
        <html><body>
          <ul>
            <li><a href="/open-positions/42">Senior Backend Engineer</a></li>
            <li><a href="/open-positions/43">Data Analyst</a></li>
          </ul>
        </body></html>
        """
        results = parse_generic_ats(html)
        titles = [r["title"] for r in results]
        self.assertTrue(
            any("Engineer" in t or "Analyst" in t for t in titles),
            f"No expected titles found in: {titles}",
        )

    def test_fallback_ignores_short_anchor_text(self):
        html = """
        <html><body>
          <a href="/careers/abc">Go</a>
        </body></html>
        """
        results = parse_generic_ats(html)
        # "Go" is 2 chars — shorter than the minimum 3 threshold in fallback
        titles = [r["title"] for r in results]
        self.assertFalse(any(t == "Go" for t in titles))


class TestParseGenericAtsUrlResolution(unittest.TestCase):
    """Tests for relative URL resolution."""

    def test_relative_urls_resolved_with_source_url(self):
        html = """
        <html><body>
          <div class="opening">
            <h3>DevOps Engineer</h3>
            <a href="/jobs/devops-55">See role</a>
          </div>
        </body></html>
        """
        results = parse_generic_ats_full(html, source_url="https://company.com").jobs
        self.assertGreater(len(results), 0)
        url = results[0]["url"]
        self.assertTrue(url.startswith("https://company.com"), url)

    def test_absolute_urls_preserved(self):
        html = """
        <html><body>
          <div class="opening">
            <h3>ML Scientist</h3>
            <a href="https://external.ats.io/company/job/ml-scientist-99">Apply</a>
          </div>
        </body></html>
        """
        results = parse_generic_ats(html)
        self.assertGreater(len(results), 0)
        url = results[0]["url"]
        self.assertEqual(url, "https://external.ats.io/company/job/ml-scientist-99")


class TestParseGenericAtsParserRegistry(unittest.TestCase):
    """Verify that generic_ats_parser is registered and resolvable via parser_name."""

    def test_registry_resolves_by_parser_name(self):
        from app.parsers.registry import get_parser_for_source, parse_generic_ats as _registered
        # Resolve via parser_name kwarg (used for promoted sources)
        fn = get_parser_for_source("unknown-source-name", parser_name="generic_ats_parser")
        self.assertIsNotNone(fn)

    def test_registry_returns_none_for_unknown_source_and_no_parser_name(self):
        from app.parsers.registry import get_parser_for_source
        fn = get_parser_for_source("totally-unknown-source-xyz")
        self.assertIsNone(fn)

    def test_registry_direct_key_generic_ats_parser(self):
        from app.parsers.registry import get_parser_for_source
        fn = get_parser_for_source("generic_ats_parser")
        self.assertIsNotNone(fn)


if __name__ == "__main__":
    unittest.main()
