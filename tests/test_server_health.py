from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.cli.main import build_parser
from app.cli.serve import handle_serve
from app.server import build_server_config, create_app


class ServerHealthTests(unittest.TestCase):
    def test_create_app_returns_fastapi_instance(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            app = create_app(root_dir=Path(tmp))
            self.assertIsInstance(app, FastAPI)

    def test_health_route_returns_ok_payload(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            app = create_app(root_dir=Path(tmp))

            with TestClient(app) as client:
                response = client.get("/api/v1/health")

            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.json(), {"status": "ok"})


class ServeCliTests(unittest.TestCase):
    def test_build_parser_registers_serve_command(self) -> None:
        parser = build_parser()
        args = parser.parse_args(["serve"])

        self.assertEqual(args.command, "serve")
        self.assertEqual(args.host, "127.0.0.1")
        self.assertEqual(args.port, 8420)
        self.assertIs(args.handler, handle_serve)

    def test_handle_serve_runs_uvicorn_with_expected_defaults(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            parser = build_parser()
            args = parser.parse_args(
                [
                    "--root-dir",
                    tmp,
                    "serve",
                    "--host",
                    "0.0.0.0",
                    "--port",
                    "9000",
                ]
            )

            with patch("app.cli.serve.uvicorn.run") as run_mock:
                exit_code = handle_serve(args)

            self.assertEqual(exit_code, 0)
            run_mock.assert_called_once()
            app = run_mock.call_args.args[0]
            self.assertIsInstance(app, FastAPI)
            self.assertEqual(run_mock.call_args.kwargs["host"], "0.0.0.0")
            self.assertEqual(run_mock.call_args.kwargs["port"], 9000)

    def test_build_server_config_uses_expected_defaults(self) -> None:
        config = build_server_config()
        self.assertEqual(config.host, "127.0.0.1")
        self.assertEqual(config.port, 8420)


if __name__ == "__main__":
    unittest.main()
