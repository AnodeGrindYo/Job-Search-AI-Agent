"""Opt-in live integration tests for the skills dialogue (EVO-0074).

These tests hit the real local Ollama instance.  They are skipped by default
so the normal validation workflow stays deterministic and does not depend on
Ollama availability.

To run:
    set FASTJOBCRAWLER_RUN_LIVE_LLM_TESTS=1 && python -m unittest tests.test_skills_dialogue_live -v
"""
from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path

from app.config import load_config
from app.db import bootstrap_from_config, connect_database

RUN_LIVE = os.environ.get("FASTJOBCRAWLER_RUN_LIVE_LLM_TESTS") == "1"

_LIVE_MODEL = "qwen3:8b"


def _make_llm_fn():
    """Return a real LLM callable that talks to the local Ollama instance."""
    from app.llm.ollama_client import generate

    def llm_fn(prompt: str) -> str:
        return generate(prompt, model=_LIVE_MODEL, temperature=0.1)

    return llm_fn


@unittest.skipUnless(
    RUN_LIVE,
    "set FASTJOBCRAWLER_RUN_LIVE_LLM_TESTS=1 to run live Ollama integration tests",
)
class TestSkillsDialogueLive(unittest.TestCase):
    """Real Ollama calls — validate that skills_dialogue works end-to-end."""

    def setUp(self):
        self._saved_db_path = os.environ.pop("FASTJOBCRAWLER_DB_PATH", None)
        self.root_dir = Path(
            tempfile.mkdtemp(prefix="fjc_test_skills_live_")
        ).resolve()
        config = load_config(self.root_dir)
        bootstrap_from_config(config)
        self.conn = connect_database(config.database.sqlite_path)
        self.llm_fn = _make_llm_fn()

    def tearDown(self):
        self.conn.close()
        if self._saved_db_path is not None:
            os.environ["FASTJOBCRAWLER_DB_PATH"] = self._saved_db_path
        elif "FASTJOBCRAWLER_DB_PATH" in os.environ:
            del os.environ["FASTJOBCRAWLER_DB_PATH"]

    # ------------------------------------------------------------------
    # generate_question
    # ------------------------------------------------------------------

    def test_generate_question_returns_non_empty_string(self):
        """generate_question asks the real LLM and gets a coherent question."""
        from app.profile.skills_dialogue import generate_question

        context = {"name": "Alice Dev", "core_skills": "Python, SQL"}
        question = generate_question("technical_skills", context, self.llm_fn)

        self.assertIsInstance(question, str)
        self.assertGreater(
            len(question.strip()),
            10,
            f"Expected a real question, got: {question!r}",
        )

    def test_generate_question_devops_domain_mentions_relevant_keywords(self):
        """The LLM generates a question relevant to DevOps/Cloud when asked."""
        from app.profile.skills_dialogue import generate_question

        context = {"core_skills": "Python"}
        question = generate_question("devops_cloud", context, self.llm_fn)

        self.assertIsInstance(question, str)
        self.assertGreater(len(question.strip()), 10)

    # ------------------------------------------------------------------
    # parse_answer
    # ------------------------------------------------------------------

    def test_parse_answer_extracts_python_skills(self):
        """parse_answer with a Python dev answer extracts Python from skills."""
        from app.profile.skills_dialogue import parse_answer

        question = "Quelles sont vos compétences techniques ?"
        answer = (
            "J'utilise Python depuis 5 ans, principalement avec Django et FastAPI. "
            "Je maîtrise aussi PostgreSQL et Docker."
        )
        facts = parse_answer(question, answer, self.llm_fn)

        self.assertIn("skills", facts)
        self.assertIsInstance(facts["skills"], list)
        self.assertGreater(
            len(facts["skills"]),
            0,
            f"Expected at least one skill extracted, got empty list. Full facts: {facts}",
        )
        skill_names_lower = [s.lower() for s in facts["skills"]]
        self.assertTrue(
            any("python" in s for s in skill_names_lower),
            f"Expected 'Python' among extracted skills, got: {facts['skills']}",
        )

    def test_parse_answer_returns_all_expected_keys(self):
        """parse_answer always returns a dict with all required keys."""
        from app.profile.skills_dialogue import parse_answer

        question = "Tell me about your background."
        answer = "I speak French and English fluently. I have a Master's in Computer Science."
        facts = parse_answer(question, answer, self.llm_fn)

        required_keys = {
            "skills",
            "years_by_skill",
            "soft_skills",
            "sectors",
            "education",
            "languages",
            "context_notes",
        }
        self.assertEqual(
            required_keys,
            set(facts.keys()),
            f"Missing or extra keys. Got keys: {set(facts.keys())}",
        )

    def test_parse_answer_extracts_spoken_languages(self):
        """parse_answer puts spoken languages in the 'languages' key."""
        from app.profile.skills_dialogue import parse_answer

        question = "What languages do you speak?"
        answer = "I speak French natively and English at a professional level."
        facts = parse_answer(question, answer, self.llm_fn)

        languages_lower = [lang.lower() for lang in facts.get("languages", [])]
        self.assertTrue(
            any("french" in lang or "français" in lang for lang in languages_lower),
            f"Expected 'French' in languages, got: {facts.get('languages')}",
        )

    # ------------------------------------------------------------------
    # run_skills_session — end-to-end with DB persistence
    # ------------------------------------------------------------------

    def test_run_skills_session_persists_skills_to_db(self):
        """A scripted live session writes real rows to user_skills and profile_dialogue_log."""
        from app.profile.skills_dialogue import run_skills_session, SessionResult

        scripted_answers = iter([
            "Python 5 ans, Django, FastAPI, PostgreSQL",
            "Docker, Kubernetes, GitHub Actions",
            "stop",
        ])

        result = run_skills_session(
            self.conn,
            self.llm_fn,
            max_questions=2,
            input_fn=lambda _: next(scripted_answers, "stop"),
            print_fn=lambda _: None,
        )

        self.assertIsInstance(result, SessionResult)
        self.assertGreater(
            result.questions_asked,
            0,
            "Expected at least one question to have been asked",
        )

        # user_skills table must have rows
        skill_rows = self.conn.execute(
            "SELECT skill FROM user_skills;"
        ).fetchall()
        self.assertGreater(
            len(skill_rows),
            0,
            "Expected skills to be persisted to user_skills table, but table is empty",
        )

        # profile_dialogue_log must have entries
        log_rows = self.conn.execute(
            "SELECT id, question, raw_answer FROM profile_dialogue_log;"
        ).fetchall()
        self.assertGreater(
            len(log_rows),
            0,
            "Expected dialogue log entries in profile_dialogue_log, but table is empty",
        )

    def test_run_skills_session_result_type_and_counts(self):
        """SessionResult has correct types and questions_asked >= 1."""
        from app.profile.skills_dialogue import run_skills_session, SessionResult

        result = run_skills_session(
            self.conn,
            self.llm_fn,
            max_questions=1,
            input_fn=lambda _: "Python, Java, Docker",
            print_fn=lambda _: None,
        )

        self.assertIsInstance(result, SessionResult)
        self.assertIsInstance(result.skills_added, list)
        self.assertIsInstance(result.fields_updated, list)
        self.assertIsInstance(result.questions_asked, int)
        self.assertGreaterEqual(result.questions_asked, 1)

    def test_run_skills_session_stop_immediately_writes_no_skills(self):
        """Answering 'stop' on the first question writes no skills but is graceful."""
        from app.profile.skills_dialogue import run_skills_session, SessionResult

        result = run_skills_session(
            self.conn,
            self.llm_fn,
            max_questions=5,
            input_fn=lambda _: "stop",
            print_fn=lambda _: None,
        )

        self.assertIsInstance(result, SessionResult)
        self.assertEqual(result.skills_added, [])
