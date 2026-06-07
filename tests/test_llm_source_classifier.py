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
            "geographic_scope": "country",
            "geographic_focus": "France",
            "resource_focus": "profession_specific",
            "estimated_volume": "high",
            "has_relevant_job_listings": True,
            "reasoning": "Active French job board with many nursing listings",
        })
        result = _parse_classification_response(raw)
        self.assertEqual(result.site_type, "job_board")
        self.assertAlmostEqual(result.relevance_score, 0.85)
        self.assertEqual(result.geographic_scope, "country")
        self.assertEqual(result.geographic_focus, "France")
        self.assertEqual(result.resource_focus, "profession_specific")
        self.assertEqual(result.estimated_volume, "high")
        self.assertTrue(result.has_relevant_job_listings)
        self.assertIn("French job board", result.reasoning)

    def test_markdown_fenced_json(self):
        raw = "```json\n" + json.dumps({
            "site_type": "aggregator",
            "relevance_score": 0.6,
            "geographic_scope": "global",
            "geographic_focus": None,
            "resource_focus": "general_job_board",
            "estimated_volume": "medium",
            "has_relevant_job_listings": False,
            "reasoning": "Generic aggregator",
        }) + "\n```"
        result = _parse_classification_response(raw)
        self.assertEqual(result.site_type, "aggregator")
        self.assertAlmostEqual(result.relevance_score, 0.6)

    def test_unknown_site_type_defaults_to_unrelated(self):
        raw = json.dumps({
            "site_type": "blog",
            "relevance_score": 0.3,
            "geographic_scope": "country",
            "geographic_focus": "France",
            "resource_focus": "profession_specific",
            "estimated_volume": "low",
            "has_relevant_job_listings": False,
            "reasoning": "Not a known type",
        })
        result = _parse_classification_response(raw)
        self.assertEqual(result.site_type, "unrelated")

    def test_relevance_score_clamped(self):
        raw = json.dumps({
            "site_type": "job_board",
            "relevance_score": 1.5,
            "geographic_scope": "region",
            "geographic_focus": "Europe",
            "resource_focus": "sector_specific",
            "estimated_volume": "high",
            "has_relevant_job_listings": True,
            "reasoning": "Clamped",
        })
        result = _parse_classification_response(raw)
        self.assertAlmostEqual(result.relevance_score, 1.0)

    def test_negative_relevance_score_clamped(self):
        raw = json.dumps({
            "site_type": "job_board",
            "relevance_score": -0.5,
            "geographic_scope": "country",
            "geographic_focus": "France",
            "resource_focus": "profession_specific",
            "estimated_volume": "low",
            "has_relevant_job_listings": False,
            "reasoning": "Negative",
        })
        result = _parse_classification_response(raw)
        self.assertAlmostEqual(result.relevance_score, 0.0)

    def test_missing_fields_use_defaults(self):
        raw = json.dumps({"site_type": "company_careers"})
        result = _parse_classification_response(raw)
        self.assertEqual(result.site_type, "company_careers")
        self.assertAlmostEqual(result.relevance_score, 0.0)
        self.assertEqual(result.geographic_scope, "unknown")
        self.assertIsNone(result.geographic_focus)
        self.assertEqual(result.resource_focus, "unknown")
        self.assertEqual(result.estimated_volume, "unknown")
        self.assertFalse(result.has_relevant_job_listings)

    def test_invalid_geographic_scope_defaults_to_unknown(self):
        raw = json.dumps({
            "site_type": "job_board",
            "relevance_score": 0.5,
            "geographic_scope": "mars",
            "geographic_focus": "Olympus Mons",
            "resource_focus": "profession_specific",
            "estimated_volume": "medium",
            "has_relevant_job_listings": True,
            "reasoning": "Out of this world",
        })
        result = _parse_classification_response(raw)
        self.assertEqual(result.geographic_scope, "unknown")

    def test_blank_geographic_focus_normalized_to_none(self):
        raw = json.dumps({
            "site_type": "aggregator",
            "relevance_score": 0.4,
            "geographic_scope": "global",
            "geographic_focus": "   ",
            "resource_focus": "general_job_board",
            "estimated_volume": "medium",
            "has_relevant_job_listings": False,
            "reasoning": "Blank focus",
        })
        result = _parse_classification_response(raw)
        self.assertIsNone(result.geographic_focus)

    def test_invalid_resource_focus_defaults_to_unknown(self):
        raw = json.dumps({
            "site_type": "job_board",
            "relevance_score": 0.5,
            "geographic_scope": "country",
            "geographic_focus": "France",
            "resource_focus": "something_made_up",
            "estimated_volume": "medium",
            "has_relevant_job_listings": True,
            "reasoning": "Unknown focus",
        })
        result = _parse_classification_response(raw)
        self.assertEqual(result.resource_focus, "unknown")

    def test_invalid_volume_defaults_to_unknown(self):
        raw = json.dumps({
            "site_type": "job_board",
            "relevance_score": 0.7,
            "geographic_scope": "country",
            "geographic_focus": "France",
            "resource_focus": "profession_specific",
            "estimated_volume": "enormous",
            "has_relevant_job_listings": True,
            "reasoning": "Big",
        })
        result = _parse_classification_response(raw)
        self.assertEqual(result.estimated_volume, "unknown")

    def test_non_numeric_relevance_defaults_to_zero(self):
        raw = json.dumps({
            "site_type": "job_board",
            "relevance_score": "very high",
            "geographic_scope": "country",
            "geographic_focus": "France",
            "resource_focus": "profession_specific",
            "estimated_volume": "high",
            "has_relevant_job_listings": True,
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
            "geographic_scope": "city",
            "geographic_focus": "Toulouse",
            "resource_focus": "profession_specific",
            "estimated_volume": "medium",
            "has_relevant_job_listings": True,
            "reasoning": "Local staffing agency in Toulouse",
        })
        result = _parse_classification_response(raw)
        self.assertEqual(result.site_type, "staffing_agency")
        self.assertEqual(result.geographic_scope, "city")
        self.assertEqual(result.geographic_focus, "Toulouse")

    # --- Profession-neutral classification across diverse domains ---
    # These prove the structured schema classifies non-tech sources cleanly,
    # as ordinary data, with no privileged tech/Toulouse/developer category.

    def test_restaurant_sector_source_classifies_cleanly(self):
        raw = json.dumps({
            "site_type": "job_board",
            "relevance_score": 0.8,
            "geographic_scope": "country",
            "geographic_focus": "France",
            "resource_focus": "sector_specific",
            "estimated_volume": "medium",
            "has_relevant_job_listings": True,
            "reasoning": "Job board dedicated to restaurant and hospitality roles",
        })
        result = _parse_classification_response(raw)
        self.assertEqual(result.resource_focus, "sector_specific")
        self.assertTrue(result.has_relevant_job_listings)

    def test_healthcare_profession_source_classifies_cleanly(self):
        raw = json.dumps({
            "site_type": "job_board",
            "relevance_score": 0.75,
            "geographic_scope": "region",
            "geographic_focus": "Occitanie",
            "resource_focus": "profession_specific",
            "estimated_volume": "medium",
            "has_relevant_job_listings": True,
            "reasoning": "Recruitment site dedicated to nurses and caregivers",
        })
        result = _parse_classification_response(raw)
        self.assertEqual(result.resource_focus, "profession_specific")
        self.assertEqual(result.geographic_focus, "Occitanie")

    def test_construction_sector_source_classifies_cleanly(self):
        raw = json.dumps({
            "site_type": "aggregator",
            "relevance_score": 0.65,
            "geographic_scope": "global",
            "geographic_focus": None,
            "resource_focus": "sector_specific",
            "estimated_volume": "high",
            "has_relevant_job_listings": True,
            "reasoning": "Aggregator covering construction trades worldwide",
        })
        result = _parse_classification_response(raw)
        self.assertEqual(result.site_type, "aggregator")
        self.assertEqual(result.resource_focus, "sector_specific")
        self.assertIsNone(result.geographic_focus)

    def test_administrative_profession_source_classifies_cleanly(self):
        raw = json.dumps({
            "site_type": "company_careers",
            "relevance_score": 0.55,
            "geographic_scope": "city",
            "geographic_focus": "Lyon",
            "resource_focus": "profession_specific",
            "estimated_volume": "low",
            "has_relevant_job_listings": True,
            "reasoning": "Careers page listing administrative assistant openings in Lyon",
        })
        result = _parse_classification_response(raw)
        self.assertEqual(result.resource_focus, "profession_specific")
        self.assertEqual(result.geographic_focus, "Lyon")

    def test_toulouse_source_is_ordinary_city_not_privileged_category(self):
        """A Toulouse-focused source is represented as ordinary geographic
        data (city + geographic_focus), not as a special schema category."""
        raw = json.dumps({
            "site_type": "job_board",
            "relevance_score": 0.6,
            "geographic_scope": "city",
            "geographic_focus": "Toulouse",
            "resource_focus": "general_job_board",
            "estimated_volume": "low",
            "has_relevant_job_listings": True,
            "reasoning": "Local job board covering all professions in Toulouse",
        })
        result = _parse_classification_response(raw)
        self.assertEqual(result.geographic_scope, "city")
        self.assertEqual(result.geographic_focus, "Toulouse")
        # "city" and "Toulouse" are ordinary values among many possible ones —
        # not a distinct enum member or privileged flag.
        self.assertNotIn("toulouse", LLMSourceClassification.__dataclass_fields__)

    def test_developer_source_is_ordinary_profession_specific_data(self):
        """A developer-focused source is represented as ordinary
        profession/sector-specific data, not a universal relevance signal."""
        raw = json.dumps({
            "site_type": "job_board",
            "relevance_score": 0.7,
            "geographic_scope": "global",
            "geographic_focus": None,
            "resource_focus": "profession_specific",
            "estimated_volume": "high",
            "has_relevant_job_listings": True,
            "reasoning": "Job board dedicated to software developer roles",
        })
        result = _parse_classification_response(raw)
        self.assertEqual(result.resource_focus, "profession_specific")
        # No dedicated "developer" or "tech" boolean/category exists on the schema.
        self.assertNotIn("has_developer_jobs", LLMSourceClassification.__dataclass_fields__)
        self.assertNotIn("job_domain", LLMSourceClassification.__dataclass_fields__)


