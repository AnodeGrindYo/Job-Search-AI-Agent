"""Tests for the active discovery orchestrator (INIT-0061f)."""

from __future__ import annotations

import unittest
from dataclasses import dataclass
from unittest.mock import MagicMock, patch

from app.sources.active_discovery import (
    ActiveDiscoveryReport,
    DiscoveryCandidate,
    run_active_discovery,
)


# Minimal stand-in for SourceRecord
@dataclass(frozen=True)
class FakeSource:
    root_url: str | None = None
    source_type: str = "job_board"


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _fake_generate_fn(prompt: str, *, model: str = "qwen3:8b") -> str:
    """Return a canned JSON array of queries."""
    return '["toulouse job board", "remote dev France"]'


def _fake_fetch_fn(url: str) -> str | None:
    """Return canned DDG HTML with two results."""
    return (
        '<div class="result">'
        '<a class="result__a" href="https://example-jobs.fr/careers">Example Jobs</a>'
        '<a class="result__snippet" href="https://example-jobs.fr/careers">'
        'Great place for tech jobs</a>'
        '</div>'
        '<div class="result">'
        '<a class="result__a" href="https://toulouse-dev.com">Toulouse Dev</a>'
        '<a class="result__snippet" href="https://toulouse-dev.com">'
        'Developer positions</a>'
        '</div>'
    )


def _make_classification(
    *,
    site_type: str = "job_board",
    relevance_score: float = 0.8,
    geographic_scope: str = "country",
    geographic_focus: str | None = "France",
    resource_focus: str = "multi_profession",
    has_relevant_job_listings: bool = True,
    reasoning: str = "relevant job board",
):
    """Build a mock classification object."""
    from app.sources.llm_classifier import LLMSourceClassification
    return LLMSourceClassification(
        site_type=site_type,
        relevance_score=relevance_score,
        geographic_scope=geographic_scope,
        geographic_focus=geographic_focus,
        resource_focus=resource_focus,
        estimated_volume="medium",
        has_relevant_job_listings=has_relevant_job_listings,
        reasoning=reasoning,
    )


def _fake_classify_fn(url, *, page_content="", link_text="", model="qwen3:8b"):
    """Return a high-relevance classification for any URL."""
    return _make_classification()


# ---------------------------------------------------------------------------
# Test: Full pipeline with mocked dependencies
# ---------------------------------------------------------------------------

class TestRunActiveDiscoveryFullPipeline(unittest.TestCase):
    """Test the full orchestration pipeline with all deps mocked."""

    def test_basic_pipeline_discovers_and_classifies(self):
        sources = [FakeSource(root_url="https://known-site.com")]
        persist_calls = []

        def persist_fn(**kwargs):
            persist_calls.append(kwargs)
            return True  # means "created"

        report = run_active_discovery(
            sources,
            generate_fn=_fake_generate_fn,
            fetch_fn=_fake_fetch_fn,
            classify_fn=_fake_classify_fn,
            persist_fn=persist_fn,
            delay_seconds=0,
            discovery_session_id="session-001",
        )

        self.assertIsInstance(report, ActiveDiscoveryReport)
        self.assertEqual(report.queries_generated, 2)
        self.assertGreater(report.urls_found, 0)
        self.assertGreater(report.urls_classified, 0)
        # Persist should have been called for novel URLs
        self.assertGreater(report.candidates_persisted, 0)
        self.assertGreater(len(persist_calls), 0)
        # Check persist kwargs
        for call in persist_calls:
            self.assertEqual(call["discovery_method"], "llm_web_search")
            self.assertIsNotNone(call["llm_score"])
            self.assertIsNotNone(call["llm_site_type"])
            self.assertEqual(call["discovery_session_id"], "session-001")
        self.assertEqual(report.discovery_session_id, "session-001")

    def test_dry_run_skips_persistence(self):
        sources = [FakeSource(root_url="https://known-site.com")]
        persist_fn = MagicMock()

        report = run_active_discovery(
            sources,
            generate_fn=_fake_generate_fn,
            fetch_fn=_fake_fetch_fn,
            classify_fn=_fake_classify_fn,
            persist_fn=persist_fn,
            delay_seconds=0,
            dry_run=True,
        )

        persist_fn.assert_not_called()
        self.assertEqual(report.candidates_persisted, 0)
        # Candidates should still be reported
        self.assertGreater(len(report.candidates), 0)

    def test_known_domains_filtered_out(self):
        # Mark example-jobs.fr as already known
        sources = [FakeSource(root_url="https://example-jobs.fr")]
        persist_calls = []

        def persist_fn(**kwargs):
            persist_calls.append(kwargs)
            return True

        report = run_active_discovery(
            sources,
            generate_fn=_fake_generate_fn,
            fetch_fn=_fake_fetch_fn,
            classify_fn=_fake_classify_fn,
            persist_fn=persist_fn,
            delay_seconds=0,
        )

        # example-jobs.fr should be filtered out as known domain
        for call in persist_calls:
            self.assertNotIn("example-jobs.fr", call["discovered_url"])


