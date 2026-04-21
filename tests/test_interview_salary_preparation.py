"""Tests for deterministic interview salary preparation."""

from __future__ import annotations

import os
import shutil
import tempfile
import unittest
from pathlib import Path

from app.config import load_config
from app.cv_profile import upsert_cv_profile
from app.db import bootstrap_from_config, connect_database
from app.db.persistence import create_application, create_company, create_job_opening
from app.interview_coach import build_salary_preparation
from app.interview_simulation import InterviewSessionMissing, schedule_interview_session
from app.qualification.profile import upsert_profile


class InterviewSalaryPreparationTests(unittest.TestCase):
    def setUp(self) -> None:
        self._saved_db_path = os.environ.pop("FASTJOBCRAWLER_DB_PATH", None)
        self.root_dir = Path(tempfile.mkdtemp(prefix="fjc_test_salary_prep_")).resolve()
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
            salary_raw="60000-75000 EUR",
            salary_min=60000.0,
            salary_max=75000.0,
            posting_url="https://example.test/jobs/python",
            description_text="Python FastAPI SQLite automation and LLM workflows.",
            description_source="test",
            relevance_score=96.0,
            seniority_hint="senior",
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
        upsert_cv_profile(
            self.conn,
            headline="Senior Python Engineer",
            summary="Builds local-first automation platforms.",
            target_roles=["Backend Engineer"],
            core_skills=["Python", "FastAPI", "SQLite"],
        )
        upsert_profile(
            self.conn,
            min_salary=65000.0,
            max_salary=85000.0,
            salary_currency="EUR",
            remote_level="partial",
        )
        self.conn.commit()

    def tearDown(self) -> None:
        self.conn.close()
        shutil.rmtree(self.root_dir)
        if self._saved_db_path is not None:
            os.environ["FASTJOBCRAWLER_DB_PATH"] = self._saved_db_path
        elif "FASTJOBCRAWLER_DB_PATH" in os.environ:
            del os.environ["FASTJOBCRAWLER_DB_PATH"]

    def test_salary_preparation_uses_stored_local_evidence(self) -> None:
        session = schedule_interview_session(
            self.conn,
            application_id=self.application.id,
            scheduled_at="2099-01-01T10:00:00Z",
        )

        preparation = build_salary_preparation(self.conn, session.id)

        self.assertEqual(preparation["interview_session_id"], session.id)
        self.assertEqual(preparation["company"]["name"], "Example Tech")
        self.assertEqual(preparation["role"]["salary_min"], 60000.0)
        self.assertEqual(preparation["role"]["salary_max"], 75000.0)
        self.assertEqual(preparation["constraints"]["profile_range"]["min"], 65000.0)
        self.assertEqual(preparation["strategy"]["alignment"], "ranges_overlap")
        self.assertIn("job_openings", preparation["evidence"]["sources"])
        self.assertIn("user_profile", preparation["evidence"]["sources"])
        self.assertIn("cv_profile", preparation["evidence"]["sources"])
        self.assertEqual(preparation["evidence"]["warnings"], [])
        self.assertFalse(preparation["llm_used"])
        self.assertFalse(preparation["evidence"]["external_research_used"])
        self.assertFalse(preparation["evidence"]["market_benchmark_used"])
        self.assertGreaterEqual(len(preparation["talking_points"]), 4)
        self.assertIn("recommended_first_response", preparation["scripts"])

    def test_salary_preparation_records_partial_salary_context(self) -> None:
        sparse_company = create_company(
            self.conn,
            name="Sparse Co",
            canonical_name="sparse-co",
            company_type="software_company",
        )
        sparse_opening = create_job_opening(
            self.conn,
            company_id=sparse_company.id,
            raw_title="Backend Engineer",
            status="qualified",
        )
        self.conn.execute(
            "UPDATE user_profile SET min_salary = NULL, max_salary = NULL WHERE id = 1;"
        )
        self.conn.commit()
        session = schedule_interview_session(self.conn, opening_id=sparse_opening.id)

        preparation = build_salary_preparation(self.conn, session.id)

        self.assertEqual(
            preparation["strategy"]["alignment"],
            "opening_salary_missing",
        )
        self.assertIn("opening_salary_missing", preparation["evidence"]["warnings"])
        self.assertIn(
            "profile_salary_constraints_missing",
            preparation["evidence"]["warnings"],
        )
        self.assertEqual(
            preparation["scripts"]["recommended_first_response"],
            preparation["scripts"]["range_request"],
        )
        self.assertFalse(preparation["evidence"]["external_research_used"])
        self.assertIsNone(preparation["constraints"]["external_benchmark"])

    def test_missing_session_raises_expected_error(self) -> None:
        with self.assertRaises(InterviewSessionMissing):
            build_salary_preparation(self.conn, 9999)


if __name__ == "__main__":
    unittest.main()
