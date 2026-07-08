"""Unit tests for onboarding answer reformulation."""

from __future__ import annotations

import unittest
from unittest.mock import MagicMock

from app.llm.onboarding_reformulator import (
    DEFAULT_ONBOARDING_MODEL,
    _parse_json_response,
    _strip_markdown_fences,
    _strip_thinking_tags,
    build_accumulated_profile,
    reformulate_step,
)


class TestOnboardingResponseParsing(unittest.TestCase):
    def test_strips_thinking_tags(self):
        result = _strip_thinking_tags(
            "<thinking>hidden chain</thinking>{\"headline\": \"Dev\"}"
        )

        self.assertEqual(result, '{"headline": "Dev"}')

    def test_strips_multiline_markdown_fences(self):
        result = _strip_markdown_fences('```json\n{"headline": "Dev"}\n```')

        self.assertEqual(result, '{"headline": "Dev"}')

    def test_parses_nested_json_from_surrounding_text(self):
        text = (
            "Result:\n"
            '{"headline": "Dev", "experiences": [{"company": "Acme"}]}'
            "\nDone."
        )

        result = _parse_json_response(text)

        self.assertIsNotNone(result)
        self.assertEqual(result["experiences"][0]["company"], "Acme")

    def test_rejects_invalid_json(self):
        self.assertIsNone(_parse_json_response("not valid json"))


class TestOnboardingReformulation(unittest.TestCase):
    def test_invalid_step_does_not_call_model(self):
        generate_fn = MagicMock(return_value='{"headline": "Dev"}')

        result = reformulate_step(99, {"background": "Developer"}, generate_fn=generate_fn)

        self.assertIsNone(result)
        generate_fn.assert_not_called()

    def test_unsupported_language_does_not_call_model(self):
        generate_fn = MagicMock(return_value='{"headline": "Dev"}')

        result = reformulate_step(
            1,
            {"background": "Developer"},
            language="de",
            generate_fn=generate_fn,
        )

        self.assertIsNone(result)
        generate_fn.assert_not_called()

    def test_reformulates_with_expected_model_and_language_context(self):
        generate_fn = MagicMock(
            return_value='{"skills_required": ["Python"], "core_skills": ["Python"]}'
        )

        result = reformulate_step(
            2,
            {"skills": "Python, FastAPI"},
            language="en",
            generate_fn=generate_fn,
        )

        self.assertEqual(result["skills_required"], ["Python"])
        call = generate_fn.call_args
        self.assertIn("Language: en", call.args[0])
        self.assertEqual(call.kwargs["model"], DEFAULT_ONBOARDING_MODEL)
        self.assertEqual(call.kwargs["temperature"], 0.1)

    def test_uses_explicit_model_override(self):
        generate_fn = MagicMock(return_value='{"headline": "Developer"}')

        result = reformulate_step(
            1,
            {"background": "Backend engineer"},
            model="qwen3:8b",
            generate_fn=generate_fn,
        )

        self.assertEqual(result["headline"], "Developer")
        self.assertEqual(generate_fn.call_args.kwargs["model"], "qwen3:8b")

    def test_model_failure_returns_none(self):
        generate_fn = MagicMock(side_effect=RuntimeError("ollama unavailable"))

        result = reformulate_step(1, {"background": "Developer"}, generate_fn=generate_fn)

        self.assertIsNone(result)

    def test_default_path_extracts_skills_without_model_wait(self):
        result = reformulate_step(
            2,
            {"competences": "accueil, telephone, Excel moyen, organisation, mail"},
        )

        self.assertEqual(
            result["skills_required"],
            ["accueil", "telephone", "Excel moyen", "organisation", "mail"],
        )

    def test_default_path_cleans_conversational_skill_answers(self):
        result = reformulate_step(
            2,
            {
                "competences": (
                    "Je suis patiente avec les clients, ponctuelle, j'apprends vite. "
                    "Je sais faire des mails et classer des dossiers simples."
                ),
                "outils": "Word, Gmail, un peu Excel mais pas les tableaux compliques.",
            },
        )

        self.assertIn("patiente avec les clients", result["skills_required"])
        self.assertIn("ponctuelle", result["skills_required"])
        self.assertIn("j'apprends vite", result["skills_required"])
        self.assertIn("mails", result["core_skills"])
        self.assertIn("Word", result["core_skills"])
        self.assertNotIn("Je suis patiente avec les clients", result["core_skills"])

    def test_default_path_extracts_target_roles_and_geography(self):
        result = reformulate_step(
            3,
            {
                "postes": "assistante administrative junior, secretaire polyvalente",
                "geographie": "Lyon, Villeurbanne, hybride si possible",
            },
        )

        self.assertEqual(
            result["target_roles"],
            ["assistante administrative junior", "secretaire polyvalente"],
        )
        self.assertEqual(result["remote_level"], "hybrid")
        self.assertIn("Lyon", result["onsite_zones"])

    def test_default_path_does_not_turn_geography_only_answer_into_role(self):
        result = reformulate_step(
            3,
            {"location_constraints": "Lyon, Villeurbanne, proche transports. Hybride si possible."},
        )

        self.assertEqual(result["target_roles"], [])
        self.assertEqual(result["remote_level"], "hybrid")
        self.assertEqual(result["onsite_zones"], ["Lyon", "Villeurbanne"])

    def test_default_path_keeps_positive_preferences_out_of_blacklist(self):
        result = reformulate_step(
            4,
            {
                "work_preferences": "Stabilite, equipe correcte, horaires pas trop tard.",
                "deal_breakers": "Pas de vente agressive, pas de porte a porte.",
            },
        )

        self.assertNotIn("Stabilite", result["blacklisted_keywords"])
        self.assertNotIn("equipe correcte", result["blacklisted_keywords"])
        self.assertIn("Pas de vente agressive", result["blacklisted_keywords"])

    def test_default_path_review_step_does_not_overwrite_headline(self):
        result = reformulate_step(
            5,
            {"review": "Je suis fiable avec les clients et je garde mon calme."},
        )

        self.assertNotIn("headline", result)
        self.assertNotIn("summary", result)
        self.assertEqual(
            result["review_notes"],
            "Je suis fiable avec les clients et je garde mon calme.",
        )


class TestBuildAccumulatedProfile(unittest.TestCase):
    def test_merges_step_results_in_step_order(self):
        result = build_accumulated_profile(
            {
                "2": {"summary": "new", "skills_required": ["Python"]},
                "1": {"headline": "Developer", "summary": "old"},
            }
        )

        self.assertEqual(result["headline"], "Developer")
        self.assertEqual(result["summary"], "new")
        self.assertEqual(result["skills_required"], ["Python"])


if __name__ == "__main__":
    unittest.main()
