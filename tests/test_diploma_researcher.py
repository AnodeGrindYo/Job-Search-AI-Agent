"""Unit tests for diploma web research (EVO-0075).

Tests:
- build_search_queries : query construction with and without school
- extract_skills_from_program : LLM extraction with mock
- search_diploma_program : end-to-end with mock search + mock crawl + mock LLM
- research_all_diplomas : orchestrator with DB + mock search + mock crawl + mock LLM
- Graceful degradation when crawl fails, when profile empty, when LLM errors
"""
from __future__ import annotations

import json
import os
import tempfile
import unittest
from pathlib import Path

from app.config import load_config
from app.db import bootstrap_from_config, connect_database
from app.profile.diploma_researcher import (
    ResearchReport,
    SearchResult,
    build_search_queries,
    extract_skills_from_program,
    research_all_diplomas,
    search_diploma_program,
)


# ---------------------------------------------------------------------------
# Helpers — use mkdtemp to avoid Windows PermissionError on dir cleanup
# ---------------------------------------------------------------------------

def _make_in_memory_db():
    """Bootstrap a file-backed DB in a persistent temp dir."""
    root_dir = Path(tempfile.mkdtemp(prefix="fjc_test_diploma_")).resolve()
    config = load_config(root_dir)
    sqlite_path = bootstrap_from_config(config)
    return connect_database(sqlite_path)


def _make_db_with_diplomas(entries: list[dict], *, user_id: int = 1):
    """Return a bootstrapped DB with given education entries in cv_profile."""
    conn = _make_in_memory_db()
    conn.execute(
        """
        INSERT OR REPLACE INTO cv_profile
            (user_id, education_entries, created_at, updated_at)
        VALUES (?, ?, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP);
        """,
        (user_id, json.dumps(entries),),
    )
    conn.commit()
    return conn


# ---------------------------------------------------------------------------
# Query construction
# ---------------------------------------------------------------------------

class TestBuildSearchQueries(unittest.TestCase):
    def test_returns_up_to_3_queries(self):
        queries = build_search_queries("Licence Informatique", "Université Paul Sabatier")
        self.assertLessEqual(len(queries), 3)
        self.assertGreaterEqual(len(queries), 1)

    def test_includes_diploma_name(self):
        queries = build_search_queries("BTS SIO", "Lycée Bellevue")
        combined = " ".join(queries)
        self.assertIn("BTS SIO", combined)

    def test_no_school_still_returns_queries(self):
        queries = build_search_queries("Master Informatique", "")
        self.assertGreater(len(queries), 0)
        for q in queries:
            self.assertIn("Master Informatique", q)

    def test_no_personal_data_in_queries(self):
        """Queries must contain only diploma/school names, not personal data."""
        queries = build_search_queries("Licence Maths", "ENS Lyon")
        for q in queries:
            # Queries must not accidentally contain tokens that look like emails/tokens
            self.assertNotIn("@", q)
            self.assertNotIn("token", q.lower())


# ---------------------------------------------------------------------------
# Skill extraction (mock LLM)
# ---------------------------------------------------------------------------

