"""Tests for game session and consent endpoints - EVO-0094."""

from __future__ import annotations

import json
import shutil
import tempfile
import unittest
from pathlib import Path
from typing import Any

from fastapi.testclient import TestClient

from app.config import load_config
from app.db import bootstrap_from_config, connect_database
from app.db.persistence.users import create_session
from app.server.app import create_app


class _MockWorkflowController:
    def run_step(self, connection: Any, *, step_name: str, config: Any) -> dict[str, Any]:
        return {
            "status": "ok",
            "step_name": step_name,
            "dry_run": config.dry_run,
            "result": {"processed": 0},
        }

    def start(self, config: Any) -> dict[str, Any]:
        return {"status": "starting", "mode": config.mode, "dry_run": config.dry_run}

    def pause(self) -> dict[str, Any]:
        return {"status": "pause_requested", "lock_info": {"pid": 1234}}


def _make_env() -> tuple[Path, object, TestClient]:
    root_dir = Path(tempfile.mkdtemp(prefix="fjc_test_gsession_")).resolve()
    config = load_config(root_dir)
    bootstrap_from_config(config)
    app = create_app(root_dir=root_dir)
    app.state.workflow_controller = _MockWorkflowController()
    client = TestClient(app, raise_server_exceptions=True)
    client.headers.update(_auth_headers(app))
    return root_dir, config, client


def _auth_headers(app: Any) -> dict[str, str]:
    connection = connect_database(app.state.sqlite_path)
    try:
        token, _session = create_session(connection, 1, label="game-session-test")
        connection.commit()
        return {"Authorization": f"Bearer {token}"}
    finally:
        connection.close()


class GameSessionDefaultTests(unittest.TestCase):
    def setUp(self) -> None:
        self.root_dir, self.config, self.client = _make_env()

    def tearDown(self) -> None:
        self.client.close()
        shutil.rmtree(self.root_dir, ignore_errors=True)

    def test_session_defaults_to_first_launch_demo_mode(self) -> None:
        response = self.client.get("/api/v1/game/session")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data["first_launch"])
        self.assertEqual(data["mode"], "demo")
        self.assertTrue(data["demo_mode"])
        self.assertFalse(data["real_mode"])

    def test_session_exposes_local_data_dir_visibility(self) -> None:
        response = self.client.get("/api/v1/game/session")
        data = response.json()
        self.assertTrue(data["local_data"]["visible"])
        self.assertEqual(data["local_data"]["data_dir"], str(self.config.paths.data_dir))
        self.assertEqual(
            Path(data["local_data"]["preferences_path"]).name,
            "user_1.json",
        )

    def test_consent_defaults_to_no_permissions(self) -> None:
        response = self.client.get("/api/v1/game/consent")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertFalse(data["automation_permission"])
        self.assertFalse(data["send_permission"])
        self.assertFalse(data["real_data_permission"])
        self.assertTrue(data["send_requires_explicit_consent"])

    def test_game_session_requires_authentication(self) -> None:
        with TestClient(self.client.app, raise_server_exceptions=True) as client:
            response = client.get("/api/v1/game/session")
        self.assertEqual(response.status_code, 401)
        self.assertEqual(
            response.json(),
            {"detail": "Authentication required. Provide a Bearer token."},
        )