class TestFallbackClassification(unittest.TestCase):
    def test_fallback_is_conservative(self):
        result = _fallback_classification("https://example.com")
        self.assertEqual(result.site_type, "unrelated")
        self.assertAlmostEqual(result.relevance_score, 0.0)
        self.assertEqual(result.geographic_scope, "unknown")
        self.assertIsNone(result.geographic_focus)
        self.assertEqual(result.resource_focus, "unknown")
        self.assertFalse(result.has_relevant_job_listings)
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
            "geographic_scope": "country",
            "geographic_focus": "France",
            "resource_focus": "multi_profession",
            "estimated_volume": "high",
            "has_relevant_job_listings": True,
            "reasoning": "Major French multi-profession job board",
        })
        result = classify_source_with_llm(
            "https://www.welcometothejungle.com",
            page_content="<html>Welcome to the Jungle - emplois...</html>",
            link_text="Welcome to the Jungle",
        )
        self.assertEqual(result.site_type, "job_board")
        self.assertAlmostEqual(result.relevance_score, 0.9)
        self.assertTrue(result.has_relevant_job_listings)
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
            "geographic_scope": "region",
            "geographic_focus": "Europe",
            "resource_focus": "profession_specific",
            "estimated_volume": "low",
            "has_relevant_job_listings": True,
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
            "geographic_scope": "unknown",
            "geographic_focus": None,
            "resource_focus": "unknown",
            "estimated_volume": "unknown",
            "has_relevant_job_listings": False,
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
            "geographic_scope": "global",
            "geographic_focus": None,
            "resource_focus": "general_job_board",
            "estimated_volume": "medium",
            "has_relevant_job_listings": False,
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
        for any profession, sector, or geography (INIT-0154-D/E)."""
        mock_generate.return_value = json.dumps({
            "site_type": "job_board",
            "relevance_score": 0.5,
            "geographic_scope": "global",
            "geographic_focus": None,
            "resource_focus": "general_job_board",
            "estimated_volume": "medium",
            "has_relevant_job_listings": False,
            "reasoning": "Generic board",
        })
        classify_source_with_llm("https://example.com")
        prompt = mock_generate.call_args[0][0]
        lowered = prompt.casefold()
        self.assertNotIn("dev/ai job search", lowered)
        self.assertNotIn("developer/ai/tech jobs", lowered)
        self.assertNotIn("especially in toulouse", lowered)
        self.assertIn("any profession", lowered)
        self.assertIn("do not privilege any single place", lowered)

    @patch("app.sources.llm_classifier.generate")
    def test_prompt_requests_profession_neutral_structured_fields(self, mock_generate):
        """The JSON schema requested in the prompt must use neutral field
        names — no built-in tech/ai_ml/toulouse/has_developer_jobs vocabulary."""
        mock_generate.return_value = json.dumps({
            "site_type": "job_board",
            "relevance_score": 0.5,
            "geographic_scope": "global",
            "geographic_focus": None,
            "resource_focus": "general_job_board",
            "estimated_volume": "medium",
            "has_relevant_job_listings": False,
            "reasoning": "Generic board",
        })
        classify_source_with_llm("https://example.com")
        prompt = mock_generate.call_args[0][0]
        self.assertIn('"geographic_scope"', prompt)
        self.assertIn('"geographic_focus"', prompt)
        self.assertIn('"resource_focus"', prompt)
        self.assertIn('"has_relevant_job_listings"', prompt)
        # Old privileged vocabulary must be gone from the requested schema.
        self.assertNotIn('"geography"', prompt)
        self.assertNotIn('"job_domain"', prompt)
        self.assertNotIn('"has_developer_jobs"', prompt)
        self.assertNotIn('"tech"', prompt)
        self.assertNotIn('"ai_ml"', prompt)

    @patch("app.sources.llm_classifier.generate")
    def test_classification_is_frozen_dataclass(self, mock_generate):
        mock_generate.return_value = json.dumps({
            "site_type": "job_board",
            "relevance_score": 0.8,
            "geographic_scope": "country",
            "geographic_focus": "France",
            "resource_focus": "profession_specific",
            "estimated_volume": "high",
            "has_relevant_job_listings": True,
            "reasoning": "Test",
        })
        result = classify_source_with_llm("https://example.com")
        self.assertIsInstance(result, LLMSourceClassification)
        with self.assertRaises(AttributeError):
            result.site_type = "other"  # type: ignore[misc]

    def test_structured_output_no_longer_requires_old_privileged_fields(self):
        """The dataclass contract itself must be free of the old
        tech/ai_ml/toulouse/has_developer_jobs vocabulary (INIT-0154-E)."""
        fields = LLMSourceClassification.__dataclass_fields__
        for legacy_field in ("geography", "job_domain", "has_developer_jobs"):
            self.assertNotIn(legacy_field, fields)
        for neutral_field in (
            "geographic_scope",
            "geographic_focus",
            "resource_focus",
            "has_relevant_job_listings",
        ):
            self.assertIn(neutral_field, fields)


if __name__ == "__main__":
    unittest.main()