# ---------------------------------------------------------------------------
# Test: Query generation failure
# ---------------------------------------------------------------------------

class TestRunActiveDiscoveryQueryFailure(unittest.TestCase):
    """Test behavior when LLM query generation fails."""

    def test_query_generation_error_returns_empty_report(self):
        def broken_generate(prompt, *, model="qwen3:8b"):
            raise RuntimeError("LLM unavailable")

        report = run_active_discovery(
            [],
            generate_fn=broken_generate,
            fetch_fn=_fake_fetch_fn,
        )

        self.assertEqual(report.queries_generated, 0)
        self.assertEqual(report.urls_found, 0)
        self.assertEqual(report.candidates_persisted, 0)
        self.assertGreater(len(report.errors), 0)
        self.assertIn("Query generation failed", report.errors[0])


# ---------------------------------------------------------------------------
# Test: Classification failure resilience
# ---------------------------------------------------------------------------

class TestRunActiveDiscoveryClassificationFailure(unittest.TestCase):
    """Test that classification errors don't crash the pipeline."""

    def test_classification_error_logged_but_continues(self):
        call_count = {"n": 0}

        def flaky_classify(url, *, page_content="", link_text="", model="qwen3:8b"):
            call_count["n"] += 1
            if call_count["n"] == 1:
                raise RuntimeError("LLM timeout")
            return _make_classification()

        sources = [FakeSource(root_url="https://known-site.com")]
        report = run_active_discovery(
            sources,
            generate_fn=_fake_generate_fn,
            fetch_fn=_fake_fetch_fn,
            classify_fn=flaky_classify,
            delay_seconds=0,
        )

        # Should have at least 1 error from the flaky classify
        self.assertGreater(len(report.errors), 0)
        self.assertIn("Classification failed", report.errors[0])


# ---------------------------------------------------------------------------
# Test: Persist failure resilience
# ---------------------------------------------------------------------------

class TestRunActiveDiscoveryPersistFailure(unittest.TestCase):
    """Test that persistence errors don't crash the pipeline."""

    def test_persist_error_logged_but_continues(self):
        def broken_persist(**kwargs):
            raise RuntimeError("DB locked")

        sources = [FakeSource(root_url="https://known-site.com")]
        report = run_active_discovery(
            sources,
            generate_fn=_fake_generate_fn,
            fetch_fn=_fake_fetch_fn,
            classify_fn=_fake_classify_fn,
            persist_fn=broken_persist,
            delay_seconds=0,
        )

        self.assertGreater(len(report.errors), 0)
        self.assertIn("Persist failed", report.errors[0])
        self.assertEqual(report.candidates_persisted, 0)


# ---------------------------------------------------------------------------
# Test: Relevance filter
# ---------------------------------------------------------------------------

class TestRunActiveDiscoveryRelevanceFilter(unittest.TestCase):
    """Test that min_relevance threshold is applied."""

    def test_low_relevance_candidates_skipped(self):
        def low_score_classify(url, *, page_content="", link_text="", model="qwen3:8b"):
            return _make_classification(relevance_score=0.1)

        persist_calls = []

        def persist_fn(**kwargs):
            persist_calls.append(kwargs)
            return True

        sources = [FakeSource(root_url="https://known-site.com")]
        report = run_active_discovery(
            sources,
            generate_fn=_fake_generate_fn,
            fetch_fn=_fake_fetch_fn,
            classify_fn=low_score_classify,
            persist_fn=persist_fn,
            delay_seconds=0,
            min_relevance=0.5,
        )

        # All candidates below 0.5 should be skipped
        self.assertEqual(report.candidates_persisted, 0)
        self.assertGreater(report.candidates_skipped, 0)
        self.assertEqual(len(persist_calls), 0)


# ---------------------------------------------------------------------------
# Test: Limit queries
# ---------------------------------------------------------------------------

