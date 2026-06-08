from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.db import connect_database
from app.db.persistence import (
    create_company,
    create_job_opening,
    create_source,
    create_source_candidate,
    get_source_candidate_by_id,
    get_source_crawl_planning_override,
    upsert_source_crawl_planning_override,
)
from app.db.persistence.source_candidates import mark_candidate_promoted
from app.db.persistence.users import create_session, create_user
from app.server import create_app


def _auth_headers(app) -> dict[str, str]:
    connection = connect_database(app.state.sqlite_path)
    try:
        token, _session = create_session(
            connection,
            1,
            label="sources-candidates-api-test",
        )
        connection.commit()
        return {"Authorization": f"Bearer {token}"}
    finally:
        connection.close()


class ServerSourcesCandidatesTests(unittest.TestCase):
    def setUp(self) -> None:
        self._temp_dir = tempfile.TemporaryDirectory()
        self.root_dir = Path(self._temp_dir.name)
        self.app = create_app(root_dir=self.root_dir)
        self.connection = connect_database(self.app.state.sqlite_path)
        self.client = TestClient(self.app)
        self.client.headers.update(_auth_headers(self.app))

    def tearDown(self) -> None:
        self.client.close()
        self.connection.close()
        self._temp_dir.cleanup()

    def test_sources_list_requires_authentication(self) -> None:
        with TestClient(self.app) as client:
            response = client.get("/api/v1/sources")

        self.assertEqual(response.status_code, 401)
        self.assertEqual(
            response.json(),
            {"detail": "Authentication required. Provide a Bearer token."},
        )

    def test_sources_create_requires_authentication(self) -> None:
        with TestClient(self.app) as client:
            response = client.post(
                "/api/v1/sources",
                json={
                    "source_name": "Unauth Source",
                    "source_type": "job_board",
                },
            )

        self.assertEqual(response.status_code, 401)
        self.assertEqual(
            response.json(),
            {"detail": "Authentication required. Provide a Bearer token."},
        )

    def test_candidates_list_requires_authentication(self) -> None:
        with TestClient(self.app) as client:
            response = client.get("/api/v1/candidates")

        self.assertEqual(response.status_code, 401)
        self.assertEqual(
            response.json(),
            {"detail": "Authentication required. Provide a Bearer token."},
        )

    def test_candidate_review_requires_authentication(self) -> None:
        with TestClient(self.app) as client:
            response = client.patch(
                "/api/v1/candidates/1/review",
                json={"review_status": "accepted"},
            )

        self.assertEqual(response.status_code, 401)
        self.assertEqual(
            response.json(),
            {"detail": "Authentication required. Provide a Bearer token."},
        )

    def test_list_sources_returns_paginated_filtered_records(self) -> None:
        active_source = create_source(
            self.connection,
            source_name="AIJobs.tech",
            source_type="job_board",
            root_url="https://aijobs.tech/jobs",
            access_mode="html",
            status="active",
            success_rate=0.92,
        )
        pending_source = create_source(
            self.connection,
            source_name="Pending Board",
            source_type="job_board",
            root_url="https://pending.example/jobs",
            access_mode="html",
            status="pending",
            success_rate=0.2,
        )
        create_job_opening(
            self.connection,
            company_id=self._seed_company_id(),
            source_id=active_source.id,
            raw_title="Applied ML Engineer",
            canonical_url="https://aijobs.tech/jobs/1",
        )
        upsert_source_crawl_planning_override(
            self.connection,
            source_id=active_source.id,
            crawl_priority="high",
            parser_strategy="html_listing",
            notes=("monitor this source",),
        )
        self.connection.commit()

        response = self.client.get(
            "/api/v1/sources",
            params={
                "source_type": "job_board",
                "status": "active",
                "access_mode": "html",
                "sort": "yield_score",
                "order": "desc",
                "limit": 10,
                "offset": 0,
            },
        )

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["total"], 1)
        self.assertEqual(payload["limit"], 10)
        self.assertEqual(payload["offset"], 0)
        self.assertEqual(
            payload["pagination"],
            {"limit": 10, "offset": 0, "total": 1, "has_more": False},
        )
        self.assertEqual(payload["items"], payload["data"])
        self.assertEqual(len(payload["data"]), 1)
        record = payload["data"][0]
        self.assertEqual(record["id"], active_source.id)
        self.assertEqual(record["source_name"], "AIJobs.tech")
        self.assertEqual(record["status"], "active")
        self.assertEqual(record["openings_count"], 1)
        self.assertTrue(record["has_planning_override"])
        self.assertEqual(record["promoted_candidates_count"], 0)
        self.assertNotEqual(record["id"], pending_source.id)

    def test_get_source_returns_detail_with_override(self) -> None:
        source = create_source(
            self.connection,
            source_name="Remote Board",
            source_type="remote_job_board",
            root_url="https://remote.example/jobs",
            access_mode="api",
            status="active",
        )
        upsert_source_crawl_planning_override(
            self.connection,
            source_id=source.id,
            crawl_priority="high",
            source_classification="remote",
            target_page_type="listing",
            parser_strategy="api",
            notes=("keep active",),
            todos=("revisit weekly",),
        )
        promoted_candidate = create_source_candidate(
            self.connection,
            discovered_url="https://remote.example/new",
            is_promotable=True,
        )
        promoted_candidate = mark_candidate_promoted(
            self.connection,
            promoted_candidate.id,
            source.id,
        )
        create_job_opening(
            self.connection,
            company_id=self._seed_company_id(),
            source_id=source.id,
            raw_title="Senior Backend Engineer",
            canonical_url="https://remote.example/jobs/42",
        )
        self.connection.commit()

        response = self.client.get(f"/api/v1/sources/{source.id}")

        self.assertEqual(response.status_code, 200)
        payload = response.json()["data"]
        self.assertEqual(payload["id"], source.id)
        self.assertEqual(payload["openings_count"], 1)
        self.assertEqual(payload["promoted_candidates_count"], 1)
        self.assertTrue(payload["has_planning_override"])
        self.assertEqual(payload["planning_override"]["source_id"], source.id)
        self.assertEqual(payload["planning_override"]["crawl_priority"], "high")
        self.assertEqual(promoted_candidate.promoted_source_id, source.id)

    def test_list_candidates_returns_paginated_filtered_records(self) -> None:
        promoted_source = create_source(
            self.connection,
            source_name="Promoted Source",
            source_type="job_board",
            root_url="https://promoted.example/jobs",
            status="active",
        )
        promoted_candidate = create_source_candidate(
            self.connection,
            discovered_url="https://remote.example/jobs",
            source_name="Remote Example",
            source_type_candidate="remote_job_board",
            domain="remote.example",
            confidence_score=0.9,
            llm_score=0.8,
            discovery_session_id="session-remote",
            review_status="accepted",
            review_notes="human ok",
            reviewed_at="2026-04-11T12:00:00Z",
            is_promotable=True,
        )
        mark_candidate_promoted(
            self.connection,
            promoted_candidate.id,
            promoted_source.id,
        )
        create_source_candidate(
            self.connection,
            discovered_url="https://rejected.example/jobs",
            source_name="Rejected Example",
            source_type_candidate="job_board",
            domain="rejected.example",
            confidence_score=0.2,
            llm_score=0.1,
            is_promotable=False,
            rejection_reason="low signal",
        )
        self.connection.commit()

        response = self.client.get(
            "/api/v1/candidates",
            params={
                "source_type": "remote_job_board",
                "is_promotable": "true",
                "promoted": "true",
                "rejected": "false",
                "domain": "remote.example",
                "min_confidence": 0.5,
                "min_llm_score": 0.5,
                "review_status": "accepted",
                "discovery_session_id": "session-remote",
                "sort": "confidence_score",
                "order": "desc",
                "limit": 10,
                "offset": 0,
            },
        )

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["total"], 1)
        self.assertEqual(
            payload["pagination"],
            {"limit": 10, "offset": 0, "total": 1, "has_more": False},
        )
        self.assertEqual(payload["items"], payload["data"])
        self.assertEqual(len(payload["data"]), 1)
        record = payload["data"][0]
        self.assertEqual(record["domain"], "remote.example")
        self.assertTrue(record["is_promotable"])
        self.assertEqual(record["review_status"], "accepted")
        self.assertEqual(record["discovery_session_id"], "session-remote")
        self.assertEqual(record["promoted_source_id"], promoted_source.id)
        self.assertEqual(record["promoted_source_name"], "Promoted Source")

    def test_get_candidate_returns_detail(self) -> None:
        promoted_source = create_source(
            self.connection,
            source_name="Promoted Candidate Source",
            source_type="careers_site",
            root_url="https://career.example",
            status="active",
        )
        candidate = create_source_candidate(
            self.connection,
            discovered_url="https://career.example/jobs",
            source_name="Career Example",
            source_type_candidate="careers_site",
            domain="career.example",
            confidence_score=0.7,
            llm_score=0.6,
            llm_reasoning="strong fit",
        )
        candidate = mark_candidate_promoted(
            self.connection,
            candidate.id,
            promoted_source.id,
        )
        self.connection.commit()

        response = self.client.get(f"/api/v1/candidates/{candidate.id}")

        self.assertEqual(response.status_code, 200)
        payload = response.json()["data"]
        self.assertEqual(payload["id"], candidate.id)
        self.assertEqual(payload["source_name"], "Career Example")
        self.assertEqual(payload["promoted_source_name"], "Promoted Candidate Source")
        self.assertEqual(payload["llm_reasoning"], "strong fit")
        self.assertIn("priority_score", payload)
        self.assertIn("priority_band", payload)
        self.assertIn("priority_reasons", payload)

    def test_candidate_read_paths_expose_duplicate_metadata(self) -> None:
        source = create_source(
            self.connection,
            source_name="Acme Careers",
            source_type="careers_site",
            root_url="https://acme.example.com/careers",
            status="active",
        )
        candidate = create_source_candidate(
            self.connection,
            discovered_url="https://jobs.acme.example.com/openings",
            source_name="Acme Jobs",
            source_type_candidate="company_careers_hub",
            is_promotable=True,
        )
        self.connection.commit()

        list_response = self.client.get("/api/v1/candidates")
        self.assertEqual(list_response.status_code, 200)
        list_payload = list_response.json()["data"]
        duplicate_row = next(row for row in list_payload if row["id"] == candidate.id)
        self.assertEqual(duplicate_row["duplicate_of_source_id"], source.id)
        self.assertEqual(duplicate_row["duplicate_match_method"], "domain_label_source_match")
        self.assertIsNone(duplicate_row["duplicate_of_candidate_id"])

        detail_response = self.client.get(f"/api/v1/candidates/{candidate.id}")
        self.assertEqual(detail_response.status_code, 200)
        detail_payload = detail_response.json()["data"]
        self.assertEqual(detail_payload["duplicate_of_source_id"], source.id)
        self.assertGreaterEqual(detail_payload["duplicate_match_score"], 0.82)
        self.assertIn("priority_score", detail_payload)
        self.assertIn("session_quality_score", detail_payload)

    def test_list_candidates_can_sort_by_priority_score(self) -> None:
        accepted = create_source_candidate(
            self.connection,
            discovered_url="https://priority-accepted.example.com/jobs",
            source_name="Priority Accepted",
            confidence_score=0.75,
            llm_score=0.85,
            is_promotable=True,
            review_status="accepted",
            discovery_session_id="session-priority",
        )
        create_source_candidate(
            self.connection,
            discovered_url="https://priority-rejected.example.com/jobs",
            source_name="Priority Rejected",
            confidence_score=0.75,
            llm_score=0.85,
            is_promotable=False,
            review_status="rejected",
            discovery_session_id="session-priority",
        )
        self.connection.commit()

        response = self.client.get(
            "/api/v1/candidates",
            params={"sort": "priority_score", "order": "desc"},
        )

        self.assertEqual(response.status_code, 200)
        payload = response.json()["data"]
        self.assertEqual(payload[0]["id"], accepted.id)
        self.assertGreaterEqual(payload[0]["priority_score"], payload[1]["priority_score"])

    def test_patch_candidate_review_updates_review_state(self) -> None:
        candidate = create_source_candidate(
            self.connection,
            discovered_url="https://review-me.example/jobs",
            source_name="Review Me",
            is_promotable=False,
        )
        self.connection.commit()

        response = self.client.patch(
            f"/api/v1/candidates/{candidate.id}/review",
            json={"review_status": "accepted", "review_notes": "validated by operator"},
        )

        self.assertEqual(response.status_code, 200)
        payload = response.json()["data"]
        self.assertEqual(payload["review_status"], "accepted")
        self.assertEqual(payload["review_notes"], "validated by operator")
        self.assertTrue(payload["is_promotable"])
        self.assertIsNotNone(payload["reviewed_at"])

    def test_patch_candidate_review_rejects_invalid_status(self) -> None:
        candidate = create_source_candidate(
            self.connection,
            discovered_url="https://review-invalid.example/jobs",
            source_name="Review Invalid",
            is_promotable=False,
        )
        self.connection.commit()

        response = self.client.patch(
            f"/api/v1/candidates/{candidate.id}/review",
            json={"review_status": "pending"},
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()["error"]["code"], "INVALID_CANDIDATE_REVIEW")

    def test_not_found_routes_return_api_error_shape(self) -> None:
        source_response = self.client.get("/api/v1/sources/999")
        self.assertEqual(source_response.status_code, 404)
        self.assertEqual(
            source_response.json(),
            {
                "error": {
                    "code": "SOURCE_NOT_FOUND",
                    "message": "Source not found: 999",
                }
            },
        )

        candidate_response = self.client.get("/api/v1/candidates/999")
        self.assertEqual(candidate_response.status_code, 404)
        self.assertEqual(
            candidate_response.json(),
            {
                "error": {
                    "code": "CANDIDATE_NOT_FOUND",
                    "message": "Candidate not found: 999",
                }
            },
        )

    def test_invalid_sort_returns_400(self) -> None:
        source_response = self.client.get("/api/v1/sources", params={"sort": "bad-field"})
        self.assertEqual(source_response.status_code, 400)
        self.assertEqual(
            source_response.json(),
            {
                "error": {
                    "code": "INVALID_SORT",
                    "message": "Unsupported sort field: bad-field",
                }
            },
        )

        candidate_response = self.client.get(
            "/api/v1/candidates",
            params={"sort": "bad-field"},
        )
        self.assertEqual(candidate_response.status_code, 400)
        self.assertEqual(
            candidate_response.json(),
            {
                "error": {
                    "code": "INVALID_SORT",
                    "message": "Unsupported sort field: bad-field",
                }
            },
        )

    def test_post_sources_creates_source(self) -> None:
        response = self.client.post(
            "/api/v1/sources",
            json={
                "source_name": "Manual Board",
                "source_type": "job_board",
                "root_url": "https://manual.example/jobs",
                "access_mode": "html",
                "status": "active",
            },
        )

        self.assertEqual(response.status_code, 200)
        payload = response.json()["data"]
        self.assertEqual(payload["source_name"], "Manual Board")
        self.assertEqual(payload["source_type"], "job_board")
        self.assertEqual(payload["root_url"], "https://manual.example/jobs")
        self.assertEqual(payload["status"], "active")

    def test_post_sources_rejects_lookup_conflict(self) -> None:
        create_source(
            self.connection,
            source_name="Conflict Board",
            source_type="job_board",
            root_url="https://conflict.example/jobs",
        )
        self.connection.commit()

        response = self.client.post(
            "/api/v1/sources",
            json={
                "source_name": "Conflict Board",
                "source_type": "job_board",
                "root_url": "https://conflict.example/jobs",
            },
        )

        self.assertEqual(response.status_code, 409)
        self.assertEqual(response.json()["error"]["code"], "SOURCE_LOOKUP_CONFLICT")

    def test_put_sources_updates_partial_fields(self) -> None:
        source = create_source(
            self.connection,
            source_name="Mutable Source",
            source_type="job_board",
            root_url="https://mutable.example/jobs",
            access_mode="html",
            status="pending",
        )
        self.connection.commit()

        response = self.client.put(
            f"/api/v1/sources/{source.id}",
            json={
                "source_name": "Mutable Source Updated",
                "access_mode": "api",
                "notes": "Updated via API",
            },
        )

        self.assertEqual(response.status_code, 200)
        payload = response.json()["data"]
        self.assertEqual(payload["source_name"], "Mutable Source Updated")
        self.assertEqual(payload["access_mode"], "api")
        self.assertEqual(payload["notes"], "Updated via API")
        self.assertEqual(payload["status"], "pending")

    def test_patch_source_status_updates_only_status(self) -> None:
        source = create_source(
            self.connection,
            source_name="Status Source",
            source_type="job_board",
            root_url="https://status.example/jobs",
            status="pending",
            notes="keep notes",
        )
        self.connection.commit()

        response = self.client.patch(
            f"/api/v1/sources/{source.id}/status",
            json={"status": "active"},
        )

        self.assertEqual(response.status_code, 200)
        payload = response.json()["data"]
        self.assertEqual(payload["status"], "active")
        self.assertEqual(payload["notes"], "keep notes")

    @patch("app.crawlers.run_sources.run_crawl_sources")
    def test_post_source_crawl_returns_summary(self, mock_run_crawl_sources) -> None:
        source = create_source(
            self.connection,
            source_name="AIJobs.tech",
            source_type="job_board",
            root_url="https://www.aijobs.tech/fr/",
            status="active",
        )
        self.connection.commit()
        mock_run_crawl_sources.return_value = {
            "total_selected": 1,
            "total_crawled": 1,
            "total_failed": 0,
            "total_parsed": 2,
            "total_persisted": 2,
            "dry_run": False,
            "sources": [{"source_id": source.id, "status": "ok"}],
        }

        response = self.client.post(f"/api/v1/sources/{source.id}/crawl", json={})

        self.assertEqual(response.status_code, 200)
        payload = response.json()["data"]
        self.assertEqual(payload["requested_source_id"], source.id)
        self.assertEqual(payload["total_selected"], 1)
        self.assertEqual(payload["sources"][0]["source_id"], source.id)
        mock_run_crawl_sources.assert_called_once()

    def test_put_source_planning_override_sets_override(self) -> None:
        source = create_source(
            self.connection,
            source_name="Planning Source",
            source_type="job_board",
            root_url="https://planning.example/jobs",
        )
        self.connection.commit()

        response = self.client.put(
            f"/api/v1/sources/{source.id}/planning",
            json={
                "crawl_priority": "high",
                "target_scope": "Manual review",
                "notes": ["keep close watch"],
            },
        )

        self.assertEqual(response.status_code, 200)
        payload = response.json()["data"]
        self.assertTrue(payload["has_planning_override"])
        self.assertEqual(payload["planning_override"]["crawl_priority"], "high")
        override = get_source_crawl_planning_override(self.connection, source_id=source.id)
        self.assertIsNotNone(override)

    def test_delete_source_planning_override_clears_override(self) -> None:
        source = create_source(
            self.connection,
            source_name="Clear Planning Source",
            source_type="job_board",
            root_url="https://clear-planning.example/jobs",
        )
        upsert_source_crawl_planning_override(
            self.connection,
            source_id=source.id,
            crawl_priority="high",
            notes=("temporary",),
        )
        self.connection.commit()

        response = self.client.delete(f"/api/v1/sources/{source.id}/planning")

        self.assertEqual(response.status_code, 200)
        payload = response.json()["data"]
        self.assertFalse(payload["has_planning_override"])
        self.assertIsNone(payload["planning_override"])

    def test_promote_candidate_promotes_single_candidate(self) -> None:
        candidate = create_source_candidate(
            self.connection,
            discovered_url="https://promote-me.example/jobs",
            source_name="Promote Me",
            source_type_candidate="job_board",
            is_promotable=True,
        )
        self.connection.commit()

        response = self.client.post(f"/api/v1/candidates/{candidate.id}/promote")

        self.assertEqual(response.status_code, 200)
        payload = response.json()["data"]
        self.assertEqual(payload["result"]["candidate_id"], candidate.id)
        self.assertIn(
            payload["result"]["action"],
            {
                "promoted",
                "linked_existing",
                "linked_existing_duplicate",
                "linked_duplicate_candidate",
                "already_promoted",
            },
        )
        refreshed = get_source_candidate_by_id(self.connection, candidate.id)
        self.assertIsNotNone(refreshed)
        assert refreshed is not None
        self.assertIsNotNone(refreshed.promoted_source_id)

    def test_bulk_promote_candidates_promotes_matching_candidates(self) -> None:
        candidate = create_source_candidate(
            self.connection,
            discovered_url="https://bulk-promote.example/jobs",
            source_name="Bulk Promote",
            source_type_candidate="remote_job_board",
            confidence_score=0.9,
            llm_score=0.8,
            is_promotable=True,
        )
        self.connection.commit()

        response = self.client.post(
            "/api/v1/candidates/bulk-promote",
            json={"min_confidence": 0.5, "min_llm_score": 0.5},
        )

        self.assertEqual(response.status_code, 200)
        payload = response.json()["data"]
        self.assertEqual(payload["candidates_seen"], 1)
        self.assertEqual(payload["candidates_promoted"], 1)
        refreshed = get_source_candidate_by_id(self.connection, candidate.id)
        self.assertIsNotNone(refreshed)
        assert refreshed is not None
        self.assertIsNotNone(refreshed.promoted_source_id)

    def _seed_company_id(self) -> int:
        company = create_company(
            self.connection,
            name="Seed Company",
            canonical_name=f"seed-company-{self.connection.total_changes}",
        )
        self.connection.commit()
        return company.id


