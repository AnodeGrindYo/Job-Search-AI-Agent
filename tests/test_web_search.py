"""Tests for INIT-0061e: Web Search Integration.

All tests use mocked fetch — no live HTTP requests.
"""

from __future__ import annotations

import unittest

from app.sources.web_search import (
    SearchResult,
    WebSearchReport,
    build_duckduckgo_url,
    execute_web_searches,
    parse_duckduckgo_html,
    reformulate_query,
    _extract_real_url,
)


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

SAMPLE_DDG_HTML = """\
<html><body>
<div class="results">
  <div class="result results_links results_links_deep web-result">
    <a class="result__a" href="https://www.remotejobs.com/dev">Remote Developer Jobs</a>
    <a class="result__snippet" href="https://www.remotejobs.com/dev">
      Find remote developer positions worldwide.
    </a>
  </div>
  <div class="result results_links results_links_deep web-result">
    <a class="result__a" href="//duckduckgo.com/l/?uddg=https%3A%2F%2Fjobs.toulouse.fr%2Ftech&rut=abc">
      Toulouse Tech Jobs
    </a>
    <a class="result__snippet" href="//duckduckgo.com/l/?uddg=https%3A%2F%2Fjobs.toulouse.fr%2Ftech&rut=abc">
      Emploi tech dans la région toulousaine.
    </a>
  </div>
  <div class="result results_links results_links_deep web-result">
    <a class="result__a" href="https://www.duckduckgo.com/about">About DDG</a>
  </div>
</div>
</body></html>
"""

EMPTY_DDG_HTML = "<html><body><div class='no-results'>No results</div></body></html>"


# ---------------------------------------------------------------------------
# URL building tests
# ---------------------------------------------------------------------------


class TestBuildDuckDuckGoUrl(unittest.TestCase):
    def test_simple_query(self) -> None:
        url = build_duckduckgo_url("python jobs")
        self.assertIn("html.duckduckgo.com", url)
        self.assertIn("q=python+jobs", url)

    def test_special_characters(self) -> None:
        url = build_duckduckgo_url("développeur IA France")
        self.assertIn("html.duckduckgo.com", url)
        # Should be URL-encoded
        self.assertIn("q=", url)


# ---------------------------------------------------------------------------
# URL extraction tests
# ---------------------------------------------------------------------------


class TestExtractRealUrl(unittest.TestCase):
    def test_direct_url(self) -> None:
        self.assertEqual(
            _extract_real_url("https://example.com/jobs"),
            "https://example.com/jobs",
        )

    def test_ddg_redirect(self) -> None:
        result = _extract_real_url(
            "//duckduckgo.com/l/?uddg=https%3A%2F%2Fexample.com%2Fjobs&rut=abc"
        )
        self.assertEqual(result, "https://example.com/jobs")

    def test_protocol_relative(self) -> None:
        result = _extract_real_url("//example.com/page")
        self.assertEqual(result, "https://example.com/page")

    def test_invalid_url_returns_none(self) -> None:
        self.assertIsNone(_extract_real_url("javascript:void(0)"))

    def test_empty_returns_none(self) -> None:
        self.assertIsNone(_extract_real_url(""))


# ---------------------------------------------------------------------------
# HTML parsing tests
# ---------------------------------------------------------------------------


class TestParseDuckDuckGoHtml(unittest.TestCase):
    def test_extracts_results_from_sample(self) -> None:
        results = parse_duckduckgo_html(SAMPLE_DDG_HTML)
        urls = [r.url for r in results]
        # Should find remotejobs.com and toulouse
        self.assertIn("https://www.remotejobs.com/dev", urls)
        self.assertIn("https://jobs.toulouse.fr/tech", urls)
        # Should NOT include duckduckgo.com
        self.assertTrue(all("duckduckgo.com" not in r.url for r in results))

    def test_extracts_titles(self) -> None:
        results = parse_duckduckgo_html(SAMPLE_DDG_HTML)
        titles = {r.title for r in results}
        self.assertIn("Remote Developer Jobs", titles)

    def test_extracts_snippets(self) -> None:
        results = parse_duckduckgo_html(SAMPLE_DDG_HTML)
        remote_result = [r for r in results if "remotejobs" in r.url][0]
        self.assertIn("remote developer", remote_result.snippet.lower())

    def test_deduplicates_results(self) -> None:
        # Double the HTML to create duplicate results
        doubled = SAMPLE_DDG_HTML + SAMPLE_DDG_HTML
        results = parse_duckduckgo_html(doubled)
        urls = [r.url for r in results]
        self.assertEqual(len(urls), len(set(urls)))

    def test_empty_html(self) -> None:
        results = parse_duckduckgo_html(EMPTY_DDG_HTML)
        self.assertEqual(results, [])

    def test_no_crash_on_malformed(self) -> None:
        results = parse_duckduckgo_html("<html><broken>")
        self.assertEqual(results, [])


