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
    geography: str = "france",
    job_domain: str = "tech",
    has_developer_jobs: bool = True,
    reasoning: str = "relevant job board",
):
    """Build a mock classification object."""
    from app.sources.llm_classifier import LLMSourceClassification
    return LLMSourceClassification(
        site_type=site_type,
        relevance_score=relevance_score,
        geography=geography,
        job_domain=job_domain,
        estimated_volume="medium",
        has_developer_jobs=has_developer_jobs,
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
            llm_geography="france",
            llm_job_domain="tech",
            llm_has_developer_jobs=True,
            llm_reasoning="test",
        )
        self.assertFalse(c.persisted)


if __name__ == "__main__":
    unittest.main()
