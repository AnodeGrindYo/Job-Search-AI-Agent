"""Tests for LLM-powered interview coach (INIT-0144-A).

All Ollama calls are mocked — no live inference required.
Covers:
- generate_interview_questions: structure, fallback on LLM failure
- generate_response_feedback: keys, score range, fallback
- generate_session_debrief: keys, fallback
- generate_salary_brief: keys, fallback
- generate_company_brief: keys, fallback
- JSON parsing: valid JSON, embedded JSON, plain text fallback
- Language detection helper
"""

import json
import unittest
from unittest.mock import patch, MagicMock

from app.llm.interview_coach import (
    _detect_language,
    _parse_json,
    generate_company_brief,
    generate_interview_questions,
    generate_response_feedback,
    generate_salary_brief,
    generate_session_debrief,
)

# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

CANDIDATE_CTX = "Développeur Python senior, 5 ans d'expérience, spécialisé IA/Data."
COMPANY_CTX = "Entreprise Toulouse, secteur IA, startup 50 personnes."
OPENING_CTX = "Data Engineer - CDI - Hybride Toulouse."

QUESTIONS_JSON = json.dumps([
    {"question_text": "Décrivez un projet data complexe.", "question_type": "behavioral", "hint": "STAR"},
    {"question_text": "Comment optimisez-vous un pipeline Spark ?", "question_type": "technical", "hint": "performance"},
    {"question_text": "Pourquoi nous rejoindre ?", "question_type": "culture", "hint": "motivation"},
])

FEEDBACK_JSON = json.dumps({
    "strengths": ["Bonne structure STAR", "Exemple concret"],
    "gaps": ["Manque de chiffres"],
    "suggestion": "Ajouter les métriques d'impact.",
    "score": 4,
})

DEBRIEF_JSON = json.dumps({
    "strengths": ["Bonne communication"],
    "watch_points": ["Manque de précision technique"],
    "top_questions": ["Q2 très bien répondue"],
    "preparation_tips": ["Retravailler la partie architecture"],
})

SALARY_JSON = json.dumps({
    "range_estimate": "50k-65k EUR/an",
    "candidate_arguments": ["5 ans d'expérience", "spécialisation IA"],
    "employer_counterarguments": ["Budget limité → valoriser l'équité + remote"],
})

BRIEF_JSON = json.dumps({
    "key_facts": ["Startup IA fondée en 2020", "Clients CAC40"],
    "tech_signals": ["Python, Spark, LLM en prod"],
    "questions_to_ask": ["Quelle est la roadmap IA ?"],
    "positioning_angle": "Candidat IA senior qui accélère la mise en prod.",
})


# ---------------------------------------------------------------------------
# Language detection
# ---------------------------------------------------------------------------

class TestDetectLanguage(unittest.TestCase):

    def test_french_city_detected(self):
        self.assertEqual(_detect_language("Toulouse", None), "fr")

    def test_cdi_detected(self):
        self.assertEqual(_detect_language(None, "CDI - Paris"), "fr")

    def test_english_default(self):
        self.assertEqual(_detect_language("Berlin startup", "Remote EU"), "en")

    def test_none_context_returns_en(self):
        self.assertEqual(_detect_language(None, None), "en")


# ---------------------------------------------------------------------------
# JSON parsing
# ---------------------------------------------------------------------------

class TestParseJson(unittest.TestCase):

    def test_valid_json_list(self):
        data = json.dumps([{"a": 1}, {"b": 2}])
        result = _parse_json(data, fallback=[])
        self.assertEqual(len(result), 2)

    def test_valid_json_dict(self):
        data = json.dumps({"score": 4, "strengths": ["good"]})
        result = _parse_json(data, fallback={})
        self.assertEqual(result["score"], 4)

    def test_embedded_json_extracted(self):
        text = 'Voici le résultat:\n```json\n[{"q": "test"}]\n```'
        result = _parse_json(text, fallback=[])
        self.assertEqual(len(result), 1)

    def test_plain_text_returns_fallback(self):
        result = _parse_json("Voici ma réponse en texte.", fallback={"default": True})
        self.assertTrue(result.get("default"))

    def test_none_returns_fallback(self):
        result = _parse_json(None, fallback=[])
        self.assertEqual(result, [])


