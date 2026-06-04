"""Tests for src/app/profile/skills_dialogue.py — EVO-0074."""

from __future__ import annotations

import json
import sqlite3
import unittest

from app.profile.skills_dialogue import (
    SessionResult,
    analyse_profile_gaps,
    generate_question,
    parse_answer,
    run_skills_session,
    _normalize_facts,
    _safe_parse_json,
    _is_ambiguous_answer,
    _merge_facts,
)


def _make_db() -> sqlite3.Connection:
    """Return an in-memory SQLite connection with the minimal schema."""
    conn = sqlite3.connect(":memory:")
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS user_profile (
            id INTEGER PRIMARY KEY,
            first_name TEXT,
            last_name TEXT,
            skills_required TEXT,
            skills_nice_to_have TEXT,
            onsite_zones TEXT,
            remote_level TEXT,
            user_id INTEGER
        );
        CREATE TABLE IF NOT EXISTS cv_profile (
            id INTEGER PRIMARY KEY,
            core_skills TEXT,
            education_entries TEXT,
            languages TEXT,
            target_roles TEXT,
            user_id INTEGER
        );
        CREATE TABLE IF NOT EXISTS user_skills (
            id INTEGER PRIMARY KEY,
            skill TEXT NOT NULL UNIQUE,
            category TEXT,
            source TEXT NOT NULL DEFAULT 'manual',
            years_experience REAL,
            context_notes TEXT,
            confidence REAL NOT NULL DEFAULT 1.0,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS profile_dialogue_log (
            id INTEGER PRIMARY KEY,
            session_id TEXT NOT NULL,
            asked_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            question TEXT NOT NULL,
            raw_answer TEXT NOT NULL,
            facts_extracted TEXT
        );
        """
    )
    return conn


class TestAnalyseProfileGaps(unittest.TestCase):

    def test_empty_profile_returns_all_gaps(self):
        conn = _make_db()
        gaps = analyse_profile_gaps(conn)
        self.assertIn("technical_skills", gaps)
        self.assertIn("languages", gaps)

    def test_rich_skills_skips_technical_gap(self):
        conn = _make_db()
        conn.execute(
            "INSERT INTO user_profile (id, user_id, skills_required) VALUES (1, 1, ?)",
            ("Python,JavaScript,SQL,Docker,Kubernetes,React,FastAPI,Postgres,Linux,Bash",),
        )
        conn.commit()
        gaps = analyse_profile_gaps(conn)
        self.assertNotIn("technical_skills", gaps)

    def test_cv_with_languages_skips_languages_gap(self):
        conn = _make_db()
        conn.execute(
            "INSERT INTO cv_profile (id, user_id, languages) VALUES (1, 1, ?)",
            (json.dumps(["French", "English"]),),
        )
        conn.commit()
        gaps = analyse_profile_gaps(conn)
        self.assertNotIn("languages", gaps)

    def test_cv_with_education_skips_education_gap(self):
        conn = _make_db()
        conn.execute(
            "INSERT INTO cv_profile (id, user_id, education_entries) VALUES (1, 1, ?)",
            (json.dumps([{"degree": "MSc Computer Science"}]),),
        )
        conn.commit()
        gaps = analyse_profile_gaps(conn)
        self.assertNotIn("education", gaps)

    def test_no_duplicates_in_gaps(self):
        conn = _make_db()
        gaps = analyse_profile_gaps(conn)
        self.assertEqual(len(gaps), len(set(gaps)))


class TestGenerateQuestion(unittest.TestCase):

    def test_returns_llm_output(self):
        def mock_llm(prompt: str) -> str:
            return "What programming languages have you used professionally?"

        question = generate_question("technical_skills", {}, mock_llm)
        self.assertEqual(question, "What programming languages have you used professionally?")

    def test_prompt_contains_domain_label(self):
        captured: list[str] = []

        def mock_llm(prompt: str) -> str:
            captured.append(prompt)
            return "A question"

        generate_question("devops_cloud", {"known_skills": "Python"}, mock_llm)
        self.assertTrue(any("DevOps" in p or "Cloud" in p for p in captured))

    def test_strips_whitespace(self):
        def mock_llm(prompt: str) -> str:
            return "   How many years of Python?   "

        question = generate_question("technical_skills", {}, mock_llm)
        self.assertEqual(question, "How many years of Python?")


class TestParseAnswer(unittest.TestCase):

    def _mock_llm_returns(self, payload: dict):
        def mock_llm(prompt: str) -> str:
            return json.dumps(payload)
        return mock_llm

    def test_basic_extraction(self):
        payload = {
            "skills": ["Python", "Django"],
            "years_by_skill": {"Python": 5, "Django": 3},
            "soft_skills": [],
            "sectors": [],
            "education": [],
            "languages": [],
            "context_notes": None,
        }
        facts = parse_answer("What do you know?", "Python 5 years, Django 3 years", self._mock_llm_returns(payload))
        self.assertEqual(facts["skills"], ["Python", "Django"])
        self.assertEqual(facts["years_by_skill"]["Python"], 5)

    def test_malformed_json_returns_empty(self):
        def mock_llm(prompt: str) -> str:
            return "Sorry, I cannot extract."

        facts = parse_answer("Q?", "A", mock_llm)
        self.assertIsInstance(facts, dict)
        self.assertEqual(facts.get("skills", []), [])

    def test_markdown_fenced_json(self):
        payload = {"skills": ["Rust"], "years_by_skill": {}, "soft_skills": [],
                   "sectors": [], "education": [], "languages": [], "context_notes": None}

        def mock_llm(prompt: str) -> str:
            return f"```json\n{json.dumps(payload)}\n```"

        facts = parse_answer("Q?", "I know Rust", mock_llm)
        self.assertIn("Rust", facts["skills"])


class TestNormalizeFacts(unittest.TestCase):

    def test_string_skills_split(self):
        raw = {"skills": "Python, Django, SQL"}
        facts = _normalize_facts(raw)
        self.assertEqual(facts["skills"], ["Python", "Django", "SQL"])

    def test_empty_inputs(self):
        facts = _normalize_facts({})
        self.assertEqual(facts["skills"], [])
        self.assertIsNone(facts["context_notes"])

    def test_filters_empty_strings(self):
        raw = {"skills": ["Python", "", "  "]}
        facts = _normalize_facts(raw)
        self.assertEqual(facts["skills"], ["Python"])


class TestSafeParseJson(unittest.TestCase):

    def test_clean_json(self):
        result = _safe_parse_json('{"key": "value"}')
        self.assertEqual(result, {"key": "value"})

    def test_fenced_json(self):
        result = _safe_parse_json('```json\n{"key": "value"}\n```')
        self.assertEqual(result, {"key": "value"})

    def test_garbage_returns_empty(self):
        result = _safe_parse_json("blah blah")
        self.assertEqual(result, {})

    def test_embedded_json(self):
        result = _safe_parse_json('Some text {"key": 1} more text')
        self.assertEqual(result, {"key": 1})


class TestIsAmbiguousAnswer(unittest.TestCase):

    def test_empty_answer_is_ambiguous(self):
        facts = {"skills": [], "soft_skills": [], "sectors": [], "education": [], "languages": []}
        self.assertTrue(_is_ambiguous_answer(facts))

    def test_has_skills_not_ambiguous(self):
        facts = {"skills": ["Python"], "soft_skills": [], "sectors": [], "education": [], "languages": []}
        self.assertFalse(_is_ambiguous_answer(facts))

    def test_only_notes_not_ambiguous(self):
        facts = {"skills": [], "soft_skills": [], "sectors": [], "education": [], "languages": [],
                 "context_notes": "Some notes"}
        self.assertFalse(_is_ambiguous_answer(facts))


class TestMergeFacts(unittest.TestCase):

    def test_merges_skills_no_duplicates(self):
        a = {"skills": ["Python", "SQL"], "soft_skills": [], "sectors": [],
             "education": [], "languages": [], "years_by_skill": {}, "context_notes": None}
        b = {"skills": ["SQL", "Docker"], "soft_skills": [], "sectors": [],
             "education": [], "languages": [], "years_by_skill": {}, "context_notes": None}
        merged = _merge_facts(a, b)
        self.assertEqual(merged["skills"], ["Python", "SQL", "Docker"])

    def test_merges_context_notes(self):
        a = {"skills": [], "soft_skills": [], "sectors": [], "education": [],
             "languages": [], "years_by_skill": {}, "context_notes": "Note A"}
        b = {"skills": [], "soft_skills": [], "sectors": [], "education": [],
             "languages": [], "years_by_skill": {}, "context_notes": "Note B"}
        merged = _merge_facts(a, b)
        self.assertIn("Note A", merged["context_notes"])
        self.assertIn("Note B", merged["context_notes"])


class TestRunSkillsSession(unittest.TestCase):

    def _make_llm(self, responses: list[str]):
        calls: list[str] = list(responses)

        def mock_llm(prompt: str) -> str:
            if calls:
                return calls.pop(0)
            return '{"skills":[],"years_by_skill":{},"soft_skills":[],"sectors":[],"education":[],"languages":[],"context_notes":null}'

        return mock_llm

    def _make_inputs(self, answers: list[str]):
        queue = list(answers)

        def mock_input(prompt: str = "") -> str:
            if queue:
                return queue.pop(0)
            return "stop"

        return mock_input

    def test_stop_immediately(self):
        conn = _make_db()
        outputs: list[str] = []
        llm = self._make_llm(["Generated question?"])
        result = run_skills_session(
            conn,
            llm,
            max_questions=5,
            input_fn=self._make_inputs(["stop"]),
            print_fn=outputs.append,
        )
        self.assertIsInstance(result, SessionResult)
        self.assertEqual(result.questions_asked, 0)

    def test_skip_question(self):
        conn = _make_db()
        outputs: list[str] = []
        llm = self._make_llm(["What languages do you know?", "A question", "Another question"])
        result = run_skills_session(
            conn,
            llm,
            max_questions=3,
            input_fn=self._make_inputs(["skip", "stop"]),
            print_fn=outputs.append,
        )
        self.assertEqual(result.questions_asked, 1)

    def test_skills_persisted_to_db(self):
        conn = _make_db()
        facts_json = json.dumps({
            "skills": ["Python", "FastAPI"],
            "years_by_skill": {"Python": 5},
            "soft_skills": [],
            "sectors": [],
            "education": [],
            "languages": [],
            "context_notes": None,
        })
        llm = self._make_llm(["What are your main languages?", facts_json])
        run_skills_session(
            conn,
            llm,
            max_questions=1,
            input_fn=self._make_inputs(["Python 5 years, FastAPI"]),
            print_fn=lambda _: None,
        )
        rows = conn.execute("SELECT skill FROM user_skills;").fetchall()
        skill_names = [r[0] for r in rows]
        self.assertIn("Python", skill_names)
        self.assertIn("FastAPI", skill_names)

    def test_dialogue_log_written(self):
        conn = _make_db()
        facts_json = json.dumps({
            "skills": ["Docker"],
            "years_by_skill": {},
            "soft_skills": [],
            "sectors": [],
            "education": [],
            "languages": [],
            "context_notes": None,
        })
        llm = self._make_llm(["Tell me about your DevOps skills?", facts_json])
        run_skills_session(
            conn,
            llm,
            max_questions=1,
            input_fn=self._make_inputs(["Docker"]),
            print_fn=lambda _: None,
        )
        rows = conn.execute("SELECT question, raw_answer FROM profile_dialogue_log;").fetchall()
        self.assertEqual(len(rows), 1)
        self.assertIn("Docker", rows[0][1])

    def test_max_questions_respected(self):
        conn = _make_db()
        # LLM alternates: question, parse_result, question, parse_result ...
        llm_responses: list[str] = []
        for _ in range(20):
            llm_responses.append("A question?")
            llm_responses.append(json.dumps({
                "skills": [], "years_by_skill": {}, "soft_skills": [],
                "sectors": [], "education": [], "languages": [], "context_notes": None,
            }))
        llm = self._make_llm(llm_responses)

        answers = ["some answer"] * 20

        result = run_skills_session(
            conn,
            llm,
            max_questions=3,
            input_fn=self._make_inputs(answers),
            print_fn=lambda _: None,
        )
        self.assertLessEqual(result.questions_asked, 3)

    def test_session_result_type(self):
        conn = _make_db()
        llm = self._make_llm(["Q?", '{"skills":["Go"],"years_by_skill":{},"soft_skills":[],"sectors":[],"education":[],"languages":[],"context_notes":null}'])
        result = run_skills_session(
            conn,
            llm,
            max_questions=1,
            input_fn=self._make_inputs(["Go"]),
            print_fn=lambda _: None,
        )
        self.assertIsInstance(result, SessionResult)
        self.assertIsInstance(result.skills_added, list)
        self.assertIsInstance(result.fields_updated, list)
        self.assertIsInstance(result.questions_asked, int)


if __name__ == "__main__":
    unittest.main()
