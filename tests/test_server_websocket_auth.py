from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from typing import Any

from fastapi.routing import APIWebSocketRoute
from fastapi.testclient import TestClient
from starlette.routing import WebSocketRoute
from starlette.websockets import WebSocketDisconnect

from app.db import connect_database
from app.db.persistence.users import create_session
from app.server import create_app


def _auth_headers(app: Any) -> dict[str, str]:
    connection = connect_database(app.state.sqlite_path)
    try:
        token, _session = create_session(connection, 1, label="websocket-auth-test")
        connection.commit()
        return {"Authorization": f"Bearer {token}"}
    finally:
        connection.close()


def _auth_token(app: Any) -> str:
    return _auth_headers(app)["Authorization"].split(" ", 1)[1]


class ServerWebSocketAuthTests(unittest.TestCase):
    def setUp(self) -> None:
        self._temp_dir = tempfile.TemporaryDirectory()
        self.root_dir = Path(self._temp_dir.name)
        self.app = create_app(root_dir=self.root_dir)
        self.client = TestClient(self.app)

    def tearDown(self) -> None:
        self.client.close()
        self._temp_dir.cleanup()

    def test_all_websocket_routes_are_known_and_protected(self) -> None:
        known_websocket_paths = ["/ws"]
        discovered_websocket_paths = sorted(
            path
            for route in self.app.routes
            for path in [getattr(route, "path", "")]
            if (
                isinstance(route, (APIWebSocketRoute, WebSocketRoute))
                or "websocket" in type(route).__name__.lower()
            )
        )

        self.assertEqual(
            sorted(set(discovered_websocket_paths) - set(known_websocket_paths)),
            [],
        )
        for path in known_websocket_paths:
            with self.subTest(path=path):
                with self.assertRaises(WebSocketDisconnect) as raised:
                    with self.client.websocket_connect(path):
                        pass
                self.assertEqual(raised.exception.code, 1008)

    def test_websocket_rejects_invalid_bearer_token(self) -> None:
        with self.assertRaises(WebSocketDisconnect) as raised:
            with self.client.websocket_connect(
                "/ws",
                headers={"Authorization": "Bearer invalid-token"},
            ):
                pass

        self.assertEqual(raised.exception.code, 1008)

    def test_websocket_accepts_valid_session_token(self) -> None:
        with self.client.websocket_connect("/ws", headers=_auth_headers(self.app)) as websocket:
            payload = websocket.receive_json()

        self.assertEqual(payload["type"], "connection.ready")
        self.assertEqual(payload["data"], {"channels": []})

    def test_websocket_accepts_valid_query_token(self) -> None:
        with self.client.websocket_connect(f"/ws?token={_auth_token(self.app)}") as websocket:
            payload = websocket.receive_json()

        self.assertEqual(payload["type"], "connection.ready")
        self.assertEqual(payload["data"], {"channels": []})


if __name__ == "__main__":
    unittest.main()