# ---------------------------------------------------------------------------
# Interview questions
# ---------------------------------------------------------------------------

class TestGenerateInterviewQuestions(unittest.TestCase):

    @patch("app.llm.interview_coach._call_llm")
    def test_returns_list_of_dicts(self, mock_llm):
        mock_llm.return_value = QUESTIONS_JSON
        result = generate_interview_questions(
            CANDIDATE_CTX, COMPANY_CTX, OPENING_CTX,
            interview_type="technical", n_questions=3, lang="fr",
        )
        self.assertIsInstance(result, list)
        self.assertEqual(len(result), 3)

    @patch("app.llm.interview_coach._call_llm")
    def test_each_question_has_required_keys(self, mock_llm):
        mock_llm.return_value = QUESTIONS_JSON
        result = generate_interview_questions(CANDIDATE_CTX, COMPANY_CTX)
        for q in result:
            self.assertIn("question_text", q)
            self.assertIn("question_type", q)
            self.assertIn("hint", q)

    @patch("app.llm.interview_coach._call_llm")
    def test_fallback_on_llm_failure(self, mock_llm):
        mock_llm.side_effect = ConnectionError("Ollama not running")
        result = generate_interview_questions(CANDIDATE_CTX, COMPANY_CTX)
        self.assertEqual(result, [])

    @patch("app.llm.interview_coach._call_llm")
    def test_fallback_on_invalid_json(self, mock_llm):
        mock_llm.return_value = "Voici des questions: 1. Question une..."
        result = generate_interview_questions(CANDIDATE_CTX, COMPANY_CTX)
        self.assertIsInstance(result, list)

    @patch("app.llm.interview_coach._call_llm")
    def test_lang_fr_used_when_specified(self, mock_llm):
        mock_llm.return_value = QUESTIONS_JSON
        generate_interview_questions(CANDIDATE_CTX, COMPANY_CTX, lang="fr")
        call_args = mock_llm.call_args
        # Check the prompt (first positional arg) uses French
        prompt = call_args[0][0]
        self.assertIn("français", prompt.lower())

    @patch("app.llm.interview_coach._call_llm")
    def test_no_opening_context(self, mock_llm):
        mock_llm.return_value = QUESTIONS_JSON
        result = generate_interview_questions(CANDIDATE_CTX, COMPANY_CTX)
        self.assertIsInstance(result, list)


# ---------------------------------------------------------------------------
# Response feedback
# ---------------------------------------------------------------------------

class TestGenerateResponseFeedback(unittest.TestCase):

    @patch("app.llm.interview_coach._call_llm")
    def test_returns_dict_with_required_keys(self, mock_llm):
        mock_llm.return_value = FEEDBACK_JSON
        result = generate_response_feedback(
            "Décrivez un projet.", "J'ai dirigé un pipeline ETL...", CANDIDATE_CTX, lang="fr",
        )
        self.assertIn("strengths", result)
        self.assertIn("gaps", result)
        self.assertIn("suggestion", result)
        self.assertIn("score", result)

    @patch("app.llm.interview_coach._call_llm")
    def test_score_is_integer(self, mock_llm):
        mock_llm.return_value = FEEDBACK_JSON
        result = generate_response_feedback("Q", "A", CANDIDATE_CTX)
        self.assertIsInstance(result["score"], int)

    @patch("app.llm.interview_coach._call_llm")
    def test_fallback_on_failure(self, mock_llm):
        mock_llm.side_effect = Exception("network error")
        result = generate_response_feedback("Q", "A", CANDIDATE_CTX)
        self.assertEqual(result["score"], 0)
        self.assertEqual(result["strengths"], [])

    @patch("app.llm.interview_coach._call_llm")
    def test_suggestion_is_string(self, mock_llm):
        mock_llm.return_value = FEEDBACK_JSON
        result = generate_response_feedback("Q", "A", CANDIDATE_CTX)
        self.assertIsInstance(result["suggestion"], str)


# ---------------------------------------------------------------------------
# Session debrief
# ---------------------------------------------------------------------------