class TestRunActiveDiscoveryLimitQueries(unittest.TestCase):
    """Test that limit_queries caps the number of queries."""

    def test_limit_queries_caps_search(self):
        def many_queries(prompt, *, model="qwen3:8b"):
            return '["q1", "q2", "q3", "q4", "q5"]'

        fetch_count = {"n": 0}

        def counting_fetch(url):
            fetch_count["n"] += 1
            return '<a class="result__a" href="https://newsite.com">New</a>'

        sources = []
        report = run_active_discovery(
            sources,
            generate_fn=many_queries,
            fetch_fn=counting_fetch,
            classify_fn=_fake_classify_fn,
            limit_queries=2,
            delay_seconds=0,
        )

        self.assertEqual(report.queries_generated, 2)
        # Should have searched at most 2 queries
        self.assertLessEqual(report.queries_searched, 2)

    def test_query_seeds_bypass_llm_generation(self):
        generate_fn = MagicMock(side_effect=RuntimeError("should not be called"))
        searched_urls: list[str] = []

        def fetch_fn(url):
            searched_urls.append(url)
            return '<a class="result__a" href="https://profile-site.com/jobs">Profile Site</a>'

        report = run_active_discovery(
            [],
            generate_fn=generate_fn,
            fetch_fn=fetch_fn,
            classify_fn=_fake_classify_fn,
            query_seeds=["profile driven query", "remote python board"],
            delay_seconds=0,
            dry_run=True,
        )

        generate_fn.assert_not_called()
        self.assertEqual(report.queries_generated, 2)
        self.assertGreater(len(searched_urls), 0)


# ---------------------------------------------------------------------------
# Test: Empty sources
# ---------------------------------------------------------------------------

class TestRunActiveDiscoveryEmptySources(unittest.TestCase):
    """Test discovery with no existing sources."""

    def test_empty_registry_still_generates_queries(self):
        report = run_active_discovery(
            [],
            generate_fn=_fake_generate_fn,
            fetch_fn=_fake_fetch_fn,
            classify_fn=_fake_classify_fn,
            delay_seconds=0,
            dry_run=True,
        )

        self.assertEqual(report.queries_generated, 2)
        self.assertGreater(report.urls_found, 0)


# ---------------------------------------------------------------------------
# Test: No persist_fn
# ---------------------------------------------------------------------------

class TestRunActiveDiscoveryNoPersistFn(unittest.TestCase):
    """Test that when persist_fn is None nothing persists."""

    def test_no_persist_fn_acts_like_dry_run(self):
        sources = [FakeSource(root_url="https://known-site.com")]
        report = run_active_discovery(
            sources,
            generate_fn=_fake_generate_fn,
            fetch_fn=_fake_fetch_fn,
            classify_fn=_fake_classify_fn,
            persist_fn=None,
            delay_seconds=0,
        )

        self.assertEqual(report.candidates_persisted, 0)
        self.assertGreater(len(report.candidates), 0)


# ---------------------------------------------------------------------------
# Test: DiscoveryCandidate dataclass
# ---------------------------------------------------------------------------

class TestDiscoveryCandidate(unittest.TestCase):
    """Test the DiscoveryCandidate dataclass."""

    def test_default_persisted_is_false(self):
        c = DiscoveryCandidate(
            url="https://example.com",
            title="Example",
            snippet="a snippet",
            llm_site_type="job_board",
            llm_relevance_score=0.9,
            llm_geographic_scope="country",
            llm_geographic_focus="France",
            llm_resource_focus="multi_profession",
            llm_has_relevant_job_listings=True,
            llm_reasoning="test",
        )
        self.assertFalse(c.persisted)


# ---------------------------------------------------------------------------
# Tests: Post-cycle rescue queries (INIT-0062b)
# ---------------------------------------------------------------------------

def _make_generate_fn_with_rescue(rescue_response='["rescue toulouse dev", "rescue AI france"]'):
    """Return a generate_fn that serves initial queries then rescue queries."""
    call_count = {"n": 0}

    def gen(prompt: str, *, model: str = "qwen3:8b") -> str:
        call_count["n"] += 1
        if "rescue" in prompt.lower() or "gap" in prompt.lower():
            return rescue_response
        return '["toulouse job board", "remote dev France"]'

    return gen


