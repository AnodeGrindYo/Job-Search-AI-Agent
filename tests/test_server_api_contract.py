from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from app.db import connect_database
from app.db.persistence import create_company
from app.db.persistence.users import create_session
from app.server import create_app
from app.server.api_contract import (
    ASYNC_STATUS_VALUES,
    IDEMPOTENCY_KEY_HEADER,
    ROUTE_CONTRACT_INVENTORY,
    api_error_payload,
    build_idempotency_request,
    normalize_async_status,
    paginated_response,
)


class ServerAPIContractHelperTests(unittest.TestCase):
    def test_standard_api_error_payload_shape(self) -> None:
        payload = api_error_payload(
            code="TARGET_PROFILE_REQUIRED",
            message="A complete target profile is required.",
            details={"profile_step": "required"},
            request_id="req-1",
        )

        self.assertEqual(
            payload,
            {
                "error": {
                    "code": "TARGET_PROFILE_REQUIRED",
                    "message": "A complete target profile is required.",
                    "details": {"profile_step": "required"},
                    "request_id": "req-1",
                }
            },
        )

    def test_paginated_response_keeps_standard_and_legacy_fields(self) -> None:
        payload = paginated_response(
            [{"id": 1}, {"id": 2}],
            limit=2,
            offset=2,
            total=5,
        )

        self.assertEqual(payload["items"], [{"id": 1}, {"id": 2}])
        self.assertEqual(payload["data"], payload["items"])
        self.assertEqual(
            payload["pagination"],
            {"limit": 2, "offset": 2, "total": 5, "has_more": True},
        )
        self.assertEqual(payload["total"], 5)
        self.assertEqual(payload["limit"], 2)
        self.assertEqual(payload["offset"], 2)

    def test_idempotency_header_parsing_builds_stable_payload_hash(self) -> None:
        first = build_idempotency_request(
            key=" client-key-1 ",
            payload={"b": 2, "a": 1},
        )
        second = build_idempotency_request(
            key="client-key-1",
            payload={"a": 1, "b": 2},
        )

        self.assertIsNotNone(first)
        self.assertIsNotNone(second)
        assert first is not None
        assert second is not None
        self.assertEqual(first.key, "client-key-1")
        self.assertEqual(first.payload_hash, second.payload_hash)

    def test_idempotency_header_rejects_blank_key(self) -> None:
        with self.assertRaisesRegex(ValueError, "cannot be blank"):
            build_idempotency_request(key="   ", payload={})

    def test_async_status_contract_maps_current_workflow_values(self) -> None:
        self.assertIn("queued", ASYNC_STATUS_VALUES)
        self.assertIn("running", ASYNC_STATUS_VALUES)
        self.assertIn("completed", ASYNC_STATUS_VALUES)
        self.assertEqual(normalize_async_status("ok"), "completed")
        self.assertEqual(normalize_async_status("error"), "failed")
        self.assertEqual(normalize_async_status("running"), "running")


