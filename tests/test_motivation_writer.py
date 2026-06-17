"""Tests for the motivation-letter generation pipeline."""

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
from app.cv_profile import upsert_cv_profile
from app.db import bootstrap_from_config, connect_database
from app.llm.motivation_writer import (
    build_company_context,
    build_opening_context,
    build_user_context,
    detect_language,
    load_user_data,
    query_targets,
    run_motivation_pipeline,
    _sanitize_dirname,
    _strip_thinking,
)
from app.qualification.profile import upsert_profile


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

_SAMPLE_USER_DATA = {
    "format": "jobcrawler.user_export.llm.v1",
    "llm_ready_markdown": "# Profil\nDéveloppeur full-stack Python/React.",
    "profile": {
        "bio": "Passionné de tech",
        "skills": ["Python", "React"],
        "target_titles": "Développeur",
        "years_experience": "5",
        "cv_experiences": [
            {"role": "Dev", "company": "Acme", "start_date": "2020", "end_date": "2023", "description": "Backend dev"},
        ],
        "cv_education": [
            {"degree": "Master", "institution": "INSA", "year": "2019"},
        ],
        "cv_projects": [
            {"name": "Chatbot", "description": "LLM chatbot"},
        ],
    },
    "account": {
        "display_name": "Alice Test",
        "preferred_city": "Toulouse",
        "preferred_contracts": "CDI",
    },
}


class _MotivationTestBase(unittest.TestCase):
    """Shared setup: temp dir with bootstrapped DB."""

    def setUp(self):
        self._saved_db = os.environ.pop("FASTJOBCRAWLER_DB_PATH", None)
        self.root_dir = Path(tempfile.mkdtemp(prefix="fjc_test_motiv_")).resolve()
        config = load_config(self.root_dir)
        self.sqlite_path = config.database.sqlite_path
        bootstrap_from_config(config)
        self.connection = connect_database(self.sqlite_path)
        # user_data dir
        self.user_data_dir = self.root_dir / "user_data"
        self.user_data_dir.mkdir()
        (self.user_data_dir / "profile.json").write_text(
            json.dumps(_SAMPLE_USER_DATA, ensure_ascii=False), encoding="utf-8",
        )
        self.output_dir = self.root_dir / "var" / "letters"
        upsert_profile(
            self.connection,
            first_name="Alice",
            last_name="Test",
            email="alice@example.test",
            onsite_zones=["Toulouse"],
            remote_level="partial",
            skills_required=["Python", "React"],
            skills_nice_to_have=["Docker"],
            github_username="alice-test",
            user_id=1,
        )
        upsert_cv_profile(
            self.connection,
            headline="DÃ©veloppeuse full-stack Python/React",
            summary="Profil orientÃ© automatisation, applications web et intÃ©gration API.",
            target_roles=["DÃ©veloppeuse full-stack", "Backend Python"],
            core_skills=["Python", "React", "API", "Docker"],
            experiences=[
                {
                    "role": "DÃ©veloppeuse full-stack",
                    "company": "Acme",
                    "description": "Conception d'API Python et interfaces React pour automatiser des workflows mÃ©tier.",
                    "skills": ["Python", "React", "API"],
                },
            ],
            education_entries=[
                {
                    "degree": "Master informatique",
                    "institution": "INSA",
                    "description": "Formation en architecture logicielle, bases de donnÃ©es et cloud.",
                    "skills": ["architecture logicielle", "bases de donnÃ©es", "cloud"],
                },
            ],
            projects=[
                {
                    "name": "Chatbot",
                    "description": "Assistant LLM connectÃ© Ã  des APIs internes.",
                    "skills": ["LLM", "API"],
                },
            ],
            user_id=1,
        )

    def tearDown(self):
        self.connection.close()
        shutil.rmtree(self.root_dir)
        if self._saved_db is not None:
            os.environ["FASTJOBCRAWLER_DB_PATH"] = self._saved_db
        else:
            os.environ.pop("FASTJOBCRAWLER_DB_PATH", None)

    def _insert_company(self, name="TestCo", careers_url=None, sector=None, headquarters_city=None):
        cur = self.connection.execute(
            "INSERT INTO companies (name, canonical_name, careers_url, sector, headquarters_city) VALUES (?, ?, ?, ?, ?)",
            (name, name.lower().replace(" ", "-"), careers_url, sector, headquarters_city),
        )
        self.connection.commit()
        return cur.lastrowid

    def _insert_opening(self, company_id, raw_title="Dev Python", relevance_score=5):
        cur = self.connection.execute(
            "INSERT INTO job_openings (company_id, raw_title, relevance_score, status) VALUES (?, ?, ?, 'discovered')",
            (company_id, raw_title, relevance_score),
        )
        self.connection.commit()
        return cur.lastrowid

    def _insert_intelligence(self, company_id, summary_short="A tech company"):
        self.connection.execute(
            "INSERT INTO company_intelligence (company_id, summary_short, investigation_status) VALUES (?, ?, 'complete')",
            (company_id, summary_short),
        )
        self.connection.commit()


