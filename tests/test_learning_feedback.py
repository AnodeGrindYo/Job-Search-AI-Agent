"""Tests for application outcome feedback persistence."""

from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path

from app.config import load_config
from app.db import bootstrap_from_config, connect_database
from app.db.persistence import (
    LearningFeedbackApplicationNotFound,
    LearningFeedbackAttributionError,
    LearningFeedbackCVDocumentNotFound,
    LearningFeedbackRecord,
    LearningFeedbackValidationError,
    create_application,
    create_company,
    create_cv_document,
    create_job_opening,
    create_learning_feedback,
    get_learning_feedback_by_id,
    list_learning_feedback,
)


class LearningFeedbackTests(unittest.TestCase):
    def setUp(self) -> None:
        self._saved_db_path = os.environ.pop("FASTJOBCRAWLER_DB_PATH", None)
        self.root_dir = Path(tempfile.mkdtemp(prefix="fjc_test_learning_")).resolve()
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
            message_version="letter-v2",
            contact_used="jobs@example.test",
            status="submitted",
        )
        self.cv_document = create_cv_document(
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
        self.conn.commit()

    def tearDown(self) -> None:
        self.conn.close()
        if self._saved_db_path is not None:
            os.environ["FASTJOBCRAWLER_DB_PATH"] = self._saved_db_path
        elif "FASTJOBCRAWLER_DB_PATH" in os.environ:
            del os.environ["FASTJOBCRAWLER_DB_PATH"]

    def test_create_feedback_snapshots_application_and_cv_attribution(self) -> None:
        feedback = create_learning_feedback(
            self.conn,
            application_id=self.application.id,
            cv_document_id=self.cv_document.id,
            outcome="reply",
            outcome_at="2026-04-21T10:00:00Z",
            source="manual",
            channel="email",
            score=84.5,
            notes="Recruiter replied with screening request.",
            evidence={"subject": "Screening", "message_id": "local-fixture"},
        )
        self.conn.commit()

        self.assertIsInstance(feedback, LearningFeedbackRecord)
        self.assertEqual(feedback.application_id, self.application.id)
        self.assertEqual(feedback.company_id, self.company.id)
        self.assertEqual(feedback.job_opening_id, self.opening.id)
        self.assertEqual(feedback.cv_document_id, self.cv_document.id)
        self.assertEqual(feedback.outcome, "reply")
        self.assertEqual(feedback.outcome_at, "2026-04-21T10:00:00Z")
        self.assertEqual(feedback.source, "manual")
        self.assertEqual(feedback.channel, "email")
        self.assertEqual(feedback.template, "modern")
        self.assertEqual(feedback.cv_version, "cv-v1")
        self.assertEqual(feedback.message_version, "letter-v2")
        self.assertEqual(feedback.contact_used, "jobs@example.test")
        self.assertEqual(feedback.score, 84.5)
        self.assertEqual(feedback.evidence["subject"], "Screening")

        fetched = get_learning_feedback_by_id(self.conn, feedback.id)
        self.assertEqual(fetched, feedback)

    def test_list_feedback_filters_by_application_outcome_and_cv_document(self) -> None:
        first = create_learning_feedback(
            self.conn,
            application_id=self.application.id,
            cv_document_id=self.cv_document.id,
            outcome="interview",
            outcome_at="2026-04-22T10:00:00Z",
            source="manual",
        )
        create_learning_feedback(
            self.conn,
            application_id=self.application.id,
            outcome="reply",
            outcome_at="2026-04-21T10:00:00Z",
            source="manual",
        )
        self.conn.commit()

        records, total = list_learning_feedback(
            self.conn,
            application_id=self.application.id,
            outcome="interview",
            cv_document_id=self.cv_document.id,
        )

        self.assertEqual(total, 1)
        self.assertEqual([record.id for record in records], [first.id])

    def test_list_feedback_orders_newest_outcome_first(self) -> None:
        older = create_learning_feedback(
            self.conn,
            application_id=self.application.id,
            outcome="reply",
            outcome_at="2026-04-21T10:00:00Z",
        )
        newer = create_learning_feedback(
            self.conn,
            application_id=self.application.id,
            outcome="interview",
            outcome_at="2026-04-22T10:00:00Z",
        )
        self.conn.commit()

        records, total = list_learning_feedback(self.conn, application_id=self.application.id)

        self.assertEqual(total, 2)
        self.assertEqual([record.id for record in records], [newer.id, older.id])

    def test_invalid_feedback_values_are_rejected(self) -> None:
        with self.assertRaises(LearningFeedbackValidationError):
            create_learning_feedback(
                self.conn,
                application_id=self.application.id,
                outcome="maybe",
            )
        with self.assertRaises(LearningFeedbackValidationError):
            create_learning_feedback(
                self.conn,
                application_id=self.application.id,
                outcome="reply",
                source="email_auto",
            )
        with self.assertRaises(LearningFeedbackValidationError):
            create_learning_feedback(
                self.conn,
                application_id=self.application.id,
                outcome="reply",
                score=101.0,
            )

    def test_missing_application_is_rejected_before_insert(self) -> None:
        with self.assertRaises(LearningFeedbackApplicationNotFound):
            create_learning_feedback(self.conn, application_id=999, outcome="reply")

    def test_missing_cv_document_is_rejected_before_insert(self) -> None:
        with self.assertRaises(LearningFeedbackCVDocumentNotFound):
            create_learning_feedback(
                self.conn,
                application_id=self.application.id,
                cv_document_id=999,
                outcome="reply",
            )

    def test_cv_document_must_match_application_opening_when_known(self) -> None:
        other_opening = create_job_opening(
            self.conn,
            company_id=self.company.id,
            raw_title="React Frontend Engineer",
            normalized_title="react frontend engineer",
            raw_location="Remote",
            normalized_location="Remote",
            remote_type="full_remote",
            posting_url="https://example.test/jobs/react",
            description_text="React TypeScript frontend role.",
            description_source="test",
            relevance_score=85.0,
            status="qualified",
        )
        other_cv = create_cv_document(
            self.conn,
            opening_id=other_opening.id,
            template="modern",
            language="fr",
            profile_snapshot={"headline": "Engineer"},
            opening_snapshot={"raw_title": other_opening.raw_title},
            content={"headline": "Engineer"},
            ats_score=88.0,
            ats_keywords=["react"],
            ats_missing_keywords=[],
            generation_notes={"llm_used": False},
        )
        self.conn.commit()

        with self.assertRaises(LearningFeedbackAttributionError):
            create_learning_feedback(
                self.conn,
                application_id=self.application.id,
                cv_document_id=other_cv.id,
                outcome="reply",
            )

    def test_application_company_and_opening_overrides_must_not_conflict(self) -> None:
        other_company = create_company(
            self.conn,
            name="Other Tech",
            canonical_name="other-tech",
            company_type="software_company",
        )
        other_opening = create_job_opening(
            self.conn,
            company_id=self.company.id,
            raw_title="React Frontend Engineer",
            normalized_title="react frontend engineer",
            raw_location="Remote",
            normalized_location="Remote",
            remote_type="full_remote",
            posting_url="https://example.test/jobs/react",
            description_text="React TypeScript frontend role.",
            description_source="test",
            relevance_score=85.0,
            status="qualified",
        )
        self.conn.commit()

        with self.assertRaises(LearningFeedbackAttributionError):
            create_learning_feedback(
                self.conn,
                application_id=self.application.id,
                outcome="reply",
                company_id=other_company.id,
            )
        with self.assertRaises(LearningFeedbackAttributionError):
            create_learning_feedback(
                self.conn,
                application_id=self.application.id,
                outcome="reply",
                job_opening_id=other_opening.id,
            )


if __name__ == "__main__":
    unittest.main()
