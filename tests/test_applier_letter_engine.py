"""Tests for applier.letter_engine — EVO-0025-A.

Covers:
* build_user_context_from_db — identity fields, FastJobCrawler injection
* generate_and_persist_letter — round-trip with mock LLM for targeted and
  spontaneous applications; idempotent update; error cases
"""

from __future__ import annotations

import json
import os
import shutil
import sqlite3
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from app.config import load_config
from app.db import bootstrap_from_config, connect_database
from app.applier.letter_engine import (
    build_user_context_from_db,
    generate_and_persist_letter,
    query_openings_pending_letters,
)


# ---------------------------------------------------------------------------
# Shared test base
# ---------------------------------------------------------------------------

class _LetterEngineTestBase(unittest.TestCase):
    """Bootstrapped in-memory SQLite via temp root dir."""

    def setUp(self):
        self._saved_db = os.environ.pop("FASTJOBCRAWLER_DB_PATH", None)
        self.root_dir = Path(tempfile.mkdtemp(prefix="fjc_test_le_")).resolve()
        config = load_config(self.root_dir)
        bootstrap_from_config(config)
        self.connection = connect_database(config.database.sqlite_path)

    def tearDown(self):
        self.connection.close()
        shutil.rmtree(self.root_dir, ignore_errors=True)
        if self._saved_db is not None:
            os.environ["FASTJOBCRAWLER_DB_PATH"] = self._saved_db

    # --- convenience seeders ---

    def _seed_company(self, company_id: int = 1, name: str = "TestCorp") -> None:
        self.connection.execute(
            "INSERT OR IGNORE INTO companies (id, name, canonical_name)"
            " VALUES (?, ?, ?);",
            (company_id, name, name.lower()),
        )
        self.connection.commit()

    def _seed_opening(
        self,
        opening_id: int = 1,
        company_id: int = 1,
        title: str = "Développeur Python",
        description_text: str | None = None,
        relevance_reasons: str | None = None,
    ) -> None:
        self.connection.execute(
            "INSERT OR IGNORE INTO job_openings"
            " (id, company_id, raw_title, description_text, relevance_reasons, relevance_score)"
            " VALUES (?, ?, ?, ?, ?, 1.0);",
            (opening_id, company_id, title, description_text, relevance_reasons),
        )
        self.connection.commit()


    def _seed_cv_profile(self) -> None:
        from app.cv_profile import upsert_cv_profile

        upsert_cv_profile(
            self.connection,
            headline="Assistant polyvalent",
            summary="Profil orienté organisation et relation client.",
            target_roles=["Assistant polyvalent"],
            core_skills=["organisation", "relation client", "accueil"],
            experiences=[
                {
                    "title": "Assistant",
                    "company": "Structure Test",
                    "description": "Organisation de dossiers et accueil de clients.",
                    "skills": ["organisation", "accueil"],
                }
            ],
            education_entries=[
                {
                    "degree": "Formation gestion administrative",
                    "institution": "Centre Test",
                    "description": "Classement, saisie de données et accueil téléphonique.",
                    "skills": ["gestion administrative", "saisie de données"],
                }
            ],
        )


# ---------------------------------------------------------------------------
# build_user_context_from_db
# ---------------------------------------------------------------------------

