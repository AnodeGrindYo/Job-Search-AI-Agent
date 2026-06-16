from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from app.db import connect_database
from app.db.persistence.clarification_tasks import upsert_clarification_tasks_from_plan
from app.db.persistence.users import create_session, create_user
from app.qualification.profile import get_profile
from app.server import create_app


class WorkflowClarificationTaskRoutesTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmpdir = tempfile.TemporaryDirectory()
        self.app = create_app(root_dir=Path(self.tmpdir.name))
        self.client = TestClient(self.app)
        self.connection = connect_database(self.app.state.sqlite_path)
        token, _session = create_session(self.connection, 1, label="workflow-clarification-test")
        self.connection.commit()
        self.client.headers.update({"Authorization": f"Bearer {token}"})

    def tearDown(self) -> None:
        self.connection.close()
        self.client.close()
        self.tmpdir.cleanup()

    def test_list_clarification_tasks_is_user_scoped(self) -> None:
        other_user = create_user(
            self.connection,
            "clarification-other@example.test",
            "Other User",
        )
        upsert_clarification_tasks_from_plan(
            self.connection,
            {
                "result": {
                    "clarification_questions": [
                        {
                            "key": "missing_linkedin",
                            "question": "Quel LinkedIn faut-il utiliser ?",
                            "target_field": "profile.linkedin_url",
                            "reason": "proof_missing",
                            "application_ids": [],
                            "blocker_count": 2,
                            "reusable": True,
                            "sensitive": False,
                        }
                    ]
                }
            },
            user_id=1,
        )
        upsert_clarification_tasks_from_plan(
            self.connection,
            {
                "result": {
                    "clarification_questions": [
                        {
                            "key": "missing_portfolio",
                            "question": "Quel portfolio faut-il utiliser ?",
                            "target_field": "profile.portfolio_url",
                            "reason": "proof_missing",
                            "application_ids": [],
                            "blocker_count": 1,
                            "reusable": True,
                            "sensitive": False,
                        }
                    ]
                }
            },
            user_id=other_user.id,
        )

        response = self.client.get("/api/v1/workflow/clarification-tasks")

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["count"], 1)
        self.assertEqual(payload["tasks"][0]["clarification_key"], "missing_linkedin")

    def test_answer_clarification_task_updates_profile_when_reusable(self) -> None:
        upsert_clarification_tasks_from_plan(
            self.connection,
            {
                "result": {
                    "clarification_questions": [
                        {
                            "key": "missing_github",
                            "question": "Quel GitHub faut-il utiliser ?",
                            "target_field": "profile.github_username",
                            "reason": "proof_missing",
                            "application_ids": [],
                            "blocker_count": 3,
                            "reusable": True,
                            "sensitive": False,
                        }
                    ]
                }
            },
            user_id=1,
        )

        response = self.client.post(
            "/api/v1/workflow/clarification-tasks/missing_github/answer",
            json={
                "answer_value": "https://github.com/fastjob-owner",
                "answer_source": "test",
                "apply_to_profile": True,
            },
        )

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["task"]["status"], "answered")
        self.assertEqual(
            payload["profile_updates"]["user_profile.github_username"],
            "fastjob-owner",
        )

        profile = get_profile(self.connection, user_id=1)
        self.assertIsNotNone(profile)
        self.assertEqual(profile.github_username, "fastjob-owner")

    def test_answer_missing_task_returns_404(self) -> None:
        response = self.client.post(
            "/api/v1/workflow/clarification-tasks/missing_task/answer",
            json={"answer_value": "test"},
        )

        self.assertEqual(response.status_code, 404)
        self.assertIn("clarification task not found", response.json()["detail"])


if __name__ == "__main__":
    unittest.main()