# ---------------------------------------------------------------------------
# Unit tests
# ---------------------------------------------------------------------------

class TestSanitizeDirname(unittest.TestCase):

    def test_basic(self):
        self.assertEqual(_sanitize_dirname("Capgemini"), "capgemini")

    def test_spaces(self):
        self.assertEqual(_sanitize_dirname("My Company"), "my_company")

    def test_special_chars(self):
        result = _sanitize_dirname("L'Oréal S.A.")
        # Punctuation stripped, produces non-empty safe name
        self.assertNotIn("'", result)
        self.assertNotIn(".", result)
        self.assertTrue(len(result) > 0)

    def test_max_length(self):
        self.assertTrue(len(_sanitize_dirname("A" * 200)) <= 80)

    def test_empty(self):
        self.assertEqual(_sanitize_dirname(""), "unknown")


class TestStripThinking(unittest.TestCase):

    def test_removes_think_blocks(self):
        text = "<think>reasoning here</think>Hello world"
        self.assertEqual(_strip_thinking(text), "Hello world")

    def test_no_think_block(self):
        self.assertEqual(_strip_thinking("Hello"), "Hello")

    def test_multiline(self):
        text = "<think>\nline1\nline2\n</think>\nResult"
        self.assertEqual(_strip_thinking(text), "Result")


class TestLoadUserData(_MotivationTestBase):

    def test_load_newest(self):
        data = load_user_data(self.user_data_dir)
        self.assertEqual(data["format"], "jobcrawler.user_export.llm.v1")

    def test_no_json(self):
        empty = self.root_dir / "empty_dir"
        empty.mkdir()
        with self.assertRaises(FileNotFoundError):
            load_user_data(empty)


class TestBuildUserContext(unittest.TestCase):

    def test_uses_llm_ready_markdown(self):
        ctx = build_user_context(_SAMPLE_USER_DATA)
        self.assertIn("Développeur full-stack", ctx)

    def test_fallback_without_markdown(self):
        data = dict(_SAMPLE_USER_DATA)
        data.pop("llm_ready_markdown")
        ctx = build_user_context(data)
        self.assertIn("Alice Test", ctx)
        self.assertIn("Python", ctx)


class TestDetectLanguage(unittest.TestCase):

    def test_france_hq(self):
        self.assertEqual(detect_language({"headquarters_city": "Toulouse"}), "fr")

    def test_france_opening_location(self):
        company = {"headquarters_city": ""}
        opening = {"raw_location": "Paris, France"}
        self.assertEqual(detect_language(company, opening), "fr")

    def test_foreign(self):
        company = {"headquarters_city": "San Francisco"}
        self.assertEqual(detect_language(company), "en")

    def test_no_location(self):
        self.assertEqual(detect_language({}), "en")

    def test_region_match(self):
        company = {"headquarters_city": "Occitanie"}
        self.assertEqual(detect_language(company), "fr")