class TestBuildUserContextFromDb(_LetterEngineTestBase):

    def test_legacy_context_no_longer_injects_fastjobcrawler_evidence(self):
        """FastJobCrawler must not be injected unless it is real user evidence."""
        ctx = build_user_context_from_db(self.connection)
        self.assertEqual(ctx, "(profil non configuré)")
        self.assertNotIn("FastJobCrawler", ctx)

    def test_identity_fields_included_when_set(self):
        """first_name, last_name, email appear in context after upsert."""
        from app.qualification.profile import upsert_profile
        upsert_profile(
            self.connection,
            first_name="Alice",
            last_name="Martin",
            email="alice@example.com",
        )
        ctx = build_user_context_from_db(self.connection)
        self.assertIn("Alice", ctx)
        self.assertIn("Martin", ctx)
        self.assertIn("alice@example.com", ctx)

    def test_skills_required_included(self):
        from app.qualification.profile import upsert_profile
        upsert_profile(self.connection, skills_required=["Python", "FastAPI"])
        ctx = build_user_context_from_db(self.connection)
        self.assertIn("Python", ctx)
        self.assertIn("FastAPI", ctx)

    def test_cv_profile_headline_and_summary_included(self):
        from app.cv_profile import get_cv_profile
        self.connection.execute(
            "INSERT OR REPLACE INTO cv_profile"
            " (id, headline, summary)"
            " VALUES (1, 'Lead Dev Python', 'Expert en systèmes distribués.');",
        )
        self.connection.commit()
        ctx = build_user_context_from_db(self.connection)
        self.assertIn("Lead Dev Python", ctx)
        self.assertIn("Expert en systèmes distribués.", ctx)

    def test_github_repos_section_omitted_when_empty(self):
        ctx = build_user_context_from_db(self.connection)
        self.assertNotIn("Projets GitHub notables", ctx)

    def test_github_repos_included_when_available(self):
        from app.github_skills.persistence import upsert_github_repos

        upsert_github_repos(
            self.connection,
            [
                {
                    "repo_name": "portfolio-api",
                    "description": "API locale pour automatiser la prospection.",
                    "stars": 3,
                    "languages_json": json.dumps({"Python": 1000}),
                    "topics_json": json.dumps(["fastapi", "sqlite"]),
                }
            ],
        )

        ctx = build_user_context_from_db(self.connection)

        self.assertIn("Projets GitHub notables", ctx)
        self.assertIn("portfolio-api", ctx)
        self.assertIn("API locale pour automatiser la prospection.", ctx)
        self.assertIn("langage principal: Python", ctx)

    def test_github_repos_prioritized_by_target_topic_before_stars(self):
        from app.github_skills.persistence import upsert_github_repos

        upsert_github_repos(
            self.connection,
            [
                {
                    "repo_name": "popular-react-app",
                    "description": "Application front-end.",
                    "stars": 100,
                    "languages_json": json.dumps({"TypeScript": 2000}),
                    "topics_json": json.dumps(["react"]),
                },
                {
                    "repo_name": "modest-fastapi-service",
                    "description": "Service backend API.",
                    "stars": 1,
                    "languages_json": json.dumps({"Python": 3000}),
                    "topics_json": json.dumps(["fastapi"]),
                },
            ],
        )

        ctx = build_user_context_from_db(
            self.connection,
            target_text="Offre developpeur Python FastAPI backend",
        )

        self.assertLess(
            ctx.index("modest-fastapi-service"),
            ctx.index("popular-react-app"),
        )

    def test_github_repos_limited_to_three_entries(self):
        from app.github_skills.persistence import upsert_github_repos

        upsert_github_repos(
            self.connection,
            [
                {
                    "repo_name": f"repo-{index}",
                    "stars": index,
                    "languages_json": json.dumps({"Python": 100 + index}),
                }
                for index in range(5)
            ],
        )

        ctx = build_user_context_from_db(self.connection)

        self.assertIn("repo-4", ctx)
        self.assertIn("repo-3", ctx)
        self.assertIn("repo-2", ctx)
        self.assertNotIn("repo-1", ctx)
        self.assertNotIn("repo-0", ctx)


