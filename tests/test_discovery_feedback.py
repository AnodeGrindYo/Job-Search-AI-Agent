"""Tests for INIT-0061h — Discovery Feedback Prompt Enrichment.

Validates that yield feedback from previously crawled sources is correctly
incorporated into query generation prompts, creating a learning loop.
"""

from __future__ import annotations

import unittest
from dataclasses import dataclass
from unittest.mock import MagicMock

from app.sources.query_generator import (
    RegistryContext,
    YieldFeedback,
    build_yield_feedback,
    generate_discovery_queries,
    _build_feedback_section,
    _build_query_generation_prompt,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

@dataclass
class _FakeSource:
    root_url: str
    yield_score: float | None = None


def _make_context(**overrides):
    defaults = dict(
        known_domains=("example.com", "jobs.fr"),
        source_types={"job_board": 2},
        total_sources=2,
    )
    defaults.update(overrides)
    return RegistryContext(**defaults)


def _make_feedback(**overrides):
    defaults = dict(
        top_sources=(("bestsite.com", 0.85), ("goodsite.fr", 0.72)),
        low_sources=(("badsite.com", 0.05),),
        gaps=("AI startup boards", "freelance platforms"),
    )
    defaults.update(overrides)
    return YieldFeedback(**defaults)


# ---------------------------------------------------------------------------
# YieldFeedback dataclass
# ---------------------------------------------------------------------------

class TestYieldFeedbackDataclass(unittest.TestCase):

    def test_frozen(self):
        fb = _make_feedback()
        with self.assertRaises(AttributeError):
            fb.gaps = ()

    def test_fields(self):
        fb = _make_feedback()
        self.assertEqual(len(fb.top_sources), 2)
        self.assertEqual(len(fb.low_sources), 1)
        self.assertEqual(len(fb.gaps), 2)


# ---------------------------------------------------------------------------
# _build_feedback_section
# ---------------------------------------------------------------------------

class TestBuildFeedbackSection(unittest.TestCase):

    def test_none_returns_empty(self):
        self.assertEqual(_build_feedback_section(None), "")

    def test_empty_feedback_returns_empty(self):
        fb = YieldFeedback(top_sources=(), low_sources=(), gaps=())
        self.assertEqual(_build_feedback_section(fb), "")

    def test_top_sources_included(self):
        fb = YieldFeedback(
            top_sources=(("bestsite.com", 0.85),),
            low_sources=(),
            gaps=(),
        )
        section = _build_feedback_section(fb)
        self.assertIn("Top-performing", section)
        self.assertIn("bestsite.com", section)
        self.assertIn("85%", section)

    def test_low_sources_included(self):
        fb = YieldFeedback(
            top_sources=(),
            low_sources=(("badsite.com", 0.05),),
            gaps=(),
        )
        section = _build_feedback_section(fb)
        self.assertIn("Low-performing", section)
        self.assertIn("badsite.com", section)
        self.assertIn("AVOID", section)

    def test_gaps_included(self):
        fb = YieldFeedback(
            top_sources=(),
            low_sources=(),
            gaps=("AI startup boards",),
        )
        section = _build_feedback_section(fb)
        self.assertIn("Coverage gaps", section)
        self.assertIn("AI startup boards", section)

    def test_all_sections(self):
        fb = _make_feedback()
        section = _build_feedback_section(fb)
        self.assertIn("Top-performing", section)
        self.assertIn("Low-performing", section)
        self.assertIn("Coverage gaps", section)


# ---------------------------------------------------------------------------
# _build_query_generation_prompt with feedback
# ---------------------------------------------------------------------------

class TestPromptWithFeedback(unittest.TestCase):

    def test_prompt_without_feedback_unchanged(self):
        ctx = _make_context()
        prompt = _build_query_generation_prompt(ctx)
        self.assertIn("example.com", prompt)
        self.assertNotIn("Top-performing", prompt)
        self.assertNotIn("Low-performing", prompt)

    def test_prompt_with_feedback_includes_sections(self):
        ctx = _make_context()
        fb = _make_feedback()
        prompt = _build_query_generation_prompt(ctx, feedback=fb)
        self.assertIn("Top-performing", prompt)
        self.assertIn("bestsite.com", prompt)
        self.assertIn("Low-performing", prompt)
        self.assertIn("badsite.com", prompt)
        self.assertIn("Coverage gaps", prompt)
        self.assertIn("AI startup boards", prompt)

    def test_prompt_with_none_feedback_same_as_without(self):
        ctx = _make_context()
        p1 = _build_query_generation_prompt(ctx)
        p2 = _build_query_generation_prompt(ctx, feedback=None)
        self.assertEqual(p1, p2)


# ---------------------------------------------------------------------------
# build_yield_feedback
# ---------------------------------------------------------------------------

class TestBuildYieldFeedback(unittest.TestCase):

    def test_basic(self):
        sources = [
            _FakeSource("https://good.com/jobs", 0.90),
            _FakeSource("https://mid.fr/carriere", 0.50),
            _FakeSource("https://bad.net/", 0.10),
        ]
        fb = build_yield_feedback(sources)
        self.assertIsInstance(fb, YieldFeedback)
        # Top should be sorted descending
        self.assertEqual(fb.top_sources[0][0], "good.com")
        self.assertEqual(fb.top_sources[0][1], 0.90)

    def test_none_scores_excluded(self):
        sources = [
            _FakeSource("https://a.com", None),
            _FakeSource("https://b.com", 0.5),
        ]
        fb = build_yield_feedback(sources)
        self.assertEqual(len(fb.top_sources), 1)
        self.assertEqual(fb.top_sources[0][0], "b.com")

    def test_empty_sources(self):
        fb = build_yield_feedback([])
        self.assertEqual(fb.top_sources, ())
        self.assertEqual(fb.low_sources, ())

    def test_gaps_passed_through(self):
        fb = build_yield_feedback([], gaps=("niche boards",))
        self.assertEqual(fb.gaps, ("niche boards",))

    def test_top_n_limit(self):
        sources = [_FakeSource(f"https://s{i}.com", float(i) / 10) for i in range(1, 11)]
        fb = build_yield_feedback(sources, top_n=3)
        self.assertEqual(len(fb.top_sources), 3)
        # Best first
        self.assertAlmostEqual(fb.top_sources[0][1], 1.0)

    def test_low_n_limit(self):
        sources = [_FakeSource(f"https://s{i}.com", float(i) / 10) for i in range(1, 11)]
        fb = build_yield_feedback(sources, low_n=2)
        self.assertEqual(len(fb.low_sources), 2)
        # Worst sources (lowest scores at end of sorted-descending list)
        self.assertAlmostEqual(fb.low_sources[-1][1], 0.1)

    def test_no_root_url_excluded(self):
        sources = [_FakeSource("", 0.5), _FakeSource("https://ok.com", 0.8)]
        fb = build_yield_feedback(sources)
        self.assertEqual(len(fb.top_sources), 1)


# ---------------------------------------------------------------------------
# generate_discovery_queries with feedback
# ---------------------------------------------------------------------------

class TestGenerateWithFeedback(unittest.TestCase):

    def test_feedback_reaches_prompt(self):
        """Verify the feedback content is embedded in the prompt sent to LLM."""
        captured = {}

        def fake_generate(prompt, *, model="qwen3:8b"):
            captured["prompt"] = prompt
            return '["q1", "q2"]'

        ctx = _make_context()
        fb = _make_feedback()
        queries = generate_discovery_queries(
            ctx, generate_fn=fake_generate, feedback=fb,
        )
        self.assertIn("Top-performing", captured["prompt"])
        self.assertIn("bestsite.com", captured["prompt"])
        self.assertEqual(queries, ["q1", "q2"])

    def test_no_feedback_still_works(self):
        def fake_generate(prompt, *, model="qwen3:8b"):
            return '["a", "b"]'

        ctx = _make_context()
        queries = generate_discovery_queries(ctx, generate_fn=fake_generate)
        self.assertEqual(queries, ["a", "b"])


# ---------------------------------------------------------------------------
# Integration: build_yield_feedback → generate_discovery_queries
# ---------------------------------------------------------------------------

class TestFeedbackIntegration(unittest.TestCase):

    def test_end_to_end(self):
        """Build feedback from sources, pass to query gen, verify prompt."""
        sources = [
            _FakeSource("https://great.com", 0.95),
            _FakeSource("https://ok.fr", 0.30),
            _FakeSource("https://terrible.net", 0.02),
        ]
        fb = build_yield_feedback(sources, gaps=("AI niche boards",))

        captured = {}

        def fake_generate(prompt, *, model="qwen3:8b"):
            captured["prompt"] = prompt
            return '["query1"]'

        ctx = _make_context()
        generate_discovery_queries(
            ctx, generate_fn=fake_generate, feedback=fb,
        )
        prompt = captured["prompt"]
        self.assertIn("great.com", prompt)
        self.assertIn("terrible.net", prompt)
        self.assertIn("AI niche boards", prompt)


if __name__ == "__main__":
    unittest.main()
