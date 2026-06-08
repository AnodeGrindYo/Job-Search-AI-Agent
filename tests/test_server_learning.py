"""API tests for learning feedback routes."""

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
    list_learning_feedback,
)
from app.db.persistence.users import create_session
from app.server import create_app


def _auth_headers(app) -> dict[str, str]:
    connection = connect_database(app.state.sqlite_path)
    try:
        token, _session = create_session(connection, 1, label="learning-api-test")
        connection.commit()
        return {"Authorization": f"Bearer {token}"}
    finally:
        connection.close()


class ServerLearningFeedbackTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmpdir = tempfile.TemporaryDirectory()
        self.app = create_app(root_dir=Path(self.tmpdir.name))
        self.client = TestClient(self.app)
        self.client.headers.update(_auth_headers(self.app))
        self.conn = connect_database(self.app.state.sqlite_path)
        self.company = create_company(
            self.conn,
            name="Example Tech",
            canonical_name="example-tech",
            domain="example.test",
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
            description_text="Python FastAPI SQLite backend automation.",
            description_source="test",
            relevance_score=95.0,
            status="qualified",
        )
        self.application = create_application(
            self.conn,
            company_id=self.company.id,
            job_opening_id=self.opening.id,
            application_type="opening_application",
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
        self.client.close()
        self.tmpdir.cleanup()

    def test_list_learning_feedback_requires_authentication(self) -> None:
        with TestClient(self.app) as client:
            response = client.get("/api/v1/learning/feedback")

        self.assertEqual(response.status_code, 401)
        self.assertEqual(
            response.json(),
            {"detail": "Authentication required. Provide a Bearer token."},
        )

    def test_create_learning_feedback_requires_authentication(self) -> None:
        with TestClient(self.app) as client:
            response = client.post(
                "/api/v1/learning/feedback",
                json={"application_id": self.application.id, "outcome": "reply"},
            )

        self.assertEqual(response.status_code, 401)
        self.assertEqual(
            response.json(),
            {"detail": "Authentication required. Provide a Bearer token."},
        )

    def test_create_learning_feedback_persists_and_emits_learning_event(self) -> None:
        with self.client.websocket_connect("/ws") as websocket:
            websocket.receive_json()
            websocket.send_json({"type": "subscribe", "channels": ["learning"]})
            ack = websocket.receive_json()
            self.assertEqual(ack["data"], {"channels": ["learning"]})

            response = self.client.post(
                "/api/v1/learning/feedback",
                json={
                    "application_id": self.application.id,
                    "cv_document_id": self.cv_document.id,
                    "outcome": "reply",
                    "outcome_at": "2026-04-21T10:00:00Z",
                    "source": "manual",
                    "channel": "email",
                    "score": 84.5,
                    "notes": "Recruiter replied.",
                    "evidence": {"subject": "Screening"},
                },
            )

            self.assertEqual(response.status_code, 200)
            payload = response.json()["data"]
            self.assertEqual(payload["application_id"], self.application.id)
            self.assertEqual(payload["company_id"], self.company.id)
            self.assertEqual(payload["job_opening_id"], self.opening.id)
            self.assertEqual(payload["cv_document_id"], self.cv_document.id)
            self.assertEqual(payload["outcome"], "reply")
            self.assertEqual(payload["template"], "modern")
            self.assertEqual(payload["cv_version"], "cv-v1")
            self.assertEqual(payload["message_version"], "letter-v2")
            self.assertEqual(payload["contact_used"], "jobs@example.test")
            self.assertEqual(payload["evidence"], {"subject": "Screening"})

            records, total = list_learning_feedback(
                self.conn,
                application_id=self.application.id,
            )
            self.assertEqual(total, 1)
            self.assertEqual(records[0].id, payload["id"])

            event = websocket.receive_json()
            self.assertEqual(event["type"], "learning.feedback.recorded")
            self.assertEqual(event["data"]["id"], payload["id"])
            self.assertEqual(event["data"]["outcome"], "reply")
            self.assertEqual(event["data"]["cv_document_id"], self.cv_document.id)

    def test_list_learning_feedback_filters_records(self) -> None:
        create_response = self.client.post(
            "/api/v1/learning/feedback",
            json={
                "application_id": self.application.id,
                "cv_document_id": self.cv_document.id,
                "outcome": "interview",
                "outcome_at": "2026-04-22T10:00:00Z",
            },
        )
        self.assertEqual(create_response.status_code, 200)

        response = self.client.get(
            "/api/v1/learning/feedback",
            params={
                "application_id": self.application.id,
                "opening_id": self.opening.id,
                "cv_document_id": self.cv_document.id,
                "outcome": "interview",
            },
        )

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["total"], 1)
        self.assertEqual(
            payload["pagination"],
            {"limit": 50, "offset": 0, "total": 1, "has_more": False},
        )
        self.assertEqual(payload["items"], payload["data"])
        self.assertEqual(payload["data"][0]["outcome"], "interview")

    def test_create_learning_feedback_maps_expected_errors(self) -> None:
        missing_application = self.client.post(
            "/api/v1/learning/feedback",
            json={"application_id": 999, "outcome": "reply"},
        )
        self.assertEqual(missing_application.status_code, 404)
        self.assertEqual(missing_application.json()["error"]["code"], "APPLICATION_NOT_FOUND")

        invalid_outcome = self.client.post(
            "/api/v1/learning/feedback",
            json={"application_id": self.application.id, "outcome": "maybe"},
        )
        self.assertEqual(invalid_outcome.status_code, 400)
        self.assertEqual(invalid_outcome.json()["error"]["code"], "INVALID_LEARNING_FEEDBACK")

        missing_cv = self.client.post(
            "/api/v1/learning/feedback",
            json={
                "application_id": self.application.id,
                "cv_document_id": 999,
                "outcome": "reply",
            },
        )
        self.assertEqual(missing_cv.status_code, 404)
        self.assertEqual(missing_cv.json()["error"]["code"], "CV_DOCUMENT_NOT_FOUND")

    def test_invalid_list_filters_return_stable_error(self) -> None:
        response = self.client.get(
            "/api/v1/learning/feedback",
            params={"outcome": "maybe"},
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(
            response.json()["error"]["code"],
            "INVALID_LEARNING_FEEDBACK_FILTER",
        )

    def test_learning_feedback_summary_reports_deterministic_signals(self) -> None:
        for outcome in ("reply", "interview", "silence"):
            response = self.client.post(
                "/api/v1/learning/feedback",
                json={
                    "application_id": self.application.id,
                    "cv_document_id": self.cv_document.id,
                    "outcome": outcome,
                    "source": "manual",
                    "channel": "email",
                },
            )
            self.assertEqual(response.status_code, 200)

        response = self.client.get(
            "/api/v1/learning/feedback/summary",
            params={
                "company_id": self.company.id,
                "min_feedback": 3,
                "min_group_size": 2,
            },
        )

        self.assertEqual(response.status_code, 200)
        payload = response.json()["data"]
        self.assertEqual(payload["total_feedback"], 3)
        self.assertEqual(payload["filters_applied"], {"company_id": self.company.id})
        self.assertEqual(payload["outcomes"]["reply"], 1)
        self.assertEqual(payload["outcomes"]["interview"], 1)
        self.assertEqual(payload["outcomes"]["silence"], 1)
        self.assertEqual(payload["rates"]["response_rate"], 0.6667)
        self.assertTrue(payload["limits"]["uses_explicit_feedback_only"])
        self.assertTrue(payload["limits"]["silence_is_not_inferred"])

    def test_invalid_summary_filter_returns_stable_error(self) -> None:
        response = self.client.get(
            "/api/v1/learning/feedback/summary",
            params={"source": "email_auto"},
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(
            response.json()["error"]["code"],
            "INVALID_LEARNING_FEEDBACK_SUMMARY_FILTER",
        )


if __name__ == "__main__":
    unittest.main()
