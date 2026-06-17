from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from fastapi.routing import APIRoute, Mount
from fastapi.testclient import TestClient

from app.auth.session import require_admin
from app.server import create_app
from app.server.mcp import (
    MCP_EXCLUDED_PATH_PREFIXES,
    MCP_MOUNT_PATH,
    build_mcp_operation_ids,
)


def _route_uses_admin_dependency(route: APIRoute) -> bool:
    stack = list(route.dependant.dependencies)
    while stack:
        dependency = stack.pop()
        if dependency.call is require_admin:
            return True
        stack.extend(dependency.dependencies)
    return False


class ServerMCPContractTests(unittest.TestCase):
    def setUp(self) -> None:
        self._temp_dir = tempfile.TemporaryDirectory()
        self.app = create_app(root_dir=Path(self._temp_dir.name))
        self.client = TestClient(self.app)

    def tearDown(self) -> None:
        self.client.close()
        self._temp_dir.cleanup()

    def test_mcp_http_endpoint_is_mounted(self) -> None:
        mounted_paths = {
            route.path
            for route in self.app.routes
            if isinstance(route, (APIRoute, Mount))
        }

        self.assertIn(MCP_MOUNT_PATH, mounted_paths)
        self.assertEqual(self.app.state.mcp_mount_path, MCP_MOUNT_PATH)

    def test_mcp_exposes_agent_product_operations(self) -> None:
        operation_ids = set(self.app.state.mcp_operation_ids)
        openapi = self.app.openapi()

        expected_routes = [
            ("/api/v1/profile", "get"),
            ("/api/v1/cv/profile", "put"),
            ("/api/v1/openings", "get"),
            ("/api/v1/applications", "get"),
            ("/api/v1/applications", "post"),
            ("/api/v1/applications/{application_id}/send", "post"),
            ("/api/v1/workflow/start", "post"),
            ("/api/v1/workflow/status", "get"),
            ("/api/v1/onboarding/progress", "get"),
        ]
        missing: list[str] = []
        for path, method in expected_routes:
            with self.subTest(path=path, method=method):
                operation = openapi["paths"].get(path, {}).get(method)
                self.assertIsNotNone(operation)
                assert operation is not None
                operation_id = operation.get("operationId")
                if operation_id not in operation_ids:
                    missing.append(f"{method.upper()} {path} -> {operation_id}")

        self.assertEqual(missing, [])

    def test_mcp_operation_allowlist_excludes_admin_and_operator_routes(self) -> None:
        operation_ids = set(self.app.state.mcp_operation_ids)
        openapi = self.app.openapi()

        excluded_operation_ids: set[str] = set()
        for path, methods in openapi["paths"].items():
            if path.startswith(MCP_EXCLUDED_PATH_PREFIXES):
                for operation in methods.values():
                    operation_id = operation.get("operationId")
                    if operation_id:
                        excluded_operation_ids.add(operation_id)

        for route in self.app.routes:
            if not isinstance(route, APIRoute) or not _route_uses_admin_dependency(route):
                continue
            for method in set(route.methods or ()) - {"HEAD", "OPTIONS"}:
                operation = openapi["paths"].get(route.path, {}).get(method.lower())
                if operation and operation.get("operationId"):
                    excluded_operation_ids.add(operation["operationId"])

        self.assertTrue(excluded_operation_ids)
        self.assertTrue(operation_ids.isdisjoint(excluded_operation_ids))

    def test_mcp_operation_builder_matches_mounted_state(self) -> None:
        self.assertEqual(
            tuple(build_mcp_operation_ids(self.app)),
            self.app.state.mcp_operation_ids,
        )


if __name__ == "__main__":
    unittest.main()