class ServerOpenAPIContractTests(unittest.TestCase):
    def setUp(self) -> None:
        self._temp_dir = tempfile.TemporaryDirectory()
        self.root_dir = Path(self._temp_dir.name)
        self.app = create_app(root_dir=self.root_dir)
        self.client = TestClient(self.app)

    def tearDown(self) -> None:
        self.client.close()
        self._temp_dir.cleanup()

    def _auth_headers(self) -> dict[str, str]:
        connection = connect_database(self.app.state.sqlite_path)
        try:
            token, _session = create_session(
                connection,
                1,
                label="api-contract-test",
            )
            connection.commit()
            return {"Authorization": f"Bearer {token}"}
        finally:
            connection.close()

    def test_openapi_json_is_loadable_and_has_metadata(self) -> None:
        response = self.client.get("/openapi.json")

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["info"]["title"], "FastJobCrawler API")
        self.assertEqual(payload["info"]["version"], "0.1.0")
        self.assertIn("Commercial contract foundations", payload["info"]["description"])

    def test_openapi_documents_security_and_contract_schemas(self) -> None:
        payload = self.client.get("/openapi.json").json()

        self.assertIn("HTTPBearer", payload["components"]["securitySchemes"])
        schemas = payload["components"]["schemas"]
        self.assertIn("APIErrorEnvelope", schemas)
        self.assertIn("PaginatedResponse", schemas)
        self.assertIn("PaginationMetadata", schemas)

    def test_openapi_documents_representative_routes(self) -> None:
        payload = self.client.get("/openapi.json").json()
        paths = payload["paths"]

        self.assertIn("/api/v1/openings", paths)
        self.assertIn("/api/v1/applications", paths)
        self.assertIn("/api/v1/companies", paths)
        self.assertIn("/api/v1/sources", paths)
        self.assertIn("/api/v1/candidates", paths)
        self.assertIn("/api/v1/cv/documents", paths)
        self.assertIn("/api/v1/interview/upcoming", paths)
        self.assertIn("/api/v1/learning/feedback", paths)
        self.assertIn("/api/v1/workflow/runs", paths)
        self.assertEqual(paths["/api/v1/openings"]["get"]["tags"], ["openings"])
        self.assertIn("404", paths["/api/v1/openings/{opening_id}"]["get"]["responses"])
        self.assertIn("400", paths["/api/v1/applications"]["post"]["responses"])
        self.assertEqual(
            paths["/api/v1/companies"]["get"]["responses"]["200"]["content"]
            ["application/json"]["schema"]["$ref"],
            "#/components/schemas/PaginatedResponse",
        )

    def test_openapi_documents_idempotency_headers_on_high_risk_posts(self) -> None:
        payload = self.client.get("/openapi.json").json()

        routes = [
            ("/api/v1/applications", "post"),
            ("/api/v1/applications/{application_id}/send", "post"),
            ("/api/v1/workflow/start", "post"),
        ]
        for path, method in routes:
            with self.subTest(path=path, method=method):
                parameters = payload["paths"][path][method].get("parameters", [])
                self.assertIn(
                    {"name": IDEMPOTENCY_KEY_HEADER, "in": "header"},
                    [
                        {"name": parameter["name"], "in": parameter["in"]}
                        for parameter in parameters
                    ],
                )

    def test_target_profile_required_route_uses_standard_error_shape(self) -> None:
        response = self.client.post(
            "/api/v1/workflow/start",
            headers={**self._auth_headers(), "X-Request-ID": "contract-req-1"},
            json={},
        )

        self.assertEqual(response.status_code, 422)
        payload = response.json()
        self.assertEqual(payload["error"]["code"], "TARGET_PROFILE_REQUIRED")
        self.assertEqual(payload["error"]["request_id"], "contract-req-1")
        self.assertEqual(payload["error"]["details"], {"profile_step": "required"})

    def test_representative_paginated_endpoint_uses_standard_shape(self) -> None:
        connection = connect_database(self.app.state.sqlite_path)
        try:
            create_company(connection, name="ContractCo", canonical_name="contractco")
            connection.commit()
        finally:
            connection.close()

        response = self.client.get(
            "/api/v1/applications",
            headers=self._auth_headers(),
            params={"limit": 1, "offset": 0},
        )

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertIn("items", payload)
        self.assertIn("pagination", payload)
        self.assertEqual(payload["pagination"]["limit"], 1)
        self.assertEqual(payload["items"], payload["data"])

    def test_representative_idempotency_header_is_parsed(self) -> None:
        connection = connect_database(self.app.state.sqlite_path)
        try:
            company = create_company(
                connection,
                name="IdempotentCo",
                canonical_name="idempotentco",
            )
            connection.commit()
        finally:
            connection.close()

        response = self.client.post(
            "/api/v1/applications",
            headers={**self._auth_headers(), IDEMPOTENCY_KEY_HEADER: "client-create-1"},
            json={"company_id": company.id, "status": "draft"},
        )

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["idempotency"]["key"], "client-create-1")
        self.assertEqual(
            payload["idempotency"]["storage"],
            "persistent",
        )


class ServerRouteContractInventoryTests(unittest.TestCase):
    def test_all_route_files_are_classified_in_contract_inventory(self) -> None:
        route_dir = Path(__file__).resolve().parents[1] / "src" / "app" / "server" / "routes"
        route_files = {
            path.name
            for path in route_dir.glob("*.py")
            if path.name != "__init__.py"
        }

        self.assertEqual(route_files - set(ROUTE_CONTRACT_INVENTORY), set())

    def test_public_auth_admin_route_classification_representatives_are_stable(self) -> None:
        self.assertEqual(
            ROUTE_CONTRACT_INVENTORY["health.py"]["auth_level"],
            "public",
        )
        self.assertEqual(
            ROUTE_CONTRACT_INVENTORY["applications.py"]["auth_level"],
            "auth_required",
        )
        self.assertEqual(
            ROUTE_CONTRACT_INVENTORY["admin_sources.py"]["auth_level"],
            "admin_required",
        )


if __name__ == "__main__":
    unittest.main()
