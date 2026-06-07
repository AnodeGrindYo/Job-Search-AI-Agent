"""Tests for the dev/test application-materials profile fixture set (INIT-0154-F).

Verifies that:
  1. the credentials file exists and is clearly marked DEV/TEST ONLY,
  2. all fixture credentials use fake/example domains and obvious fake passwords,
  3. all required professions are represented and loadable,
  4. no profile is named ``default_profile`` (or similar generic names),
  5. the legacy tech/Toulouse fixture is physically separated into its own file
     and reachable only through the explicit legacy/demo loader — never a default.
"""
from __future__ import annotations

import re
import unittest
from pathlib import Path

from tests.fixtures.dev_profiles import (
    UnknownDevTestProfileError,
    UnknownLegacyDemoProfileError,
    get_dev_test_profile,
    get_explicit_legacy_demo_profile,
    list_dev_test_profile_ids,
    load_dev_test_profiles,
)

_CREDENTIALS_PATH = Path(__file__).parent / "fixtures" / "dev_profiles" / "dev_test_credentials.md"

_FORBIDDEN_GENERIC_NAMES = frozenset(
    {"default_profile", "compatibility_default", "default", "generic_user", "user"}
)

_REQUIRED_PROFESSION_PROFILE_IDS = (
    "restaurant_service_lyon",
    "administrative_assistant_nantes",
    "healthcare_support_bordeaux",
    "construction_worker_rennes",
    "education_support_grenoble",
    "student_job_paris",
    "career_change_retail_to_admin",
    "international_remote_support",
)

_LEGACY_TECH_PROFILE_ID = "demo_tech_toulouse_profile"

_HIDDEN_DEFAULT_TERMS = ("toulouse", "ai/ml", "devops", "python developer", "data engineer")

_EXAMPLE_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.(test|com|invalid)$")
_RESERVED_DOMAINS = ("example.com", "example.test", "invalid.test")


class DevTestCredentialsFileTests(unittest.TestCase):
    """Test 1+2: the credentials file exists, is clearly marked, and is fake-only."""

    def setUp(self):
        self.text = _CREDENTIALS_PATH.read_text(encoding="utf-8")

    def test_credentials_file_exists(self):
        self.assertTrue(_CREDENTIALS_PATH.is_file())

    def test_credentials_file_is_clearly_marked_dev_test_only(self):
        upper = self.text.upper()
        for marker in ("DEV / TEST ONLY", "FAKE PASSWORDS", "NEVER USE IN PRODUCTION", "SAFE TO COMMIT"):
            self.assertIn(marker, upper, f"missing required marker: {marker!r}")

    def test_credentials_file_lists_every_profile(self):
        for profile_id in (*_REQUIRED_PROFESSION_PROFILE_IDS, _LEGACY_TECH_PROFILE_ID):
            self.assertIn(profile_id, self.text)

    def test_credentials_file_only_uses_reserved_domains(self):
        emails = re.findall(r"[\w.+-]+@[\w.-]+\.\w+", self.text)
        self.assertTrue(emails, "expected at least one email address in the credentials file")
        for email in emails:
            self.assertTrue(
                any(email.endswith(f"@{domain}") or email.endswith(f".{domain}") for domain in _RESERVED_DOMAINS),
                f"email {email!r} does not use a reserved/example domain",
            )


class DevTestProfileDatasetTests(unittest.TestCase):
    """Tests 3-5: dataset shape, profession coverage, and naming guardrails."""

    def setUp(self):
        self.profiles = load_dev_test_profiles()
        self.by_id = {profile["profile_id"]: profile for profile in self.profiles}

    def test_dataset_is_non_empty(self):
        self.assertEqual(len(self.profiles), len(_REQUIRED_PROFESSION_PROFILE_IDS))

    def test_all_required_profession_profiles_present(self):
        for profile_id in _REQUIRED_PROFESSION_PROFILE_IDS:
            self.assertIn(profile_id, self.by_id, f"missing required profile: {profile_id}")

    def test_legacy_tech_profile_is_absent_from_main_dataset(self):
        """The legacy fixture lives in its own file — it must never surface here."""
        self.assertNotIn(_LEGACY_TECH_PROFILE_ID, self.by_id)
        self.assertNotIn(_LEGACY_TECH_PROFILE_ID, list_dev_test_profile_ids())
        with self.assertRaises(UnknownDevTestProfileError):
            get_dev_test_profile(_LEGACY_TECH_PROFILE_ID)

    def test_no_profile_uses_a_forbidden_generic_name(self):
        for profile in self.profiles:
            normalized = profile["profile_id"].strip().lower()
            self.assertNotIn(normalized, _FORBIDDEN_GENERIC_NAMES)
            self.assertNotIn(normalized, {"default_profile"})

    def test_profile_ids_are_unique(self):
        ids = [profile["profile_id"] for profile in self.profiles]
        self.assertEqual(len(ids), len(set(ids)))

    def test_each_profile_has_fake_credentials(self):
        for profile in self.profiles:
            email = profile["email"]
            password = profile["password"]
            self.assertTrue(
                any(email.endswith(f"@{domain}") for domain in _RESERVED_DOMAINS),
                f"{profile['profile_id']}: email {email!r} is not on a reserved domain",
            )
            self.assertTrue(
                password.startswith("TestOnly!"),
                f"{profile['profile_id']}: password does not look like an obvious test password",
            )

    def test_each_profile_has_required_dataset_fields(self):
        required_top_level = (
            "profile_id", "email", "password", "display_name",
            "target_profile", "candidate_profile", "evidence_items",
            "sample_job_offer", "expected_behavior_notes",
        )
        required_candidate_fields = (
            "headline", "summary", "skills", "experiences",
            "education_entries", "languages", "constraints",
            "availability", "mobility",
        )
        for profile in self.profiles:
            for field in required_top_level:
                self.assertIn(field, profile, f"{profile['profile_id']}: missing field {field!r}")
            for field in required_candidate_fields:
                self.assertIn(
                    field,
                    profile["candidate_profile"],
                    f"{profile['profile_id']}: candidate_profile missing field {field!r}",
                )
            self.assertTrue(profile["evidence_items"], f"{profile['profile_id']}: no evidence_items")
            self.assertTrue(profile["sample_job_offer"].get("title"))
            self.assertTrue(profile["expected_behavior_notes"])

    def test_get_dev_test_profile_returns_a_known_profile(self):
        profile = get_dev_test_profile("restaurant_service_lyon")
        self.assertEqual(profile["profile_id"], "restaurant_service_lyon")
        self.assertEqual(profile["display_name"], "Test Profile — Restaurant Service (Lyon)")

    def test_get_dev_test_profile_raises_on_unknown_id(self):
        with self.assertRaises(UnknownDevTestProfileError):
            get_dev_test_profile("does-not-exist")

    def test_loader_returns_independent_copies(self):
        first = get_dev_test_profile("restaurant_service_lyon")
        first["display_name"] = "mutated"
        second = get_dev_test_profile("restaurant_service_lyon")
        self.assertNotEqual(second["display_name"], "mutated")

    def test_list_dev_test_profile_ids_matches_loaded_profiles(self):
        self.assertEqual(set(list_dev_test_profile_ids()), set(self.by_id))