def _rescue_fetch_fn(url: str) -> str | None:
    """Return DDG HTML with different results for initial vs rescue queries."""
    # Rescue queries contain "rescue" in the search URL query string
    if "rescue" in url.lower():
        return (
            '<div class="result">'
            '<a class="result__a" href="https://rescue-site.fr/jobs">Rescue Site</a>'
            '<a class="result__snippet" href="https://rescue-site.fr/jobs">'
            'Found via rescue query</a>'
            '</div>'
        )
    # Initial queries return standard results
    return _fake_fetch_fn(url)


class TestRescueQueries(unittest.TestCase):
    """Test post-cycle rescue query reflection (INIT-0062b)."""

    def test_rescue_queries_generated_and_executed(self):
        """Rescue queries should be generated and searched after initial pass."""
        gen = _make_generate_fn_with_rescue()
        persist_calls = []

        def persist_fn(**kwargs):
            persist_calls.append(kwargs)
            return True

        report = run_active_discovery(
            [FakeSource(root_url="https://known-site.com")],
            generate_fn=gen,
            fetch_fn=_rescue_fetch_fn,
            classify_fn=_fake_classify_fn,
            persist_fn=persist_fn,
            delay_seconds=0,
        )

        self.assertGreater(report.rescue_queries_generated, 0)
        # Rescue URLs should have been found and merged
        self.assertGreater(report.rescue_urls_found, 0)
        # rescue-site.fr should appear in persisted candidates
        rescue_urls = [c["discovered_url"] for c in persist_calls
                       if "rescue-site.fr" in c["discovered_url"]]
        self.assertGreater(len(rescue_urls), 0)

    def test_rescue_report_fields_default_to_zero(self):
        """When no generate_fn, rescue fields should be 0."""
        report = run_active_discovery(
            [],
            generate_fn=None,
            fetch_fn=_fake_fetch_fn,
            classify_fn=_fake_classify_fn,
            delay_seconds=0,
            dry_run=True,
        )
        self.assertEqual(report.rescue_queries_generated, 0)
        self.assertEqual(report.rescue_urls_found, 0)

    def test_rescue_no_duplicates_with_initial_results(self):
        """Rescue should not re-add URLs already found in initial search."""
        def fetch_always_same(url):
            return (
                '<a class="result__a" href="https://example-jobs.fr/careers">'
                'Example Jobs</a>'
            )

        gen = _make_generate_fn_with_rescue()
        report = run_active_discovery(
            [FakeSource(root_url="https://known-site.com")],
            generate_fn=gen,
            fetch_fn=fetch_always_same,
            classify_fn=_fake_classify_fn,
            delay_seconds=0,
            dry_run=True,
        )

        # All results point to the same URL, so rescue should add 0 new
        self.assertEqual(report.rescue_urls_found, 0)

    def test_rescue_failure_does_not_crash_pipeline(self):
        """If rescue query generation fails, pipeline continues."""
        call_count = {"n": 0}

        def gen(prompt, *, model="qwen3:8b"):
            call_count["n"] += 1
            if "rescue" in prompt.lower() or "gap" in prompt.lower():
                raise RuntimeError("LLM overloaded")
            return '["toulouse job board"]'

        report = run_active_discovery(
            [FakeSource(root_url="https://known-site.com")],
            generate_fn=gen,
            fetch_fn=_fake_fetch_fn,
            classify_fn=_fake_classify_fn,
            delay_seconds=0,
            dry_run=True,
        )

        # Pipeline should complete despite rescue failure
        self.assertIsInstance(report, ActiveDiscoveryReport)
        self.assertEqual(report.rescue_queries_generated, 0)
        self.assertGreater(len(report.errors), 0)
        self.assertIn("Rescue query generation failed", report.errors[-1])

    def test_rescue_queries_empty_response(self):
        """If LLM returns empty rescue queries, no crash."""
        gen = _make_generate_fn_with_rescue(rescue_response='[]')
        report = run_active_discovery(
            [FakeSource(root_url="https://known-site.com")],
            generate_fn=gen,
            fetch_fn=_fake_fetch_fn,
            classify_fn=_fake_classify_fn,
            delay_seconds=0,
            dry_run=True,
        )

        self.assertEqual(report.rescue_queries_generated, 0)
        self.assertEqual(report.rescue_urls_found, 0)

    def test_rescue_urls_classified_and_persisted(self):
        """URLs found via rescue queries should be classified and persisted."""
        gen = _make_generate_fn_with_rescue()
        persist_calls = []

        def persist_fn(**kwargs):
            persist_calls.append(kwargs)
            return True

        report = run_active_discovery(
            [FakeSource(root_url="https://known-site.com")],
            generate_fn=gen,
            fetch_fn=_rescue_fetch_fn,
            classify_fn=_fake_classify_fn,
            persist_fn=persist_fn,
            delay_seconds=0,
        )

        # At least some candidates from rescue should be classified
        self.assertGreater(report.urls_classified, 0)
        # All classified candidates should have been offered for persistence
        self.assertGreater(report.candidates_persisted, 0)