class GameSessionUpdateTests(unittest.TestCase):
    def setUp(self) -> None:
        self.root_dir, self.config, self.client = _make_env()

    def tearDown(self) -> None:
        self.client.close()
        shutil.rmtree(self.root_dir, ignore_errors=True)

    def test_put_session_updates_mode_and_first_launch(self) -> None:
        response = self.client.put(
            "/api/v1/game/session",
            json={"first_launch": False, "mode": "real"},
        )
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertFalse(data["first_launch"])
        self.assertEqual(data["mode"], "real")
        self.assertFalse(data["demo_mode"])
        self.assertTrue(data["real_mode"])

    def test_put_consent_updates_permissions(self) -> None:
        response = self.client.put(
            "/api/v1/game/consent",
            json={
                "automation_permission": True,
                "send_permission": True,
                "real_data_permission": True,
            },
        )
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data["automation_permission"])
        self.assertTrue(data["send_permission"])
        self.assertTrue(data["real_data_permission"])

    def test_disabling_automation_also_disables_send_permission(self) -> None:
        self.client.put(
            "/api/v1/game/consent",
            json={"automation_permission": True, "send_permission": True},
        )
        response = self.client.put(
            "/api/v1/game/consent",
            json={"automation_permission": False},
        )
        data = response.json()
        self.assertFalse(data["automation_permission"])
        self.assertFalse(data["send_permission"])

    def test_send_permission_requires_automation_permission(self) -> None:
        response = self.client.put(
            "/api/v1/game/consent",
            json={"send_permission": True},
        )
        self.assertEqual(response.status_code, 400)
        data = response.json()
        self.assertEqual(data["code"], "INVALID_GAME_CONSENT")

    def test_session_update_cannot_enable_send_permission(self) -> None:
        response = self.client.put(
            "/api/v1/game/session",
            json={"send_permission": True},
        )
        self.assertEqual(response.status_code, 422)

    def test_invalid_session_mode_rejected(self) -> None:
        response = self.client.put("/api/v1/game/session", json={"mode": "cloud"})
        self.assertEqual(response.status_code, 422)

    def test_invalid_consent_extra_field_rejected(self) -> None:
        response = self.client.put(
            "/api/v1/game/consent",
            json={"automation_permission": True, "delete_data": True},
        )
        self.assertEqual(response.status_code, 422)


class GameSessionPersistenceTests(unittest.TestCase):
    def setUp(self) -> None:
        self.root_dir, self.config, self.client = _make_env()

    def tearDown(self) -> None:
        self.client.close()
        shutil.rmtree(self.root_dir, ignore_errors=True)

    def test_preferences_persist_across_app_instances(self) -> None:
        self.client.put("/api/v1/game/session", json={"first_launch": False, "mode": "real"})
        self.client.put(
            "/api/v1/game/consent",
            json={"automation_permission": True, "send_permission": True},
        )
        self.client.close()

        app = create_app(root_dir=self.root_dir)
        app.state.workflow_controller = _MockWorkflowController()
        self.client = TestClient(app, raise_server_exceptions=True)
        self.client.headers.update(_auth_headers(app))

        session = self.client.get("/api/v1/game/session").json()
        consent = self.client.get("/api/v1/game/consent").json()
        self.assertFalse(session["first_launch"])
        self.assertEqual(session["mode"], "real")
        self.assertTrue(consent["automation_permission"])
        self.assertTrue(consent["send_permission"])

    def test_reset_game_preferences_does_not_delete_database(self) -> None:
        self.client.put("/api/v1/game/session", json={"first_launch": False, "mode": "real"})
        self.client.put(
            "/api/v1/game/consent",
            json={"automation_permission": True, "send_permission": True},
        )
        db_path = self.config.database.sqlite_path
        self.assertTrue(db_path.is_file())

        response = self.client.put(
            "/api/v1/game/session",
            json={"reset_game_preferences": True},
        )
        data = response.json()
        consent = self.client.get("/api/v1/game/consent").json()
        self.assertTrue(data["first_launch"])
        self.assertEqual(data["mode"], "demo")
        self.assertFalse(consent["automation_permission"])
        self.assertFalse(consent["send_permission"])
        self.assertTrue(db_path.is_file())

    def test_preferences_file_contains_only_game_preferences(self) -> None:
        self.client.put("/api/v1/game/session", json={"first_launch": False})
        preferences_path = self.config.paths.data_dir / "game_preferences" / "user_1.json"
        payload = json.loads(preferences_path.read_text(encoding="utf-8"))
        self.assertEqual(set(payload.keys()), {"session", "consent"})


class GameCommandConsentIsolationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.root_dir, self.config, self.client = _make_env()

    def tearDown(self) -> None:
        self.client.close()
        shutil.rmtree(self.root_dir, ignore_errors=True)

    def test_game_commands_do_not_change_send_permission(self) -> None:
        before = self.client.get("/api/v1/game/consent").json()
        self.assertFalse(before["send_permission"])

        response = self.client.post("/api/v1/game/commands/scan", json={"dry_run": True})
        self.assertEqual(response.status_code, 200)

        after = self.client.get("/api/v1/game/consent").json()
        self.assertFalse(after["send_permission"])


if __name__ == "__main__":
    unittest.main()