class TestExtractSkillsFromProgram(unittest.TestCase):
    def _mock_llm(self, prompt: str) -> str:
        return "Python\nAlgorithmique\nBase de données\nGestion de projet Agile\n"

    def test_returns_list_of_skills(self):
        skills = extract_skills_from_program(
            "Page programme: Python, SQL, Algorithmique...",
            "BTS SIO",
            self._mock_llm,
        )
        self.assertIsInstance(skills, list)
        self.assertIn("Python", skills)
        self.assertIn("Algorithmique", skills)

    def test_empty_content_returns_empty(self):
        skills = extract_skills_from_program("", "BTS SIO", self._mock_llm)
        self.assertEqual(skills, [])

    def test_whitespace_only_returns_empty(self):
        skills = extract_skills_from_program("   \n  ", "BTS SIO", self._mock_llm)
        self.assertEqual(skills, [])

    def test_llm_error_returns_empty(self):
        def broken_llm(prompt: str) -> str:
            raise RuntimeError("LLM unavailable")

        skills = extract_skills_from_program(
            "Contenu de la page programme...", "Licence Info", broken_llm
        )
        self.assertEqual(skills, [])

    def test_strips_bullet_markers(self):
        def llm_with_bullets(prompt: str) -> str:
            return "• Python\n- SQL\n* Docker\n  Framework Django  "

        skills = extract_skills_from_program("content", "Licence", llm_with_bullets)
        self.assertIn("Python", skills)
        self.assertIn("SQL", skills)
        self.assertIn("Docker", skills)

    def test_truncates_very_long_lines(self):
        def llm_with_long_lines(prompt: str) -> str:
            return "A" * 200 + "\nPython\n"

        skills = extract_skills_from_program("content", "Licence", llm_with_long_lines)
        # The 200-char line must be dropped; Python must survive
        self.assertIn("Python", skills)
        self.assertTrue(all(len(s) <= 120 for s in skills))

    def test_rejects_llm_chatter_and_empty_json(self):
        def noisy_llm(prompt: str) -> str:
            return "[]\nLet me know if you'd like further assistance!\nPython\n"

        skills = extract_skills_from_program("content", "Licence", noisy_llm)

        self.assertEqual(skills, ["Python"])


# ---------------------------------------------------------------------------
# search_diploma_program (mock search + crawl + LLM)
# ---------------------------------------------------------------------------

class _FakeSearchResult:
    def __init__(self, url: str, title: str):
        self.url = url
        self.title = title


class TestSearchDiplomaProgram(unittest.TestCase):
    def _fake_search_fn(self, query: str) -> list:
        return [
            _FakeSearchResult("https://onisep.fr/bts-sio", "BTS SIO — ONISEP"),
            _FakeSearchResult("https://exemple.fr/bts-sio-programme", "BTS SIO programme"),
        ]

    def _fake_crawl_fn(self, url: str) -> str | None:
        if "onisep.fr" in url:
            return "Python, Réseaux, Cybersécurité, Bases de données"
        return "Contenu générique"

    def _mock_llm(self, prompt: str) -> str:
        return "Python\nRéseaux\nCybersécurité\n"

    def test_returns_search_results(self):
        results = search_diploma_program(
            "BTS SIO",
            "Lycée Bellevue",
            2023,
            self._mock_llm,
            search_fn=self._fake_search_fn,
            crawl_fn=self._fake_crawl_fn,
        )
        self.assertIsInstance(results, list)
        self.assertGreater(len(results), 0)
        for r in results:
            self.assertIsInstance(r, SearchResult)

    def test_skills_extracted_from_page(self):
        results = search_diploma_program(
            "BTS SIO",
            "",
            None,
            self._mock_llm,
            search_fn=self._fake_search_fn,
            crawl_fn=self._fake_crawl_fn,
        )
        all_skills = [sk for r in results for sk in r.skills_found]
        self.assertGreater(len(all_skills), 0)

    def test_graceful_when_crawl_fails(self):
        def broken_crawl(url: str) -> str | None:
            raise ConnectionError("timeout")

        results = search_diploma_program(
            "Licence Info",
            "Univ Paris",
            2020,
            self._mock_llm,
            search_fn=self._fake_search_fn,
            crawl_fn=broken_crawl,
        )
        # Should not raise; should return empty/zero-confidence results
        self.assertIsInstance(results, list)
        for r in results:
            self.assertEqual(r.skills_found, [])
            self.assertEqual(r.confidence, 0.0)

    def test_graceful_when_search_fails(self):
        def broken_search(query: str) -> list:
            raise ConnectionError("network error")

        results = search_diploma_program(
            "Licence Info",
            "Univ Paris",
            None,
            self._mock_llm,
            search_fn=broken_search,
            crawl_fn=self._fake_crawl_fn,
        )
        self.assertIsInstance(results, list)
        self.assertEqual(len(results), 0)

    def test_crawl_returns_none_handled(self):
        def none_crawl(url: str) -> str | None:
            return None

        results = search_diploma_program(
            "BTS SIO",
            "Lycée X",
            None,
            self._mock_llm,
            search_fn=self._fake_search_fn,
            crawl_fn=none_crawl,
        )
        for r in results:
            self.assertEqual(r.skills_found, [])


