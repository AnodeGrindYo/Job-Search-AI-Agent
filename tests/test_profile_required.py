"""Tests for the profile-required gate and TargetProfile contract.

These tests verify that:
  1. require_complete_profile() blocks compat-default placeholders.
  2. normalize_profile() builds a real profile from valid onboarding data.
  3. COMPATIBILITY_DEFAULT is identifiable and not silently used as product default.
  4. Diverse non-tech/non-Toulouse profiles are representable and round-trip cleanly.
"""
import unittest

from app.profile.target_profile import (
    COMPATIBILITY_DEFAULT,
    ProfileRequiredError,
    TargetProfile,
    normalize_profile,
    require_complete_profile,
)


class TestProfileRequiredGate(unittest.TestCase):

    def test_compat_default_is_flagged(self):
        self.assertTrue(COMPATIBILITY_DEFAULT.is_compat_default)

    def test_require_complete_profile_raises_on_compat_default(self):
        with self.assertRaises(ProfileRequiredError) as ctx:
            require_complete_profile(COMPATIBILITY_DEFAULT)
        self.assertEqual(ctx.exception.error_code, "TARGET_PROFILE_REQUIRED")

    def test_require_complete_profile_passes_on_real_profile(self):
        profile = TargetProfile(
            display_name="Alice",
            target_roles=("infirmière",),
            target_locations=("bordeaux",),
            remote_policy="hybrid",
            is_compat_default=False,
        )
        require_complete_profile(profile)  # must not raise

    def test_normalize_profile_empty_returns_compat_default(self):
        result = normalize_profile(None)
        self.assertTrue(result.is_compat_default)

    def test_normalize_profile_empty_dict_returns_compat_default(self):
        result = normalize_profile({})
        self.assertTrue(result.is_compat_default)

    def test_normalize_profile_no_roles_or_locations_returns_compat_default(self):
        result = normalize_profile({"display_name": "Bob"})
        self.assertTrue(result.is_compat_default)

    def test_normalize_profile_real_data_not_compat_default(self):
        result = normalize_profile({
            "display_name": "Marie",
            "target_roles": ["aide-soignante"],
            "target_locations": ["marseille"],
            "remote_policy": "no_remote",
        })
        self.assertFalse(result.is_compat_default)
        self.assertEqual(result.display_name, "Marie")

    def test_compat_default_has_toulouse(self):
        self.assertIn("toulouse", COMPATIBILITY_DEFAULT.target_locations)

    def test_compat_default_has_tech_roles(self):
        roles = COMPATIBILITY_DEFAULT.target_roles
        self.assertTrue(any("developer" in r or "engineer" in r for r in roles))


class TestDiverseProfiles(unittest.TestCase):
    """Profiles for non-tech, non-Toulouse job seekers round-trip correctly."""

    def _make(self, roles, locations, remote="any", display_name="Test User"):
        raw = {
            "display_name": display_name,
            "target_roles": roles,
            "target_locations": locations,
            "remote_policy": remote,
        }
        return normalize_profile(raw)

    def test_restaurant_worker_profile(self):
        p = self._make(["serveur", "cuisinier"], ["paris"], "no_remote")
        self.assertFalse(p.is_compat_default)
        self.assertIn("serveur", p.target_roles)
        self.assertIn("paris", p.target_locations)
        self.assertEqual(p.remote_policy, "no_remote")
        require_complete_profile(p)  # no raise

    def test_administrative_assistant_profile(self):
        p = self._make(["assistant administratif", "secrétaire"], ["lyon"], "hybrid")
        self.assertFalse(p.is_compat_default)
        self.assertIn("lyon", p.target_locations)
        require_complete_profile(p)

    def test_healthcare_profile(self):
        p = self._make(["aide-soignant", "infirmier"], ["marseille", "bordeaux"])
        self.assertFalse(p.is_compat_default)
        self.assertIn("marseille", p.target_locations)
        require_complete_profile(p)

    def test_construction_profile(self):
        p = self._make(["maçon", "ouvrier bâtiment"], ["lille", "roubaix"])
        self.assertFalse(p.is_compat_default)
        require_complete_profile(p)

    def test_teaching_profile(self):
        p = self._make(["professeur", "enseignant"], ["grenoble"])
        self.assertFalse(p.is_compat_default)
        require_complete_profile(p)

    def test_student_job_profile(self):
        p = self._make(["job étudiant", "caissier"], ["bordeaux"])
        self.assertFalse(p.is_compat_default)
        require_complete_profile(p)

    def test_career_change_profile(self):
        p = self._make(["assistant rh", "chargé de recrutement"], ["nantes"], "hybrid")
        self.assertFalse(p.is_compat_default)
        require_complete_profile(p)

    def test_international_remote_profile(self):
        p = self._make(["software engineer"], [], "remote_only")
        # No locations is valid when remote_only; roles satisfy the profile gate
        self.assertFalse(p.is_compat_default)
        require_complete_profile(p)

    def test_legacy_toulouse_tech_explicit(self):
        """The Toulouse/tech profile still works — it must be passed explicitly."""
        p = self._make(
            ["python developer", "data engineer"],
            ["toulouse"],
            "remote_ok",
            display_name="Demo Tech User",
        )
        self.assertFalse(p.is_compat_default)
        self.assertIn("toulouse", p.target_locations)
        require_complete_profile(p)


class TestProfileDoesNotDefaultToToulouse(unittest.TestCase):
    """Profiles with no location data must not silently inherit Toulouse."""

    def test_profile_with_roles_only_not_toulouse(self):
        p = normalize_profile({
            "display_name": "Chef Martin",
            "target_roles": ["cuisinier"],
        })
        # This hits the "has at least roles" branch → is NOT compat_default
        self.assertFalse(p.is_compat_default)
        self.assertNotIn("toulouse", p.target_locations)

    def test_profile_with_locations_only_not_toulouse_default(self):
        p = normalize_profile({
            "display_name": "Alice",
            "target_locations": ["paris"],
        })
        self.assertFalse(p.is_compat_default)
        self.assertNotIn("toulouse", p.target_locations)
        self.assertIn("paris", p.target_locations)


if __name__ == "__main__":
    unittest.main()
