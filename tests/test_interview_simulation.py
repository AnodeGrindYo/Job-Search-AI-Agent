"""Tests for deterministic interview simulation persistence and service."""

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
    create_job_opening,
    get_interview_session_by_id,
    list_simulation_responses,
    list_upcoming_interview_sessions,
)
from app.interview_simulation import (
    build_simulation_feedback,
    schedule_interview_session,
    start_interview_simulation,
    submit_simulation_response,
)


class InterviewSimulationTests(unittest.TestCase):
    def setUp(self) -> None:
        self._saved_db_path = os.environ.pop("FASTJOBCRAWLER_DB_PATH", None)
        self.root_dir = Path(tempfile.mkdtemp(prefix="fjc_test_interview_")).resolve()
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
            posting_url="https://example.test/jobs/python",
            description_text="Python FastAPI SQLite automation and local-first LLM workflows.",
            description_source="test",
            relevance_score=96.0,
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
            core_skills=["Python", "FastAPI", "SQLite", "LLM"],
            projects=[{"name": "FastJobCrawler", "raw_notes": "Local-first job automation"}],
        )
        self.conn.commit()

    def tearDown(self) -> None:
        self.conn.close()
        if self._saved_db_path is not None:
            os.environ["FASTJOBCRAWLER_DB_PATH"] = self._saved_db_path
        elif "FASTJOBCRAWLER_DB_PATH" in os.environ:
            del os.environ["FASTJOBCRAWLER_DB_PATH"]

    def test_schedule_session_from_application_resolves_context(self) -> None:
        session = schedule_interview_session(
            self.conn,
            application_id=self.application.id,
            scheduled_at="2099-01-01T10:00:00Z",
            interview_type="technical",
        )

        self.assertEqual(session.company_id, self.company.id)
        self.assertEqual(session.opening_id, self.opening.id)
        self.assertEqual(session.application_id, self.application.id)
        self.assertEqual(session.status, "scheduled")

        upcoming, total = list_upcoming_interview_sessions(self.conn)
        self.assertEqual(total, 1)
        self.assertEqual(upcoming[0].id, session.id)

    def test_start_simulation_generates_contextual_questions(self) -> None:
        session = schedule_interview_session(self.conn, opening_id=self.opening.id)

        started = start_interview_simulation(self.conn, session.id)
        restarted = start_interview_simulation(self.conn, session.id)

        self.assertEqual(started.status, "in_progress")
        self.assertEqual(len(started.questions), 5)
        self.assertEqual(restarted.id, started.id)
        self.assertEqual(restarted.questions, started.questions)
        self.assertEqual(started.context_snapshot["company"]["name"], "Example Tech")
        self.assertEqual(started.context_snapshot["opening"]["id"], self.opening.id)
        self.assertIn("python", started.context_snapshot["keywords"])
        self.assertFalse(started.context_snapshot["llm_used"])
        self.assertIn("python backend engineer", started.questions[0]["text"])

    def test_submit_responses_persists_feedback_and_completes_session(self) -> None:
        session = start_interview_simulation(
            self.conn,
            schedule_interview_session(self.conn, application_id=self.application.id).id,
        )

        final_state = None
        for question in session.questions:
            response, refreshed, state = submit_simulation_response(
                self.conn,
                session.id,
                answer_text=(
                    "At Example Tech I would connect Python, FastAPI, SQLite and "
                    "local-first automation. Example: I delivered an API workflow "
                    "with measurable impact and clear result for users."
                ),
            )
            self.assertEqual(response.interview_session_id, session.id)
            self.assertGreaterEqual(response.score, 75.0)
            self.assertIn("strengths", response.feedback)
            final_state = state

        self.assertIsNotNone(final_state)
        self.assertTrue(final_state["completed"])
        stored_responses = list_simulation_responses(self.conn, session.id)
        self.assertEqual(len(stored_responses), len(session.questions))

        completed = get_interview_session_by_id(self.conn, session.id)
        self.assertIsNotNone(completed)
        self.assertEqual(completed.status, "completed")
        self.assertIsNotNone(completed.overall_score)
        self.assertGreaterEqual(completed.overall_score, 75.0)

        feedback = build_simulation_feedback(self.conn, session.id)
        self.assertEqual(feedback["answered"], 5)
        self.assertEqual(feedback["total_questions"], 5)
        self.assertFalse(feedback["llm_used"])


if __name__ == "__main__":
    unittest.main()
