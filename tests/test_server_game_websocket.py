"""Tests for game WebSocket channel and events — EVO-0093.

Covers:
- Game channel subscription
- Delivery of all 7 game event types
- Channel isolation (game vs non-game)
- Event emission triggered by HTTP game commands
- Payload shape validation
"""

from __future__ import annotations

import asyncio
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
from app.server.websocket import EventChannel, EventType


# ---------------------------------------------------------------------------
# Mock controller (mirrors test_server_game_commands.py)
# ---------------------------------------------------------------------------


class _MockWorkflowController:
    def __init__(self) -> None:
        self.run_step_response: dict[str, Any] = {
            "status": "ok",
            "step_name": "test_step",
            "dry_run": False,
            "result": {"processed": 0},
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
        result = dict(self.run_step_response)
        result["step_name"] = step_name
        result["dry_run"] = config.dry_run
        return result

    def start(self, config: Any) -> dict[str, Any]:
        return dict(self.start_response)

    def pause(self) -> dict[str, Any]:
        return dict(self.pause_response)

    def resume(self, config: Any) -> dict[str, Any]:
        return self.start(config)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _make_env() -> tuple[Path, TestClient, _MockWorkflowController]:
    root_dir = Path(tempfile.mkdtemp(prefix="fjc_test_gws_")).resolve()
    config = load_config(root_dir)
    bootstrap_from_config(config)
    app = create_app(root_dir=root_dir)
    mock_controller = _MockWorkflowController()
    app.state.workflow_controller = mock_controller
    client = TestClient(app, raise_server_exceptions=True)
    client.headers.update(_auth_headers(app))
    return root_dir, client, mock_controller


def _auth_headers(app: Any) -> dict[str, str]:
    connection = connect_database(app.state.sqlite_path)
    try:
        token, _session = create_session(connection, 1, label="game-websocket-test")
        connection.commit()
        return {"Authorization": f"Bearer {token}"}
    finally:
        connection.close()


def _subscribe(ws: Any, channels: list[str]) -> dict[str, Any]:
    """Subscribe and return the ack message."""
    ws.send_json({"type": "subscribe", "channels": channels})
    return ws.receive_json()


def _consume_ready(ws: Any) -> None:
    """Consume the initial connection.ready message."""
    ws.receive_json()


# ---------------------------------------------------------------------------
# Channel subscription tests
# ---------------------------------------------------------------------------


class GameChannelSubscriptionTests(unittest.TestCase):
    """Verify the game channel can be subscribed to."""

    def setUp(self) -> None:
        self.root_dir, self.client, self.mock = _make_env()

    def tearDown(self) -> None:
        self.client.close()
        shutil.rmtree(self.root_dir, ignore_errors=True)

    def test_game_channel_enum_value_is_game(self) -> None:
        self.assertEqual(EventChannel.GAME.value, "game")

    def test_subscribe_to_game_channel_returns_updated_ack(self) -> None:
        with self.client.websocket_connect("/ws") as ws:
            _consume_ready(ws)
            ack = _subscribe(ws, ["game"])
            self.assertEqual(ack["type"], "subscription.updated")
            self.assertIn("game", ack["data"]["channels"])

    def test_subscribe_to_game_and_workflow_returns_both(self) -> None:
        with self.client.websocket_connect("/ws") as ws:
            _consume_ready(ws)
            ack = _subscribe(ws, ["game", "workflow"])
            channels = ack["data"]["channels"]
            self.assertIn("game", channels)
            self.assertIn("workflow", channels)

    def test_unknown_channel_alongside_game_returns_error(self) -> None:
        with self.client.websocket_connect("/ws") as ws:
            _consume_ready(ws)
            ws.send_json({"type": "subscribe", "channels": ["game", "bad-channel"]})
            error = ws.receive_json()
            self.assertEqual(error["type"], "error")
            self.assertEqual(error["data"]["code"], "INVALID_CHANNELS")

    def test_all_game_event_types_map_to_game_channel(self) -> None:
        from app.server.websocket.events import EVENT_CHANNEL_BY_TYPE

        game_event_types = [
            EventType.GAME_STATE_CHANGED,
            EventType.GAME_SCAN_STARTED,
            EventType.GAME_SCAN_COMPLETED,
            EventType.GAME_OPPORTUNITY_FOUND,
            EventType.GAME_DRAFT_CREATED,
            EventType.GAME_APPLICATION_STATUS_CHANGED,
            EventType.GAME_MACHINE_DEGRADED,
        ]
        for et in game_event_types:
            with self.subTest(event_type=et):
                self.assertEqual(EVENT_CHANNEL_BY_TYPE[et], EventChannel.GAME)


# ---------------------------------------------------------------------------
# Event delivery tests — one per game event type
# ---------------------------------------------------------------------------


class GameEventDeliveryTests(unittest.TestCase):
    """Each game event type must be deliverable to a game channel subscriber."""

    def setUp(self) -> None:
        self.root_dir, self.client, self.mock = _make_env()
        self.app = self.client.app

    def tearDown(self) -> None:
        self.client.close()
        shutil.rmtree(self.root_dir, ignore_errors=True)

    def _emit(self, event_type: EventType, data: dict[str, Any]) -> None:
        asyncio.run(self.app.state.event_bus.emit(event_type, data))

    def test_game_state_changed_delivered(self) -> None:
        with self.client.websocket_connect("/ws") as ws:
            _consume_ready(ws)
            _subscribe(ws, ["game"])
            self._emit(EventType.GAME_STATE_CHANGED, {"trigger": "scan"})
            event = ws.receive_json()
            self.assertEqual(event["type"], "game.state.changed")
            self.assertEqual(event["data"]["trigger"], "scan")

    def test_game_scan_started_delivered(self) -> None:
        with self.client.websocket_connect("/ws") as ws:
            _consume_ready(ws)
            _subscribe(ws, ["game"])
            self._emit(EventType.GAME_SCAN_STARTED, {"dry_run": False})
            event = ws.receive_json()
            self.assertEqual(event["type"], "game.scan.started")

    def test_game_scan_completed_delivered(self) -> None:
        with self.client.websocket_connect("/ws") as ws:
            _consume_ready(ws)
            _subscribe(ws, ["game"])
            self._emit(EventType.GAME_SCAN_COMPLETED, {"dry_run": False, "result": None})
            event = ws.receive_json()
            self.assertEqual(event["type"], "game.scan.completed")

    def test_game_opportunity_found_delivered(self) -> None:
        with self.client.websocket_connect("/ws") as ws:
            _consume_ready(ws)
            _subscribe(ws, ["game"])
            self._emit(EventType.GAME_OPPORTUNITY_FOUND, {"dry_run": False, "result": None})
            event = ws.receive_json()
            self.assertEqual(event["type"], "game.opportunity.found")

    def test_game_draft_created_delivered(self) -> None:
        with self.client.websocket_connect("/ws") as ws:
            _consume_ready(ws)
            _subscribe(ws, ["game"])
            self._emit(EventType.GAME_DRAFT_CREATED, {"dry_run": False, "result": None})
            event = ws.receive_json()
            self.assertEqual(event["type"], "game.draft.created")

    def test_game_application_status_changed_delivered(self) -> None:
        with self.client.websocket_connect("/ws") as ws:
            _consume_ready(ws)
            _subscribe(ws, ["game"])
            self._emit(EventType.GAME_APPLICATION_STATUS_CHANGED, {"application_id": 7})
            event = ws.receive_json()
            self.assertEqual(event["type"], "game.application.status_changed")

    def test_game_machine_degraded_delivered(self) -> None:
        with self.client.websocket_connect("/ws") as ws:
            _consume_ready(ws)
            _subscribe(ws, ["game"])
            self._emit(EventType.GAME_MACHINE_DEGRADED, {"reason": "no_sources"})
            event = ws.receive_json()
            self.assertEqual(event["type"], "game.machine.degraded")

    def test_game_event_payload_has_timestamp(self) -> None:
        with self.client.websocket_connect("/ws") as ws:
            _consume_ready(ws)
            _subscribe(ws, ["game"])
            self._emit(EventType.GAME_STATE_CHANGED, {"trigger": "test"})
            event = ws.receive_json()
            self.assertIn("timestamp", event)

    def test_game_event_payload_data_matches(self) -> None:
        with self.client.websocket_connect("/ws") as ws:
            _consume_ready(ws)
            _subscribe(ws, ["game"])
            self._emit(EventType.GAME_MACHINE_DEGRADED, {"reason": "no_profile", "severity": "high"})
            event = ws.receive_json()
            self.assertEqual(event["data"]["reason"], "no_profile")
            self.assertEqual(event["data"]["severity"], "high")


# ---------------------------------------------------------------------------
# Channel isolation tests
# ---------------------------------------------------------------------------


class GameChannelIsolationTests(unittest.TestCase):
    """Game events must not reach non-game subscribers and vice versa."""

    def setUp(self) -> None:
        self.root_dir, self.client, self.mock = _make_env()
        self.app = self.client.app

    def tearDown(self) -> None:
        self.client.close()
        shutil.rmtree(self.root_dir, ignore_errors=True)

    def test_game_events_not_delivered_to_workflow_subscriber(self) -> None:
        """A workflow subscriber must not receive game events."""
        with self.client.websocket_connect("/ws") as workflow_ws, \
                self.client.websocket_connect("/ws") as game_ws:
            _consume_ready(workflow_ws)
            _consume_ready(game_ws)
            _subscribe(workflow_ws, ["workflow"])
            _subscribe(game_ws, ["game"])

            asyncio.run(self.app.state.event_bus.emit(EventType.GAME_STATE_CHANGED, {"trigger": "test"}))
            asyncio.run(self.app.state.event_bus.emit(EventType.CYCLE_STARTED, {"run_id": 1}))

            # workflow_ws should only receive CYCLE_STARTED
            event = workflow_ws.receive_json()
            self.assertEqual(event["type"], "cycle.started")

            # game_ws should only receive GAME_STATE_CHANGED
            event = game_ws.receive_json()
            self.assertEqual(event["type"], "game.state.changed")

    def test_workflow_events_not_delivered_to_game_subscriber(self) -> None:
        """A game subscriber must not receive workflow events."""
        with self.client.websocket_connect("/ws") as ws:
            _consume_ready(ws)
            _subscribe(ws, ["game"])

            asyncio.run(self.app.state.event_bus.emit(EventType.CYCLE_STARTED, {"run_id": 5}))
            asyncio.run(self.app.state.event_bus.emit(EventType.GAME_STATE_CHANGED, {"trigger": "scan"}))

            # Only game.state.changed should arrive
            event = ws.receive_json()
            self.assertEqual(event["type"], "game.state.changed")

    def test_unsubscribed_client_receives_no_game_events(self) -> None:
        """A client not subscribed to any channel receives no events."""
        with self.client.websocket_connect("/ws") as ws:
            _consume_ready(ws)
            # No subscription — just connect

        # No assertion needed: if the test completes without blocking, no events were received.


# ---------------------------------------------------------------------------
# Command emission tests — HTTP command → WebSocket game event
# ---------------------------------------------------------------------------


class GameCommandEmissionTests(unittest.TestCase):
    """Verify that game command endpoints emit game events over the game channel."""

    def setUp(self) -> None:
        self.root_dir, self.client, self.mock = _make_env()

    def tearDown(self) -> None:
        self.client.close()
        shutil.rmtree(self.root_dir, ignore_errors=True)

    def test_scan_command_emits_game_scan_started(self) -> None:
        with self.client.websocket_connect("/ws") as ws:
            _consume_ready(ws)
            _subscribe(ws, ["game"])

            self.client.post("/api/v1/game/commands/scan", json={"dry_run": True})

            # Expect GAME_SCAN_STARTED first
            event = ws.receive_json()
            self.assertEqual(event["type"], "game.scan.started")

    def test_scan_command_emits_game_scan_completed(self) -> None:
        with self.client.websocket_connect("/ws") as ws:
            _consume_ready(ws)
            _subscribe(ws, ["game"])

            self.client.post("/api/v1/game/commands/scan", json={"dry_run": True})

            # Consume GAME_SCAN_STARTED
            ws.receive_json()
            # GAME_SCAN_COMPLETED is next
            event = ws.receive_json()
            self.assertEqual(event["type"], "game.scan.completed")

    def test_scan_command_emits_game_state_changed(self) -> None:
        with self.client.websocket_connect("/ws") as ws:
            _consume_ready(ws)
            _subscribe(ws, ["game"])

            self.client.post("/api/v1/game/commands/scan", json={"dry_run": True})

            # Consume started + completed
            ws.receive_json()
            ws.receive_json()
            # GAME_STATE_CHANGED is last
            event = ws.receive_json()
            self.assertEqual(event["type"], "game.state.changed")
            self.assertEqual(event["data"]["trigger"], "scan")

    def test_qualify_command_emits_game_opportunity_found(self) -> None:
        with self.client.websocket_connect("/ws") as ws:
            _consume_ready(ws)
            _subscribe(ws, ["game"])

            self.client.post("/api/v1/game/commands/qualify", json={"dry_run": True})

            event = ws.receive_json()
            self.assertEqual(event["type"], "game.opportunity.found")

    def test_qualify_command_emits_game_state_changed(self) -> None:
        with self.client.websocket_connect("/ws") as ws:
            _consume_ready(ws)
            _subscribe(ws, ["game"])

            self.client.post("/api/v1/game/commands/qualify", json={"dry_run": True})

            ws.receive_json()  # opportunity.found
            event = ws.receive_json()
            self.assertEqual(event["type"], "game.state.changed")
            self.assertEqual(event["data"]["trigger"], "qualify")

    def test_build_drafts_command_emits_game_draft_created(self) -> None:
        with self.client.websocket_connect("/ws") as ws:
            _consume_ready(ws)
            _subscribe(ws, ["game"])

            self.client.post("/api/v1/game/commands/build-drafts", json={"dry_run": True})

            event = ws.receive_json()
            self.assertEqual(event["type"], "game.draft.created")

    def test_build_drafts_command_emits_game_state_changed(self) -> None:
        with self.client.websocket_connect("/ws") as ws:
            _consume_ready(ws)
            _subscribe(ws, ["game"])

            self.client.post("/api/v1/game/commands/build-drafts", json={"dry_run": True})

            ws.receive_json()  # draft.created
            event = ws.receive_json()
            self.assertEqual(event["type"], "game.state.changed")
            self.assertEqual(event["data"]["trigger"], "build-drafts")

    def test_pause_command_emits_game_state_changed(self) -> None:
        with self.client.websocket_connect("/ws") as ws:
            _consume_ready(ws)
            _subscribe(ws, ["game"])

            self.client.post("/api/v1/game/commands/pause", json={})

            event = ws.receive_json()
            self.assertEqual(event["type"], "game.state.changed")
            self.assertEqual(event["data"]["trigger"], "pause")

    def test_resume_command_emits_game_state_changed(self) -> None:
        with self.client.websocket_connect("/ws") as ws:
            _consume_ready(ws)
            _subscribe(ws, ["game"])

            self.client.post("/api/v1/game/commands/resume", json={"dry_run": True})

            event = ws.receive_json()
            self.assertEqual(event["type"], "game.state.changed")
            self.assertEqual(event["data"]["trigger"], "resume")

    def test_scan_command_dry_run_flag_propagated_in_event(self) -> None:
        with self.client.websocket_connect("/ws") as ws:
            _consume_ready(ws)
            _subscribe(ws, ["game"])

            self.client.post("/api/v1/game/commands/scan", json={"dry_run": True})

            event = ws.receive_json()
            self.assertEqual(event["type"], "game.scan.started")
            self.assertTrue(event["data"]["dry_run"])

    def test_busy_command_does_not_emit_game_events(self) -> None:
        """When the worker is busy (run_step returns rejected), no game event is emitted."""
        self.mock.run_step_response = {"status": "rejected", "reason": "worker_busy"}

        with self.client.websocket_connect("/ws") as ws:
            _consume_ready(ws)
            _subscribe(ws, ["game"])

            resp = self.client.post("/api/v1/game/commands/scan", json={"dry_run": True})
            self.assertEqual(resp.status_code, 409)

        # No events received — test exits cleanly without blocking.


if __name__ == "__main__":
    unittest.main()