class TestBuildCompanyContext(unittest.TestCase):

    def test_basic(self):
        company = {"name": "Airbus", "sector": "Aero"}
        ctx = build_company_context(company)
        self.assertIn("Airbus", ctx)
        self.assertIn("Aero", ctx)

    def test_with_intelligence(self):
        company = {"name": "Airbus"}
        intel = {"summary_short": "Major aircraft manufacturer", "technical_signals": "Rust, Python"}
        ctx = build_company_context(company, intel)
        self.assertIn("aircraft manufacturer", ctx)
        self.assertIn("Rust", ctx)


class TestBuildOpeningContext(unittest.TestCase):

    def test_basic(self):
        opening = {"raw_title": "ML Engineer", "raw_location": "Toulouse", "remote_type": "hybrid"}
        ctx = build_opening_context(opening)
        self.assertIn("ML Engineer", ctx)
        self.assertIn("Toulouse", ctx)


# ---------------------------------------------------------------------------
# Query tests (DB)
# ---------------------------------------------------------------------------

class TestQueryTargets(_MotivationTestBase):

    def test_targeted_opening(self):
        cid = self._insert_company("Acme Corp", careers_url="https://acme.com/careers")
        self._insert_opening(cid, "Backend Dev", relevance_score=7)
        targets = query_targets(self.connection)
        self.assertEqual(len(targets), 1)
        self.assertIsNotNone(targets[0]["opening"])
        self.assertEqual(targets[0]["company"]["name"], "Acme Corp")

    def test_spontaneous_company(self):
        cid = self._insert_company("SpontCo", careers_url="https://spontco.com/jobs")
        # no opening — should appear as spontaneous target
        targets = query_targets(self.connection)
        spontaneous = [t for t in targets if t["opening"] is None]
        self.assertEqual(len(spontaneous), 1)
        self.assertEqual(spontaneous[0]["output_file"], "candidature_spontanee")

    def test_company_with_opening_not_spontaneous(self):
        """Company with a relevant opening should NOT also appear as spontaneous."""
        cid = self._insert_company("DualCo", careers_url="https://dual.com/careers")
        self._insert_opening(cid, "DevOps", relevance_score=5)
        targets = query_targets(self.connection)
        spontaneous = [t for t in targets if t["opening"] is None]
        self.assertEqual(len(spontaneous), 0)

    def test_no_careers_url_no_spontaneous(self):
        """Company without careers_url should not appear as spontaneous."""
        self._insert_company("NoCareers")
        targets = query_targets(self.connection)
        self.assertEqual(len(targets), 0)

    def test_zero_relevance_excluded(self):
        cid = self._insert_company("LowCo")
        self._insert_opening(cid, "Intern", relevance_score=0)
        targets = query_targets(self.connection)
        targeted = [t for t in targets if t["opening"] is not None]
        self.assertEqual(len(targeted), 0)

    def test_intelligence_joined(self):
        cid = self._insert_company("IntelCo", careers_url="https://intel.co/j")
        self._insert_opening(cid, "AI Dev", relevance_score=8)
        self._insert_intelligence(cid, summary_short="AI startup")
        targets = query_targets(self.connection)
        self.assertIsNotNone(targets[0]["intelligence"])
        self.assertEqual(targets[0]["intelligence"]["summary_short"], "AI startup")


# ---------------------------------------------------------------------------
# Pipeline tests (skill-pack generation)
# ---------------------------------------------------------------------------

def _fake_generate(prompt, *, model="", system="", base_url="", temperature=0.1):
    """Deterministic mock for ollama_client.generate."""
    if "lettre de motivation" in prompt.lower():
        return "Madame, Monsieur, lettre mock."
    return "Objet: Candidature\n\nBonjour, email mock."


