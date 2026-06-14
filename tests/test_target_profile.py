"""Tests for the generic TargetProfile domain (INIT-0126).

Covers:
- normalize_profile() with various input shapes
- COMPATIBILITY_DEFAULT flag and content
- location acceptability for Toulouse / Paris / Berlin / remote profiles
- role matching helpers
- profile_to_dict round-trip
"""

import unittest

from app.profile.target_profile import (
    COMPATIBILITY_DEFAULT,
    TargetProfile,
    is_location_acceptable,
    matches_excluded_role,
    matches_target_role,
    normalize_profile,
    profile_to_dict,
)


class TestCompatibilityDefault(unittest.TestCase):
    def test_is_flagged(self):
        self.assertTrue(COMPATIBILITY_DEFAULT.is_compat_default)

    def test_has_toulouse_location(self):
        self.assertIn("toulouse", COMPATIBILITY_DEFAULT.target_locations)

    def test_has_ai_roles(self):
        self.assertIn("data engineer", COMPATIBILITY_DEFAULT.target_roles)
        self.assertIn("devops", COMPATIBILITY_DEFAULT.target_roles)

    def test_has_excluded_roles(self):
        self.assertIn("sales", COMPATIBILITY_DEFAULT.excluded_roles)
        self.assertIn("rh", COMPATIBILITY_DEFAULT.excluded_roles)

    def test_display_name_signals_compat(self):
        self.assertIn("compat", COMPATIBILITY_DEFAULT.display_name)


class TestNormalizeProfile(unittest.TestCase):
    def test_none_returns_compat_default(self):
        profile = normalize_profile(None)
        self.assertTrue(profile.is_compat_default)

    def test_empty_dict_returns_compat_default(self):
        profile = normalize_profile({})
        self.assertTrue(profile.is_compat_default)

    def test_dict_without_meaningful_fields_returns_compat_default(self):
        profile = normalize_profile({"display_name": "Bob"})
        self.assertTrue(profile.is_compat_default)

    def test_lille_accountant_profile(self):
        raw = {
            "display_name": "Alice",
            "target_roles": ["comptable", "contrôleur de gestion"],
            "target_locations": ["lille", "lens"],
            "target_countries": ["fr"],
            "remote_policy": "hybrid",
        }
        profile = normalize_profile(raw)
        self.assertFalse(profile.is_compat_default)
        self.assertIn("comptable", profile.target_roles)
        self.assertIn("lille", profile.target_locations)
        self.assertEqual(profile.remote_policy, "hybrid")

    def test_berlin_onsite_developer(self):
        raw = {
            "display_name": "Klaus",
            "target_roles": ["software engineer", "backend developer"],
            "target_locations": ["berlin", "hamburg"],
            "target_countries": ["de"],
            "remote_policy": "no_remote",
        }
        profile = normalize_profile(raw)
        self.assertFalse(profile.is_compat_default)
        self.assertEqual(profile.remote_policy, "no_remote")
        self.assertIn("berlin", profile.target_locations)
        self.assertNotIn("toulouse", profile.target_locations)

    def test_global_remote_marketer(self):
        raw = {
            "display_name": "Marie",
            "target_roles": ["marketing manager", "growth hacker", "content manager"],
            "target_locations": [],
            "target_countries": [],
            "remote_policy": "remote_only",
        }
        profile = normalize_profile(raw)
        self.assertFalse(profile.is_compat_default)
        self.assertEqual(profile.remote_policy, "remote_only")
        self.assertEqual(profile.target_locations, ())

    def test_hybrid_paris_pm(self):
        raw = {
            "display_name": "Jean",
            "target_roles": ["product manager", "chef de produit"],
            "target_locations": ["paris", "la défense", "boulogne"],
            "target_countries": ["fr"],
            "remote_policy": "hybrid",
            "min_salary": 55000,
            "salary_currency": "EUR",
        }
        profile = normalize_profile(raw)
        self.assertFalse(profile.is_compat_default)
        self.assertIn("paris", profile.target_locations)
        self.assertEqual(profile.min_salary, 55000)

    def test_json_list_string_roles(self):
        raw = {
            "target_roles": '["python developer", "backend"]',
            "target_locations": ["paris"],
        }
        profile = normalize_profile(raw)
        self.assertIn("python developer", profile.target_roles)
        self.assertIn("backend", profile.target_roles)

    def test_roles_lowercased(self):
        raw = {
            "target_roles": ["Data Engineer", "ML ENGINEER"],
            "target_locations": ["paris"],
        }
        profile = normalize_profile(raw)
        self.assertIn("data engineer", profile.target_roles)
        self.assertIn("ml engineer", profile.target_roles)

    def test_remote_policy_aliases(self):
        for alias, expected in [
            ("full", "remote_only"),
            ("hybrid_or_remote", "remote_ok"),
            ("onsite", "no_remote"),
            ("partial", "hybrid"),
        ]:
            raw = {"target_roles": ["developer"], "target_locations": ["paris"], "remote_policy": alias}
            p = normalize_profile(raw)
            self.assertEqual(p.remote_policy, expected, f"alias={alias}")

    def test_unknown_remote_policy_becomes_any(self):
        raw = {"target_roles": ["developer"], "target_locations": ["paris"], "remote_policy": "banana"}
        p = normalize_profile(raw)
        self.assertEqual(p.remote_policy, "any")


