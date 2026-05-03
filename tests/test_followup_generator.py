"""Tests for the follow-up message generator — EVO-0027-C."""

from __future__ import annotations

import unittest

from app.followup.generator import (
    FollowupMessage,
    _build_followup_prompt,
    _parse_followup_response,
    generate_followup_message,
)


class BuildFollowupPromptTests(unittest.TestCase):
    """Tests for _build_followup_prompt."""

    def test_prompt_contains_company_name(self) -> None:
        prompt = _build_followup_prompt(
            company_name="Acme Corp",
            job_title=None,
            applied_at=None,
            followup_count=0,
        )
        self.assertIn("Acme Corp", prompt)

    def test_prompt_first_followup_uses_premiere(self) -> None:
        prompt = _build_followup_prompt(
            company_name="X",
            job_title=None,
            applied_at=None,
            followup_count=0,
        )
        self.assertIn("première", prompt)

    def test_prompt_second_followup_uses_deuxieme(self) -> None:
        prompt = _build_followup_prompt(
            company_name="X",
            job_title=None,
            applied_at=None,
            followup_count=1,
        )
        self.assertIn("deuxième", prompt)

    def test_prompt_includes_job_title_when_provided(self) -> None:
        prompt = _build_followup_prompt(
            company_name="X",
            job_title="Développeur Python Senior",
            applied_at=None,
            followup_count=0,
        )
        self.assertIn("Développeur Python Senior", prompt)

    def test_prompt_generic_line_when_no_job_title(self) -> None:
        prompt = _build_followup_prompt(
            company_name="X",
            job_title=None,
            applied_at=None,
            followup_count=0,
        )
        self.assertIn("opportunité", prompt)

    def test_prompt_includes_applied_at_when_provided(self) -> None:
        prompt = _build_followup_prompt(
            company_name="X",
            job_title=None,
            applied_at="2025-01-15",
            followup_count=0,
        )
        self.assertIn("2025-01-15", prompt)

    def test_prompt_includes_original_snippet_when_provided(self) -> None:
        snippet = "Je suis très intéressé par votre poste."
        prompt = _build_followup_prompt(
            company_name="X",
            job_title=None,
            applied_at=None,
            followup_count=0,
            original_message_snippet=snippet,
        )
        self.assertIn(snippet, prompt)

    def test_prompt_snippet_is_truncated_at_500_chars(self) -> None:
        long_snippet = "x" * 700
        prompt = _build_followup_prompt(
            company_name="X",
            job_title=None,
            applied_at=None,
            followup_count=0,
            original_message_snippet=long_snippet,
        )
        self.assertIn("x" * 500, prompt)
        # The 700-char string should not appear (truncated to 500)
        self.assertNotIn(long_snippet, prompt)


class ParseFollowupResponseTests(unittest.TestCase):
    """Tests for _parse_followup_response."""

    def test_parses_well_formed_response(self) -> None:
        raw = (
            "SUJET: Relance candidature développeur\n"
            "CORPS:\n"
            "Bonjour,\n\nJe me permets de revenir vers vous.\n\nCordialement,"
        )
        result = _parse_followup_response(raw)
        self.assertIsInstance(result, FollowupMessage)
        self.assertEqual(result.subject, "Relance candidature développeur")
        self.assertIn("Bonjour", result.body)

    def test_strips_think_tags(self) -> None:
        raw = (
            "<think>internal reasoning</think>\n"
            "SUJET: Mon sujet\n"
            "CORPS:\n"
            "Mon corps."
        )
        result = _parse_followup_response(raw)
        self.assertEqual(result.subject, "Mon sujet")
        self.assertNotIn("<think>", result.body)

    def test_fallback_subject_when_missing(self) -> None:
        raw = "CORPS:\nSeulement le corps, pas de sujet."
        result = _parse_followup_response(raw)
        self.assertEqual(result.subject, "Relance de candidature")

    def test_fallback_body_when_missing_corps_marker(self) -> None:
        raw = "Texte libre sans marqueurs du tout."
        result = _parse_followup_response(raw)
        self.assertEqual(result.body, raw)
        self.assertEqual(result.subject, "Relance de candidature")

    def test_empty_raw_gives_fallback(self) -> None:
        result = _parse_followup_response("")
        self.assertEqual(result.subject, "Relance de candidature")
        self.assertEqual(result.body, "")

    def test_case_insensitive_markers(self) -> None:
        raw = "sujet: Mon titre\ncorps:\nMon message."
        result = _parse_followup_response(raw)
        self.assertEqual(result.subject, "Mon titre")
        self.assertIn("Mon message", result.body)


