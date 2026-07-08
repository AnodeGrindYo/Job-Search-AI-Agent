from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.cv_profile import upsert_cv_profile
from app.db import connect_database
from app.db.persistence.users import create_session
from app.onboarding.wizard import save_profile_step
from app.qualification.profile import upsert_profile
from app.server import create_app


class LocalUiUxChecklistRecipeTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmpdir = tempfile.TemporaryDirectory()
        self.root_dir = Path(self.tmpdir.name)
        self.app = create_app(root_dir=self.root_dir)
        self.client = TestClient(self.app)
        self.connection = connect_database(self.app.state.sqlite_path)
        token, _session = create_session(self.connection, 1, label="ux-checklist")
        self.connection.commit()
        self.client.headers.update({"Authorization": f"Bearer {token}"})

    def tearDown(self) -> None:
        self.connection.close()
        self.client.close()
        self.tmpdir.cleanup()

    def _seed_profile(self, *, role: str, location: str = "paris") -> None:
        save_profile_step(
            self.connection,
            1,
            {
                "display_name": "Checklist User",
                "target_roles": [role],
                "target_locations": [location],
                "target_countries": ["fr"],
                "remote_policy": "hybrid",
            },
        )
        upsert_profile(
            self.connection,
            user_id=1,
            first_name="Checklist",
            skills_required=[role],
            onsite_zones=[location],
            remote_level="partial",
        )
        upsert_cv_profile(
            self.connection,
            user_id=1,
            headline=role,
            summary=f"Profile for {role}",
            target_roles=[role],
            core_skills=[role],
        )
        self.connection.commit()

    def test_workspace_new_starts_with_cv_import_and_no_foreign_data(self) -> None:
        response = self.client.get("/api/v1/assistant/bootstrap")

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertIn("donnez-moi votre CV", payload["reply"])
        self.assertEqual(payload["suggestions"], [])
        self.assertEqual(len(payload["widgets"]), 1)
        self.assertEqual(payload["widgets"][0]["type"], "cv_start")
        self.assertEqual(payload["widgets"][0]["status"], "import")
        self.assertNotIn("Serge", str(payload))

    def test_workspace_with_existing_profile_resumes_the_user_context(self) -> None:
        self._seed_profile(role="operations manager", location="lyon")

        response = self.client.get("/api/v1/assistant/bootstrap")

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertIn("J'ai retrouve votre dossier", payload["reply"])
        self.assertNotIn("donnez-moi votre CV", payload["reply"])
        self.assertIn("links", [widget["type"] for widget in payload["widgets"]])
        self.assertNotIn("profile_preferences", [widget["type"] for widget in payload["widgets"]])

    @patch("app.server.services.workflow_control._get_step_fn")
    def test_required_recipe_profiles_can_delegate_a_mission(self, mock_get_step_fn) -> None:
        mock_get_step_fn.return_value = lambda connection, budget, dry_run: {"status": "ok"}
        for role in ("operations manager", "accountant", "data engineer"):
            with self.subTest(role=role):
                self.connection.execute("DELETE FROM user_profile WHERE user_id = 1;")
                self.connection.execute("DELETE FROM cv_profile WHERE user_id = 1;")
                self.connection.commit()
                self._seed_profile(role=role)

                response = self.client.post(
                    "/api/v1/workflow/step",
                    json={"step_name": "source_expansion", "dry_run": True},
                )

                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.json()["data"]["status"], "ok")

    @patch("app.server.services.workflow_control._get_step_fn")
    def test_agent_can_collect_sort_and_prepare_without_manual_source(self, mock_get_step_fn) -> None:
        self._seed_profile(role="operations manager", location="lyon")
        step_results = {
            "crawl_openings": {"status": "ok", "total_persisted": 3, "total_failed": 0},
            "qualification": {"status": "ok", "qualified": 2, "rejected": 1},
            "candidate_generation": {"status": "ok", "letters_generated": 2, "letters_failed": 0},
        }

        def fake_step(step_name: str):
            return lambda connection, budget, dry_run: step_results[step_name]

        mock_get_step_fn.side_effect = fake_step
        for step_name in ("crawl_openings", "qualification", "candidate_generation"):
            response = self.client.post(
                "/api/v1/workflow/step",
                json={"step_name": step_name, "dry_run": True},
            )
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.json()["data"]["result"]["status"], "ok")

    def test_mobile_responsive_surfaces_are_present_in_source(self) -> None:
        repo_root = Path(__file__).resolve().parents[1]
        layout_css = (repo_root / "ui/src/styles/layout.css").read_text(encoding="utf-8")
        chat_css = (repo_root / "ui/src/styles/chat.css").read_text(encoding="utf-8")
        components_css = (repo_root / "ui/src/styles/components.css").read_text(encoding="utf-8")
        cv_start_widget = (
            repo_root / "ui/src/features/assistant/widgets/CvStartWidget.tsx"
        ).read_text(encoding="utf-8")
        chat_home = (repo_root / "ui/src/features/assistant/ChatHomePage.tsx").read_text(
            encoding="utf-8"
        )

        self.assertIn("@media (max-width: 899px)", chat_css)
        self.assertIn("bottomnav", layout_css)
        self.assertIn("mobile-menu", layout_css)
        self.assertIn("grid-template-columns: repeat(auto-fit", components_css)
        self.assertNotIn("CvChatBuilder", cv_start_widget)
        self.assertIn("CV_BUILDER_TURNS", chat_home)


if __name__ == "__main__":
    unittest.main()
