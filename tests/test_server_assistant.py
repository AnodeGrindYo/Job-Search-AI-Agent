from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.cv_profile import upsert_cv_profile
from app.db import connect_database
from app.db.persistence.clarification_tasks import upsert_clarification_tasks_from_plan
from app.db.persistence.users import create_session, update_user
from app.qualification.profile import upsert_profile
from app.server import create_app
from app.server.routes.assistant import _split_model_stream


class AssistantRoutesTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmpdir = tempfile.TemporaryDirectory()
        self.app = create_app(root_dir=Path(self.tmpdir.name))
        self.client = TestClient(self.app)
        self.connection = connect_database(self.app.state.sqlite_path)
        token, _session = create_session(self.connection, 1, label="assistant-test")
        self.connection.commit()
        self.client.headers.update({"Authorization": f"Bearer {token}"})

    def tearDown(self) -> None:
        self.connection.close()
        self.client.close()
        self.tmpdir.cleanup()

    def test_bootstrap_empty_user_starts_with_cv_actions_only(self) -> None:
        response = self.client.get("/api/v1/assistant/bootstrap")

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertIn("donnez-moi votre CV", payload["reply"])
        self.assertEqual(payload["suggestions"][0], "Importer mon CV")
        self.assertEqual(len(payload["widgets"]), 2)
        widget = payload["widgets"][0]
        self.assertEqual(widget["type"], "journey")
        self.assertEqual(widget["status"], "CV manquant")
        self.assertEqual(widget["actions"], [])
        self.assertEqual(payload["widgets"][1]["type"], "cv_start")

    def test_build_cv_message_opens_builder_in_conversation(self) -> None:
        response = self.client.post(
            "/api/v1/assistant/respond",
            json={"message": "Construire mon CV"},
        )

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertIn("une petite question a la fois", payload["reply"])
        self.assertEqual(payload["widgets"][0]["type"], "journey")
        self.assertEqual(payload["widgets"][1]["type"], "cv_start")
        self.assertEqual(payload["widgets"][1]["status"], "build")

    def test_bootstrap_empty_user_does_not_greet_placeholder_tester_name(self) -> None:
        update_user(self.connection, 1, display_name="Testeur 20260705200012")
        self.connection.commit()

        response = self.client.get("/api/v1/assistant/bootstrap")

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertTrue(payload["reply"].startswith("Bonjour. "))
        self.assertNotIn("Testeur", payload["reply"])

    def test_bootstrap_existing_profile_does_not_reset_user_to_first_run(self) -> None:
        upsert_profile(
            self.connection,
            user_id=1,
            first_name="Amina",
            skills_required=["Python"],
            portfolio_url="https://portfolio.example.test",
        )
        upsert_cv_profile(
            self.connection,
            user_id=1,
            headline="Data Scientist",
            summary="Builds production AI products.",
            core_skills=["Python", "ML"],
        )

        response = self.client.get("/api/v1/assistant/bootstrap")

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertIn("J'ai retrouve votre dossier", payload["reply"])
        self.assertNotIn("donnez-moi votre CV", payload["reply"])
        self.assertEqual(payload["widgets"][0]["type"], "journey")
        self.assertIn("onboarding_checklist", [widget["type"] for widget in payload["widgets"]])
        self.assertIn("profile_preferences", [widget["type"] for widget in payload["widgets"]])
        widget = next(widget for widget in payload["widgets"] if widget["type"] == "links")
        labels = [action["label"] for action in widget["actions"]]
        self.assertIn("Revoir mon CV de reference", labels)
        self.assertIn("Verifier mon profil", labels)

    def test_bootstrap_surfaces_clarification_tasks_when_present(self) -> None:
        upsert_cv_profile(
            self.connection,
            user_id=1,
            headline="Data Scientist",
            core_skills=["Python"],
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

        response = self.client.get("/api/v1/assistant/bootstrap")

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertIn("Questions en attente", payload["suggestions"])
        self.assertIn("clarification_tasks", [widget["type"] for widget in payload["widgets"]])

    def test_openings_message_returns_openings_widget(self) -> None:
        response = self.client.post(
            "/api/v1/assistant/respond",
            json={"message": "montre moi mes offres"},
        )

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["widgets"][0]["type"], "journey")
        self.assertEqual(payload["widgets"][1]["type"], "openings")

    def test_profile_message_surfaces_preferences_widget(self) -> None:
        upsert_cv_profile(
            self.connection,
            user_id=1,
            headline="Backend Engineer",
            core_skills=["Python"],
        )

        response = self.client.post(
            "/api/v1/assistant/respond",
            json={"message": "montre mon profil"},
        )

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        widget_types = [widget["type"] for widget in payload["widgets"]]
        self.assertIn("profile_preferences", widget_types)

    def test_autopilot_message_returns_resume_links_when_blocked(self) -> None:
        upsert_cv_profile(
            self.connection,
            user_id=1,
            headline="Backend Engineer",
            core_skills=["Python"],
        )

        response = self.client.post(
            "/api/v1/assistant/respond",
            json={"message": "lance l'auto-pilote"},
        )

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertIn("Blocage actuel", payload["reply"])
        self.assertEqual(payload["widgets"][0]["type"], "journey")
        self.assertEqual(payload["widgets"][1]["type"], "onboarding_checklist")
        self.assertEqual(payload["widgets"][2]["type"], "profile_preferences")
        self.assertEqual(payload["widgets"][3]["type"], "links")

    def test_stream_split_exposes_only_real_model_thinking_tags(self) -> None:
        parts = list(
            _split_model_stream(
                [
                    "<thi",
                    "nk>Je lis le dossier</think>Bonjour",
                    " Amina",
                ]
            )
        )

        self.assertEqual(
            parts,
            [
                ("thought_delta", "Je lis le dossier"),
                ("answer_delta", "Bonjour"),
                ("answer_delta", " Amina"),
            ],
        )

    def test_stream_endpoint_returns_real_ollama_chunks_as_sse(self) -> None:
        with patch(
            "app.server.routes.assistant.stream_generate",
            return_value=iter(["<think>Analyse</think>", "Reponse finale"]),
        ) as mock_stream:
            with self.client.stream(
                "POST",
                "/api/v1/assistant/respond-stream",
                json={"message": "montre mon profil"},
            ) as response:
                body = response.read().decode("utf-8")

        self.assertEqual(response.status_code, 200)
        self.assertIn("event: metadata", body)
        self.assertIn("event: thought_delta", body)
        self.assertIn('"text": "Analyse"', body)
        self.assertIn("event: answer_delta", body)
        self.assertIn('"text": "Reponse finale"', body)
        self.assertIn("event: final", body)
        self.assertIn('"reply": "Reponse finale"', body)
        mock_stream.assert_called_once()


if __name__ == "__main__":
    unittest.main()