class GenerateFollowupMessageTests(unittest.TestCase):
    """Tests for generate_followup_message (LLM injected)."""

    def _make_generate_fn(self, response: str):
        """Return a fake generate_fn that always returns *response*."""
        calls: list[dict] = []

        def fake_generate(prompt: str, *, model: str = "", system: str | None = None, **kwargs) -> str:
            calls.append({"prompt": prompt, "model": model, "system": system})
            return response

        fake_generate.calls = calls  # type: ignore[attr-defined]
        return fake_generate

    def test_returns_followup_message_instance(self) -> None:
        fn = self._make_generate_fn(
            "SUJET: Relance\nCORPS:\nBonjour."
        )
        result = generate_followup_message(
            company_name="Acme",
            generate_fn=fn,
        )
        self.assertIsInstance(result, FollowupMessage)
        self.assertEqual(result.subject, "Relance")

    def test_passes_company_name_to_prompt(self) -> None:
        fn = self._make_generate_fn("SUJET: X\nCORPS:\nY.")
        generate_followup_message(
            company_name="SpecialCo",
            generate_fn=fn,
        )
        self.assertIn("SpecialCo", fn.calls[0]["prompt"])

    def test_passes_model_to_generate_fn(self) -> None:
        fn = self._make_generate_fn("SUJET: X\nCORPS:\nY.")
        generate_followup_message(
            company_name="Acme",
            model="qwen3:14b",
            generate_fn=fn,
        )
        self.assertEqual(fn.calls[0]["model"], "qwen3:14b")

    def test_passes_system_prompt(self) -> None:
        fn = self._make_generate_fn("SUJET: X\nCORPS:\nY.")
        generate_followup_message(
            company_name="Acme",
            generate_fn=fn,
        )
        self.assertIsNotNone(fn.calls[0]["system"])

    def test_followup_count_zero_produces_premiere_in_prompt(self) -> None:
        fn = self._make_generate_fn("SUJET: X\nCORPS:\nY.")
        generate_followup_message(
            company_name="Acme",
            followup_count=0,
            generate_fn=fn,
        )
        self.assertIn("première", fn.calls[0]["prompt"])

    def test_followup_count_one_produces_deuxieme_in_prompt(self) -> None:
        fn = self._make_generate_fn("SUJET: X\nCORPS:\nY.")
        generate_followup_message(
            company_name="Acme",
            followup_count=1,
            generate_fn=fn,
        )
        self.assertIn("deuxième", fn.calls[0]["prompt"])

    def test_job_title_appears_in_prompt(self) -> None:
        fn = self._make_generate_fn("SUJET: X\nCORPS:\nY.")
        generate_followup_message(
            company_name="Acme",
            job_title="Ingénieur ML",
            generate_fn=fn,
        )
        self.assertIn("Ingénieur ML", fn.calls[0]["prompt"])

    def test_applied_at_appears_in_prompt(self) -> None:
        fn = self._make_generate_fn("SUJET: X\nCORPS:\nY.")
        generate_followup_message(
            company_name="Acme",
            applied_at="2025-02-10",
            generate_fn=fn,
        )
        self.assertIn("2025-02-10", fn.calls[0]["prompt"])

    def test_llm_error_propagates(self) -> None:
        def failing_fn(prompt: str, **kwargs) -> str:
            raise ConnectionError("Ollama not available")

        with self.assertRaises(ConnectionError):
            generate_followup_message(
                company_name="Acme",
                generate_fn=failing_fn,
            )

    def test_fallback_subject_when_llm_returns_plain_text(self) -> None:
        fn = self._make_generate_fn("Juste du texte libre sans structure.")
        result = generate_followup_message(
            company_name="Acme",
            generate_fn=fn,
        )
        self.assertEqual(result.subject, "Relance de candidature")
        self.assertIn("Juste du texte", result.body)
