from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from app.cv_profile import upsert_cv_profile
from app.db import connect_database
from app.db.persistence.users import create_session
from app.qualification.profile import upsert_profile
from app.server import create_app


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
        labels = [action["label"] for action in widget["actions"]]
        self.assertEqual(labels, ["Importer mon CV", "Construire mon CV avec l'IA"])
        self.assertEqual(payload["widgets"][1]["type"], "cv_import")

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
        self.assertIn("profile_preferences", [widget["type"] for widget in payload["widgets"]])
        widget = next(widget for widget in payload["widgets"] if widget["type"] == "links")
        labels = [action["label"] for action in widget["actions"]]
        self.assertIn("Revoir mon CV de reference", labels)
        self.assertIn("Verifier mon profil", labels)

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
        self.assertEqual(payload["widgets"][1]["type"], "profile_preferences")
        self.assertEqual(payload["widgets"][2]["type"], "links")


if __name__ == "__main__":
    unittest.main()
