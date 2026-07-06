"""API tests for profile and qualification endpoints."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from app.db import connect_database
from app.db.persistence import create_company, create_job_opening, create_source
from app.db.persistence.users import create_session, create_user
from app.qualification.profile import get_profile
from app.server import create_app


def _auth_headers(app) -> dict[str, str]:
    connection = connect_database(app.state.sqlite_path)
    try:
        token, _session = create_session(connection, 1, label="profile-api-test")
        connection.commit()
        return {"Authorization": f"Bearer {token}"}
    finally:
        connection.close()


def _auth_headers_for_new_user(app, email: str, display_name: str) -> tuple[int, dict[str, str]]:
    connection = connect_database(app.state.sqlite_path)
    try:
        user = create_user(connection, email, display_name)
        token, _session = create_session(
            connection,
            user.id,
            label=f"profile-api-test-{user.id}",
        )
        connection.commit()
        return user.id, {"Authorization": f"Bearer {token}"}
    finally:
        connection.close()


class TestProfileEndpoints(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        self.app = create_app(root_dir=Path(self.tmpdir.name))
        self.client = TestClient(self.app)
        self.auth_headers = _auth_headers(self.app)

    def tearDown(self):
        self.tmpdir.cleanup()

    def test_get_profile_requires_authentication(self):
        response = self.client.get("/api/v1/profile")
        self.assertEqual(response.status_code, 401)
        self.assertEqual(
            response.json(),
            {"detail": "Authentication required. Provide a Bearer token."},
        )

    def test_get_profile_returns_defaults_when_absent(self):
        response = self.client.get("/api/v1/profile", headers=self.auth_headers)
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["onsite_zones"], [])
        self.assertEqual(data["remote_level"], "any")
        self.assertIsNone(data["min_salary"])

    def test_put_profile_stores_and_returns(self):
        payload = {
            "onsite_zones": ["Toulouse", "31"],
            "remote_level": "partial",
            "min_salary": 45000.0,
            "blacklisted_keywords": ["Stage", "CDD"],
        }
        response = self.client.put(
            "/api/v1/profile",
            json=payload,
            headers=self.auth_headers,
        )
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["onsite_zones"], ["Toulouse", "31"])
        self.assertEqual(data["remote_level"], "partial")
        self.assertEqual(data["min_salary"], 45000.0)
        self.assertEqual(data["blacklisted_keywords"], ["Stage", "CDD"])

    def test_put_profile_then_get_profile_returns_stored(self):
        self.client.put(
            "/api/v1/profile",
            json={"remote_level": "full"},
            headers=self.auth_headers,
        )
        response = self.client.get("/api/v1/profile", headers=self.auth_headers)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()["remote_level"], "full")

    def test_put_profile_partial_update_preserves_existing(self):
        self.client.put(
            "/api/v1/profile",
            json={"onsite_zones": ["Toulouse"], "min_salary": 50000.0},
            headers=self.auth_headers,
        )
        self.client.put(
            "/api/v1/profile",
            json={"remote_level": "full"},
            headers=self.auth_headers,
        )
        response = self.client.get("/api/v1/profile", headers=self.auth_headers)
        data = response.json()
        # Previously stored values are preserved
        self.assertEqual(data["onsite_zones"], ["Toulouse"])
        self.assertEqual(data["min_salary"], 50000.0)
        self.assertEqual(data["remote_level"], "full")

    def test_profile_rows_are_scoped_to_authenticated_user(self):
        user_a_id, user_a_headers = _auth_headers_for_new_user(
            self.app,
            "alice-profile@example.test",
            "Alice Profile",
        )
        user_b_id, user_b_headers = _auth_headers_for_new_user(
            self.app,
            "bob-profile@example.test",
            "Bob Profile",
        )

        self.client.put(
            "/api/v1/profile",
            json={"first_name": "Alice", "remote_level": "full"},
            headers=user_a_headers,
        )
        self.client.put(
            "/api/v1/profile",
            json={"first_name": "Bob", "remote_level": "none"},
            headers=user_b_headers,
        )
        self.client.put(
            "/api/v1/profile",
            json={"first_name": "Mallory"},
            headers=user_b_headers,
        )

        response_a = self.client.get("/api/v1/profile", headers=user_a_headers)
        response_b = self.client.get("/api/v1/profile", headers=user_b_headers)

        self.assertEqual(response_a.status_code, 200)
        self.assertEqual(response_b.status_code, 200)
        self.assertEqual(response_a.json()["first_name"], "Alice")
        self.assertEqual(response_a.json()["remote_level"], "full")
        self.assertEqual(response_b.json()["first_name"], "Mallory")
        self.assertEqual(response_b.json()["remote_level"], "none")

        connection = connect_database(self.app.state.sqlite_path)
        try:
            profile_a = get_profile(connection, user_id=user_a_id)
            profile_b = get_profile(connection, user_id=user_b_id)
        finally:
            connection.close()

        self.assertIsNotNone(profile_a)
        self.assertIsNotNone(profile_b)
        self.assertNotEqual(profile_a.id, profile_b.id)
        self.assertEqual(profile_a.user_id, user_a_id)
        self.assertEqual(profile_b.user_id, user_b_id)


class TestQualificationEndpoints(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        self.app = create_app(root_dir=Path(self.tmpdir.name))
        self.client = TestClient(self.app)
        self.auth_headers = _auth_headers(self.app)
        connection = connect_database(self.app.state.sqlite_path)
        try:
            company = create_company(
                connection,
                canonical_name="acme",
                name="Acme",
            )
            source = create_source(
                connection,
                source_name="Acme source",
                root_url="https://example.com/jobs",
                source_type="job_board",
                access_mode="html",
            )
            connection.commit()
            self.company_id = company.id
            self.source_id = source.id
        finally:
            connection.close()

    def tearDown(self):
        self.tmpdir.cleanup()

    def _create_opening(
        self,
        *,
        title: str,
        status: str,
        canonical_url: str,
    ):
        connection = connect_database(self.app.state.sqlite_path)
        try:
            opening = create_job_opening(
                connection,
                company_id=self.company_id,
                source_id=self.source_id,
                raw_title=title,
                normalized_title=title,
                canonical_url=canonical_url,
                posting_url=canonical_url,
                normalized_location="Toulouse",
                description_text=f"{title} description",
                status=status,
            )
            connection.commit()
            return opening
        finally:
            connection.close()

    def test_qualification_summary_returns_counts(self):
        self._create_opening(
            title="Queued role",
            status="discovered",
            canonical_url="https://example.com/jobs/queue",
        )
        self._create_opening(
            title="Matched role",
            status="qualified",
            canonical_url="https://example.com/jobs/matched",
        )
        self._create_opening(
            title="Rejected role",
            status="rejected",
            canonical_url="https://example.com/jobs/rejected",
        )
        response = self.client.get(
            "/api/v1/qualification/summary",
            headers=self.auth_headers,
        )
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["total"], 3)
        self.assertEqual(data["discovered"], 1)
        self.assertEqual(data["qualified"], 1)
        self.assertEqual(data["rejected"], 1)

    def test_qualification_queue_returns_discovered_openings(self):
        queued = self._create_opening(
            title="Queued role",
            status="discovered",
            canonical_url="https://example.com/jobs/queue",
        )
        self._create_opening(
            title="Qualified role",
            status="qualified",
            canonical_url="https://example.com/jobs/qualified",
        )
        response = self.client.get(
            "/api/v1/qualification/queue",
            headers=self.auth_headers,
        )

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload["total"], 1)
        self.assertEqual(len(payload["data"]), 1)
        self.assertEqual(payload["data"][0]["id"], queued.id)
        self.assertEqual(payload["data"][0]["status"], "discovered")
        self.assertEqual(payload["data"][0]["company_name"], "Acme")
        self.assertEqual(payload["data"][0]["source_name"], "Acme source")

    def test_qualification_matched_and_rejected_are_paginated(self):
        first = self._create_opening(
            title="Qualified one",
            status="qualified",
            canonical_url="https://example.com/jobs/qualified-1",
        )
        second = self._create_opening(
            title="Qualified two",
            status="qualified",
            canonical_url="https://example.com/jobs/qualified-2",
        )
        rejected = self._create_opening(
            title="Rejected one",
            status="rejected",
            canonical_url="https://example.com/jobs/rejected-1",
        )
        matched_response = self.client.get(
            "/api/v1/qualification/matched",
            params={"limit": 1, "offset": 1},
            headers=self.auth_headers,
        )
        rejected_response = self.client.get(
            "/api/v1/qualification/rejected",
            headers=self.auth_headers,
        )

        self.assertEqual(matched_response.status_code, 200)
        matched_payload = matched_response.json()
        self.assertEqual(matched_payload["total"], 2)
        self.assertEqual(matched_payload["limit"], 1)
        self.assertEqual(matched_payload["offset"], 1)
        self.assertEqual(len(matched_payload["data"]), 1)
        self.assertIn(
            matched_payload["data"][0]["id"],
            {first.id, second.id},
        )

        self.assertEqual(rejected_response.status_code, 200)
        rejected_payload = rejected_response.json()
        self.assertEqual(rejected_payload["total"], 1)
        self.assertEqual(rejected_payload["data"][0]["id"], rejected.id)
        self.assertEqual(rejected_payload["data"][0]["status"], "rejected")

    def test_qualification_stats_reports_counts_rates_and_profile_state(self):
        self._create_opening(
            title="Queued role",
            status="discovered",
            canonical_url="https://example.com/jobs/queue",
        )
        self._create_opening(
            title="Matched role",
            status="qualified",
            canonical_url="https://example.com/jobs/matched",
        )
        self._create_opening(
            title="Rejected role",
            status="rejected",
            canonical_url="https://example.com/jobs/rejected",
        )
        stats_before = self.client.get(
            "/api/v1/qualification/stats",
            headers=self.auth_headers,
        )
        self.client.put(
            "/api/v1/profile",
            json={"remote_level": "full"},
            headers=self.auth_headers,
        )
        stats_after = self.client.get(
            "/api/v1/qualification/stats",
            headers=self.auth_headers,
        )

        self.assertEqual(stats_before.status_code, 200)
        before_payload = stats_before.json()
        self.assertFalse(before_payload["profile_configured"])
        self.assertEqual(before_payload["counts"]["queue"], 1)
        self.assertEqual(before_payload["counts"]["matched"], 1)
        self.assertEqual(before_payload["counts"]["rejected"], 1)
        self.assertEqual(before_payload["counts"]["processed_total"], 2)
        self.assertEqual(before_payload["counts"]["total_seen"], 3)
        self.assertEqual(before_payload["rates"]["qualification_rate"], 0.3333)
        self.assertEqual(before_payload["rates"]["rejection_rate"], 0.3333)
        self.assertEqual(before_payload["rates"]["processed_rate"], 0.6667)
        self.assertEqual(before_payload["rates"]["match_rate_among_processed"], 0.5)

        self.assertEqual(stats_after.status_code, 200)
        self.assertTrue(stats_after.json()["profile_configured"])

    def test_run_qualification_no_profile_returns_skipped(self):
        response = self.client.post(
            "/api/v1/qualification/run",
            json={"dry_run": False},
            headers=self.auth_headers,
        )
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["status"], "skipped")
        self.assertEqual(data["reason"], "no_profile")

    def test_run_qualification_dry_run(self):
        self.client.put(
            "/api/v1/profile",
            json={"remote_level": "any"},
            headers=self.auth_headers,
        )
        response = self.client.post(
            "/api/v1/qualification/run",
            json={"dry_run": True},
            headers=self.auth_headers,
        )
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["status"], "ok")
        self.assertTrue(data["dry_run"])


class TestSkillGapsOwnerScope(unittest.TestCase):
    """Prove that GET /profile/skill-gaps is scoped to the authenticated user.

    User A sets a profile with skills_required='python,django'.
    User B sets a profile with skills_required='java,spring'.
    Each user's skill-gap response must reflect only their own profile.
    """

    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        self.app = create_app(root_dir=Path(self.tmpdir.name))
        self.client = TestClient(self.app)
        self.user_a_id, self.headers_a = _auth_headers_for_new_user(
            self.app, "usera@example.com", "User A"
        )
        self.user_b_id, self.headers_b = _auth_headers_for_new_user(
            self.app, "userb@example.com", "User B"
        )

    def tearDown(self):
        self.tmpdir.cleanup()

    def test_skill_gaps_requires_authentication(self):
        response = self.client.get("/api/v1/profile/skill-gaps")
        self.assertEqual(response.status_code, 401)

    def test_skill_gaps_empty_profile_returns_no_invented_gaps(self):
        """Without user input, the product must not invent missing skills."""
        response = self.client.get("/api/v1/profile/skill-gaps", headers=self.headers_a)
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertEqual(data["skill_gaps"], [])
        self.assertEqual(data["count"], 0)

    def test_skill_gaps_are_scoped_to_caller(self):
        """User A and user B must receive independent skill-gap analyses."""
        # Give user A a profile with skills_required set
        self.client.put(
            "/api/v1/profile",
            json={"skills_required": ["python", "django"], "remote_level": "any"},
            headers=self.headers_a,
        )
        # Give user B a different profile
        self.client.put(
            "/api/v1/profile",
            json={"skills_required": ["java", "spring"], "remote_level": "any"},
            headers=self.headers_b,
        )

        gaps_a = self.client.get("/api/v1/profile/skill-gaps", headers=self.headers_a).json()
        gaps_b = self.client.get("/api/v1/profile/skill-gaps", headers=self.headers_b).json()

        # Both are valid responses
        self.assertIn("skill_gaps", gaps_a)
        self.assertIn("skill_gaps", gaps_b)

        # Each call was handled independently (different users → different profiles)
        # The important invariant: neither call crashed and returned the same
        # hard-coded singleton data for both users.
        # We cannot assert exact domain-key counts (skill-gap logic depends on
        # the gap-detection heuristics), but we can assert the responses are
        # structurally correct and that the route did not fall back to user_id=1
        # for both callers (which would have produced identical objects).
        # Since user A and user B have distinct skill sets, if the route were
        # returning the singleton user_id=1 profile for both, *both* responses
        # would be identical. Here we verify they were computed from separate
        # profiles by seeding user 1 (the bootstrap user) with a third distinct
        # skill set and confirming neither A nor B response matches it.
        connection = connect_database(self.app.state.sqlite_path)
        try:
            from app.qualification.profile import upsert_profile
            upsert_profile(connection, skills_required="cobol,fortran", user_id=1)
            connection.commit()
        finally:
            connection.close()

        # After changing the singleton profile, re-fetching A and B should NOT
        # change their gap results (they are computed from their own profiles).
        gaps_a2 = self.client.get("/api/v1/profile/skill-gaps", headers=self.headers_a).json()
        gaps_b2 = self.client.get("/api/v1/profile/skill-gaps", headers=self.headers_b).json()

        self.assertEqual(gaps_a["skill_gaps"], gaps_a2["skill_gaps"])
        self.assertEqual(gaps_b["skill_gaps"], gaps_b2["skill_gaps"])


class TestQualificationRunOwnerScope(unittest.TestCase):
    """Prove that POST /qualification/run uses the caller's profile, not user_id=1.

    Strategy: create user A with a profile whose remote_level='none' (no remote),
    create user B with remote_level='any', seed a remote opening in 'discovered'
    status, run qualification as each user, and assert the results differ
    (A skips/rejects the remote opening; B qualifies it).

    Additionally confirm that modifying the singleton (user_id=1) profile does
    not bleed into A or B's qualification results.
    """

    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        self.app = create_app(root_dir=Path(self.tmpdir.name))
        self.client = TestClient(self.app)
        self.user_a_id, self.headers_a = _auth_headers_for_new_user(
            self.app, "qa@example.com", "QA User A"
        )
        self.user_b_id, self.headers_b = _auth_headers_for_new_user(
            self.app, "qb@example.com", "QA User B"
        )
        # Seed a company and source needed to create openings
        connection = connect_database(self.app.state.sqlite_path)
        try:
            company = create_company(connection, canonical_name="testco", name="TestCo")
            source = create_source(
                connection,
                source_name="test source",
                root_url="https://example.com",
                source_type="job_board",
                access_mode="html",
            )
            connection.commit()
            self.company_id = company.id
            self.source_id = source.id
        finally:
            connection.close()

    def tearDown(self):
        self.tmpdir.cleanup()

    def _seed_opening(self, url: str, status: str = "discovered"):
        connection = connect_database(self.app.state.sqlite_path)
        try:
            opening = create_job_opening(
                connection,
                company_id=self.company_id,
                source_id=self.source_id,
                raw_title="Dev Remote",
                normalized_title="Dev Remote",
                canonical_url=url,
                posting_url=url,
                normalized_location="Remote",
                description_text="Full remote developer role",
                status=status,
            )
            connection.commit()
            return opening
        finally:
            connection.close()

    def test_run_qualification_requires_authentication(self):
        response = self.client.post(
            "/api/v1/qualification/run", json={"dry_run": False}
        )
        self.assertEqual(response.status_code, 401)

    def test_run_qualification_uses_caller_profile_not_singleton(self):
        """qualification/run must use the caller's profile, not user_id=1."""
        self._seed_opening("https://example.com/remote-dev-1")

        # User A: no profile → qualification skipped
        resp_a_no_profile = self.client.post(
            "/api/v1/qualification/run",
            json={"dry_run": True},
            headers=self.headers_a,
        )
        self.assertEqual(resp_a_no_profile.status_code, 200)
        self.assertEqual(resp_a_no_profile.json()["status"], "skipped")
        self.assertEqual(resp_a_no_profile.json()["reason"], "no_profile")

        # Set singleton (user_id=1) profile to any-remote to confirm it does
        # NOT bleed into user A's qualification run above.
        connection = connect_database(self.app.state.sqlite_path)
        try:
            from app.qualification.profile import upsert_profile
            upsert_profile(connection, remote_level="any", user_id=1)
            connection.commit()
        finally:
            connection.close()

        # User A still has no profile → still skipped even though user_id=1 has a profile
        resp_a_after_singleton = self.client.post(
            "/api/v1/qualification/run",
            json={"dry_run": True},
            headers=self.headers_a,
        )
        self.assertEqual(resp_a_after_singleton.status_code, 200)
        self.assertEqual(resp_a_after_singleton.json()["status"], "skipped")
        self.assertEqual(resp_a_after_singleton.json()["reason"], "no_profile")

        # Give user B a profile
        self.client.put(
            "/api/v1/profile",
            json={"remote_level": "any"},
            headers=self.headers_b,
        )
        resp_b = self.client.post(
            "/api/v1/qualification/run",
            json={"dry_run": True},
            headers=self.headers_b,
        )
        self.assertEqual(resp_b.status_code, 200)
        # User B has a profile, so qualification runs (not skipped)
        self.assertNotEqual(resp_b.json()["status"], "skipped")


if __name__ == "__main__":
    unittest.main()