class TestRoleMatching(unittest.TestCase):
    def setUp(self):
        self.profile = normalize_profile({
            "target_roles": ["data engineer", "backend"],
            "excluded_roles": ["sales", "stage", "stagiaire"],
            "target_locations": ["paris"],
        })

    def test_positive_match(self):
        self.assertTrue(matches_target_role("Senior Data Engineer", self.profile))

    def test_positive_partial_match(self):
        self.assertTrue(matches_target_role("Backend Developer Python", self.profile))

    def test_no_positive_match(self):
        self.assertFalse(matches_target_role("Marketing Manager", self.profile))

    def test_excluded_match(self):
        self.assertTrue(matches_excluded_role("Commercial / Sales", self.profile))

    def test_excluded_partial(self):
        self.assertTrue(matches_excluded_role("Stage - Développeur", self.profile))

    def test_not_excluded(self):
        self.assertFalse(matches_excluded_role("Data Engineer Senior", self.profile))


class TestLocationAcceptability(unittest.TestCase):
    """Verify location logic for Toulouse compat profile and generic profiles."""

    def test_compat_full_remote_accepted(self):
        ok, reason = is_location_acceptable("", "full", COMPATIBILITY_DEFAULT)
        self.assertTrue(ok)
        self.assertIsNone(reason)

    def test_compat_toulouse_onsite_accepted(self):
        ok, reason = is_location_acceptable("Toulouse 31000", "onsite", COMPATIBILITY_DEFAULT)
        self.assertTrue(ok)

    def test_compat_blagnac_hybrid_accepted(self):
        ok, reason = is_location_acceptable("Blagnac (31)", "hybrid", COMPATIBILITY_DEFAULT)
        self.assertTrue(ok)

    def test_compat_paris_onsite_rejected(self):
        ok, reason = is_location_acceptable("Paris 75001", "onsite", COMPATIBILITY_DEFAULT)
        self.assertFalse(ok)
        self.assertIsNotNone(reason)

    def test_lille_profile_lille_accepted(self):
        profile = normalize_profile({
            "target_roles": ["comptable"],
            "target_locations": ["lille"],
            "location_area_patterns": [r"\b(lille|roubaix|tourcoing|villeneuve[- ]d'ascq)\b"],
            "remote_policy": "hybrid",
        })
        ok, _ = is_location_acceptable("Lille métropole", "hybrid", profile)
        self.assertTrue(ok)

    def test_lille_profile_toulouse_rejected(self):
        profile = normalize_profile({
            "target_roles": ["comptable"],
            "target_locations": ["lille"],
            "location_area_patterns": [r"\b(lille|roubaix|tourcoing)\b"],
            "remote_policy": "hybrid",
        })
        ok, reason = is_location_acceptable("Toulouse 31000", "onsite", profile)
        self.assertFalse(ok)
        self.assertIn("lille", reason.lower())

    def test_no_location_constraint_accepts_all(self):
        profile = normalize_profile({
            "target_roles": ["developer"],
            "target_locations": [],
            "target_countries": ["fr"],
            "remote_policy": "remote_only",
        })
        # No area patterns — should not reject onsite jobs based on location
        ok, _ = is_location_acceptable("Lyon Part-Dieu", "onsite", profile)
        self.assertTrue(ok)

    def test_no_remote_policy_rejects_full_remote(self):
        profile = normalize_profile({
            "target_roles": ["developer"],
            "target_locations": ["berlin"],
            "remote_policy": "no_remote",
        })
        ok, reason = is_location_acceptable("", "full", profile)
        self.assertFalse(ok)
        self.assertIn("remote", reason.lower())

    def test_no_location_text_no_rejection(self):
        ok, reason = is_location_acceptable("", "onsite", COMPATIBILITY_DEFAULT)
        self.assertTrue(ok)
        self.assertIsNone(reason)


class TestProfileToDict(unittest.TestCase):
    def test_round_trip(self):
        raw = {
            "display_name": "Test User",
            "target_roles": ["developer", "engineer"],
            "excluded_roles": ["sales"],
            "required_skills": ["python", "sql"],
            "target_locations": ["paris", "lyon"],
            "target_countries": ["fr"],
            "remote_policy": "hybrid",
            "contract_types": ["cdi"],
            "min_salary": 45000.0,
            "salary_currency": "EUR",
            "preferred_languages": ["fr", "en"],
        }
        profile = normalize_profile(raw)
        d = profile_to_dict(profile)

        self.assertEqual(d["display_name"], "Test User")
        self.assertIn("developer", d["target_roles"])
        self.assertEqual(d["remote_policy"], "hybrid")
        self.assertEqual(d["min_salary"], 45000.0)
        self.assertFalse(d["is_compat_default"])

    def test_compat_default_serialises(self):
        d = profile_to_dict(COMPATIBILITY_DEFAULT)
        self.assertTrue(d["is_compat_default"])
        self.assertIn("toulouse", d["target_locations"])


if __name__ == "__main__":
    unittest.main()
