"""Tests for the LLM company analyst module (INIT-0062e)."""

from __future__ import annotations

import json
import unittest

from app.llm.company_analyst import (
    CompanyAnalysis,
    _build_analysis_prompt,
    _build_company_context,
    _dict_to_analysis,
    _parse_analysis_response,
    analyze_company,
)


# ------------------------------------------------------------------
# Fixtures
# ------------------------------------------------------------------

_SAMPLE_COMPANY = {
    "id": 1,
    "canonical_name": "TechCorp Toulouse",
    "name": "TechCorp",
    "domain": "techcorp.fr",
    "company_type": "ESN",
    "sector": "IT Consulting",
    "size_band": "50-200",
    "headquarters_city": "Toulouse",
    "has_toulouse_presence": 1,
    "careers_url": "https://techcorp.fr/carrieres",
    "notes": "Strong AI team, growing data practice",
}

_SAMPLE_OPENINGS = [
    {
        "raw_title": "Senior Python Developer",
        "raw_location": "Toulouse, France",
        "remote_type": "hybrid",
    },
    {
        "raw_title": "ML Engineer",
        "raw_location": "Remote",
        "remote_type": "full_remote",
    },
]

_SAMPLE_EVIDENCE = {
    "technical_signals": "python, fastapi, kubernetes, pytorch",
    "ai_signals": "machine learning, NLP, LLM fine-tuning",
    "hiring_signals": "actively hiring, 5 new positions this month",
    "local_presence_details": "Office in Toulouse, 30 employees locally",
}

_VALID_LLM_RESPONSE = json.dumps({
    "summary_activity": "TechCorp is an IT consulting company (ESN) based in Toulouse specializing in AI/ML solutions.",
    "summary_tech_stack": "Python, FastAPI, Kubernetes, PyTorch, NLP pipelines",
    "summary_culture": "Growing mid-size ESN with a hybrid work policy. Strong AI team suggests innovation culture.",
    "best_positioning_angle": "Highlight AI/ML expertise and full-stack Python skills. Mention Toulouse-based availability for hybrid.",
    "fit_score": 0.85,
    "fit_reasoning": "Strong fit due to AI focus, Toulouse presence, hybrid work, and Python stack.",
    "weak_signals": ["Rapid growth may indicate unstable processes", "ESN model could mean client-facing assignments"],
})


# ------------------------------------------------------------------
# Tests: CompanyAnalysis dataclass
# ------------------------------------------------------------------


class TestCompanyAnalysis(unittest.TestCase):

    def test_default_values(self):
        a = CompanyAnalysis()
        self.assertEqual(a.summary_activity, "")
        self.assertEqual(a.fit_score, 0.0)
        self.assertIsNone(a.weak_signals)

    def test_to_dict(self):
        a = CompanyAnalysis(
            summary_activity="Test",
            fit_score=0.7,
            weak_signals=["signal1"],
        )
        d = a.to_dict()
        self.assertEqual(d["summary_activity"], "Test")
        self.assertEqual(d["fit_score"], 0.7)
        self.assertEqual(d["weak_signals"], ["signal1"])

    def test_to_dict_none_weak_signals_becomes_empty_list(self):
        a = CompanyAnalysis()
        d = a.to_dict()
        self.assertEqual(d["weak_signals"], [])


# ------------------------------------------------------------------
# Tests: _build_company_context
# ------------------------------------------------------------------


class TestBuildCompanyContext(unittest.TestCase):

    def test_includes_company_name(self):
        ctx = _build_company_context(_SAMPLE_COMPANY, [])
        self.assertIn("TechCorp Toulouse", ctx)

    def test_includes_domain(self):
        ctx = _build_company_context(_SAMPLE_COMPANY, [])
        self.assertIn("techcorp.fr", ctx)

    def test_includes_openings(self):
        ctx = _build_company_context(_SAMPLE_COMPANY, _SAMPLE_OPENINGS)
        self.assertIn("Senior Python Developer", ctx)
        self.assertIn("ML Engineer", ctx)
        self.assertIn("2 total", ctx)

    def test_includes_evidence(self):
        ctx = _build_company_context(_SAMPLE_COMPANY, [], _SAMPLE_EVIDENCE)
        self.assertIn("pytorch", ctx)
        self.assertIn("machine learning", ctx)

    def test_caps_openings_at_15(self):
        many_openings = [{"raw_title": f"Job {i}"} for i in range(20)]
        ctx = _build_company_context(_SAMPLE_COMPANY, many_openings)
        self.assertIn("Job 14", ctx)
        self.assertNotIn("Job 15", ctx)

    def test_truncates_to_max_chars(self):
        huge_notes = {"canonical_name": "X", "notes": "x" * 20000}
        ctx = _build_company_context(huge_notes, [])
        self.assertLessEqual(len(ctx), 8000)

    def test_minimal_company(self):
        ctx = _build_company_context({"canonical_name": "Bare Inc"}, [])
        self.assertIn("Bare Inc", ctx)

    def test_uses_name_fallback(self):
        ctx = _build_company_context({"name": "Fallback Co"}, [])
        self.assertIn("Fallback Co", ctx)


