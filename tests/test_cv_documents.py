"""Tests for generated CV document persistence and deterministic generation."""

from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path

from app.config import load_config
from app.cv_generation import (
    CVGenerationInvalidOption,
    CVGenerationProfileMissing,
    generate_cv_for_opening,
    run_cv_generation,
)
from app.cv_profile import upsert_cv_profile
from app.db import bootstrap_from_config, connect_database
from app.db.persistence import (
    create_company,
    create_cv_document,
    create_job_opening,
    get_cv_document_by_id,
    get_latest_cv_document_for_opening,
    list_cv_documents,
)
from app.db.persistence.users import create_user
from app.qualification.profile import upsert_profile


class CVDocumentTests(unittest.TestCase):
    def setUp(self) -> None:
        self._saved_db_path = os.environ.pop("FASTJOBCRAWLER_DB_PATH", None)
        self.root_dir = Path(tempfile.mkdtemp(prefix="fjc_test_cv_docs_")).resolve()
        config = load_config(self.root_dir)
        self.sqlite_path = config.database.sqlite_path
        bootstrap_from_config(config)
        self.conn = connect_database(self.sqlite_path)
        self.company = create_company(
            self.conn,
            name="Example Tech",
            canonical_name="example-tech",
            company_type="software_company",
        )
        self.conn.commit()

    def tearDown(self) -> None:
        self.conn.close()
        if self._saved_db_path is not None:
            os.environ["FASTJOBCRAWLER_DB_PATH"] = self._saved_db_path
        elif "FASTJOBCRAWLER_DB_PATH" in os.environ:
            del os.environ["FASTJOBCRAWLER_DB_PATH"]

    def _create_opening(
        self,
        *,
        title: str,
        description: str,
        score: float = 80.0,
    ):
        opening = create_job_opening(
            self.conn,
            company_id=self.company.id,
            raw_title=title,
            normalized_title=title.lower(),
            raw_location="Toulouse",
            normalized_location="Toulouse",
            remote_type="hybrid",
            posting_url=f"https://example.test/jobs/{title.replace(' ', '-').lower()}",
            description_text=description,
            description_source="test",
            relevance_score=score,
            status="qualified",
        )
        self.conn.commit()
        return opening

    def _store_profile(self) -> None:
        upsert_cv_profile(
            self.conn,
            headline="Senior Python and React Engineer",
            summary="Builds local-first automation platforms and product APIs.",
            target_roles=["Backend Engineer", "Fullstack Engineer"],
            core_skills=["Python", "FastAPI", "SQLite", "React", "TypeScript"],
            experiences=[
                {
                    "title": "Lead Engineer",
                    "company": "Acme",
                    "raw_notes": "Delivered API automation with Python and React.",
                }
            ],
            education_entries=[
                {
                    "degree": "Cloud architecture training",
                    "institution": "Example Academy",
                    "description": "Training extracted skills: Azure, Docker and API design.",
                    "skills": ["Azure", "Docker", "API design"],
                }
            ],
            projects=[{"name": "FastJobCrawler", "raw_notes": "Local-first LLM workflow"}],
        )

    def test_create_and_list_cv_document_round_trips_json_payloads(self) -> None:
        opening = self._create_opening(
            title="Python Backend Engineer",
            description="Python FastAPI SQLite backend role.",
        )

        created = create_cv_document(
            self.conn,
            opening_id=opening.id,
            template="modern",
            language="fr",
            profile_snapshot={"headline": "Engineer"},
            opening_snapshot={"raw_title": opening.raw_title},
            content={"headline": "Engineer", "skills": ["Python"]},
            ats_score=92.5,
            ats_keywords=["python", "fastapi"],
            ats_missing_keywords=["docker"],
            generation_notes={"llm_used": False},
        )
        self.conn.commit()

        fetched = get_cv_document_by_id(self.conn, created.id)
        self.assertIsNotNone(fetched)
        self.assertEqual(fetched.user_id, 1)
        self.assertEqual(fetched.content["skills"], ["Python"])
        self.assertEqual(fetched.ats_score, 92.5)
        self.assertEqual(fetched.ats_keywords, ["python", "fastapi"])
        self.assertEqual(fetched.generation_notes["llm_used"], False)

        latest = get_latest_cv_document_for_opening(
            self.conn,
            opening_id=opening.id,
            template="modern",
            language="fr",
        )
        self.assertIsNotNone(latest)
        self.assertEqual(latest.id, created.id)

        documents, total = list_cv_documents(self.conn, opening_id=opening.id)
        self.assertEqual(total, 1)
        self.assertEqual([doc.id for doc in documents], [created.id])

    def test_cv_document_queries_can_filter_by_owner(self) -> None:
        user_two = create_user(self.conn, "cv-document-owner@example.test", "CV Owner")
        opening = self._create_opening(
            title="Python Backend Engineer",
            description="Python FastAPI SQLite backend role.",
        )

        user_one_doc = create_cv_document(
            self.conn,
            user_id=1,
            opening_id=opening.id,
            template="modern",
            language="fr",
            profile_snapshot={"headline": "User One"},
            opening_snapshot={"raw_title": opening.raw_title},
            content={"headline": "User One", "skills": ["Python"]},
            ats_score=90.0,
            ats_keywords=["python"],
            ats_missing_keywords=[],
        )
        user_two_doc = create_cv_document(
            self.conn,
            user_id=user_two.id,
            opening_id=opening.id,
            template="modern",
            language="fr",
            profile_snapshot={"headline": "User Two"},
            opening_snapshot={"raw_title": opening.raw_title},
            content={"headline": "User Two", "skills": ["FastAPI"]},
            ats_score=80.0,
            ats_keywords=["fastapi"],
            ats_missing_keywords=[],
        )
        self.conn.commit()

        self.assertIsNotNone(get_cv_document_by_id(self.conn, user_one_doc.id, user_id=1))
        self.assertIsNone(get_cv_document_by_id(self.conn, user_one_doc.id, user_id=user_two.id))

        latest_user_one = get_latest_cv_document_for_opening(
            self.conn,
            opening_id=opening.id,
            template="modern",
            language="fr",
            user_id=1,
        )
        latest_user_two = get_latest_cv_document_for_opening(
            self.conn,
            opening_id=opening.id,
            template="modern",
            language="fr",
            user_id=user_two.id,
        )
        self.assertEqual(latest_user_one.id, user_one_doc.id)
        self.assertEqual(latest_user_two.id, user_two_doc.id)

        user_one_documents, user_one_total = list_cv_documents(
            self.conn,
            opening_id=opening.id,
            user_id=1,
        )
        user_two_documents, user_two_total = list_cv_documents(
            self.conn,
            opening_id=opening.id,
            user_id=user_two.id,
        )
        self.assertEqual(user_one_total, 1)
        self.assertEqual([document.id for document in user_one_documents], [user_one_doc.id])
        self.assertEqual(user_two_total, 1)
        self.assertEqual([document.id for document in user_two_documents], [user_two_doc.id])

    def test_generate_cv_varies_content_between_different_openings(self) -> None:
        self._store_profile()
        python_opening = self._create_opening(
            title="Python Backend Engineer",
            description="Python FastAPI SQLite API automation for backend systems.",
            score=95.0,
        )
        react_opening = self._create_opening(
            title="React Frontend Engineer",
            description="React TypeScript frontend product role with API integration.",
            score=90.0,
        )

        python_doc = generate_cv_for_opening(self.conn, opening_id=python_opening.id)
        react_doc = generate_cv_for_opening(self.conn, opening_id=react_opening.id)

        self.assertNotEqual(python_doc.content["target_role"], react_doc.content["target_role"])
        self.assertNotEqual(python_doc.ats_keywords, react_doc.ats_keywords)
        self.assertLess(
            python_doc.content["skills"].index("Python"),
            python_doc.content["skills"].index("React"),
        )
        self.assertLess(
            react_doc.content["skills"].index("React"),
            react_doc.content["skills"].index("Python"),
        )

    def test_generate_cv_persists_combined_skill_pack_and_collected_evidence(self) -> None:
        from app.github_skills.persistence import upsert_github_repos, upsert_github_skills

        self._store_profile()
        upsert_profile(
            self.conn,
            first_name="Ada",
            last_name="Lovelace",
            email="ada@example.test",
            phone="+33 6 00 00 00 00",
            address="Toulouse, France",
            linkedin_url="https://linkedin.example.test/ada",
            github_username="adalovelace",
            portfolio_url="https://portfolio.example.test",
        )
        upsert_github_skills(
            self.conn,
            [{"skill": "Docker", "score": 0.8, "repo_count": 1, "category": "devops"}],
        )
        upsert_github_repos(
            self.conn,
            [
                {
                    "repo_name": "deployment-tooling",
                    "full_name": "adalovelace/deployment-tooling",
                    "description": "Docker automation for API deployment.",
                    "skills_json": '["Docker", "API"]',
                    "topics_json": '["deployment"]',
                    "languages_json": '{"Python": 1000}',
                    "last_pushed_at": "2026-01-01T00:00:00Z",
                }
            ],
        )
        opening = self._create_opening(
            title="API Platform Engineer",
            description="API platform role requiring Docker automation and Azure deployment.",
        )

        document = generate_cv_for_opening(self.conn, opening_id=opening.id)

        self.assertEqual(document.generation_notes["generator"], "application_materials_combined_v1")
        self.assertEqual(document.generation_notes["skill_pack_id"], "combined_v1")
        self.assertEqual(document.content["application_materials"]["skill_pack_id"], "combined_v1")
        self.assertIn("tailored_bullets", document.content)
        self.assertIn("Docker", document.content["skills"])
        self.assertIn("ada@example.test", document.content["contact"])
        self.assertIn("https://github.com/adalovelace", document.content["contact"])
        self.assertEqual(document.profile_snapshot["email"], "ada@example.test")
        self.assertEqual(document.profile_snapshot["github_username"], "adalovelace")
        self.assertTrue(
            any(skill["skill"] == "Docker" for skill in document.profile_snapshot["github_skills"])
        )
        self.assertTrue(
            any(project.get("source") == "github_repos" for project in document.content["projects"])
        )
        self.assertTrue(
            any(
                project.get("url") == "https://github.com/adalovelace/deployment-tooling"
                for project in document.content["projects"]
            )
        )
        self.assertTrue(
            any("Azure" in str(entry) for entry in document.content["education_entries"])
        )

    def test_run_cv_generation_skips_existing_documents(self) -> None:
        self._store_profile()
        opening = self._create_opening(
            title="Python Backend Engineer",
            description="Python FastAPI SQLite API automation.",
        )

        first = run_cv_generation(self.conn, limit=1)
        second = run_cv_generation(self.conn, limit=1)

        self.assertEqual(first["status"], "ok")
        self.assertEqual(first["selected"], 1)
        self.assertEqual(first["generated"], 1)
        self.assertEqual(len(first["generated_ids"]), 1)
        self.assertEqual(second["generated"], 0)
        self.assertEqual(second["skipped_existing"], 1)

        documents, total = list_cv_documents(self.conn, opening_id=opening.id)
        self.assertEqual(total, 1)
        self.assertEqual(documents[0].id, first["generated_ids"][0])

    def test_run_cv_generation_skips_when_profile_missing(self) -> None:
        self._create_opening(
            title="Python Backend Engineer",
            description="Python FastAPI SQLite API automation.",
        )

        result = run_cv_generation(self.conn)

        self.assertEqual(result["status"], "skipped")
        self.assertEqual(result["reason"], "cv_profile_missing")

    def test_generate_cv_rejects_unsupported_template(self) -> None:
        self._store_profile()
        opening = self._create_opening(
            title="Python Backend Engineer",
            description="Python FastAPI SQLite API automation.",
        )

        with self.assertRaises(CVGenerationInvalidOption):
            generate_cv_for_opening(
                self.conn,
                opening_id=opening.id,
                template="unknown",
            )

    def test_generate_cv_requires_profile(self) -> None:
        opening = self._create_opening(
            title="Python Backend Engineer",
            description="Python FastAPI SQLite API automation.",
        )

        with self.assertRaises(CVGenerationProfileMissing):
            generate_cv_for_opening(self.conn, opening_id=opening.id)


if __name__ == "__main__":
    unittest.main()