class TestQueryOpeningsPendingLetters(_LetterEngineTestBase):
    def _seed_ranked_opening(
        self,
        *,
        opening_id: int,
        company_id: int,
        title: str,
        relevance_score: float,
        description_text: str,
    ) -> None:
        self.connection.execute(
            """
            INSERT INTO job_openings (
                id, company_id, raw_title, relevance_score, description_text
            )
            VALUES (?, ?, ?, ?, ?);
            """,
            (opening_id, company_id, title, relevance_score, description_text),
        )
        self.connection.commit()

    def test_skill_priority_reorders_without_dropping_openings(self) -> None:
        from app.qualification.profile import upsert_profile

        self._seed_company(1, "PythonCorp")
        self._seed_company(2, "SalesCorp")
        self._seed_company(3, "SqliteCorp")
        self._seed_ranked_opening(
            opening_id=1,
            company_id=1,
            title="Python backend developer",
            relevance_score=0.2,
            description_text="Build local automation with FastAPI.",
        )
        self._seed_ranked_opening(
            opening_id=2,
            company_id=2,
            title="Account executive",
            relevance_score=0.9,
            description_text="Sales operations role.",
        )
        self._seed_ranked_opening(
            opening_id=3,
            company_id=3,
            title="SQLite tooling engineer",
            relevance_score=0.4,
            description_text="Maintain local database workflows.",
        )
        upsert_profile(
            self.connection,
            skills_required=["Python", "FastAPI"],
            skills_nice_to_have=["SQLite"],
        )

        pending = query_openings_pending_letters(self.connection)

        self.assertEqual(pending, [1, 3, 2])
        self.assertCountEqual(pending, [1, 2, 3])

    def test_skill_priority_limit_applies_after_reordering(self) -> None:
        from app.qualification.profile import upsert_profile

        self._seed_company(1, "PythonCorp")
        self._seed_company(2, "SalesCorp")
        self._seed_ranked_opening(
            opening_id=1,
            company_id=1,
            title="Python backend developer",
            relevance_score=0.2,
            description_text="Build FastAPI services.",
        )
        self._seed_ranked_opening(
            opening_id=2,
            company_id=2,
            title="Account executive",
            relevance_score=0.9,
            description_text="Sales operations role.",
        )
        upsert_profile(self.connection, skills_required=["Python", "FastAPI"])

        pending = query_openings_pending_letters(self.connection, limit=1)

        self.assertEqual(pending, [1])


# ---------------------------------------------------------------------------
# generate_and_persist_letter
# ---------------------------------------------------------------------------