# ------------------------------------------------------------------
# Tests: _build_analysis_prompt
# ------------------------------------------------------------------


class TestBuildAnalysisPrompt(unittest.TestCase):

    def test_generic_prompt_no_hardcoded_persona(self):
        """Without a profile the prompt must not mention Toulouse or AI/ML."""
        prompt = _build_analysis_prompt("Some company context")
        self.assertNotIn("Toulouse", prompt)
        self.assertNotIn("AI/ML", prompt)
        self.assertIn("job seeker", prompt)

    def test_profile_driven_prompt_uses_roles_and_location(self):
        """With a real TargetProfile the prompt includes that profile's data."""
        from app.profile.target_profile import TargetProfile
        profile = TargetProfile(
            display_name="Demo",
            target_roles=("python developer",),
            target_locations=("toulouse",),
            remote_policy="remote_ok",
            is_compat_default=False,
        )
        prompt = _build_analysis_prompt("Some context", target_profile=profile)
        self.assertIn("python developer", prompt)
        self.assertIn("toulouse", prompt)

    def test_compat_default_profile_uses_generic_text(self):
        """COMPATIBILITY_DEFAULT must fall back to generic neutral description."""
        from app.profile.target_profile import COMPATIBILITY_DEFAULT
        prompt = _build_analysis_prompt("Some context", target_profile=COMPATIBILITY_DEFAULT)
        self.assertIn("job seeker", prompt)
        self.assertNotIn("Toulouse", prompt)

    def test_contains_company_context(self):
        prompt = _build_analysis_prompt("Custom context here")
        self.assertIn("Custom context here", prompt)

    def test_asks_for_json(self):
        prompt = _build_analysis_prompt("")
        self.assertIn("JSON", prompt)
        self.assertIn("fit_score", prompt)
        self.assertIn("weak_signals", prompt)


# ------------------------------------------------------------------
# Tests: _parse_analysis_response
# ------------------------------------------------------------------


class TestParseAnalysisResponse(unittest.TestCase):

    def test_valid_json_response(self):
        result = _parse_analysis_response(_VALID_LLM_RESPONSE)
        self.assertIn("TechCorp", result.summary_activity)
        self.assertAlmostEqual(result.fit_score, 0.85)
        self.assertGreater(len(result.weak_signals), 0)

    def test_json_with_thinking_tags(self):
        text = "<think>Some reasoning...</think>\n" + _VALID_LLM_RESPONSE
        result = _parse_analysis_response(text)
        self.assertIn("TechCorp", result.summary_activity)

    def test_json_with_markdown_fences(self):
        text = "```json\n" + _VALID_LLM_RESPONSE + "\n```"
        result = _parse_analysis_response(text)
        self.assertIn("TechCorp", result.summary_activity)

    def test_garbage_returns_empty_analysis(self):
        result = _parse_analysis_response("This is not JSON at all")
        self.assertEqual(result.summary_activity, "")
        self.assertEqual(result.fit_score, 0.0)

    def test_partial_json_extracted(self):
        text = 'Some text {"summary_activity": "Hello", "fit_score": 0.5} more text'
        result = _parse_analysis_response(text)
        self.assertEqual(result.summary_activity, "Hello")
        self.assertAlmostEqual(result.fit_score, 0.5)

    def test_empty_string(self):
        result = _parse_analysis_response("")
        self.assertEqual(result.summary_activity, "")

    def test_fit_score_clamped_above_1(self):
        data = json.dumps({"fit_score": 1.5})
        result = _parse_analysis_response(data)
        self.assertAlmostEqual(result.fit_score, 1.0)

    def test_fit_score_clamped_below_0(self):
        data = json.dumps({"fit_score": -0.3})
        result = _parse_analysis_response(data)
        self.assertAlmostEqual(result.fit_score, 0.0)

    def test_fit_score_non_numeric_defaults_zero(self):
        data = json.dumps({"fit_score": "high"})
        result = _parse_analysis_response(data)
        self.assertAlmostEqual(result.fit_score, 0.0)


