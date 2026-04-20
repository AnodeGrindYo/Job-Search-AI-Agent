"""Tests for deterministic interview company briefs."""

from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path

from app.config import load_config
from app.cv_profile import upsert_cv_profile
from app.db import bootstrap_from_config, connect_database
from app.db.persistence import (
    create_application,
    create_company,
    create_company_intelligence,
    create_job_opening,
)
from app.interview_coach import build_company_brief
from app.interview_simulation import InterviewSessionMissing, schedule_interview_session


class InterviewCompanyBriefTests(unittest.TestCase):
    def setUp(self) -> None:
        self._saved_db_path = os.environ.pop("FASTJOBCRAWLER_DB_PATH", None)
        self.root_dir = Path(tempfile.mkdtemp(prefix="fjc_test_company_brief_")).resolve()
        config = load_config(self.root_dir)
        self.sqlite_path = config.database.sqlite_path
        bootstrap_from_config(config)
        self.conn = connect_database(self.sqlite_path)
        self.company = create_company(
            self.conn,
            name="Example Tech",
            canonical_name="example-tech",
            domain="example.test",
            company_type="software_company",
            sector="AI software",
            headquarters_city="Toulouse",
            has_toulouse_presence=True,
            best_positioning_angle="Local-first AI automation for developer teams.",
            inclusion_reason="Strong AI/data focus with Toulouse relevance.",
        )
        self.opening = create_job_opening(
            self.conn,
            company_id=self.company.id,
            raw_title="Python Backend Engineer",
            normalized_title="python backend engineer",
            raw_location="Toulouse",
            normalized_location="Toulouse",
            remote_type="hybrid",
            contract_type="CDI",
            posting_url="https://example.test/jobs/python",
            description_text="Python FastAPI SQLite automation and LLM workflows.",
            description_source="test",
            relevance_score=96.0,
            seniority_hint="senior",
            relevance_reasons="Python, FastAPI, SQLite, local-first automation.",
            status="qualified",
        )
        self.application = create_application(
            self.conn,
            company_id=self.company.id,
            job_opening_id=self.opening.id,
            application_type="opening_application",
            status="interview",
            notes="Recruiter screen planned.",
        )
        create_company_intelligence(
            self.conn,
            company_id=self.company.id,
            summary_short="AI-first software company building automation tooling.",
            summary_long="Culture evidence points to pragmatic product engineering.",
            products_or_services="Developer automation and AI workflow platforms.",
            technical_signals="Python; FastAPI; SQLite; local-first",
            why_relevant_for_user="Strong overlap with local-first AI automation.",
            investigation_status="completed",
            investigation_confidence=0.8,
        )
        upsert_cv_profile(
            self.conn,
            headline="Senior Python Engineer",
            summary="Builds local-first automation platforms.",
            target_roles=["Backend Engineer"],
            core_skills=["Python", "FastAPI", "SQLite", "LLM"],
        )
        self.conn.commit()

    def tearDown(self) -> None:
        self.conn.close()
        if self._saved_db_path is not None:
            os.environ["FASTJOBCRAWLER_DB_PATH"] = self._saved_db_path
        elif "FASTJOBCRAWLER_DB_PATH" in os.environ:
            del os.environ["FASTJOBCRAWLER_DB_PATH"]

    def test_company_brief_uses_local_evidence(self) -> None:
        session = schedule_interview_session(
            self.conn,
            application_id=self.application.id,
            scheduled_at="2099-01-01T10:00:00Z",
        )

        brief = build_company_brief(self.conn, session.id)

        self.assertEqual(brief["interview_session_id"], session.id)
        self.assertEqual(brief["company"]["name"], "Example Tech")
        self.assertEqual(brief["role"]["title"], "python backend engineer")
        self.assertEqual(
            brief["summary"],
            "AI-first software company building automation tooling.",
        )
        self.assertIn("company_intelligence", brief["evidence"]["sources"])
        self.assertIn("cv_profile", brief["evidence"]["sources"])
        self.assertFalse(brief["llm_used"])
        self.assertFalse(brief["evidence"]["external_research_used"])
        self.assertEqual(brief["evidence"]["warnings"], [])
        self.assertIn("Python", brief["positioning"]["matched_skills"])
        self.assertGreaterEqual(len(brief["likely_questions"]), 4)
        self.assertTrue(
            any(
                "Toulouse" in item or "local-presence" in item
                for item in brief["preparation_checklist"]
            )
        )

    def test_company_only_brief_records_partial_context(self) -> None:
        sparse_company = create_company(
            self.conn,
            name="Sparse Co",
            canonical_name="sparse-co",
            company_type="software_company",
        )
        session = schedule_interview_session(self.conn, company_id=sparse_company.id)

        brief = build_company_brief(self.conn, session.id)

        self.assertEqual(brief["company"]["name"], "Sparse Co")
        self.assertEqual(brief["role"], {})
        self.assertIn("opening_context_missing", brief["evidence"]["warnings"])
        self.assertIn("company_intelligence_missing", brief["evidence"]["warnings"])
        self.assertFalse(brief["llm_used"])

    def test_missing_session_raises_expected_error(self) -> None:
        with self.assertRaises(InterviewSessionMissing):
            build_company_brief(self.conn, 9999)


if __name__ == "__main__":
    unittest.main()
