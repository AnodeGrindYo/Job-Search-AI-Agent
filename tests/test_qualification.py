"""Unit tests for the qualification module: profile CRUD, filters, and orchestrator."""

from __future__ import annotations

import sqlite3
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from app.db.bootstrap import bootstrap_database
from app.db import connect_database
from app.qualification.profile import UserProfileRecord, get_profile, upsert_profile
from app.qualification.qualifier import (
    QualificationResult,
    blacklist_filter,
    geo_filter,
    qualify_opening,
    qualify_openings,
    salary_filter,
)
from app.db.persistence.job_openings import JobOpeningRecord


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_opening(**kwargs) -> JobOpeningRecord:
    """Create a minimal JobOpeningRecord for testing."""
    defaults = dict(
        id=1,
        company_id=1,
        source_id=None,
        raw_title="Software Engineer",
        normalized_title="Software Engineer",
        raw_location="Toulouse, France",
        normalized_location="Toulouse",
        remote_type="onsite",
        contract_type="CDI",
        salary_raw=None,
        salary_min=None,
        salary_max=None,
        posting_url="https://example.com/job/1",
        canonical_url="https://example.com/job/1",
        published_at=None,
        last_seen_at=None,
        description_text=None,
        description_source=None,
        relevance_score=0.8,
        seniority_hint="senior",
        relevance_reasons=None,
        rejection_reasons=None,
        status="discovered",
        created_at="2026-01-01",
        updated_at="2026-01-01",
    )
    defaults.update(kwargs)
    return JobOpeningRecord(**defaults)


def _make_profile(**kwargs) -> UserProfileRecord:
    defaults = dict(
        onsite_zones=["Toulouse"],
        remote_level="any",
        min_salary=None,
        max_salary=None,
        salary_currency="EUR",
        skills_required=[],
        skills_nice_to_have=[],
        blacklisted_companies=[],
        blacklisted_sectors=[],
        blacklisted_keywords=[],
        portfolio_url=None,
    )
    defaults.update(kwargs)
    return UserProfileRecord(**defaults)


# ---------------------------------------------------------------------------
# Profile CRUD tests
# ---------------------------------------------------------------------------

class TestProfileCrud(unittest.TestCase):
    def setUp(self):
        self.tmpdir = TemporaryDirectory()
        self.db_path = bootstrap_database(Path(self.tmpdir.name) / "test.db")
        self.conn = connect_database(self.db_path)

    def tearDown(self):
        self.conn.close()
        self.tmpdir.cleanup()

    def test_get_profile_returns_none_when_absent(self):
        result = get_profile(self.conn)
        self.assertIsNone(result)

    def test_upsert_profile_creates_record(self):
        profile = upsert_profile(
            self.conn,
            onsite_zones=["Toulouse"],
            remote_level="partial",
            min_salary=40000.0,
            blacklisted_keywords=["CDD", "Stage"],
        )
        self.assertEqual(profile.onsite_zones, ["Toulouse"])
        self.assertEqual(profile.remote_level, "partial")
        self.assertEqual(profile.min_salary, 40000.0)
        self.assertEqual(profile.blacklisted_keywords, ["CDD", "Stage"])

    def test_upsert_profile_idempotent(self):
        upsert_profile(self.conn, onsite_zones=["Toulouse"], remote_level="full")
        updated = upsert_profile(self.conn, min_salary=50000.0)
        # Previous values are preserved
        self.assertEqual(updated.onsite_zones, ["Toulouse"])
        self.assertEqual(updated.remote_level, "full")
        self.assertEqual(updated.min_salary, 50000.0)

    def test_get_profile_returns_stored_record(self):
        upsert_profile(self.conn, onsite_zones=["Paris", "Toulouse"], remote_level="any")
        profile = get_profile(self.conn)
        self.assertIsNotNone(profile)
        self.assertEqual(profile.onsite_zones, ["Paris", "Toulouse"])

    def test_upsert_profile_overwrites_on_repeat(self):
        upsert_profile(self.conn, blacklisted_keywords=["foo"])
        upsert_profile(self.conn, blacklisted_keywords=["bar"])
        profile = get_profile(self.conn)
        self.assertEqual(profile.blacklisted_keywords, ["bar"])

    def test_upsert_profile_identity_fields_round_trip(self):
        """INIT-0098: identity fields persist and round-trip correctly."""
        profile = upsert_profile(
            self.conn,
            first_name="Alice",
            last_name="Dupont",
            email="alice@example.com",
            phone="+33600000000",
            address="12 rue des Lilas, Toulouse",
            linkedin_url="https://www.linkedin.com/in/alice-dupont/",
        )
        self.assertEqual(profile.first_name, "Alice")
        self.assertEqual(profile.last_name, "Dupont")
        self.assertEqual(profile.email, "alice@example.com")
        self.assertEqual(profile.phone, "+33600000000")
        self.assertEqual(profile.address, "12 rue des Lilas, Toulouse")
        self.assertEqual(profile.linkedin_url, "https://www.linkedin.com/in/alice-dupont/")

        # Re-read via get_profile to confirm DB round-trip
        fetched = get_profile(self.conn)
        self.assertIsNotNone(fetched)
        self.assertEqual(fetched.first_name, "Alice")
        self.assertEqual(fetched.last_name, "Dupont")
        self.assertEqual(fetched.email, "alice@example.com")
        self.assertEqual(fetched.phone, "+33600000000")
        self.assertEqual(fetched.address, "12 rue des Lilas, Toulouse")
        self.assertEqual(fetched.linkedin_url, "https://www.linkedin.com/in/alice-dupont/")

    def test_upsert_profile_identity_fields_partial_update_preserves_others(self):
        """INIT-0098: partial identity update preserves pre-existing fields."""
        upsert_profile(self.conn, first_name="Alice", email="alice@example.com")
        updated = upsert_profile(self.conn, last_name="Dupont")
        self.assertEqual(updated.first_name, "Alice")
        self.assertEqual(updated.email, "alice@example.com")
        self.assertEqual(updated.last_name, "Dupont")

    def test_upsert_profile_identity_fields_default_none(self):
        """INIT-0098: identity fields default to None when not provided."""
        profile = upsert_profile(self.conn, onsite_zones=["Toulouse"])
        self.assertIsNone(profile.first_name)
        self.assertIsNone(profile.last_name)
        self.assertIsNone(profile.email)
        self.assertIsNone(profile.phone)
        self.assertIsNone(profile.address)


