"""Tests for src/app/followup/escalator.py — EVO-0027-D."""
from __future__ import annotations

import unittest
from contextlib import redirect_stdout
from io import StringIO

from src.app.followup.escalator import (
    INTERVIEW_KEYWORDS,
    REJECTION_KEYWORDS,
    EscalationResult,
    classify_response,
    escalate,
)


class TestClassifyResponseInterviewKeywords(unittest.TestCase):
    def test_keyword_entretien_in_subject(self) -> None:
        self.assertEqual(classify_response("Convocation entretien", ""), "interview")

    def test_keyword_interview_in_body(self) -> None:
        self.assertEqual(
            classify_response("", "We would like to schedule an interview with you"),
            "interview",
        )

    def test_keyword_rendez_vous_in_body(self) -> None:
        self.assertEqual(
            classify_response("Votre candidature", "Souhaitons fixer un rendez-vous"),
            "interview",
        )

    def test_keyword_visio_in_body(self) -> None:
        self.assertEqual(
            classify_response("", "Organisons une visio la semaine prochaine"),
            "interview",
        )

    def test_keyword_meeting_in_body(self) -> None:
        self.assertEqual(classify_response("", "We'd like to set up a meeting"), "interview")

    def test_keyword_call_in_subject(self) -> None:
        self.assertEqual(classify_response("Let's schedule a call", ""), "interview")


class TestClassifyResponseRejectionKeywords(unittest.TestCase):
    def test_keyword_ne_donnons_pas_suite(self) -> None:
        self.assertEqual(
            classify_response("", "Nous ne donnons pas suite à votre candidature"),
            "rejection",
        )

    def test_keyword_n_avons_pas_retenu(self) -> None:
        self.assertEqual(
            classify_response("", "Nous n'avons pas retenu votre profil"),
            "rejection",
        )

    def test_keyword_sans_suite(self) -> None:
        self.assertEqual(
            classify_response("", "Votre candidature est classée sans suite"),
            "rejection",
        )

    def test_keyword_regret(self) -> None:
        self.assertEqual(
            classify_response("", "Nous avons le regret de vous informer"),
            "rejection",
        )


class TestClassifyResponseEdgeCases(unittest.TestCase):
    def test_unknown_when_no_keyword(self) -> None:
        self.assertEqual(
            classify_response("Merci pour votre candidature", "Nous avons bien reçu"),
            "unknown",
        )

    def test_case_insensitive_interview(self) -> None:
        self.assertEqual(classify_response("ENTRETIEN PRÉVU", ""), "interview")

    def test_case_insensitive_rejection(self) -> None:
        self.assertEqual(classify_response("", "SANS SUITE"), "rejection")

    def test_interview_takes_priority_over_rejection(self) -> None:
        # Both signals present — interview must win.
        self.assertEqual(
            classify_response("Entretien", "Nous n'avons pas retenu votre profil"),
            "interview",
        )

    def test_match_in_subject_only(self) -> None:
        self.assertEqual(classify_response("Rendez-vous technique", "Bonjour,"), "interview")

    def test_match_in_body_only(self) -> None:
        self.assertEqual(
            classify_response("Suite à votre candidature", "sans suite à votre dossier"),
            "rejection",
        )

    def test_empty_strings_return_unknown(self) -> None:
        self.assertEqual(classify_response("", ""), "unknown")


class TestEscalationResultDataclass(unittest.TestCase):
    def test_fields_are_accessible(self) -> None:
        r = EscalationResult(
            application_id=1,
            classification="interview",
            matched_keyword="entretien",
        )
        self.assertEqual(r.application_id, 1)
        self.assertEqual(r.classification, "interview")
        self.assertEqual(r.matched_keyword, "entretien")

    def test_matched_keyword_can_be_none(self) -> None:
        r = EscalationResult(application_id=2, classification="unknown", matched_keyword=None)
        self.assertIsNone(r.matched_keyword)

    def test_is_frozen(self) -> None:
        r = EscalationResult(application_id=1, classification="unknown", matched_keyword=None)
        with self.assertRaises((AttributeError, TypeError)):
            r.classification = "interview"  # type: ignore[misc]


class TestEscalate(unittest.TestCase):
    def test_returns_interview_result(self) -> None:
        r = escalate(42, "Convocation entretien", "")
        self.assertEqual(r.application_id, 42)
        self.assertEqual(r.classification, "interview")
        self.assertIsNotNone(r.matched_keyword)

    def test_returns_rejection_result(self) -> None:
        r = escalate(7, "", "Votre candidature est sans suite")
        self.assertEqual(r.application_id, 7)
        self.assertEqual(r.classification, "rejection")
        self.assertIsNotNone(r.matched_keyword)

    def test_returns_unknown_result(self) -> None:
        r = escalate(99, "Hello", "Thank you for applying")
        self.assertEqual(r.application_id, 99)
        self.assertEqual(r.classification, "unknown")
        self.assertIsNone(r.matched_keyword)

    def test_does_not_write_to_stdout(self) -> None:
        buffer = StringIO()
        with redirect_stdout(buffer):
            escalate(42, "Convocation entretien", "")
        self.assertEqual(buffer.getvalue(), "")

    def test_matched_keyword_populated_for_interview(self) -> None:
        r = escalate(1, "Interview slot", "")
        self.assertEqual(r.matched_keyword, "interview")

    def test_matched_keyword_populated_for_rejection(self) -> None:
        r = escalate(1, "", "nous avons le regret")
        self.assertEqual(r.matched_keyword, "regret")


class TestKeywordConstants(unittest.TestCase):
    def test_interview_keywords_complete(self) -> None:
        for kw in ("entretien", "interview", "rendez-vous", "visio", "meeting", "call"):
            self.assertIn(kw, INTERVIEW_KEYWORDS, f"missing keyword: {kw!r}")

    def test_rejection_keywords_complete(self) -> None:
        for kw in (
            "ne donnons pas suite",
            "n'avons pas retenu",
            "sans suite",
            "regret",
        ):
            self.assertIn(kw, REJECTION_KEYWORDS, f"missing keyword: {kw!r}")


if __name__ == "__main__":
    unittest.main()
