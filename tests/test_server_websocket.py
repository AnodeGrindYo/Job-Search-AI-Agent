from __future__ import annotations

import asyncio
import tempfile
import unittest
from pathlib import Path
from typing import Any

from fastapi.testclient import TestClient

from app.db import connect_database
from app.db.persistence.users import create_session
from app.server import create_app
from app.server.websocket import EventType


def _auth_headers(app: Any) -> dict[str, str]:
    connection = connect_database(app.state.sqlite_path)
    try:
        token, _session = create_session(connection, 1, label="websocket-test")
        connection.commit()
        return {"Authorization": f"Bearer {token}"}
    finally:
        connection.close()


class ServerWebSocketTests(unittest.TestCase):
    def setUp(self) -> None:
        self._temp_dir = tempfile.TemporaryDirectory()
        self.root_dir = Path(self._temp_dir.name)
        self.app = create_app(root_dir=self.root_dir)
        self.client = TestClient(self.app)
        self.client.headers.update(_auth_headers(self.app))

    def tearDown(self) -> None:
        self.client.close()
        self._temp_dir.cleanup()

    def test_websocket_connects_and_sends_ready_message(self) -> None:
        with self.client.websocket_connect("/ws") as websocket:
            payload = websocket.receive_json()

        self.assertEqual(payload["type"], "connection.ready")
        self.assertEqual(payload["data"], {"channels": []})
        self.assertIn("timestamp", payload)

    def test_subscribe_receives_matching_event(self) -> None:
        with self.client.websocket_connect("/ws") as websocket:
            websocket.receive_json()
            websocket.send_json({"type": "subscribe", "channels": ["workflow"]})

            ack = websocket.receive_json()
            self.assertEqual(ack["type"], "subscription.updated")
            self.assertEqual(ack["data"], {"channels": ["workflow"]})

            asyncio.run(self.app.state.event_bus.emit(EventType.CYCLE_STARTED, {"run_id": 42}))

            event = websocket.receive_json()
            self.assertEqual(event["type"], "cycle.started")
            self.assertEqual(event["data"], {"run_id": 42})
            self.assertIn("timestamp", event)

    def test_event_delivery_is_filtered_by_channel(self) -> None:
        with self.client.websocket_connect("/ws") as websocket:
            websocket.receive_json()
            websocket.send_json({"type": "subscribe", "channels": ["discovery"]})
            websocket.receive_json()

            asyncio.run(self.app.state.event_bus.emit(EventType.CYCLE_STARTED, {"run_id": 1}))
            asyncio.run(self.app.state.event_bus.emit(EventType.OPENING_FOUND, {"opening_id": 7}))

            event = websocket.receive_json()
            self.assertEqual(event["type"], "opening.found")
            self.assertEqual(event["data"], {"opening_id": 7})

    def test_multiple_clients_receive_only_their_subscribed_channels(self) -> None:
        with self.client.websocket_connect("/ws") as workflow_ws, self.client.websocket_connect("/ws") as apps_ws:
            workflow_ws.receive_json()
            apps_ws.receive_json()

            workflow_ws.send_json({"type": "subscribe", "channels": ["workflow"]})
            apps_ws.send_json({"type": "subscribe", "channels": ["applications"]})
            workflow_ws.receive_json()
            apps_ws.receive_json()

            asyncio.run(self.app.state.event_bus.emit(EventType.CYCLE_COMPLETED, {"run_id": 9}))
            asyncio.run(self.app.state.event_bus.emit(EventType.APPLICATION_SENT, {"application_id": 14}))

            workflow_event = workflow_ws.receive_json()
            apps_event = apps_ws.receive_json()

            self.assertEqual(workflow_event["type"], "cycle.completed")
            self.assertEqual(workflow_event["data"], {"run_id": 9})
            self.assertEqual(apps_event["type"], "application.sent")
            self.assertEqual(apps_event["data"], {"application_id": 14})

    def test_invalid_channels_return_protocol_error(self) -> None:
        with self.client.websocket_connect("/ws") as websocket:
            websocket.receive_json()
            websocket.send_json({"type": "subscribe", "channels": ["workflow", "bad-channel"]})

            error = websocket.receive_json()
            self.assertEqual(error["type"], "error")
            self.assertEqual(error["data"]["code"], "INVALID_CHANNELS")

    def test_invalid_json_returns_protocol_error(self) -> None:
        with self.client.websocket_connect("/ws") as websocket:
            websocket.receive_json()
            websocket.send_text("not-json")

            error = websocket.receive_json()
            self.assertEqual(error["type"], "error")
            self.assertEqual(error["data"]["code"], "INVALID_JSON")

    def test_unknown_message_type_returns_protocol_error(self) -> None:
        with self.client.websocket_connect("/ws") as websocket:
            websocket.receive_json()
            websocket.send_json({"type": "ping"})

            error = websocket.receive_json()
            self.assertEqual(error["type"], "error")
            self.assertEqual(error["data"]["code"], "UNKNOWN_MESSAGE_TYPE")

    def test_disconnect_cleans_up_connection_state(self) -> None:
        manager = self.app.state.websocket_manager
        self.assertEqual(manager.connection_count(), 0)

        with self.client.websocket_connect("/ws") as websocket:
            websocket.receive_json()
            self.assertEqual(manager.connection_count(), 1)

        self.assertEqual(manager.connection_count(), 0)


if __name__ == "__main__":
    unittest.main()