# ---------------------------------------------------------------------------
# Geo filter tests
# ---------------------------------------------------------------------------

class TestGeoFilter(unittest.TestCase):
    def test_any_remote_level_passes_everything(self):
        profile = _make_profile(remote_level="any", onsite_zones=["Toulouse"])
        opening = _make_opening(normalized_location="London", remote_type="onsite")
        passed, reason = geo_filter(opening, profile)
        self.assertTrue(passed)
        self.assertIsNone(reason)

    def test_remote_opening_passes_when_remote_allowed(self):
        profile = _make_profile(remote_level="full", onsite_zones=["Toulouse"])
        opening = _make_opening(normalized_location="Paris", remote_type="remote")
        passed, reason = geo_filter(opening, profile)
        self.assertTrue(passed)

    def test_remote_opening_rejected_when_remote_none(self):
        profile = _make_profile(remote_level="none", onsite_zones=["Toulouse"])
        opening = _make_opening(normalized_location="Remote", remote_type="remote")
        passed, reason = geo_filter(opening, profile)
        self.assertFalse(passed)
        self.assertIn("remote", reason)

    def test_onsite_passes_matching_zone(self):
        profile = _make_profile(remote_level="partial", onsite_zones=["Toulouse"])
        opening = _make_opening(normalized_location="Toulouse, France", remote_type="onsite")
        passed, _ = geo_filter(opening, profile)
        self.assertTrue(passed)

    def test_onsite_rejected_unknown_zone(self):
        profile = _make_profile(remote_level="partial", onsite_zones=["Toulouse"])
        opening = _make_opening(normalized_location="Lyon", remote_type="onsite")
        passed, reason = geo_filter(opening, profile)
        self.assertFalse(passed)
        self.assertIn("lyon", reason.lower())

    def test_no_onsite_zones_accepts_all(self):
        profile = _make_profile(remote_level="partial", onsite_zones=[])
        opening = _make_opening(normalized_location="Lyon", remote_type="onsite")
        passed, _ = geo_filter(opening, profile)
        self.assertTrue(passed)


# ---------------------------------------------------------------------------
# Salary filter tests
# ---------------------------------------------------------------------------

class TestSalaryFilter(unittest.TestCase):
    def test_no_profile_min_passes_everything(self):
        profile = _make_profile(min_salary=None)
        opening = _make_opening(salary_max=20000.0)
        passed, _ = salary_filter(opening, profile)
        self.assertTrue(passed)

    def test_no_opening_salary_passes(self):
        profile = _make_profile(min_salary=50000.0)
        opening = _make_opening(salary_min=None, salary_max=None)
        passed, _ = salary_filter(opening, profile)
        self.assertTrue(passed)

    def test_opening_max_below_profile_min_rejected(self):
        profile = _make_profile(min_salary=50000.0)
        opening = _make_opening(salary_min=30000.0, salary_max=40000.0)
        passed, reason = salary_filter(opening, profile)
        self.assertFalse(passed)
        self.assertIn("50000", reason)

    def test_opening_max_meets_profile_min_passes(self):
        profile = _make_profile(min_salary=50000.0)
        opening = _make_opening(salary_min=45000.0, salary_max=65000.0)
        passed, _ = salary_filter(opening, profile)
        self.assertTrue(passed)


# ---------------------------------------------------------------------------
# Blacklist filter tests
# ---------------------------------------------------------------------------