class TestGenerateSessionDebrief(unittest.TestCase):

    @patch("app.llm.interview_coach._call_llm")
    def test_returns_dict_with_required_keys(self, mock_llm):
        mock_llm.return_value = DEBRIEF_JSON
        qa_pairs = [
            {"question_text": "Q1?", "answer_text": "A1", "score": 4},
            {"question_text": "Q2?", "answer_text": "A2", "score": 3},
        ]
        result = generate_session_debrief(qa_pairs, CANDIDATE_CTX, lang="fr")
        for key in ("strengths", "watch_points", "top_questions", "preparation_tips"):
            self.assertIn(key, result)

    @patch("app.llm.interview_coach._call_llm")
    def test_fallback_on_failure(self, mock_llm):
        mock_llm.side_effect = Exception("error")
        result = generate_session_debrief([], CANDIDATE_CTX)
        self.assertEqual(result["strengths"], [])
        self.assertEqual(result["preparation_tips"], [])

    @patch("app.llm.interview_coach._call_llm")
    def test_empty_qa_handled(self, mock_llm):
        mock_llm.return_value = DEBRIEF_JSON
        result = generate_session_debrief([], CANDIDATE_CTX)
        self.assertIsInstance(result, dict)


# ---------------------------------------------------------------------------
# Salary brief
# ---------------------------------------------------------------------------

class TestGenerateSalaryBrief(unittest.TestCase):

    @patch("app.llm.interview_coach._call_llm")
    def test_returns_dict_with_required_keys(self, mock_llm):
        mock_llm.return_value = SALARY_JSON
        result = generate_salary_brief(CANDIDATE_CTX, OPENING_CTX, COMPANY_CTX, lang="fr")
        self.assertIn("range_estimate", result)
        self.assertIn("candidate_arguments", result)
        self.assertIn("employer_counterarguments", result)

    @patch("app.llm.interview_coach._call_llm")
    def test_fallback_on_failure(self, mock_llm):
        mock_llm.side_effect = Exception("error")
        result = generate_salary_brief(CANDIDATE_CTX, None, COMPANY_CTX)
        self.assertEqual(result["range_estimate"], "unknown")

    @patch("app.llm.interview_coach._call_llm")
    def test_no_opening_context(self, mock_llm):
        mock_llm.return_value = SALARY_JSON
        result = generate_salary_brief(CANDIDATE_CTX, None, COMPANY_CTX)
        self.assertIsInstance(result, dict)


# ---------------------------------------------------------------------------
# Company brief
# ---------------------------------------------------------------------------

class TestGenerateCompanyBrief(unittest.TestCase):

    @patch("app.llm.interview_coach._call_llm")
    def test_returns_dict_with_required_keys(self, mock_llm):
        mock_llm.return_value = BRIEF_JSON
        result = generate_company_brief(COMPANY_CTX, CANDIDATE_CTX, lang="fr")
        for key in ("key_facts", "tech_signals", "questions_to_ask", "positioning_angle"):
            self.assertIn(key, result)

    @patch("app.llm.interview_coach._call_llm")
    def test_positioning_angle_is_string(self, mock_llm):
        mock_llm.return_value = BRIEF_JSON
        result = generate_company_brief(COMPANY_CTX, CANDIDATE_CTX)
        self.assertIsInstance(result["positioning_angle"], str)

    @patch("app.llm.interview_coach._call_llm")
    def test_fallback_on_failure(self, mock_llm):
        mock_llm.side_effect = ConnectionError("Ollama down")
        result = generate_company_brief(COMPANY_CTX, CANDIDATE_CTX)
        self.assertEqual(result["key_facts"], [])
        self.assertEqual(result["positioning_angle"], "")

    @patch("app.llm.interview_coach._call_llm")
    def test_english_prompt_used_for_en(self, mock_llm):
        mock_llm.return_value = BRIEF_JSON
        generate_company_brief(COMPANY_CTX, CANDIDATE_CTX, lang="en")
        call_args = mock_llm.call_args
        # System prompt should be the English version
        system = call_args[0][1]
        self.assertIn("You are", system)
        self.assertNotIn("Tu es", system)


if __name__ == "__main__":
    unittest.main()