# ---------------------------------------------------------------------------
# Full pipeline tests (mocked fetch)
# ---------------------------------------------------------------------------


class TestExecuteWebSearches(unittest.TestCase):
    def test_single_query_mocked(self) -> None:
        def mock_fetch(url: str) -> str | None:
            return SAMPLE_DDG_HTML

        report = execute_web_searches(
            ["python jobs toulouse"],
            fetch_fn=mock_fetch,
            delay_seconds=0,
        )
        self.assertEqual(report.queries_executed, 1)
        self.assertGreater(report.total_results, 0)
        self.assertIsInstance(report.results, tuple)

    def test_multiple_queries_deduplicate(self) -> None:
        def mock_fetch(url: str) -> str | None:
            return SAMPLE_DDG_HTML

        report = execute_web_searches(
            ["query 1", "query 2"],
            fetch_fn=mock_fetch,
            delay_seconds=0,
        )
        self.assertEqual(report.queries_executed, 2)
        # Same HTML returns same URLs — deduplication should keep unique count
        urls = [r.url for r in report.results]
        self.assertEqual(len(urls), len(set(urls)))

    def test_fetch_failure_skipped(self) -> None:
        def mock_fetch(url: str) -> str | None:
            return None

        report = execute_web_searches(
            ["query 1"],
            fetch_fn=mock_fetch,
            delay_seconds=0,
        )
        self.assertEqual(report.queries_executed, 0)
        self.assertEqual(report.total_results, 0)

    def test_max_results_per_query(self) -> None:
        # Build HTML with many results
        results_html = ""
        for i in range(20):
            results_html += (
                f'<a class="result__a" href="https://site{i}.example.com">'
                f"Site {i}</a>\n"
            )
        html = f"<html><body>{results_html}</body></html>"

        def mock_fetch(url: str) -> str | None:
            return html

        report = execute_web_searches(
            ["big query"],
            fetch_fn=mock_fetch,
            delay_seconds=0,
            max_results_per_query=5,
        )
        self.assertLessEqual(report.total_results, 5)

    def test_empty_queries_list(self) -> None:
        def mock_fetch(url: str) -> str | None:
            return SAMPLE_DDG_HTML

        report = execute_web_searches(
            [],
            fetch_fn=mock_fetch,
            delay_seconds=0,
        )
        self.assertEqual(report.queries_executed, 0)
        self.assertEqual(report.total_results, 0)


# ---------------------------------------------------------------------------
# Reformulation tests
# ---------------------------------------------------------------------------


class TestReformulateQuery(unittest.TestCase):
    def test_returns_alternatives(self) -> None:
        def fake_llm(prompt, model="qwen3:8b"):
            return '["alt query one", "alt query two", "alt query three"]'

        result = reformulate_query("original query", generate_fn=fake_llm)
        self.assertEqual(len(result), 3)
        self.assertEqual(result[0], "alt query one")

    def test_returns_empty_without_generate_fn(self) -> None:
        result = reformulate_query("original query")
        self.assertEqual(result, [])

    def test_handles_llm_error_gracefully(self) -> None:
        def bad_llm(prompt, model="qwen3:8b"):
            raise RuntimeError("LLM offline")

        result = reformulate_query("original query", generate_fn=bad_llm)
        self.assertEqual(result, [])

    def test_handles_malformed_json(self) -> None:
        def bad_json_llm(prompt, model="qwen3:8b"):
            return "not json at all"

        result = reformulate_query("original query", generate_fn=bad_json_llm)
        self.assertEqual(result, [])

    def test_strips_thinking_tags(self) -> None:
        def thinking_llm(prompt, model="qwen3:8b"):
            return '<think>reasoning here</think>["a", "b", "c"]'

        result = reformulate_query("original query", generate_fn=thinking_llm)
        self.assertEqual(len(result), 3)

    def test_strips_markdown_code_fence(self) -> None:
        def fenced_llm(prompt, model="qwen3:8b"):
            return '```json\n["a", "b"]\n```'

        result = reformulate_query("original query", generate_fn=fenced_llm)
        self.assertEqual(len(result), 2)

    def test_caps_at_three(self) -> None:
        def verbose_llm(prompt, model="qwen3:8b"):
            return '["a", "b", "c", "d", "e"]'

        result = reformulate_query("original query", generate_fn=verbose_llm)
        self.assertEqual(len(result), 3)