class TestBlacklistFilter(unittest.TestCase):
    def test_no_blacklist_passes_everything(self):
        profile = _make_profile(blacklisted_keywords=[])
        opening = _make_opening(normalized_title="Stage développeur")
        passed, _ = blacklist_filter(opening, profile)
        self.assertTrue(passed)

    def test_blacklisted_keyword_in_title_rejected(self):
        profile = _make_profile(blacklisted_keywords=["Stage"])
        opening = _make_opening(normalized_title="Stage développeur")
        passed, reason = blacklist_filter(opening, profile)
        self.assertFalse(passed)
        self.assertIn("Stage", reason)

    def test_keyword_case_insensitive(self):
        profile = _make_profile(blacklisted_keywords=["STAGE"])
        opening = _make_opening(normalized_title="stage développeur")
        passed, _ = blacklist_filter(opening, profile)
        self.assertFalse(passed)

    def test_keyword_in_description_rejected(self):
        profile = _make_profile(blacklisted_keywords=["intern"])
        opening = _make_opening(
            normalized_title="Developer",
            description_text="This is an internship position",
        )
        passed, reason = blacklist_filter(opening, profile)
        self.assertFalse(passed)

    def test_keyword_not_present_passes(self):
        profile = _make_profile(blacklisted_keywords=["Stage", "CDD"])
        opening = _make_opening(normalized_title="CDI Senior Engineer")
        passed, _ = blacklist_filter(opening, profile)
        self.assertTrue(passed)


# ---------------------------------------------------------------------------
# Orchestrator tests
# ---------------------------------------------------------------------------

class TestQualifyOpening(unittest.TestCase):
    def test_fully_matching_opening_qualifies(self):
        profile = _make_profile(
            remote_level="any",
            onsite_zones=["Toulouse"],
            min_salary=40000.0,
            blacklisted_keywords=[],
        )
        opening = _make_opening(
            normalized_location="Toulouse",
            remote_type="onsite",
            salary_min=50000.0,
            salary_max=70000.0,
            normalized_title="Senior Developer",
        )
        result = qualify_opening(opening, profile)
        self.assertTrue(result.qualified)
        self.assertEqual(result.reasons, [])

    def test_blacklisted_opening_is_rejected(self):
        profile = _make_profile(blacklisted_keywords=["Stage"])
        opening = _make_opening(normalized_title="Stage Python")
        result = qualify_opening(opening, profile)
        self.assertFalse(result.qualified)
        self.assertTrue(len(result.reasons) > 0)

    def test_multiple_failures_collect_all_reasons(self):
        profile = _make_profile(
            remote_level="none",
            min_salary=60000.0,
        )
        opening = _make_opening(
            remote_type="remote",
            salary_max=30000.0,
        )
        result = qualify_opening(opening, profile)
        self.assertFalse(result.qualified)
        self.assertGreaterEqual(len(result.reasons), 2)


# ---------------------------------------------------------------------------
# Pipeline step test
# ---------------------------------------------------------------------------

class TestQualifyOpenings(unittest.TestCase):
    def setUp(self):
        self.tmpdir = TemporaryDirectory()
        self.db_path = bootstrap_database(Path(self.tmpdir.name) / "test.db")
        self.conn = connect_database(self.db_path)
        # Seed a company and source
        self.conn.execute(
            "INSERT INTO companies (id, name, canonical_name) VALUES (1, 'Acme', 'acme')"
        )
        self.conn.execute(
            "INSERT INTO sources_registry (id, source_name, source_type, status) VALUES (1, 'Test', 'jobboard', 'active')"
        )
        # Insert two discovered openings
        self.conn.execute(
            """
            INSERT INTO job_openings (
                id, company_id, source_id, raw_title, normalized_title,
                raw_location, normalized_location, remote_type, status
            ) VALUES
                (1, 1, 1, 'Senior Dev', 'Senior Dev', 'Toulouse', 'Toulouse', 'onsite', 'discovered'),
                (2, 1, 1, 'Stage Intern', 'Stage Intern', 'Remote', 'Remote', 'remote', 'discovered');
            """
        )
        self.conn.commit()

    def tearDown(self):
        self.conn.close()
        self.tmpdir.cleanup()

    def test_no_profile_returns_skipped(self):
        result = qualify_openings(self.conn)
        self.assertEqual(result["status"], "skipped")
        self.assertEqual(result["reason"], "no_profile")

    def test_qualify_marks_statuses(self):
        upsert_profile(
            self.conn,
            remote_level="none",
            onsite_zones=["Toulouse"],
            blacklisted_keywords=["Stage"],
        )
        result = qualify_openings(self.conn)
        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["qualified"], 1)   # Senior Dev passes
        self.assertEqual(result["rejected"], 1)    # Stage Intern fails (remote + keyword)

        statuses = {
            row[0]: row[1]
            for row in self.conn.execute("SELECT id, status FROM job_openings;").fetchall()
        }
        self.assertEqual(statuses[1], "qualified")
        self.assertEqual(statuses[2], "rejected")

    def test_dry_run_does_not_persist(self):
        upsert_profile(self.conn, blacklisted_keywords=["Stage"])
        qualify_openings(self.conn, dry_run=True)
        statuses = {
            row[0]: row[1]
            for row in self.conn.execute("SELECT id, status FROM job_openings;").fetchall()
        }
        # Status should remain 'discovered'
        self.assertEqual(statuses[1], "discovered")
        self.assertEqual(statuses[2], "discovered")


if __name__ == "__main__":
    unittest.main()