class TestGenerateAndPersistLetter(_LetterEngineTestBase):

    _MOCK_LETTER = "Dear Hiring Manager,\n\nI am very interested in this role."

    def test_targeted_application_creates_row_and_persists_letter(self):
        """Targeted: generates letter, creates applications row, persists body."""
        self._seed_company()
        self._seed_opening()
        self._seed_cv_profile()

        with patch("app.llm.ollama_client.generate") as mock_generate:
            result = generate_and_persist_letter(self.connection, opening_id=1)

        mock_generate.assert_not_called()
        self.assertEqual(result["skill_pack_id"], "combined_v1")
        self.assertIn("Madame, Monsieur", result["cover_letter_body"])
        self.assertIn("organisation", result["cover_letter_body"].lower())
        forbidden = (
            "En lien avec",
            "competence declaree",
            "compÃ©tence dÃ©clarÃ©e",
            "directly relevant to this requirement",
            "Score ATS",
            "Skill pack",
        )
        for marker in forbidden:
            self.assertNotIn(marker.lower(), result["cover_letter_body"].lower())
        self.assertIsInstance(result["application_id"], int)

        row = self.connection.execute(
            "SELECT cover_letter_body, application_type, job_opening_id"
            " FROM applications WHERE id = ?;",
            (result["application_id"],),
        ).fetchone()
        self.assertIsNotNone(row)
        self.assertEqual(row[0], result["cover_letter_body"])
        self.assertEqual(row[1], "targeted")
        self.assertEqual(row[2], 1)

    def test_spontaneous_application_creates_row(self):
        """Spontaneous: uses company_id, sets application_type='spontaneous'."""
        self._seed_company()
        self._seed_cv_profile()

        result = generate_and_persist_letter(self.connection, company_id=1)

        self.assertIsNotNone(result["application_id"])
        row = self.connection.execute(
            "SELECT cover_letter_body, application_type, job_opening_id"
            " FROM applications WHERE id = ?;",
            (result["application_id"],),
        ).fetchone()
        self.assertIn("Madame, Monsieur", row[0])
        self.assertEqual(row[1], "spontaneous")
        self.assertIsNone(row[2])

    def test_idempotent_update_existing_application(self):
        """Calling twice for the same opening updates the same row."""
        self._seed_company()
        self._seed_opening()
        self._seed_cv_profile()

        result1 = generate_and_persist_letter(self.connection, opening_id=1)
        result2 = generate_and_persist_letter(self.connection, opening_id=1)

        self.assertEqual(result1["application_id"], result2["application_id"])
        row = self.connection.execute(
            "SELECT cover_letter_body FROM applications WHERE id = ?;",
            (result1["application_id"],),
        ).fetchone()
        self.assertEqual(row[0], result2["cover_letter_body"])

    def test_missing_opening_raises_value_error(self):
        with self.assertRaises(ValueError, msg="Opening 999 not found"):
            generate_and_persist_letter(self.connection, opening_id=999)

    def test_missing_company_raises_value_error(self):
        with self.assertRaises(ValueError, msg="Company 999 not found"):
            generate_and_persist_letter(self.connection, company_id=999)

    def test_no_id_raises_value_error(self):
        with self.assertRaises(ValueError):
            generate_and_persist_letter(self.connection)

    def test_application_status_is_draft(self):
        """Newly created application rows default to status='draft'."""
        self._seed_company()
        self._seed_opening()
        self._seed_cv_profile()

        result = generate_and_persist_letter(self.connection, opening_id=1)

        row = self.connection.execute(
            "SELECT status FROM applications WHERE id = ?;",
            (result["application_id"],),
        ).fetchone()
        self.assertEqual(row[0], "draft")

    def test_targeted_letter_uses_offer_requirements_and_candidate_evidence(self):
        self._seed_company(name="ApiCorp")
        self._seed_opening(
            title="Backend FastAPI Engineer",
            description_text=(
                "Nous recherchons une personne capable de construire des API FastAPI, "
                "d'automatiser des tests et de maintenir des pipelines CI/CD.\n"
                "Be an early applicant\n"
                "Localisation: Toulouse"
            ),
            relevance_reasons='["FastAPI developer", "Toulouse location"]',
        )
        from app.cv_profile import upsert_cv_profile

        upsert_cv_profile(
            self.connection,
            headline="Developpeur backend Python",
            summary="Backend Python, API et automatisation.",
            core_skills=["Python", "FastAPI", "GitHub Actions"],
            experiences=[
                {
                    "title": "Developpeur backend",
                    "company": "Product Lab",
                    "description": "Construction d'API FastAPI et automatisation de tests.",
                    "skills": ["FastAPI", "Python", "tests automatises"],
                }
            ],
            projects=[
                {
                    "name": "API portfolio",
                    "description": "Service FastAPI avec CI/CD GitHub Actions.",
                    "skills": ["FastAPI", "GitHub Actions"],
                }
            ],
        )

        result = generate_and_persist_letter(self.connection, opening_id=1)
        letter = result["cover_letter_body"]

        self.assertIn("Votre offre", letter)
        self.assertIn("FastAPI", letter)
        self.assertIn("Construction d'API FastAPI", letter)
        self.assertIn("API portfolio", letter)
        self.assertNotIn("Be an early applicant", letter)
        self.assertNotIn("Toulouse location", letter)
        self.assertNotIn("mission concrete avec un niveau d'exigence technique clair", letter)

    def test_letters_differ_between_distinct_opening_requirements(self):
        self._seed_company(company_id=1, name="BackendCo")
        self._seed_company(company_id=2, name="FrontendCo")
        self._seed_opening(
            opening_id=1,
            company_id=1,
            title="Backend FastAPI Engineer",
            description_text="Construire des API FastAPI et des automatisations backend.",
        )
        self._seed_opening(
            opening_id=2,
            company_id=2,
            title="Frontend Angular Engineer",
            description_text="Developper des interfaces Angular et des parcours utilisateur.",
        )
        from app.cv_profile import upsert_cv_profile

        upsert_cv_profile(
            self.connection,
            headline="Developpeur fullstack",
            summary="Backend et frontend.",
            core_skills=["Python", "FastAPI", "Angular", "TypeScript"],
            experiences=[
                {
                    "title": "Developpeur backend",
                    "company": "Backend Lab",
                    "description": "API FastAPI et automatisations backend.",
                    "skills": ["FastAPI", "Python"],
                },
                {
                    "title": "Developpeur frontend",
                    "company": "Frontend Lab",
                    "description": "Interfaces Angular et parcours utilisateur.",
                    "skills": ["Angular", "TypeScript"],
                },
            ],
        )

        backend = generate_and_persist_letter(self.connection, opening_id=1)["cover_letter_body"]
        frontend = generate_and_persist_letter(self.connection, opening_id=2)["cover_letter_body"]

        self.assertIn("FastAPI", backend)
        self.assertIn("Angular", frontend)
        self.assertNotEqual(backend, frontend)


if __name__ == "__main__":
    import unittest
    unittest.main()