class TestSearchSessionSummary(unittest.TestCase):
    """Test the SearchSessionSummary dataclass from query_generator."""

    def test_dataclass_fields(self):
        from app.sources.query_generator import SearchSessionSummary
        s = SearchSessionSummary(
            queries_with_results=("q1",),
            queries_without_results=("q2",),
            site_types_found={"job_board": 3},
            total_novel_urls=5,
            domains_found=("example.com",),
        )
        self.assertEqual(s.queries_with_results, ("q1",))
        self.assertEqual(s.total_novel_urls, 5)


class TestGenerateRescueQueries(unittest.TestCase):
    """Test the generate_rescue_queries function directly."""

    def test_returns_list_of_queries(self):
        from app.sources.query_generator import (
            generate_rescue_queries,
            SearchSessionSummary,
            RegistryContext,
        )

        summary = SearchSessionSummary(
            queries_with_results=("dev jobs toulouse",),
            queries_without_results=("obscure niche query",),
            site_types_found={"job_board": 2},
            total_novel_urls=3,
            domains_found=("example.com",),
        )
        context = RegistryContext(
            known_domains=("known-site.com",),
            source_types={"job_board": 5},
            total_sources=5,
        )

        def gen(prompt, *, model="qwen3:8b"):
            return '["freelance toulouse", "ESN recrutement dev", "startup emploi IA"]'

        result = generate_rescue_queries(
            summary, context, generate_fn=gen, model="qwen3:8b",
        )
        self.assertEqual(len(result), 3)
        self.assertIn("freelance toulouse", result)

    def test_rescue_prompt_contains_session_data(self):
        from app.sources.query_generator import (
            _build_rescue_prompt,
            SearchSessionSummary,
            RegistryContext,
        )

        summary = SearchSessionSummary(
            queries_with_results=("dev jobs toulouse",),
            queries_without_results=("niche query failed",),
            site_types_found={"job_board": 2},
            total_novel_urls=5,
            domains_found=("newsite.com",),
        )
        context = RegistryContext(
            known_domains=("old.com",),
            source_types={"job_board": 3},
            total_sources=3,
        )

        prompt = _build_rescue_prompt(summary, context)
        self.assertIn("dev jobs toulouse", prompt)
        self.assertIn("niche query failed", prompt)
        self.assertIn("newsite.com", prompt)
        self.assertIn("old.com", prompt)
        self.assertIn("rescue", prompt.lower())


# ---------------------------------------------------------------------------
# Yield feedback passthrough
# ---------------------------------------------------------------------------

class TestYieldFeedbackPassthrough(unittest.TestCase):
    """Verify that yield feedback flows from run_active_discovery to the prompt."""

    def test_feedback_reaches_prompt(self):
        from app.sources.query_generator import YieldFeedback

        feedback = YieldFeedback(
            top_sources=(("good-site.com", 0.85),),
            low_sources=(("bad-site.com", 0.05),),
            gaps=("few aggregator sources with yield data",),
        )

        captured_prompts: list[str] = []

        def capturing_generate(prompt, *, model="qwen3:8b"):
            captured_prompts.append(prompt)
            return '["query1", "query2"]'

        report = run_active_discovery(
            [FakeSource(root_url="https://known.com")],
            generate_fn=capturing_generate,
            fetch_fn=lambda url: None,
            classify_fn=_fake_classify_fn,
            delay_seconds=0,
            feedback=feedback,
        )

        self.assertGreater(len(captured_prompts), 0)
        first_prompt = captured_prompts[0]
        self.assertIn("good-site.com", first_prompt)
        self.assertIn("bad-site.com", first_prompt)
        self.assertIn("aggregator", first_prompt)

    def test_none_feedback_works(self):
        """Pipeline works fine without feedback."""
        report = run_active_discovery(
            [FakeSource(root_url="https://known.com")],
            generate_fn=_fake_generate_fn,
            fetch_fn=lambda url: None,
            classify_fn=_fake_classify_fn,
            delay_seconds=0,
            feedback=None,
        )
        self.assertEqual(report.queries_generated, 2)


if __name__ == "__main__":
    unittest.main()