class TestExecuteWebSearchesReformulation(unittest.TestCase):
    def test_reformulation_on_zero_results(self) -> None:
        call_log: list[str] = []

        def mock_search(query: str) -> list[SearchResult]:
            call_log.append(query)
            if query == "original query":
                return []
            return [SearchResult(url="https://found.example.com", title="Found", snippet="yes")]

        def mock_reformulate(failed_query: str) -> list[str]:
            return ["reformulated query"]

        report = execute_web_searches(
            ["original query"],
            search_fn=mock_search,
            reformulate_fn=mock_reformulate,
            delay_seconds=0,
        )
        self.assertEqual(report.reformulations_attempted, 1)
        self.assertEqual(report.reformulations_successful, 1)
        self.assertEqual(report.total_results, 1)
        self.assertIn("original query", call_log)
        self.assertIn("reformulated query", call_log)

    def test_no_reformulation_when_results_exist(self) -> None:
        reformulate_called = False

        def mock_search(query: str) -> list[SearchResult]:
            return [SearchResult(url="https://a.example.com", title="A", snippet="")]

        def mock_reformulate(failed_query: str) -> list[str]:
            nonlocal reformulate_called
            reformulate_called = True
            return ["should not be used"]

        report = execute_web_searches(
            ["good query"],
            search_fn=mock_search,
            reformulate_fn=mock_reformulate,
            delay_seconds=0,
        )
        self.assertFalse(reformulate_called)
        self.assertEqual(report.reformulations_attempted, 0)

    def test_no_reformulation_when_fn_is_none(self) -> None:
        def mock_search(query: str) -> list[SearchResult]:
            return []

        report = execute_web_searches(
            ["query"],
            search_fn=mock_search,
            reformulate_fn=None,
            delay_seconds=0,
        )
        self.assertEqual(report.reformulations_attempted, 0)
        self.assertEqual(report.total_results, 0)

    def test_reformulation_all_alternatives_fail(self) -> None:
        def mock_search(query: str) -> list[SearchResult]:
            return []

        def mock_reformulate(failed_query: str) -> list[str]:
            return ["alt1", "alt2"]

        report = execute_web_searches(
            ["original"],
            search_fn=mock_search,
            reformulate_fn=mock_reformulate,
            delay_seconds=0,
        )
        self.assertEqual(report.reformulations_attempted, 1)
        self.assertEqual(report.reformulations_successful, 0)
        self.assertEqual(report.total_results, 0)

    def test_reformulation_stops_on_first_success(self) -> None:
        searched: list[str] = []

        def mock_search(query: str) -> list[SearchResult]:
            searched.append(query)
            if query == "alt2":
                return [SearchResult(url="https://x.com", title="X", snippet="")]
            return []

        def mock_reformulate(fq: str) -> list[str]:
            return ["alt1", "alt2", "alt3"]

        report = execute_web_searches(
            ["orig"],
            search_fn=mock_search,
            reformulate_fn=mock_reformulate,
            delay_seconds=0,
        )
        self.assertEqual(report.reformulations_successful, 1)
        # alt3 should NOT have been searched since alt2 succeeded
        self.assertNotIn("alt3", searched)

    def test_report_has_reformulation_fields_default(self) -> None:
        def mock_search(query: str) -> list[SearchResult]:
            return [SearchResult(url="https://a.com", title="A", snippet="")]

        report = execute_web_searches(
            ["q"],
            search_fn=mock_search,
            delay_seconds=0,
        )
        self.assertEqual(report.reformulations_attempted, 0)
        self.assertEqual(report.reformulations_successful, 0)


if __name__ == "__main__":
    unittest.main()
