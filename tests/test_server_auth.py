from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from app.server import create_app


class ServerAuthRoutesTests(unittest.TestCase):
    def test_auth_me_route_is_mounted_by_create_app(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            app = create_app(root_dir=Path(tmp))

            with TestClient(app) as client:
                response = client.get("/api/v1/auth/me")

        self.assertEqual(response.status_code, 401)
        self.assertEqual(
            response.json(),
            {"detail": "Authentication required. Provide a Bearer token."},
        )


if __name__ == "__main__":
    unittest.main()
