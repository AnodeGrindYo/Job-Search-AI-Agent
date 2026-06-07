"""Tests for the LLM source classifier module.

All tests use mocked Ollama responses — no live LLM calls.
"""
from __future__ import annotations

import json
import logging
import unittest
from unittest.mock import patch

from app.sources.llm_classifier import (
    LLMSourceClassification,
    MAX_CONTENT_CHARS,
    _fallback_classification,
    _parse_classification_response,
    classify_source_with_llm,
)


class TestParseClassificationResponse(unittest.TestCase):
    """Tests for _parse_classification_response."""

    def test_valid_json(self):
        raw = json.dumps({
            "site_type": "job_board",
            "relevance_score": 0.85,
            "geography": "france",
            "job_domain": "tech",
            "estimated_volume": "high",
            "has_developer_jobs": True,
            "reasoning": "Active French job board with many tech listings",
        })
        result = _parse_classification_response(raw)
        self.assertEqual(result.site_type, "job_board")
        self.assertAlmostEqual(result.relevance_score, 0.85)
        self.assertEqual(result.geography, "france")
        self.assertEqual(result.job_domain, "tech")
        self.assertEqual(result.estimated_volume, "high")
        self.assertTrue(result.has_developer_jobs)
        self.assertIn("French job board", result.reasoning)

    def test_markdown_fenced_json(self):
        raw = "```json\n" + json.dumps({
            "site_type": "aggregator",
            "relevance_score": 0.6,
            "geography": "global",
            "job_domain": "general",
            "estimated_volume": "medium",
            "has_developer_jobs": False,
            "reasoning": "Generic aggregator",
        }) + "\n```"
        result = _parse_classification_response(raw)
        self.assertEqual(result.site_type, "aggregator")
        self.assertAlmostEqual(result.relevance_score, 0.6)

    def test_unknown_site_type_defaults_to_unrelated(self):
        raw = json.dumps({
            "site_type": "blog",
            "relevance_score": 0.3,
            "geography": "france",
            "job_domain": "tech",
            "estimated_volume": "low",
            "has_developer_jobs": False,
            "reasoning": "Not a known type",
        })
        result = _parse_classification_response(raw)
        self.assertEqual(result.site_type, "unrelated")

    def test_relevance_score_clamped(self):
        raw = json.dumps({
            "site_type": "job_board",
            "relevance_score": 1.5,
            "geography": "europe",
            "job_domain": "ai_ml",
            "estimated_volume": "high",
            "has_developer_jobs": True,
            "reasoning": "Clamped",
        })
        result = _parse_classification_response(raw)
        self.assertAlmostEqual(result.relevance_score, 1.0)

    def test_negative_relevance_score_clamped(self):
        raw = json.dumps({
            "site_type": "job_board",
            "relevance_score": -0.5,
            "geography": "france",
            "job_domain": "tech",
            "estimated_volume": "low",
            "has_developer_jobs": False,
            "reasoning": "Negative",
        })
        result = _parse_classification_response(raw)
        self.assertAlmostEqual(result.relevance_score, 0.0)

    def test_missing_fields_use_defaults(self):
        raw = json.dumps({"site_type": "company_careers"})
        result = _parse_classification_response(raw)
        self.assertEqual(result.site_type, "company_careers")
        self.assertAlmostEqual(result.relevance_score, 0.0)
        self.assertEqual(result.geography, "other")
        self.assertEqual(result.job_domain, "general")
        self.assertEqual(result.estimated_volume, "unknown")
        self.assertFalse(result.has_developer_jobs)

    def test_invalid_geography_defaults_to_other(self):
        raw = json.dumps({
            "site_type": "job_board",
            "relevance_score": 0.5,
            "geography": "mars",
            "job_domain": "tech",
            "estimated_volume": "medium",
            "has_developer_jobs": True,
            "reasoning": "Out of this world",
        })
        result = _parse_classification_response(raw)
        self.assertEqual(result.geography, "other")

    def test_invalid_volume_defaults_to_unknown(self):
        raw = json.dumps({
            "site_type": "job_board",
            "relevance_score": 0.7,
            "geography": "france",
            "job_domain": "tech",
            "estimated_volume": "enormous",
            "has_developer_jobs": True,
            "reasoning": "Big",
        })
        result = _parse_classification_response(raw)
        self.assertEqual(result.estimated_volume, "unknown")

    def test_non_numeric_relevance_defaults_to_zero(self):
        raw = json.dumps({
            "site_type": "job_board",
            "relevance_score": "very high",
            "geography": "france",
            "job_domain": "tech",
            "estimated_volume": "high",
            "has_developer_jobs": True,
            "reasoning": "Bad score",
        })
        result = _parse_classification_response(raw)
        self.assertAlmostEqual(result.relevance_score, 0.0)

    def test_invalid_json_raises(self):
        with self.assertRaises(json.JSONDecodeError):
            _parse_classification_response("not json at all")

    def test_staffing_agency_type(self):
        raw = json.dumps({
            "site_type": "staffing_agency",
            "relevance_score": 0.7,
            "geography": "toulouse",
            "job_domain": "tech",
            "estimated_volume": "medium",
            "has_developer_jobs": True,
            "reasoning": "Local ESN in Toulouse",
        })
        result = _parse_classification_response(raw)
        self.assertEqual(result.site_type, "staffing_agency")
        self.assertEqual(result.geography, "toulouse")