class TestRunMotivationPipeline(_MotivationTestBase):

    @patch("app.llm.motivation_writer.generate_cover_letter", return_value="Madame, Monsieur, lettre mock.")
    @patch("app.llm.motivation_writer.generate_application_email", return_value="Objet: Candidature\n\nEmail mock.")
    def test_generates_files(self, mock_email, mock_letter):
        cid = self._insert_company("PipelineCo", careers_url="https://pipe.co/j", headquarters_city="Toulouse")
        self._insert_opening(cid, "Dev Python", relevance_score=6)

        result = run_motivation_pipeline(
            self.connection,
            user_data_dir=self.user_data_dir,
            output_dir=self.output_dir,
        )
        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["generated"], 1)
        # Check file exists
        files = list(self.output_dir.rglob("*.md"))
        self.assertEqual(len(files), 1)
        content = files[0].read_text(encoding="utf-8")
        self.assertIn("Lettre de motivation", content)
        self.assertIn("Email de candidature", content)
        self.assertIn("combined_v1", content)
        mock_letter.assert_not_called()
        mock_email.assert_not_called()

    def test_idempotent(self):
        cid = self._insert_company("IdempCo", careers_url="https://idemp.co/j")
        self._insert_opening(cid, "Dev", relevance_score=3)

        run_motivation_pipeline(self.connection, self.user_data_dir, self.output_dir)
        result = run_motivation_pipeline(self.connection, self.user_data_dir, self.output_dir)
        self.assertEqual(result["generated"], 0)
        self.assertEqual(result["already_generated"], 1)

    def test_dry_run(self):
        cid = self._insert_company("DryCo", careers_url="https://dry.co/j")
        self._insert_opening(cid, "Dev", relevance_score=4)

        result = run_motivation_pipeline(
            self.connection,
            user_data_dir=self.user_data_dir,
            output_dir=self.output_dir,
            dry_run=True,
        )
        self.assertEqual(result["status"], "dry_run")
        self.assertEqual(result["pending"], 1)
        self.assertFalse(self.output_dir.exists())

    def test_limit(self):
        cid = self._insert_company("LimitCo", careers_url="https://lim.co/j")
        self._insert_opening(cid, "Dev A", relevance_score=5)
        self._insert_opening(cid, "Dev B", relevance_score=4)

        result = run_motivation_pipeline(
            self.connection,
            user_data_dir=self.user_data_dir,
            output_dir=self.output_dir,
            limit=1,
        )
        self.assertEqual(result["generated"], 1)

    def test_missing_user_data_no_longer_skips_db_backed_generation(self):
        empty = self.root_dir / "no_user_data"
        empty.mkdir()
        cid = self._insert_company("NoJsonCo", careers_url="https://nojson.co/j")
        self._insert_opening(cid, "Dev Python", relevance_score=4)
        result = run_motivation_pipeline(
            self.connection,
            user_data_dir=empty,
            output_dir=self.output_dir,
        )
        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["generated"], 1)

    def test_spontaneous_file(self):
        self._insert_company("SpontPipe", careers_url="https://spont.co/j")
        result = run_motivation_pipeline(
            self.connection, self.user_data_dir, self.output_dir,
        )
        self.assertEqual(result["generated"], 1)
        files = list(self.output_dir.rglob("*.md"))
        self.assertEqual(len(files), 1)
        self.assertIn("candidature_spontanee", files[0].name)


    def test_generates_english_for_foreign_company(self):
        cid = self._insert_company("USCorp", careers_url="https://us.co/j", headquarters_city="San Francisco")
        self._insert_opening(cid, "ML Engineer", relevance_score=8)

        result = run_motivation_pipeline(
            self.connection, self.user_data_dir, self.output_dir,
        )
        self.assertEqual(result["generated"], 1)
        files = list(self.output_dir.rglob("*.md"))
        content = files[0].read_text(encoding="utf-8")
        self.assertIn("Cover Letter", content)
        self.assertIn("Application Email", content)
        self.assertIn("Application", content.split("\n")[0])


if __name__ == "__main__":
    unittest.main()
