from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.error import URLError

from fastapi.testclient import TestClient

from app.db import connect_database
from app.cv_profile import upsert_cv_profile
from app.qualification.profile import upsert_profile
from app.db.persistence.users import create_session
from app.usage.ledger import record_llm_usage
from app.server import create_app


def _auth_headers(app) -> dict[str, str]:
    connection = connect_database(app.state.sqlite_path)
    try:
        token, _session = create_session(connection, 1, label="settings-api-test")
        connection.commit()
        return {"Authorization": f"Bearer {token}"}
    finally:
        connection.close()


class ServerSettingsTests(unittest.TestCase):
    def test_settings_route_requires_authentication(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            app = create_app(root_dir=Path(tmp))

            with TestClient(app) as client:
                response = client.get("/api/v1/settings")

        self.assertEqual(response.status_code, 401)
        self.assertEqual(
            response.json(),
            {"detail": "Authentication required. Provide a Bearer token."},
        )

    def test_settings_route_returns_runtime_payload(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            app = create_app(root_dir=Path(tmp))
            headers = _auth_headers(app)

            def fake_fetch(path: str) -> dict[str, object]:
                if path == "/api/version":
                    return {"version": "0.7.0"}
                if path == "/api/tags":
                    return {
                        "models": [
                            {
                                "name": "qwen3.5",
                                "model": "qwen3.5",
                                "size": 123,
                                "details": {"parameter_size": "8B"},
                            }
                        ]
                    }
                if path == "/api/ps":
                    return {
                        "models": [
                            {
                                "name": "qwen3.5",
                                "model": "qwen3.5",
                                "size_vram": 456,
                            }
                        ]
                    }
                raise AssertionError(f"Unexpected path: {path}")

            with patch("app.server.routes.settings._fetch_ollama_json", side_effect=fake_fetch):
                with TestClient(app) as client:
                    response = client.get("/api/v1/settings", headers=headers)

            self.assertEqual(response.status_code, 200)
            payload = response.json()["data"]
            self.assertEqual(payload["app"]["name"], "fastjobcrawler")
            self.assertEqual(payload["server"]["api_prefix"], "/api/v1")
            self.assertEqual(payload["workflow_defaults"]["start_payload"]["sleep_seconds"], 300)
            self.assertIsNone(payload["workflow_defaults"]["start_payload"]["max_cv_generations"])
            self.assertFalse(payload["workflow_defaults"]["persisted"])
            self.assertEqual(payload["runtime"]["llm"]["primary_model"], "qwen3.5")
            self.assertEqual(payload["ollama"]["version"], "0.7.0")
            self.assertTrue(payload["ollama"]["reachable"])
            self.assertEqual(payload["ollama"]["available_model_count"], 1)
            self.assertEqual(payload["ollama"]["running_model_count"], 1)
            self.assertEqual(payload["docs"]["development"], "docs/development.md")
            self.assertEqual(payload["sheets"]["source_of_truth"], "sqlite")

    def test_settings_route_reports_ollama_unreachable_without_failing(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            app = create_app(root_dir=Path(tmp))
            headers = _auth_headers(app)

            with patch(
                "app.server.routes.settings._fetch_ollama_json",
                side_effect=URLError("connection refused"),
            ):
                with TestClient(app) as client:
                    response = client.get("/api/v1/settings", headers=headers)

            self.assertEqual(response.status_code, 200)
            payload = response.json()["data"]
            self.assertFalse(payload["ollama"]["reachable"])
            self.assertEqual(payload["ollama"]["available_model_count"], 0)
            self.assertEqual(payload["ollama"]["running_model_count"], 0)
            self.assertIn("connection refused", payload["ollama"]["error"])

    def test_reset_workspace_deletes_user_data_but_keeps_session(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            app = create_app(root_dir=Path(tmp))
            headers = _auth_headers(app)
            connection = connect_database(app.state.sqlite_path)
            try:
                upsert_profile(connection, user_id=1, first_name="Amina", skills_required=["Python"])
                upsert_cv_profile(connection, user_id=1, headline="Engineer", core_skills=["Python"])
                connection.execute(
                    """
                    INSERT INTO workflow_runs (user_id, workspace_id, workflow_name, status, mode, triggered_by)
                    VALUES (1, 'default', 'assistant-test', 'queued', 'once', 'test');
                    """
                )
                connection.execute(
                    """
                    INSERT INTO live_action_audit_log (
                        user_id, action_type, dry_run, allowed, status
                    )
                    VALUES (1, 'application_email_send', 1, 0, 'blocked');
                    """
                )
                record_llm_usage(
                    connection,
                    user_id=1,
                    model="qwen3.5",
                    prompt_tokens=10,
                    completion_tokens=5,
                )
                connection.commit()
            finally:
                connection.close()

            with TestClient(app) as client:
                reset_response = client.post("/api/v1/settings/reset-workspace", headers=headers, json={"confirm": True})
                me_response = client.get("/api/v1/auth/me", headers=headers)

            self.assertEqual(reset_response.status_code, 200)
            payload = reset_response.json()
            self.assertTrue(payload["reset"])
            cleared_tables = " ".join(payload["tables"])
            self.assertIn("user_profile", cleared_tables)
            self.assertIn("cv_profile", cleared_tables)
            self.assertIn("workflow_runs", cleared_tables)
            self.assertIn("llm_usage", cleared_tables)
            self.assertIn("live_action_audit_log", cleared_tables)
            self.assertEqual(payload["preserved"], ["users", "user_sessions"])
            self.assertEqual(me_response.status_code, 200)

            check = connect_database(app.state.sqlite_path)
            try:
                profile_count = check.execute("SELECT COUNT(*) FROM user_profile WHERE user_id = 1;").fetchone()[0]
                cv_count = check.execute("SELECT COUNT(*) FROM cv_profile WHERE user_id = 1;").fetchone()[0]
                run_count = check.execute("SELECT COUNT(*) FROM workflow_runs WHERE user_id = 1;").fetchone()[0]
                usage_count = check.execute("SELECT COUNT(*) FROM llm_usage WHERE user_id = 1;").fetchone()[0]
                live_audit_count = check.execute("SELECT COUNT(*) FROM live_action_audit_log WHERE user_id = 1;").fetchone()[0]
                session_count = check.execute("SELECT COUNT(*) FROM user_sessions WHERE user_id = 1;").fetchone()[0]
            finally:
                check.close()

            self.assertEqual(profile_count, 0)
            self.assertEqual(cv_count, 0)
            self.assertEqual(run_count, 0)
            self.assertEqual(usage_count, 0)
            self.assertEqual(live_audit_count, 0)
            self.assertGreaterEqual(session_count, 1)


if __name__ == "__main__":
    unittest.main()
