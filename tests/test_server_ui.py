from __future__ import annotations

import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path

import dev
from fastapi.testclient import TestClient

from app.server import create_app


class ServerUiTests(unittest.TestCase):
    def test_root_and_spa_routes_serve_built_index(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root_dir = Path(tmp)
            dist_dir = root_dir / "ui" / "dist"
            assets_dir = dist_dir / "assets"
            assets_dir.mkdir(parents=True, exist_ok=True)
            index_html = "<!doctype html><html><body>ui-shell</body></html>"
            (dist_dir / "index.html").write_text(index_html, encoding="utf-8")
            (assets_dir / "app.js").write_text("console.log('ui');", encoding="utf-8")

            app = create_app(root_dir=root_dir)

            with TestClient(app) as client:
                root_response = client.get("/")
                admin_console_response = client.get("/admin-console")
                route_response = client.get("/dashboard")
                cv_route_response = client.get("/cv")
                interview_route_response = client.get("/interview")
                asset_response = client.get("/assets/app.js")
                api_response = client.get("/api/v1/health")
                missing_api_response = client.get("/api/v1/not-found")

            self.assertEqual(root_response.status_code, 200)
            self.assertIn("ui-shell", root_response.text)
            self.assertEqual(admin_console_response.status_code, 200)
            self.assertIn("FastJob Admin", admin_console_response.text)
            self.assertIn("/admin/auth/password-login", admin_console_response.text)
            self.assertNotIn("ui-shell", admin_console_response.text)
            self.assertEqual(route_response.status_code, 200)
            self.assertIn("ui-shell", route_response.text)
            self.assertEqual(cv_route_response.status_code, 200)
            self.assertIn("ui-shell", cv_route_response.text)
            self.assertEqual(interview_route_response.status_code, 200)
            self.assertIn("ui-shell", interview_route_response.text)
            self.assertEqual(asset_response.status_code, 200)
            self.assertIn("console.log('ui');", asset_response.text)
            self.assertTrue(
                asset_response.headers["content-type"].startswith("application/javascript")
            )
            self.assertEqual(api_response.status_code, 200)
            self.assertEqual(api_response.json(), {"status": "ok"})
            self.assertEqual(missing_api_response.status_code, 404)

    def test_root_returns_404_when_ui_bundle_is_missing(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            app = create_app(root_dir=Path(tmp))

            with TestClient(app) as client:
                response = client.get("/")

            self.assertEqual(response.status_code, 404)

    def test_admin_console_is_available_without_ui_bundle(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            app = create_app(root_dir=Path(tmp))

            with TestClient(app) as client:
                response = client.get("/admin-console.html")

            self.assertEqual(response.status_code, 200)
            self.assertIn("sessionStorage", response.text)
            self.assertIn("fastjob.admin.token", response.text)
            self.assertIn("admin-layout", response.text)
            self.assertIn('data-tab="users"', response.text)
            self.assertIn('data-panel="llm"', response.text)
            self.assertIn("users-layout", response.text)
            self.assertIn("model-layout", response.text)
            self.assertIn("integration-card", response.text)
            self.assertIn("Couts LLM", response.text)
            self.assertNotIn(">Business plan<", response.text)

    def test_repo_dotenv_loader_does_not_override_existing_environment(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            env_path = Path(tmp) / ".env"
            env_path.write_text(
                "FASTJOBCRAWLER_OPENPANEL_URL=http://localhost:3001\n"
                "EXISTING_VALUE=from_file\n"
                "QUOTED_VALUE='quoted local value'\n",
                encoding="utf-8",
            )

            with patch.dict(
                "os.environ",
                {"EXISTING_VALUE": "from_shell"},
                clear=True,
            ):
                dev.load_repo_dotenv(env_path)

                import os

                self.assertEqual(
                    os.environ["FASTJOBCRAWLER_OPENPANEL_URL"],
                    "http://localhost:3001",
                )
                self.assertEqual(os.environ["EXISTING_VALUE"], "from_shell")
                self.assertEqual(os.environ["QUOTED_VALUE"], "quoted local value")


if __name__ == "__main__":
    unittest.main()
