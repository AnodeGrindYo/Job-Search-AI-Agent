from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from app.db import connect_database
from app.db.persistence import create_job_opening, create_source
from app.db.persistence.companies import create_company
from app.db.persistence.users import create_session, create_user
from app.server import create_app


class ServerAdminSourcesTests(unittest.TestCase):
    def setUp(self) -> None:
        self._temp_dir = tempfile.TemporaryDirectory()
        self.root_dir = Path(self._temp_dir.name)
        self.app = create_app(root_dir=self.root_dir)
        self.connection = connect_database(self.app.state.sqlite_path)
        self.client = TestClient(self.app)
        token, _session = create_session(
            self.connection,
            1,
            label="admin-sources-api-test",
        )
        self.connection.commit()
        self.client.headers.update({"Authorization": f"Bearer {token}"})

    def tearDown(self) -> None:
        self.client.close()
        self.connection.close()
        self._temp_dir.cleanup()

    def test_admin_sources_requires_authentication(self) -> None:
        with TestClient(self.app) as client:
            response = client.get("/api/v1/admin/sources/readiness")

        self.assertEqual(response.status_code, 401)

    def test_admin_sources_rejects_non_admin_user(self) -> None:
        user = create_user(
            self.connection,
            "admin-sources-user@example.test",
            "Sources User",
            is_admin=False,
        )
        token, _session = create_session(
            self.connection,
            user.id,
            label="admin-sources-non-admin-test",
        )
        self.connection.commit()

        with TestClient(self.app) as client:
            response = client.get(
                "/api/v1/admin/sources/readiness",
                headers={"Authorization": f"Bearer {token}"},
            )

        self.assertEqual(response.status_code, 403)

    def test_seed_sources_populates_registry(self) -> None:
        response = self.client.post("/api/v1/admin/sources/seed")

        self.assertEqual(response.status_code, 200)
        payload = response.json()["data"]
        self.assertGreater(payload["definition_count"], 0)
        self.assertEqual(payload["created_count"], payload["definition_count"])
        self.assertEqual(payload["existing_count"], 0)

        sources_response = self.client.get("/api/v1/sources")
        self.assertEqual(sources_response.status_code, 200)
        self.assertGreater(sources_response.json()["total"], 0)

    def test_readiness_summary_returns_platform_counts(self) -> None:
        create_source(
            self.connection,
            source_name="Ready Source",
            source_type="job_board",
            root_url="https://ready.example/jobs",
            parser_name="remoteok",
            status="active",
            access_mode="html",
        )
        self.connection.commit()

        response = self.client.get(
            "/api/v1/admin/sources/readiness",
            params={"summary_only": "true", "status": "active"},
        )

        self.assertEqual(response.status_code, 200)
        payload = response.json()["data"]
        self.assertEqual(set(payload.keys()), {"summary"})
        self.assertGreaterEqual(payload["summary"]["total_sources"], 1)

    def test_coverage_report_and_catalog_summary_are_available(self) -> None:
        source = create_source(
            self.connection,
            source_name="Coverage Source",
            source_type="job_board",
            root_url="https://coverage.example/jobs",
            parser_name="remoteok",
            status="active",
        )
        company = create_company(
            self.connection,
            name="Coverage Company",
            canonical_name="coverage-company",
        )
        create_job_opening(
            self.connection,
            company_id=company.id,
            source_id=source.id,
            raw_title="Backend Engineer",
            canonical_url="https://coverage.example/jobs/1",
        )
        self.connection.commit()

        coverage_response = self.client.get("/api/v1/admin/sources/coverage-report")
        catalog_response = self.client.get("/api/v1/admin/sources/catalog-summary")

        self.assertEqual(coverage_response.status_code, 200)
        self.assertEqual(catalog_response.status_code, 200)
        self.assertIn("total_sources", coverage_response.json()["data"])
        self.assertIn("active_sources", coverage_response.json()["data"])
        self.assertIn("total_sources", catalog_response.json()["data"])
        self.assertIn("by_source_type", catalog_response.json()["data"])

    def test_crawl_run_requires_network_consent_for_real_run(self) -> None:
        create_source(
            self.connection,
            source_name="Network Crawl Source",
            source_type="job_board",
            root_url="https://network-crawl.example/jobs",
            parser_name="remoteok",
            status="active",
        )
        self.connection.commit()

        response = self.client.post(
            "/api/v1/admin/sources/crawl-run",
            json={"dry_run": False},
        )

        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.json()["code"], "NETWORK_ACCESS_CONSENT_REQUIRED")

    def test_crawl_run_dry_run_returns_selection_without_network(self) -> None:
        source = create_source(
            self.connection,
            source_name="Dry Crawl Source",
            source_type="job_board",
            root_url="https://dry-crawl.example/jobs",
            parser_name="remoteok",
            status="active",
        )
        self.connection.commit()

        response = self.client.post(
            "/api/v1/admin/sources/crawl-run",
            json={"dry_run": True, "source_id": source.id},
        )

        self.assertEqual(response.status_code, 200)
        payload = response.json()["data"]
        self.assertEqual(payload["status"], "dry_run")
        self.assertEqual(payload["network_access"], "not_requested")
        self.assertEqual(payload["selected_source_count"], 1)
        self.assertEqual(payload["sources"][0]["source_id"], source.id)

    def test_expand_registry_requires_network_consent_even_for_dry_run(self) -> None:
        response = self.client.post(
            "/api/v1/admin/sources/expand-registry",
            json={"dry_run": True},
        )

        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.json()["code"], "NETWORK_ACCESS_CONSENT_REQUIRED")

    def test_harvest_discovery_dry_run_uses_injected_fetch(self) -> None:
        self.app.state.admin_sources_fetch_fn = lambda url: (
            '<html><body><a href="https://jobs.example.com/openings">'
            "Remote jobs</a></body></html>"
        )

        response = self.client.post(
            "/api/v1/admin/sources/harvest-discovery",
            json={
                "seed_urls": ["https://seed.example"],
                "dry_run": True,
                "confirm_network_access": True,
                "limit_pages": 1,
            },
        )

        self.assertEqual(response.status_code, 200)
        payload = response.json()["data"]
        self.assertEqual(payload["report"]["status"], "ok")
        self.assertEqual(payload["report"]["seed_urls_used"], 1)
        self.assertEqual(payload["report"]["pages_fetched"], 1)
        self.assertGreaterEqual(payload["report"]["candidates_discovered"], 1)
        self.assertIsNotNone(payload["execution_log_id"])

    def test_harvest_discovery_requires_input_after_consent(self) -> None:
        response = self.client.post(
            "/api/v1/admin/sources/harvest-discovery",
            json={"confirm_network_access": True},
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()["code"], "NO_DISCOVERY_INPUT")

    def test_active_discovery_requires_network_then_llm_consent(self) -> None:
        network_response = self.client.post(
            "/api/v1/admin/sources/discover-active",
            json={"query_seeds": ["python jobs toulouse"]},
        )
        self.assertEqual(network_response.status_code, 403)
        self.assertEqual(
            network_response.json()["code"],
            "NETWORK_ACCESS_CONSENT_REQUIRED",
        )

        llm_response = self.client.post(
            "/api/v1/admin/sources/discover-active",
            json={
                "query_seeds": ["python jobs toulouse"],
                "confirm_network_access": True,
            },
        )
        self.assertEqual(llm_response.status_code, 403)
        self.assertEqual(llm_response.json()["code"], "LLM_USAGE_CONSENT_REQUIRED")


if __name__ == "__main__":
    unittest.main()
