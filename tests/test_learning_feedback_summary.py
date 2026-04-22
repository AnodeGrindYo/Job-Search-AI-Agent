"""Tests for deterministic learning feedback summaries."""

from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path

from app.config import load_config
from app.db import bootstrap_from_config, connect_database
from app.db.persistence import (
    LearningFeedbackValidationError,
    create_application,
    create_company,
    create_cv_document,
    create_job_opening,
    create_learning_feedback,
)
from app.reporting.learning_feedback import build_learning_feedback_summary


class LearningFeedbackSummaryTests(unittest.TestCase):
    def setUp(self) -> None:
        self._saved_db_path = os.environ.pop("FASTJOBCRAWLER_DB_PATH", None)
        self.root_dir = Path(tempfile.mkdtemp(prefix="fjc_test_learning_summary_")).resolve()
        config = load_config(self.root_dir)
        bootstrap_from_config(config)
        self.conn = connect_database(config.database.sqlite_path)
        self.company = create_company(
            self.conn,
            name="Example Tech",
            canonical_name="example-tech",
            company_type="software_company",
        )
        self.opening = create_job_opening(
            self.conn,
            company_id=self.company.id,
            raw_title="Python Backend Engineer",
            normalized_title="python backend engineer",
            raw_location="Toulouse",
            normalized_location="Toulouse",
            remote_type="hybrid",
            posting_url="https://example.test/jobs/python",
            description_text="Python FastAPI SQLite backend role.",
            description_source="test",
            relevance_score=92.0,
            status="qualified",
        )
        self.application = create_application(
            self.conn,
            company_id=self.company.id,
            job_opening_id=self.opening.id,
            application_type="job_opening",
            applied_at="2026-04-21T09:00:00Z",
            cv_version="cv-v1",
            message_version="letter-v1",
            contact_used="jobs@example.test",
            status="submitted",
        )
        self.modern_cv = create_cv_document(
            self.conn,
            opening_id=self.opening.id,
            template="modern",
            language="fr",
            profile_snapshot={"headline": "Engineer"},
            opening_snapshot={"raw_title": self.opening.raw_title},
            content={"headline": "Engineer"},
            ats_score=91.0,
            ats_keywords=["python"],
            ats_missing_keywords=[],
            generation_notes={"llm_used": False},
        )
        self.classic_cv = create_cv_document(
            self.conn,
            opening_id=self.opening.id,
            template="classic",
            language="fr",
            profile_snapshot={"headline": "Engineer"},
            opening_snapshot={"raw_title": self.opening.raw_title},
            content={"headline": "Engineer"},
            ats_score=82.0,
            ats_keywords=["python"],
            ats_missing_keywords=["fastapi"],
            generation_notes={"llm_used": False},
        )
        self.conn.commit()

    def tearDown(self) -> None:
        self.conn.close()
        if self._saved_db_path is not None:
            os.environ["FASTJOBCRAWLER_DB_PATH"] = self._saved_db_path
        elif "FASTJOBCRAWLER_DB_PATH" in os.environ:
            del os.environ["FASTJOBCRAWLER_DB_PATH"]

    def _record(
        self,
        *,
        outcome: str,
        channel: str,
        cv_document_id: int,
        outcome_at: str,
    ) -> None:
        create_learning_feedback(
            self.conn,
            application_id=self.application.id,
            cv_document_id=cv_document_id,
            outcome=outcome,
            outcome_at=outcome_at,
            source="manual",
            channel=channel,
        )

    def test_empty_summary_reports_no_feedback_without_inference(self) -> None:
        summary = build_learning_feedback_summary(self.conn)

        self.assertEqual(summary["total_feedback"], 0)
        self.assertEqual(summary["outcomes"]["reply"], 0)
        self.assertEqual(summary["rates"]["response_rate"], 0.0)
        self.assertTrue(summary["limits"]["uses_explicit_feedback_only"])
        self.assertTrue(summary["limits"]["silence_is_not_inferred"])
        self.assertEqual(
            summary["recommendations"][0]["code"],
            "NO_FEEDBACK_RECORDED",
        )

    def test_summary_aggregates_outcomes_dimensions_and_cautious_recommendations(self) -> None:
        self._record(
            outcome="reply",
            channel="email",
            cv_document_id=self.modern_cv.id,
            outcome_at="2026-04-21T10:00:00Z",
        )
        self._record(
            outcome="interview",
            channel="email",
            cv_document_id=self.modern_cv.id,
            outcome_at="2026-04-22T10:00:00Z",
        )
        self._record(
            outcome="offer",
            channel="email",
            cv_document_id=self.modern_cv.id,
            outcome_at="2026-04-23T10:00:00Z",
        )
        self._record(
            outcome="silence",
            channel="platform",
            cv_document_id=self.classic_cv.id,
            outcome_at="2026-04-24T10:00:00Z",
        )
        self._record(
            outcome="refusal",
            channel="platform",
            cv_document_id=self.classic_cv.id,
            outcome_at="2026-04-25T10:00:00Z",
        )
        self.conn.commit()

        summary = build_learning_feedback_summary(
            self.conn,
            company_id=self.company.id,
            min_feedback=5,
            min_group_size=2,
        )

        self.assertEqual(summary["total_feedback"], 5)
        self.assertEqual(summary["filters_applied"], {"company_id": self.company.id})
        self.assertEqual(summary["outcomes"]["reply"], 1)
        self.assertEqual(summary["outcomes"]["interview"], 1)
        self.assertEqual(summary["outcomes"]["offer"], 1)
        self.assertEqual(summary["outcomes"]["silence"], 1)
        self.assertEqual(summary["outcomes"]["refusal"], 1)
        self.assertEqual(summary["rates"]["response_rate"], 0.6)

        channel_groups = {item["value"]: item for item in summary["dimensions"]["channel"]}
        self.assertEqual(channel_groups["email"]["total"], 3)
        self.assertEqual(channel_groups["email"]["rates"]["response_rate"], 1.0)
        self.assertTrue(channel_groups["email"]["meets_sample_floor"])
        self.assertEqual(channel_groups["platform"]["total"], 2)
        self.assertEqual(channel_groups["platform"]["rates"]["response_rate"], 0.0)

        template_groups = {item["value"]: item for item in summary["dimensions"]["template"]}
        self.assertEqual(template_groups["modern"]["response_count"], 3)
        self.assertEqual(template_groups["classic"]["negative_count"], 1)

        recommendation_codes = {
            recommendation["code"] for recommendation in summary["recommendations"]
        }
        self.assertIn("TEST_MORE_CHANNEL", recommendation_codes)
        self.assertIn("REVIEW_LOW_SIGNAL_CHANNEL", recommendation_codes)
        self.assertIn("TEST_MORE_TEMPLATE", recommendation_codes)
        self.assertIn("REVIEW_LOW_SIGNAL_TEMPLATE", recommendation_codes)

    def test_summary_rejects_invalid_source_filter(self) -> None:
        with self.assertRaises(LearningFeedbackValidationError):
            build_learning_feedback_summary(self.conn, source="email_auto")


if __name__ == "__main__":
    unittest.main()