# ------------------------------------------------------------------
# Tests: _dict_to_analysis
# ------------------------------------------------------------------


class TestDictToAnalysis(unittest.TestCase):

    def test_full_valid_dict(self):
        d = {
            "summary_activity": "Does stuff",
            "summary_tech_stack": "Python, Go",
            "summary_culture": "Startup vibe",
            "best_positioning_angle": "Show AI skills",
            "fit_score": 0.72,
            "fit_reasoning": "Good fit because ...",
            "weak_signals": ["growth", "new market"],
        }
        a = _dict_to_analysis(d)
        self.assertEqual(a.summary_activity, "Does stuff")
        self.assertAlmostEqual(a.fit_score, 0.72)
        self.assertEqual(len(a.weak_signals), 2)

    def test_missing_keys_default(self):
        a = _dict_to_analysis({})
        self.assertEqual(a.summary_activity, "")
        self.assertAlmostEqual(a.fit_score, 0.0)
        self.assertEqual(a.weak_signals, [])

    def test_weak_signals_non_list(self):
        a = _dict_to_analysis({"weak_signals": "just a string"})
        self.assertEqual(a.weak_signals, [])

    def test_long_strings_truncated(self):
        a = _dict_to_analysis({"summary_activity": "x" * 5000})
        self.assertLessEqual(len(a.summary_activity), 1000)


# ------------------------------------------------------------------
# Tests: analyze_company (integration with mocked LLM)
# ------------------------------------------------------------------


class TestAnalyzeCompany(unittest.TestCase):

    def test_returns_analysis_from_llm(self):
        def gen(prompt, *, model="qwen3:8b"):
            return _VALID_LLM_RESPONSE

        result = analyze_company(
            _SAMPLE_COMPANY,
            _SAMPLE_OPENINGS,
            evidence=_SAMPLE_EVIDENCE,
            generate_fn=gen,
        )
        self.assertIsInstance(result, CompanyAnalysis)
        self.assertIn("TechCorp", result.summary_activity)
        self.assertGreater(result.fit_score, 0)

    def test_passes_model_to_generate(self):
        models_used = []

        def gen(prompt, *, model="qwen3:8b"):
            models_used.append(model)
            return _VALID_LLM_RESPONSE

        analyze_company(
            _SAMPLE_COMPANY, [], generate_fn=gen, model="nemotron",
        )
        self.assertEqual(models_used, ["nemotron"])

    def test_handles_llm_error_gracefully(self):
        def gen(prompt, *, model="qwen3:8b"):
            raise RuntimeError("Ollama down")

        with self.assertRaises(RuntimeError):
            analyze_company(
                _SAMPLE_COMPANY, [], generate_fn=gen,
            )

    def test_empty_company_still_works(self):
        def gen(prompt, *, model="qwen3:8b"):
            return json.dumps({"summary_activity": "Unknown company", "fit_score": 0.1})

        result = analyze_company(
            {"canonical_name": "Mystery Inc"},
            [],
            generate_fn=gen,
        )
        self.assertEqual(result.summary_activity, "Unknown company")

    def test_prompt_includes_evidence(self):
        prompts = []

        def gen(prompt, *, model="qwen3:8b"):
            prompts.append(prompt)
            return json.dumps({"summary_activity": "test"})

        analyze_company(
            _SAMPLE_COMPANY,
            _SAMPLE_OPENINGS,
            evidence=_SAMPLE_EVIDENCE,
            generate_fn=gen,
        )
        self.assertEqual(len(prompts), 1)
        self.assertIn("pytorch", prompts[0])
        self.assertIn("Senior Python Developer", prompts[0])

    def test_no_evidence_works(self):
        def gen(prompt, *, model="qwen3:8b"):
            return json.dumps({"summary_activity": "basic"})

        result = analyze_company(
            _SAMPLE_COMPANY, [], evidence=None, generate_fn=gen,
        )
        self.assertEqual(result.summary_activity, "basic")


if __name__ == "__main__":
    unittest.main()
