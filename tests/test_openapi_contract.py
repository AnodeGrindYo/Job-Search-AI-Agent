from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from app.server import create_app


class OpenAPIContractDiscoveryTests(unittest.TestCase):
    def test_openapi_documents_standard_contract_schemas(self) -> None:
        with tempfile.TemporaryDirectory() as tmpdir:
            app = create_app(root_dir=Path(tmpdir))
            with TestClient(app) as client:
                response = client.get("/openapi.json")

        self.assertEqual(response.status_code, 200)
        schemas = response.json()["components"]["schemas"]
        self.assertIn("APIErrorEnvelope", schemas)
        self.assertIn("PaginatedResponse", schemas)


if __name__ == "__main__":
    unittest.main()