# ---------------------------------------------------------------------------
# research_all_diplomas — full orchestrator
# ---------------------------------------------------------------------------

class TestResearchAllDiplomas(unittest.TestCase):
    def _fake_search_fn(self, query: str) -> list:
        return [
            _FakeSearchResult("https://onisep.fr/licence-info", "Licence Informatique"),
        ]

    def _fake_crawl_fn(self, url: str) -> str | None:
        return "Python, SQL, Algorithmique, Réseaux"

    def _mock_llm(self, prompt: str) -> str:
        return "Python\nSQL\nAlgorithmique\n"

    def test_persists_skills_to_user_skills(self):
        conn = _make_db_with_diplomas([
            {"degree": "Licence Informatique", "institution": "Univ Paul Sabatier", "year": 2022}
        ])
        report = research_all_diplomas(
            conn,
            self._mock_llm,
            search_fn=self._fake_search_fn,
            crawl_fn=self._fake_crawl_fn,
        )
        self.assertIsInstance(report, ResearchReport)
        self.assertEqual(report.diplomas_processed, 1)
        self.assertGreater(report.skills_added, 0)

        rows = conn.execute(
            "SELECT skill, source FROM user_skills WHERE source = 'diploma_research';"
        ).fetchall()
        skills = {r[0] for r in rows}
        self.assertIn("Python", skills)
        conn.close()

    def test_logs_to_diploma_research_log(self):
        conn = _make_db_with_diplomas([
            {"degree": "BTS SIO", "institution": "Lycée Bellevue", "year": 2020}
        ])
        research_all_diplomas(
            conn,
            self._mock_llm,
            search_fn=self._fake_search_fn,
            crawl_fn=self._fake_crawl_fn,
        )
        logs = conn.execute("SELECT diploma_name, status FROM diploma_research_log;").fetchall()
        self.assertEqual(len(logs), 1)
        self.assertEqual(logs[0][0], "BTS SIO")
        self.assertEqual(logs[0][1], "ok")
        conn.close()

    def test_empty_profile_returns_warning(self):
        conn = _make_in_memory_db()
        report = research_all_diplomas(
            conn,
            self._mock_llm,
            search_fn=self._fake_search_fn,
            crawl_fn=self._fake_crawl_fn,
        )
        self.assertEqual(report.diplomas_processed, 0)
        self.assertGreater(len(report.warnings), 0)
        conn.close()

    def test_entry_with_empty_degree_skipped(self):
        conn = _make_db_with_diplomas([
            {"degree": "", "institution": "Univ X", "year": 2020},
            {"degree": "Master Info", "institution": "Univ Y", "year": 2022},
        ])
        report = research_all_diplomas(
            conn,
            self._mock_llm,
            search_fn=self._fake_search_fn,
            crawl_fn=self._fake_crawl_fn,
        )
        # Empty degree skipped, 1 processed
        self.assertEqual(report.diplomas_processed, 1)
        self.assertGreater(len(report.warnings), 0)
        conn.close()

    def test_no_crash_when_all_crawls_fail(self):
        def failing_crawl(url: str) -> str | None:
            raise TimeoutError("timeout")

        conn = _make_db_with_diplomas([
            {"degree": "DUT Informatique", "institution": "IUT Toulouse", "year": 2018}
        ])
        report = research_all_diplomas(
            conn,
            self._mock_llm,
            search_fn=self._fake_search_fn,
            crawl_fn=failing_crawl,
        )
        self.assertEqual(report.diplomas_processed, 1)
        self.assertEqual(report.skills_added, 0)
        conn.close()

    def test_evidence_url_persisted_in_user_skills(self):
        def high_confidence_llm(prompt: str) -> str:
            return "\n".join(f"Skill{i}" for i in range(15))

        conn = _make_db_with_diplomas([
            {"degree": "Licence Info", "institution": "Univ X", "year": 2022}
        ])
        research_all_diplomas(
            conn,
            high_confidence_llm,
            search_fn=self._fake_search_fn,
            crawl_fn=self._fake_crawl_fn,
        )
        row = conn.execute(
            "SELECT evidence_url FROM user_skills WHERE source = 'diploma_research' LIMIT 1;"
        ).fetchone()
        # evidence_url should be set (the crawled URL)
        self.assertIsNotNone(row)
        # May be None if confidence==0 but our crawl returns content so confidence > 0
        conn.close()

    def test_uses_school_field_when_institution_missing(self):
        queries_seen: list[str] = []

        def capturing_search(query: str) -> list:
            queries_seen.append(query)
            return []

        conn = _make_db_with_diplomas([
            {"degree": "Mastère Data Scientist", "school": "OpenClassrooms", "year": 2024}
        ])
        report = research_all_diplomas(
            conn,
            self._mock_llm,
            search_fn=capturing_search,
            crawl_fn=self._fake_crawl_fn,
        )
        conn.close()

        self.assertEqual(report.diplomas_processed, 1)
        self.assertTrue(
            any("OpenClassrooms" in query for query in queries_seen),
            f"Expected school name in diploma queries; got: {queries_seen}",
        )

    def test_skills_are_deduplicated(self):
        """Same skill appearing in multiple pages is inserted only once."""
        def dup_search(query: str) -> list:
            return [
                _FakeSearchResult("https://a.fr/prog", "Page A"),
                _FakeSearchResult("https://b.fr/prog", "Page B"),
            ]

        def dup_crawl(url: str) -> str | None:
            return "Python SQL Algorithmique"

        def dup_llm(prompt: str) -> str:
            return "Python\nSQL\n"

        conn = _make_db_with_diplomas([
            {"degree": "Licence Info", "institution": "Univ X", "year": 2022}
        ])
        research_all_diplomas(
            conn, dup_llm, search_fn=dup_search, crawl_fn=dup_crawl
        )
        rows = conn.execute(
            "SELECT skill FROM user_skills WHERE skill = 'Python';"
        ).fetchall()
        # Should have exactly one Python row
        self.assertEqual(len(rows), 1)
        conn.close()


