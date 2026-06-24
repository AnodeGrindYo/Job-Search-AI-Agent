from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from app.db import connect_database
from app.db.persistence.users import create_session, create_user
from app.server import create_app


AUTH_REQUIRED_REPRESENTATIVES = [
    ("GET", "/api/v1/auth/me"),
    ("GET", "/api/v1/profile"),
    ("GET", "/api/v1/settings"),
    ("GET", "/api/v1/github/status"),
    ("GET", "/api/v1/cv/profile"),
    ("GET", "/api/v1/applications"),
    ("GET", "/api/v1/dashboard"),
    ("GET", "/api/v1/companies"),
    ("GET", "/api/v1/openings"),
    ("GET", "/api/v1/sources"),
    ("GET", "/api/v1/candidates"),
    ("GET", "/api/v1/learning/feedback"),
    ("GET", "/api/v1/onboarding/progress"),
    ("GET", "/api/v1/game/session"),
    ("GET", "/api/v1/workflow/status"),
    ("GET", "/api/v1/forms/known"),
    ("GET", "/api/v1/interview/upcoming"),
]

ADMIN_REQUIRED_REPRESENTATIVES = [
    ("GET", "/api/v1/auth/users"),
    ("GET", "/api/v1/admin/reporting/master-tracker"),
    ("GET", "/api/v1/admin/sources/readiness"),
    ("GET", "/api/v1/admin/llm-observability/summary"),
]

CLASSIFIED_PREFIXES = (
    "/api/v1/admin/",
    "/api/v1/analytics/",
    "/api/v1/applications",
    "/api/v1/assistant/",
    "/api/v1/auth/",
    "/api/v1/candidates",
    "/api/v1/companies",
    "/api/v1/cv/",
    "/api/v1/dashboard",
    "/api/v1/forms/",
    "/api/v1/game/",
    "/api/v1/github/",
    "/api/v1/health",
    "/api/v1/infra/",
    "/api/v1/interview/",
    "/api/v1/learning/",
    "/api/v1/onboarding/",
    "/api/v1/openings",
    "/api/v1/profile",
    "/api/v1/qualification/",
    "/api/v1/settings",
    "/api/v1/sources",
    "/api/v1/telemetry/",
    "/api/v1/workflow/",
)


class RestRouteProtectionContractTests(unittest.TestCase):
    def setUp(self) -> None:
        self._temp_dir = tempfile.TemporaryDirectory()
        self.app = create_app(root_dir=Path(self._temp_dir.name))
        self.client = TestClient(self.app)

    def tearDown(self) -> None:
        self.client.close()
        self._temp_dir.cleanup()

    def _non_admin_headers(self) -> dict[str, str]:
        connection = connect_database(self.app.state.sqlite_path)
        try:
            user = create_user(
                connection,
                "rest-contract-user@example.test",
                "REST Contract User",
                is_admin=False,
            )
            token, _session = create_session(
                connection,
                user.id,
                label="rest-contract-non-admin",
            )
            connection.commit()
            return {"Authorization": f"Bearer {token}"}
        finally:
            connection.close()

    def test_health_remains_public(self) -> None:
        response = self.client.get("/api/v1/health")

        self.assertEqual(response.status_code, 200)

    def test_auth_required_representatives_reject_unauthenticated_requests(self) -> None:
        for method, path in AUTH_REQUIRED_REPRESENTATIVES:
            with self.subTest(method=method, path=path):
                response = self.client.request(method, path)

            self.assertEqual(response.status_code, 401)
            self.assertEqual(
                response.json(),
                {"detail": "Authentication required. Provide a Bearer token."},
            )

    def test_admin_required_representatives_reject_unauthenticated_requests(self) -> None:
        for method, path in ADMIN_REQUIRED_REPRESENTATIVES:
            with self.subTest(method=method, path=path):
                response = self.client.request(method, path)

            self.assertEqual(response.status_code, 401)
            self.assertEqual(
                response.json(),
                {"detail": "Authentication required. Provide a Bearer token."},
            )

    def test_admin_required_representatives_reject_non_admin_users(self) -> None:
        headers = self._non_admin_headers()
        for method, path in ADMIN_REQUIRED_REPRESENTATIVES:
            with self.subTest(method=method, path=path):
                response = self.client.request(method, path, headers=headers)

            self.assertEqual(response.status_code, 403)
            self.assertEqual(response.json(), {"detail": "Admin access required."})

    def test_registered_rest_routes_match_documented_route_groups(self) -> None:
        unclassified: list[str] = []
        for route in self.app.routes:
            path = getattr(route, "path", "")
            methods = set(getattr(route, "methods", []) or [])
            rest_methods = methods - {"HEAD", "OPTIONS"}
            if not path.startswith("/api/v1") or not rest_methods:
                continue
            if not path.startswith(CLASSIFIED_PREFIXES):
                unclassified.append(f"{','.join(sorted(rest_methods))} {path}")

        self.assertEqual(unclassified, [])


if __name__ == "__main__":
    unittest.main()
