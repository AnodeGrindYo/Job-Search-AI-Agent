"""Owner-scope tests for game session/state/consent routes."""

from __future__ import annotations

import shutil
import tempfile
import unittest
from pathlib import Path
from typing import Any

from fastapi.testclient import TestClient

from app.config import load_config
from app.db import bootstrap_from_config, connect_database
from app.db.persistence.users import create_session, create_user
from app.qualification.profile import upsert_profile
from app.server.app import create_app


class _MockWorkflowController:
    def __init__(self) -> None:
        self.calls: list[dict[str, Any]] = []

    def run_step(self, connection: Any, *, step_name: str, config: Any) -> dict[str, Any]:
        self.calls.append({"step_name": step_name, "dry_run": config.dry_run})
        return {
            "status": "ok",
            "step_name": step_name,
            "dry_run": config.dry_run,
            "result": {"processed": 0},
        }

    def start(self, config: Any) -> dict[str, Any]:
        self.calls.append({"step_name": "start", "dry_run": config.dry_run})
        return {"status": "starting", "mode": config.mode, "dry_run": config.dry_run}

    def pause(self) -> dict[str, Any]:
        self.calls.append({"step_name": "pause", "dry_run": False})
        return {"status": "pause_requested", "lock_info": {"pid": 1234}}


class GameOwnerScopeTests(unittest.TestCase):
    def setUp(self) -> None:
        self.root_dir = Path(tempfile.mkdtemp(prefix="fjc_test_game_owner_")).resolve()
        config = load_config(self.root_dir)
        bootstrap_from_config(config)
        self.connection = connect_database(config.database.sqlite_path)
        self.user_b = create_user(
            self.connection,
            "game-owner-b@example.test",
            "Game Owner B",
        )
        token_a, _ = create_session(self.connection, 1, label="game-owner-a")
        token_b, _ = create_session(self.connection, self.user_b.id, label="game-owner-b")
        self.connection.commit()

        self.app = create_app(root_dir=self.root_dir)
        self.mock_controller = _MockWorkflowController()
        self.app.state.workflow_controller = self.mock_controller
        self.client = TestClient(self.app, raise_server_exceptions=True)
        self.headers_a = {"Authorization": f"Bearer {token_a}"}
        self.headers_b = {"Authorization": f"Bearer {token_b}"}

    def tearDown(self) -> None:
        self.client.close()
        self.connection.close()
        shutil.rmtree(self.root_dir, ignore_errors=True)

    def test_game_session_and_consent_are_scoped_by_authenticated_user(self) -> None:
        response_a = self.client.put(
            "/api/v1/game/session",
            json={"first_launch": False, "mode": "real"},
            headers=self.headers_a,
        )
        response_b = self.client.put(
            "/api/v1/game/session",
            json={"first_launch": True, "mode": "demo"},
            headers=self.headers_b,
        )
        consent_a = self.client.put(
            "/api/v1/game/consent",
            json={"automation_permission": True, "send_permission": True},
            headers=self.headers_a,
        )
        consent_b = self.client.put(
            "/api/v1/game/consent",
            json={"real_data_permission": True},
            headers=self.headers_b,
        )

        self.assertEqual(response_a.status_code, 200)
        self.assertEqual(response_b.status_code, 200)
        self.assertEqual(consent_a.status_code, 200)
        self.assertEqual(consent_b.status_code, 200)

        session_a = self.client.get("/api/v1/game/session", headers=self.headers_a).json()
        session_b = self.client.get("/api/v1/game/session", headers=self.headers_b).json()
        read_consent_a = self.client.get("/api/v1/game/consent", headers=self.headers_a).json()
        read_consent_b = self.client.get("/api/v1/game/consent", headers=self.headers_b).json()

        self.assertFalse(session_a["first_launch"])
        self.assertEqual(session_a["mode"], "real")
        self.assertTrue(session_b["first_launch"])
        self.assertEqual(session_b["mode"], "demo")
        self.assertTrue(read_consent_a["automation_permission"])
        self.assertTrue(read_consent_a["send_permission"])
        self.assertFalse(read_consent_a["real_data_permission"])
        self.assertFalse(read_consent_b["automation_permission"])
        self.assertFalse(read_consent_b["send_permission"])
        self.assertTrue(read_consent_b["real_data_permission"])

    def test_game_state_uses_authenticated_users_profile(self) -> None:
        upsert_profile(
            self.connection,
            user_id=1,
            first_name="Alice",
            email="alice@example.test",
            skills_required=["Python"],
        )
        upsert_profile(
            self.connection,
            user_id=self.user_b.id,
            first_name="Bob",
            email="bob@example.test",
        )

        state_a = self.client.get("/api/v1/game/state", headers=self.headers_a)
        state_b = self.client.get("/api/v1/game/state", headers=self.headers_b)

        self.assertEqual(state_a.status_code, 200)
        self.assertEqual(state_b.status_code, 200)
        self.assertTrue(state_a.json()["player"]["has_skills"])
        self.assertFalse(state_b.json()["player"]["has_skills"])

    def test_game_command_does_not_mutate_other_users_consent(self) -> None:
        self.client.put(
            "/api/v1/game/consent",
            json={"automation_permission": True, "send_permission": True},
            headers=self.headers_b,
        )

        response = self.client.post(
            "/api/v1/game/commands/scan",
            json={},
            headers=self.headers_a,
        )

        self.assertEqual(response.status_code, 200)
        consent_a = self.client.get("/api/v1/game/consent", headers=self.headers_a).json()
        consent_b = self.client.get("/api/v1/game/consent", headers=self.headers_b).json()
        self.assertFalse(consent_a["send_permission"])
        self.assertTrue(consent_b["send_permission"])

    def test_authenticated_game_websocket_receives_user_scoped_command_event(self) -> None:
        with self.client.websocket_connect("/ws", headers=self.headers_b) as websocket:
            ready = websocket.receive_json()
            self.assertEqual(ready["type"], "connection.ready")
            websocket.send_json({"type": "subscribe", "channels": ["game"]})
            ack = websocket.receive_json()
            self.assertEqual(ack["type"], "subscription.updated")

            response = self.client.post(
                "/api/v1/game/commands/scan",
                json={},
                headers=self.headers_b,
            )
            self.assertEqual(response.status_code, 200)
            event = websocket.receive_json()

        self.assertEqual(event["type"], "game.scan.started")
        self.assertEqual(event["data"]["user_id"], self.user_b.id)


if __name__ == "__main__":
    unittest.main()