class LegacyDemoProfileIsPhysicallySeparatedTests(unittest.TestCase):
    """Test 5 in depth: the Toulouse/tech fixture lives in its own file and is

    reachable *only* through the explicit legacy/demo loader — not merely
    "marked" opt-in inside the shared dataset, but physically absent from it.
    """

    def setUp(self):
        self.profiles = load_dev_test_profiles()
        self.legacy = get_explicit_legacy_demo_profile(_LEGACY_TECH_PROFILE_ID)

    def test_legacy_profile_is_marked_as_explicit_opt_in(self):
        self.assertTrue(self.legacy.get("_explicit_opt_in_only"))
        self.assertIn("explicit", self.legacy.get("_note", "").lower())
        self.assertEqual(self.legacy["profile_id"], _LEGACY_TECH_PROFILE_ID)

    def test_legacy_profile_is_absent_from_the_main_dataset(self):
        ids = [profile["profile_id"] for profile in self.profiles]
        self.assertNotIn(_LEGACY_TECH_PROFILE_ID, ids)
        self.assertNotIn(_LEGACY_TECH_PROFILE_ID, list_dev_test_profile_ids())

    def test_get_dev_test_profile_does_not_reach_the_legacy_profile(self):
        with self.assertRaises(UnknownDevTestProfileError):
            get_dev_test_profile(_LEGACY_TECH_PROFILE_ID)

    def test_demo_tech_profile_is_never_returned_as_a_default(self):
        """A 'just give me a profile to test with' lookup must not silently land on it."""
        self.assertEqual(len(self.profiles), len(_REQUIRED_PROFESSION_PROFILE_IDS))
        # Simulate the kind of "pick any profile" helper a careless caller might write,
        # and prove it cannot reach the legacy fixture without naming it explicitly.
        for profile in load_dev_test_profiles():
            self.assertNotEqual(profile["profile_id"], _LEGACY_TECH_PROFILE_ID)

    def test_explicit_legacy_loader_returns_independent_copies(self):
        first = get_explicit_legacy_demo_profile(_LEGACY_TECH_PROFILE_ID)
        first["display_name"] = "mutated"
        second = get_explicit_legacy_demo_profile(_LEGACY_TECH_PROFILE_ID)
        self.assertNotEqual(second["display_name"], "mutated")

    def test_explicit_legacy_loader_raises_on_unknown_id(self):
        with self.assertRaises(UnknownLegacyDemoProfileError):
            get_explicit_legacy_demo_profile("does-not-exist")

    def test_only_explicit_legacy_loader_carries_hidden_default_vocabulary(self):
        # Every profile in the horizontal dataset must be free of hidden defaults...
        for profile in self.profiles:
            haystack = " ".join(
                [
                    profile["display_name"],
                    profile["candidate_profile"]["headline"],
                    profile["candidate_profile"]["summary"],
                    " ".join(profile["candidate_profile"]["skills"]),
                    " ".join(profile["target_profile"]["target_locations"]),
                    " ".join(profile["target_profile"]["target_roles"]),
                ]
            ).lower()
            hits = [term for term in _HIDDEN_DEFAULT_TERMS if term in haystack]
            self.assertEqual(
                hits, [],
                f"{profile['profile_id']} unexpectedly carries hidden-default vocabulary: {hits}",
            )
        # ...while the legacy fixture, reached only by explicit id, still does
        # carry it on purpose (that's the whole point of keeping it around).
        legacy_haystack = " ".join(
            [
                self.legacy["display_name"],
                self.legacy["candidate_profile"]["headline"],
                self.legacy["candidate_profile"]["summary"],
                " ".join(self.legacy["candidate_profile"]["skills"]),
                " ".join(self.legacy["target_profile"]["target_locations"]),
                " ".join(self.legacy["target_profile"]["target_roles"]),
            ]
        ).lower()
        legacy_hits = [term for term in _HIDDEN_DEFAULT_TERMS if term in legacy_haystack]
        self.assertTrue(legacy_hits, "legacy demo profile should carry its expected tech/Toulouse vocabulary")


if __name__ == "__main__":
    unittest.main()
