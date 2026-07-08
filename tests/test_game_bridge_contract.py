"""Contract harness for the future Godot game bridge - EVO-0095.

Smoke path for a future Godot client:
1. `GET /api/v1/game/session` and `GET /api/v1/game/consent`
2. `GET /api/v1/game/state`
3. subscribe to `/ws` channel `game`
4. `POST /api/v1/game/commands/scan`
5. consume game-facing WebSocket events

This harness intentionally uses FastAPI's in-process TestClient. It requires no
Godot runtime, no browser automation, and no external network.
"""

from __future__ import annotations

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


SESSION_KEYS = {
    "first_launch",
    "mode",
    "demo_mode",
    "real_mode",
    "automation_permission",
    "send_permission",
    "real_data_permission",
    "local_data",
    "game_preferences_reset_available",
}

CONSENT_KEYS = {
    "automation_permission",
    "send_permission",
    "real_data_permission",
    "send_requires_explicit_consent",
    "automation_requires_explicit_consent",
}

STATE_KEYS = {
    "player",
    "building",
    "workflow",
    "opportunities",
    "applications",
    "sources",
    "notifications",
    "degraded",
}

COMMAND_ACCEPTED_KEYS = {"status", "command", "dry_run", "result"}
BUSY_ERROR_KEYS = {"status", "code", "message"}
STEP_ERROR_KEYS = {"status", "code", "command", "message"}
CONSENT_ERROR_KEYS = {"status", "code", "message"}


class _GodotBridgeMockWorkflowController:
    def __init__(self) -> None:
        self.run_step_response: dict[str, Any] = {
            "status": "ok",
            "step_name": "test_step",
            "dry_run": False,
            "result": {"processed": 2},
        }
        self.start_response: dict[str, Any] = {
            "status": "starting",
            "mode": "once",
            "dry_run": False,
            "thread_name": "mock",
        }
        self.pause_response: dict[str, Any] = {
            "status": "pause_requested",
            "lock_info": {"pid": 1234},
        }

    def run_step(self, connection: Any, *, step_name: str, config: Any) -> dict[str, Any]:
        del connection
        result = dict(self.run_step_response)
        result["step_name"] = step_name
        result["dry_run"] = config.dry_run
        return result

    def start(self, config: Any) -> dict[str, Any]:
        del config
        return dict(self.start_response)

    def pause(self) -> dict[str, Any]:
        return dict(self.pause_response)

    def resume(self, config: Any) -> dict[str, Any]:
        return self.start(config)


def _make_env() -> tuple[Path, object, TestClient, _GodotBridgeMockWorkflowController]:
    root_dir = Path(tempfile.mkdtemp(prefix="fjc_test_gbridge_")).resolve()
    config = load_config(root_dir)
    bootstrap_from_config(config)
    app = create_app(root_dir=root_dir)
    controller = _GodotBridgeMockWorkflowController()
    app.state.workflow_controller = controller
    client = TestClient(app, raise_server_exceptions=True)
    client.headers.update(_auth_headers(app))
    return root_dir, config, client, controller


def _auth_headers(app: Any) -> dict[str, str]:
    connection = connect_database(app.state.sqlite_path)
    try:
        token, _session = create_session(connection, 1, label="game-bridge-test")
        connection.commit()
        return {"Authorization": f"Bearer {token}"}
    finally:
        connection.close()


def _consume_ready(websocket: Any) -> dict[str, Any]:
    payload = websocket.receive_json()
    if payload["type"] != "connection.ready":  # pragma: no cover - assertion clarity
        raise AssertionError(f"expected connection.ready, got {payload!r}")
    return payload


def _subscribe_game(websocket: Any) -> dict[str, Any]:
    websocket.send_json({"type": "subscribe", "channels": ["game"]})
    payload = websocket.receive_json()
    if payload["type"] != "subscription.updated":  # pragma: no cover
        raise AssertionError(f"expected subscription.updated, got {payload!r}")
    return payload


class GameBridgeContractHappyPathTests(unittest.TestCase):
    """Simulate the first bridge loop a Godot client will execute."""

    def setUp(self) -> None:
        self.root_dir, self.config, self.client, self.controller = _make_env()

    def tearDown(self) -> None:
        self.client.close()
        shutil.rmtree(self.root_dir, ignore_errors=True)

    def test_godot_smoke_path_session_consent_state_command_websocket(self) -> None:
        session = self.client.get("/api/v1/game/session")
        self.assertEqual(session.status_code, 200)
        self.assertEqual(set(session.json().keys()), SESSION_KEYS)
        self.assertEqual(session.json()["mode"], "demo")

        consent = self.client.get("/api/v1/game/consent")
        self.assertEqual(consent.status_code, 200)
        self.assertEqual(set(consent.json().keys()), CONSENT_KEYS)
        self.assertFalse(consent.json()["send_permission"])

        state = self.client.get("/api/v1/game/state")
        self.assertEqual(state.status_code, 200)
        self.assertEqual(set(state.json().keys()), STATE_KEYS)

        with self.client.websocket_connect("/ws") as websocket:
            ready = _consume_ready(websocket)
            self.assertEqual(ready["data"], {"channels": []})

            ack = _subscribe_game(websocket)
            self.assertEqual(ack["data"], {"channels": ["game"]})

            command = self.client.post(
                "/api/v1/game/commands/scan",
                json={"dry_run": True},
            )
            self.assertEqual(command.status_code, 200)
            self.assertEqual(set(command.json().keys()), COMMAND_ACCEPTED_KEYS)
            self.assertEqual(command.json()["status"], "accepted")
            self.assertEqual(command.json()["command"], "scan")
            self.assertTrue(command.json()["dry_run"])

            event = websocket.receive_json()
            self.assertEqual(event["type"], "game.scan.started")
            self.assertEqual(event["data"], {"dry_run": True, "user_id": 1})
            self.assertIn("timestamp", event)

            event = websocket.receive_json()
            self.assertEqual(event["type"], "game.scan.completed")
            self.assertTrue(event["data"]["dry_run"])
            self.assertEqual(event["data"]["result"], {"processed": 2})
            self.assertEqual(event["data"]["user_id"], 1)

            event = websocket.receive_json()
            self.assertEqual(event["type"], "game.state.changed")
            self.assertEqual(event["data"], {"trigger": "scan", "user_id": 1})