class TestFallbackClassification(unittest.TestCase):
    def test_fallback_is_conservative(self):
        result = _fallback_classification("https://example.com")
        self.assertEqual(result.site_type, "unrelated")
        self.assertAlmostEqual(result.relevance_score, 0.0)
        self.assertFalse(result.has_developer_jobs)
        self.assertIn("fallback", result.reasoning)


class TestClassifySourceWithLLM(unittest.TestCase):
    """Integration tests using mocked Ollama generate()."""

    def setUp(self):
        logging.disable(logging.CRITICAL)

    def tearDown(self):
        logging.disable(logging.NOTSET)

    @patch("app.sources.llm_classifier.generate")
    def test_successful_classification(self, mock_generate):
        mock_generate.return_value = json.dumps({
            "site_type": "job_board",
            "relevance_score": 0.9,
            "geography": "france",
            "job_domain": "tech",
            "estimated_volume": "high",
            "has_developer_jobs": True,
            "reasoning": "Major French tech job board",
        })
        result = classify_source_with_llm(
            "https://www.welcometothejungle.com",
            page_content="<html>Welcome to the Jungle - emplois tech...</html>",
            link_text="Welcome to the Jungle",
        )
        self.assertEqual(result.site_type, "job_board")
        self.assertAlmostEqual(result.relevance_score, 0.9)
        self.assertTrue(result.has_developer_jobs)
        mock_generate.assert_called_once()

    @patch("app.sources.llm_classifier.generate")
    def test_llm_returns_invalid_json_uses_fallback(self, mock_generate):
        mock_generate.return_value = "I don't know what this is"
        result = classify_source_with_llm("https://example.com")
        self.assertEqual(result.site_type, "unrelated")
        self.assertAlmostEqual(result.relevance_score, 0.0)

    @patch("app.sources.llm_classifier.generate")
    def test_llm_raises_exception_uses_fallback(self, mock_generate):
        mock_generate.side_effect = ConnectionError("Ollama not running")
        result = classify_source_with_llm("https://example.com")
        self.assertEqual(result.site_type, "unrelated")
        self.assertAlmostEqual(result.relevance_score, 0.0)
        self.assertIn("fallback", result.reasoning)

    @patch("app.sources.llm_classifier.generate")
    def test_content_truncation(self, mock_generate):
        mock_generate.return_value = json.dumps({
            "site_type": "company_careers",
            "relevance_score": 0.5,
            "geography": "europe",
            "job_domain": "tech",
            "estimated_volume": "low",
            "has_developer_jobs": True,
            "reasoning": "Small careers page",
        })
        long_content = "x" * 10000
        classify_source_with_llm(
            "https://example.com/careers",
            page_content=long_content,
        )
        call_args = mock_generate.call_args
        prompt = call_args[0][0]
        # The content in the prompt should be truncated
        self.assertNotIn("x" * 10000, prompt)
        self.assertIn("x" * 100, prompt)  # some x's present

    @patch("app.sources.llm_classifier.generate")
    def test_empty_content(self, mock_generate):
        mock_generate.return_value = json.dumps({
            "site_type": "unrelated",
            "relevance_score": 0.1,
            "geography": "other",
            "job_domain": "general",
            "estimated_volume": "unknown",
            "has_developer_jobs": False,
            "reasoning": "No content to analyze",
        })
        result = classify_source_with_llm("https://example.com")
        self.assertEqual(result.site_type, "unrelated")
        call_args = mock_generate.call_args
        prompt = call_args[0][0]
        self.assertIn("(no content available)", prompt)

    @patch("app.sources.llm_classifier.generate")
    def test_model_parameter_passed(self, mock_generate):
        mock_generate.return_value = json.dumps({
            "site_type": "job_board",
            "relevance_score": 0.5,
            "geography": "global",
            "job_domain": "general",
            "estimated_volume": "medium",
            "has_developer_jobs": False,
            "reasoning": "Generic board",
        })
        classify_source_with_llm(
            "https://example.com",
            model="nemotron",
        )
        call_kwargs = mock_generate.call_args[1]
        self.assertEqual(call_kwargs["model"], "nemotron")

    @patch("app.sources.llm_classifier.generate")
    def test_prompt_does_not_encode_tech_toulouse_bias(self, mock_generate):
        """The classification prompt must not steer the LLM toward a
        developer/AI/Toulouse framing — active discovery must classify sites
        for any profession, sector, or geography (INIT-0154-D)."""
        mock_generate.return_value = json.dumps({
            "site_type": "job_board",
            "relevance_score": 0.5,
            "geography": "global",
            "job_domain": "general",
            "estimated_volume": "medium",
            "has_developer_jobs": False,
            "reasoning": "Generic board",
        })
        classify_source_with_llm("https://example.com")
        prompt = mock_generate.call_args[0][0]
        lowered = prompt.casefold()
        self.assertNotIn("dev/ai job search", lowered)
        self.assertNotIn("developer/ai/tech jobs", lowered)
        self.assertNotIn("especially in toulouse", lowered)
        self.assertIn("any profession", lowered)

    @patch("app.sources.llm_classifier.generate")
    def test_classification_is_frozen_dataclass(self, mock_generate):
        mock_generate.return_value = json.dumps({
            "site_type": "job_board",
            "relevance_score": 0.8,
            "geography": "france",
            "job_domain": "tech",
            "estimated_volume": "high",
            "has_developer_jobs": True,
            "reasoning": "Test",
        })
        result = classify_source_with_llm("https://example.com")
        self.assertIsInstance(result, LLMSourceClassification)
        with self.assertRaises(AttributeError):
            result.site_type = "other"  # type: ignore[misc]


if __name__ == "__main__":
    unittest.main()