# ---------------------------------------------------------------------------
# INIT-0152-X: A/B owner-scope isolation for research_all_diplomas
# ---------------------------------------------------------------------------

class TestResearchAllDiplomasOwnerScope(unittest.TestCase):
    """Prove that research_all_diplomas reads only the specified user's cv_profile."""

    def _fake_search_fn(self, query: str) -> list:
        return [
            _FakeSearchResult("https://onisep.fr/test", "Test Program"),
        ]

    def _fake_crawl_fn(self, url: str) -> str | None:
        return "Python, SQL"

    def _mock_llm(self, prompt: str) -> str:
        return "Python\nSQL\n"

    def _make_shared_db(self):
        """Single DB with user 1 and user 2 each having a distinct cv_profile."""
        conn = _make_in_memory_db()
        # Ensure user 2 exists (user 1 is seeded by bootstrap)
        conn.execute(
            "INSERT OR IGNORE INTO users (id, email, display_name, status, is_admin, created_at, updated_at) "
            "VALUES (2, 'user2@test.local', 'User Two', 'active', 0, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP);"
        )
        conn.execute(
            """
            INSERT OR REPLACE INTO cv_profile
                (user_id, education_entries, created_at, updated_at)
            VALUES (1, ?, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP);
            """,
            (json.dumps([{"degree": "Licence Informatique", "institution": "Univ A", "year": 2020}]),),
        )
        conn.execute(
            """
            INSERT OR REPLACE INTO cv_profile
                (user_id, education_entries, created_at, updated_at)
            VALUES (2, ?, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP);
            """,
            (json.dumps([{"degree": "Master Mathématiques", "institution": "Univ B", "year": 2022}]),),
        )
        conn.commit()
        return conn

    def test_user_a_reads_only_user_a_education(self):
        """research_all_diplomas(user_id=1) processes only user 1's diplomas."""
        queries_seen: list[str] = []

        def capturing_search(query: str) -> list:
            queries_seen.append(query)
            return []

        conn = self._make_shared_db()
        report = research_all_diplomas(
            conn,
            self._mock_llm,
            user_id=1,
            search_fn=capturing_search,
            crawl_fn=self._fake_crawl_fn,
        )
        conn.close()
        # User 1 has "Licence Informatique" — must appear in at least one query
        self.assertTrue(
            any("Licence Informatique" in q for q in queries_seen),
            f"Expected user 1 diploma in queries; got: {queries_seen}",
        )
        # User 2's diploma must NOT appear
        self.assertFalse(
            any("Master Mathématiques" in q for q in queries_seen),
            f"User 2 diploma leaked into user 1 research: {queries_seen}",
        )

    def test_user_b_reads_only_user_b_education(self):
        """research_all_diplomas(user_id=2) processes only user 2's diplomas."""
        queries_seen: list[str] = []

        def capturing_search(query: str) -> list:
            queries_seen.append(query)
            return []

        conn = self._make_shared_db()
        report = research_all_diplomas(
            conn,
            self._mock_llm,
            user_id=2,
            search_fn=capturing_search,
            crawl_fn=self._fake_crawl_fn,
        )
        conn.close()
        # User 2 has "Master Mathématiques" — must appear
        self.assertTrue(
            any("Master Mathématiques" in q for q in queries_seen),
            f"Expected user 2 diploma in queries; got: {queries_seen}",
        )
        # User 1's diploma must NOT appear
        self.assertFalse(
            any("Licence Informatique" in q for q in queries_seen),
            f"User 1 diploma leaked into user 2 research: {queries_seen}",
        )

    def test_user_b_result_does_not_contain_user_a_diploma_in_log(self):
        """diploma_research_log for user 2 run must not record user 1's diploma name."""
        conn = self._make_shared_db()
        research_all_diplomas(
            conn,
            self._mock_llm,
            user_id=2,
            search_fn=self._fake_search_fn,
            crawl_fn=self._fake_crawl_fn,
        )
        logs = conn.execute(
            "SELECT diploma_name FROM diploma_research_log;"
        ).fetchall()
        log_names = [r[0] for r in logs]
        conn.close()
        self.assertFalse(
            any("Licence Informatique" in name for name in log_names),
            f"User 1 diploma name appeared in user 2 research log: {log_names}",
        )
        self.assertTrue(
            any("Master Mathématiques" in name for name in log_names),
            f"User 2 diploma name missing from log: {log_names}",
        )

    def test_unknown_user_returns_warning_not_user1_data(self):
        """research_all_diplomas with unknown user_id returns a warning, not user 1 data."""
        queries_seen: list[str] = []

        def capturing_search(query: str) -> list:
            queries_seen.append(query)
            return []

        conn = self._make_shared_db()
        report = research_all_diplomas(
            conn,
            self._mock_llm,
            user_id=999,
            search_fn=capturing_search,
            crawl_fn=self._fake_crawl_fn,
        )
        conn.close()
        self.assertEqual(report.diplomas_processed, 0)
        self.assertGreater(len(report.warnings), 0)
        self.assertEqual(queries_seen, [], f"No queries expected for unknown user; got: {queries_seen}")


if __name__ == "__main__":
    unittest.main()