class GameBridgeContractPayloadTests(unittest.TestCase):
    """Assert stable top-level keys for the Godot-facing contract."""

    def setUp(self) -> None:
        self.root_dir, self.config, self.client, self.controller = _make_env()

    def tearDown(self) -> None:
        self.client.close()
        shutil.rmtree(self.root_dir, ignore_errors=True)

    def test_state_section_keys_are_stable(self) -> None:
        data = self.client.get("/api/v1/game/state").json()
        self.assertEqual(
            set(data["player"].keys()),
            {
                "status",
                "completeness",
                "has_name",
                "has_email",
                "has_skills",
                "has_target_roles",
                "has_mission_profile",
            },
        )
        self.assertEqual(
            set(data["building"].keys()),
            {"machine_state", "worker_running", "stop_requested"},
        )
        self.assertEqual(
            set(data["workflow"].keys()),
            {
                "last_run_id",
                "last_run_status",
                "last_run_started_at",
                "last_run_finished_at",
                "active_step",
                "total_runs",
            },
        )
        self.assertEqual(
            set(data["opportunities"].keys()),
            {"quest_board_count", "total_openings"},
        )
        self.assertEqual(
            set(data["applications"].keys()),
            {
                "forge_drafts",
                "forge_queued",
                "campaigns_sent",
                "journal_responses",
                "journal_rejected",
                "total",
            },
        )
        self.assertEqual(
            set(data["sources"].keys()),
            {
                "radar_sources_total",
                "radar_sources_active",
                "scanner_pending_candidates",
            },
        )
        self.assertEqual(
            set(data["notifications"].keys()),
            {"due_followups", "sent_followups", "total_alerts"},
        )

    def test_session_local_data_contract_is_stable(self) -> None:
        data = self.client.get("/api/v1/game/session").json()
        self.assertEqual(set(data["local_data"].keys()), {"visible", "data_dir", "preferences_path"})
        self.assertTrue(data["local_data"]["visible"])
        self.assertEqual(data["local_data"]["data_dir"], str(self.config.paths.data_dir))


class GameBridgeContractDegradedTests(unittest.TestCase):
    """Verify degraded and error cases are readable by the game."""

    def setUp(self) -> None:
        self.root_dir, self.config, self.client, self.controller = _make_env()

    def tearDown(self) -> None:
        self.client.close()
        shutil.rmtree(self.root_dir, ignore_errors=True)

    def test_empty_runtime_state_is_explicitly_degraded(self) -> None:
        data = self.client.get("/api/v1/game/state").json()
        self.assertTrue(data["degraded"])
        self.assertEqual(data["player"]["status"], "empty")
        self.assertEqual(data["building"]["machine_state"], "idle")
        self.assertEqual(data["sources"]["radar_sources_total"], 0)
        self.assertEqual(data["workflow"]["total_runs"], 0)

    def test_busy_command_error_is_game_readable(self) -> None:
        self.controller.run_step_response = {
            "status": "rejected",
            "reason": "worker_already_running",
            "lock_info": {"pid": 9999},
        }

        response = self.client.post("/api/v1/game/commands/scan", json={"dry_run": True})
        self.assertEqual(response.status_code, 409)
        data = response.json()
        self.assertEqual(set(data.keys()), BUSY_ERROR_KEYS)
        self.assertEqual(data["status"], "busy")
        self.assertEqual(data["code"], "GAME_WORKER_BUSY")

    def test_step_failure_error_is_game_readable(self) -> None:
        self.controller.run_step_response = {
            "status": "error",
            "step_name": "crawl_openings",
            "dry_run": False,
            "error": "Model not available",
        }

        response = self.client.post("/api/v1/game/commands/scan", json={"dry_run": True})
        self.assertEqual(response.status_code, 500)
        data = response.json()
        self.assertEqual(set(data.keys()), STEP_ERROR_KEYS)
        self.assertEqual(data["status"], "error")
        self.assertEqual(data["code"], "GAME_STEP_FAILED")
        self.assertEqual(data["command"], "scan")
        self.assertIn("Model not available", data["message"])

    def test_consent_error_is_game_readable(self) -> None:
        response = self.client.put(
            "/api/v1/game/consent",
            json={"send_permission": True},
        )
        self.assertEqual(response.status_code, 400)
        data = response.json()
        self.assertEqual(set(data.keys()), CONSENT_ERROR_KEYS)
        self.assertEqual(data["status"], "error")
        self.assertEqual(data["code"], "INVALID_GAME_CONSENT")


if __name__ == "__main__":
    unittest.main()