class SourcesCandidatesAdminOnlyTests(unittest.TestCase):
    """INIT-0152-R: verify non-admin authenticated users get 403 on all mutation routes."""

    def setUp(self) -> None:
        self._temp_dir = tempfile.TemporaryDirectory()
        self.root_dir = Path(self._temp_dir.name)
        self.app = create_app(root_dir=self.root_dir)
        self.connection = connect_database(self.app.state.sqlite_path)
        self.client = TestClient(self.app)
        # Create a non-admin user and a session for it
        non_admin = create_user(
            self.connection,
            email="non-admin@test.example",
            display_name="Non Admin",
            is_admin=False,
        )
        self.connection.commit()
        token, _session = create_session(
            self.connection,
            non_admin.id,
            label="non-admin-test",
        )
        self.connection.commit()
        self.client.headers.update({"Authorization": f"Bearer {token}"})
        # Seed a source and candidate for routes that need an existing object
        from app.db.persistence import create_source, create_source_candidate
        self.source = create_source(
            self.connection,
            source_name="Admin-Only Source",
            source_type="job_board",
            root_url="https://admin-only.example/jobs",
            status="active",
        )
        self.candidate = create_source_candidate(
            self.connection,
            discovered_url="https://admin-only-candidate.example/jobs",
            source_name="Admin Only Candidate",
            is_promotable=True,
        )
        self.connection.commit()

    def tearDown(self) -> None:
        self.client.close()
        self.connection.close()
        self._temp_dir.cleanup()

    def _assert_admin_required(self, response) -> None:
        self.assertEqual(response.status_code, 403)
        self.assertEqual(response.json().get("detail"), "Admin access required.")

    # --- source mutation routes ---

    def test_post_sources_requires_admin(self) -> None:
        response = self.client.post(
            "/api/v1/sources",
            json={"source_name": "Forbidden", "source_type": "job_board"},
        )
        self._assert_admin_required(response)

    def test_put_source_requires_admin(self) -> None:
        response = self.client.put(
            f"/api/v1/sources/{self.source.id}",
            json={"source_name": "Forbidden Update"},
        )
        self._assert_admin_required(response)

    def test_patch_source_status_requires_admin(self) -> None:
        response = self.client.patch(
            f"/api/v1/sources/{self.source.id}/status",
            json={"status": "inactive"},
        )
        self._assert_admin_required(response)

    def test_post_source_crawl_requires_admin(self) -> None:
        response = self.client.post(
            f"/api/v1/sources/{self.source.id}/crawl",
            json={},
        )
        self._assert_admin_required(response)

    def test_put_source_planning_requires_admin(self) -> None:
        response = self.client.put(
            f"/api/v1/sources/{self.source.id}/planning",
            json={"crawl_priority": "high"},
        )
        self._assert_admin_required(response)

    def test_delete_source_planning_requires_admin(self) -> None:
        response = self.client.delete(f"/api/v1/sources/{self.source.id}/planning")
        self._assert_admin_required(response)

    # --- candidate mutation routes ---

    def test_patch_candidate_review_requires_admin(self) -> None:
        response = self.client.patch(
            f"/api/v1/candidates/{self.candidate.id}/review",
            json={"review_status": "accepted"},
        )
        self._assert_admin_required(response)

    def test_post_candidate_promote_requires_admin(self) -> None:
        response = self.client.post(
            f"/api/v1/candidates/{self.candidate.id}/promote",
        )
        self._assert_admin_required(response)

    def test_post_candidates_bulk_promote_requires_admin(self) -> None:
        response = self.client.post(
            "/api/v1/candidates/bulk-promote",
            json={},
        )
        self._assert_admin_required(response)

    # --- read routes still accessible to non-admin ---

    def test_get_sources_accessible_to_non_admin(self) -> None:
        response = self.client.get("/api/v1/sources")
        self.assertEqual(response.status_code, 200)

    def test_get_source_detail_accessible_to_non_admin(self) -> None:
        response = self.client.get(f"/api/v1/sources/{self.source.id}")
        self.assertEqual(response.status_code, 200)

    def test_get_candidates_accessible_to_non_admin(self) -> None:
        response = self.client.get("/api/v1/candidates")
        self.assertEqual(response.status_code, 200)

    def test_get_candidate_detail_accessible_to_non_admin(self) -> None:
        response = self.client.get(f"/api/v1/candidates/{self.candidate.id}")
        self.assertEqual(response.status_code, 200)


if __name__ == "__main__":
    unittest.main()
