"""Owner-scope tests for learning feedback routes."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from app.db import connect_database
from app.db.persistence import (
    create_application,
    create_company,
    create_cv_document,
    create_job_opening,
)
from app.db.persistence.users import create_session, create_user
from app.server import create_app


class ServerLearningOwnerScopeTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmpdir = tempfile.TemporaryDirectory()
        self.app = create_app(root_dir=Path(self.tmpdir.name))
        self.client = TestClient(self.app)
        self.conn = connect_database(self.app.state.sqlite_path)

        token_a, _session_a = create_session(
            self.conn,
            1,
            label="learning-owner-a",
        )
        self.user_b = create_user(
            self.conn,
            "learning-owner-b@example.test",
            "Learning Owner B",
        )
        token_b, _session_b = create_session(
            self.conn,
            self.user_b.id,
            label="learning-owner-b",
        )
        self.headers_a = {"Authorization": f"Bearer {token_a}"}
        self.headers_b = {"Authorization": f"Bearer {token_b}"}

        self.company = create_company(
            self.conn,
            name="Learning Owner Co",
            canonical_name="learning-owner-co",
            domain="learning-owner.example.test",
            company_type="software_company",
        )
        self.opening = create_job_opening(
            self.conn,
            company_id=self.company.id,
            raw_title="Backend Product Engineer",
            normalized_title="backend product engineer",
            posting_url="https://learning-owner.example.test/jobs/backend",
            canonical_url="https://learning-owner.example.test/jobs/backend",
            status="qualified",
        )
        self.application_a = create_application(
            self.conn,
            user_id=1,
            company_id=self.company.id,
            job_opening_id=self.opening.id,
            application_type="opening_application",
            cv_version="alpha-cv",
            message_version="alpha-letter",
            contact_used="alpha@example.test",
            status="submitted",
        )
        self.application_b = create_application(
            self.conn,
            user_id=self.user_b.id,
            company_id=self.company.id,
            job_opening_id=self.opening.id,
            application_type="opening_application",
            cv_version="beta-cv",
            message_version="beta-letter",
            contact_used="beta@example.test",
            status="submitted",
        )
        self.cv_a = create_cv_document(
            self.conn,
            user_id=1,
            opening_id=self.opening.id,
            template="modern",
            language="fr",
            profile_snapshot={"headline": "Alpha"},
            opening_snapshot={"raw_title": self.opening.raw_title},
            content={"headline": "Alpha"},
            ats_score=90.0,
            ats_keywords=["python"],
            ats_missing_keywords=[],
        )
        self.cv_b = create_cv_document(
            self.conn,
            user_id=self.user_b.id,
            opening_id=self.opening.id,
            template="classic",
            language="fr",
            profile_snapshot={"headline": "Beta"},
            opening_snapshot={"raw_title": self.opening.raw_title},
            content={"headline": "Beta"},
            ats_score=87.0,
            ats_keywords=["python"],
            ats_missing_keywords=[],
        )
        self.conn.commit()

    def tearDown(self) -> None:
        self.conn.close()
        self.client.close()
        self.tmpdir.cleanup()

    def _record_feedback(
        self,
        headers: dict[str, str],
        *,
        application_id: int,
        cv_document_id: int,
        outcome: str,
        channel: str = "email",
    ) -> dict[str, object]:
        response = self.client.post(
            "/api/v1/learning/feedback",
            headers=headers,
            json={
                "application_id": application_id,
                "cv_document_id": cv_document_id,
                "outcome": outcome,
                "source": "manual",
                "channel": channel,
            },
        )
        self.assertEqual(response.status_code, 200)
        return response.json()["data"]

    def test_create_and_list_feedback_are_scoped_to_authenticated_owner(self) -> None:
        feedback_a = self._record_feedback(
            self.headers_a,
            application_id=self.application_a.id,
            cv_document_id=self.cv_a.id,
            outcome="reply",
        )
        feedback_b = self._record_feedback(
            self.headers_b,
            application_id=self.application_b.id,
            cv_document_id=self.cv_b.id,
            outcome="refusal",
        )

        self.assertEqual(feedback_a["user_id"], 1)
        self.assertEqual(feedback_b["user_id"], self.user_b.id)

        list_a = self.client.get("/api/v1/learning/feedback", headers=self.headers_a)
        self.assertEqual(list_a.status_code, 200)
        self.assertEqual(list_a.json()["total"], 1)
        self.assertEqual(list_a.json()["data"][0]["id"], feedback_a["id"])

        list_b = self.client.get("/api/v1/learning/feedback", headers=self.headers_b)
        self.assertEqual(list_b.status_code, 200)
        self.assertEqual(list_b.json()["total"], 1)
        self.assertEqual(list_b.json()["data"][0]["id"], feedback_b["id"])

    def test_company_and_opening_filters_do_not_bypass_owner_scope(self) -> None:
        self._record_feedback(
            self.headers_a,
            application_id=self.application_a.id,
            cv_document_id=self.cv_a.id,
            outcome="interview",
        )
        self._record_feedback(
            self.headers_b,
            application_id=self.application_b.id,
            cv_document_id=self.cv_b.id,
            outcome="silence",
        )

        params = {"company_id": self.company.id, "opening_id": self.opening.id}
        list_a = self.client.get(
            "/api/v1/learning/feedback",
            headers=self.headers_a,
            params=params,
        )
        self.assertEqual(list_a.status_code, 200)
        self.assertEqual(list_a.json()["total"], 1)
        self.assertEqual(list_a.json()["data"][0]["outcome"], "interview")

        list_b = self.client.get(
            "/api/v1/learning/feedback",
            headers=self.headers_b,
            params=params,
        )
        self.assertEqual(list_b.status_code, 200)
        self.assertEqual(list_b.json()["total"], 1)
        self.assertEqual(list_b.json()["data"][0]["outcome"], "silence")

    def test_summary_is_scoped_to_authenticated_owner(self) -> None:
        self._record_feedback(
            self.headers_a,
            application_id=self.application_a.id,
            cv_document_id=self.cv_a.id,
            outcome="reply",
        )
        self._record_feedback(
            self.headers_b,
            application_id=self.application_b.id,
            cv_document_id=self.cv_b.id,
            outcome="refusal",
        )

        summary_a = self.client.get(
            "/api/v1/learning/feedback/summary",
            headers=self.headers_a,
            params={"company_id": self.company.id, "min_feedback": 1},
        )
        self.assertEqual(summary_a.status_code, 200)
        payload_a = summary_a.json()["data"]
        self.assertEqual(payload_a["total_feedback"], 1)
        self.assertEqual(payload_a["outcomes"]["reply"], 1)
        self.assertEqual(payload_a["outcomes"]["refusal"], 0)

        summary_b = self.client.get(
            "/api/v1/learning/feedback/summary",
            headers=self.headers_b,
            params={"company_id": self.company.id, "min_feedback": 1},
        )
        self.assertEqual(summary_b.status_code, 200)
        payload_b = summary_b.json()["data"]
        self.assertEqual(payload_b["total_feedback"], 1)
        self.assertEqual(payload_b["outcomes"]["reply"], 0)
        self.assertEqual(payload_b["outcomes"]["refusal"], 1)

    def test_cross_user_application_and_cv_document_are_hidden(self) -> None:
        cross_application = self.client.post(
            "/api/v1/learning/feedback",
            headers=self.headers_b,
            json={
                "application_id": self.application_a.id,
                "outcome": "reply",
            },
        )
        self.assertEqual(cross_application.status_code, 404)
        self.assertEqual(
            cross_application.json()["error"]["code"],
            "APPLICATION_NOT_FOUND",
        )

        cross_cv = self.client.post(
            "/api/v1/learning/feedback",
            headers=self.headers_b,
            json={
                "application_id": self.application_b.id,
                "cv_document_id": self.cv_a.id,
                "outcome": "reply",
            },
        )
        self.assertEqual(cross_cv.status_code, 404)
        self.assertEqual(cross_cv.json()["error"]["code"], "CV_DOCUMENT_NOT_FOUND")


if __name__ == "__main__":
    unittest.main()
