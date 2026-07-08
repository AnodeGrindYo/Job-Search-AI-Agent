"""Tests for profile-driven scoring (INIT-0127).

Proves that score_job_opening() with an explicit TargetProfile:
- uses the profile's roles instead of hardcoded AI/Data patterns
- uses the profile's location instead of hardcoded Toulouse
- does NOT hardcode Toulouse or AI/Data when a real profile is given
"""

import unittest

from app.profile.target_profile import COMPATIBILITY_DEFAULT, normalize_profile
from app.scoring import score_job_opening


def _profile(**kwargs):
    base = {"target_roles": ["developer"], "target_locations": ["paris"]}
    base.update(kwargs)
    return normalize_profile(base)


class TestCompatDefaultPreservesExistingBehaviour(unittest.TestCase):
    """No profile = same as before. Belt-and-suspenders check."""

    def test_toulouse_python_accepted(self):
        score, reasons, rejections = score_job_opening(
            "Python Developer", "Toulouse", profile=COMPATIBILITY_DEFAULT
        )
        self.assertGreaterEqual(score, 0.5)
        self.assertFalse(rejections)

    def test_paris_onsite_rejected_compat(self):
        score, _, rejections = score_job_opening(
            "Backend Developer", "Paris", profile=COMPATIBILITY_DEFAULT
        )
        self.assertIn("Onsite/hybrid outside target area: toulouse", rejections)


class TestProfileDrivenRoleMatching(unittest.TestCase):
    def test_target_role_matched(self):
        p = _profile(target_roles=["comptable", "contrôleur de gestion"])
        score, reasons, rejections = score_job_opening("Comptable Senior", "Lille", profile=p)
        self.assertTrue(any("comptable" in r.lower() for r in reasons), reasons)

    def test_excluded_role_rejected(self):
        p = _profile(
            target_roles=["developer"],
            excluded_roles=["commercial", "sales"],
            target_locations=["paris"],
        )
        score, _, rejections = score_job_opening("Commercial / Sales Manager", "Paris", profile=p)
        self.assertTrue(any("commercial" in r.lower() or "sales" in r.lower() for r in rejections), rejections)
        self.assertLess(score, 0.5)

    def test_ai_role_not_positive_for_accountant_profile(self):
        p = _profile(
            target_roles=["comptable"],
            target_locations=["lyon"],
        )
        score, reasons, rejections = score_job_opening("Data Engineer AI", "Lyon", profile=p)
        # "Data Engineer" should NOT give a positive title hit for an accountant profile
        self.assertFalse(any("data engineer" in r.lower() for r in reasons), reasons)

    def test_non_tech_role_not_excluded_for_accountant_profile(self):
        p = _profile(
            target_roles=["comptable", "finance"],
            excluded_roles=[],
            target_locations=["lille"],
        )
        _, _, rejections = score_job_opening("Responsable Finance", "Lille", profile=p)
        # Finance should NOT be rejected for this profile (no excluded_roles)
        self.assertFalse(rejections, rejections)


class TestProfileDrivenGeography(unittest.TestCase):
    def test_target_city_onsite_accepted(self):
        p = normalize_profile({
            "target_roles": ["developer"],
            "target_locations": ["lille"],
            "location_area_patterns": [r"\b(lille|roubaix|tourcoing)\b"],
            "remote_policy": "hybrid",
        })
        score, _, rejections = score_job_opening("Python Developer", "Lille", profile=p)
        self.assertFalse([r for r in rejections if "location" in r.lower() or "onsite" in r.lower()], rejections)
        self.assertGreaterEqual(score, 0.45)

    def test_toulouse_onsite_rejected_for_paris_profile(self):
        p = normalize_profile({
            "target_roles": ["developer"],
            "target_locations": ["paris"],
            "location_area_patterns": [r"\b(paris|boulogne|neuilly|la d[eé]fense)\b"],
            "remote_policy": "hybrid",
        })
        score, _, rejections = score_job_opening("Backend Developer", "Toulouse", profile=p)
        self.assertTrue(len(rejections) > 0, "Should reject Toulouse for Paris profile")
        self.assertLess(score, 0.5)

    def test_toulouse_not_hardcoded_positive_for_berlin_profile(self):
        p = normalize_profile({
            "target_roles": ["software engineer"],
            "target_locations": ["berlin"],
            "location_area_patterns": [r"\b(berlin|munich|hamburg)\b"],
            "remote_policy": "no_remote",
        })
        score, reasons, _ = score_job_opening("Software Engineer", "Toulouse", profile=p)
        self.assertFalse(any("toulouse" in r.lower() for r in reasons), reasons)

    def test_full_remote_accepted_for_any_profile(self):
        for city in ["lille", "berlin", "miami", "paris"]:
            p = normalize_profile({
                "target_roles": ["developer"],
                "target_locations": [city],
                "remote_policy": "remote_ok",
            })
            score, _, rejections = score_job_opening(
                "Python Developer", "Full Remote", profile=p
            )
            self.assertFalse(
                any("location" in r.lower() or "onsite" in r.lower() for r in rejections),
                f"city={city} rejections={rejections}",
            )

    def test_no_remote_policy_rejects_remote_job(self):
        p = normalize_profile({
            "target_roles": ["developer"],
            "target_locations": ["berlin"],
            "remote_policy": "no_remote",
        })
        _, _, rejections = score_job_opening(
            "Python Developer", "Full Remote", profile=p
        )
        self.assertTrue(any("remote" in r.lower() for r in rejections), rejections)

    def test_no_location_constraint_accepts_any_city(self):
        p = normalize_profile({
            "target_roles": ["developer"],
            "target_locations": [],
            "remote_policy": "remote_only",
        })
        # No area patterns → should not reject based on city
        _, _, rejections = score_job_opening("Python Developer", "Lyon", profile=p)
        self.assertFalse(
            any("onsite" in r.lower() or "location" in r.lower() for r in rejections),
            rejections,
        )


class TestProfileDrivenScoreValues(unittest.TestCase):
    def test_role_and_location_hit_gives_high_score(self):
        p = normalize_profile({
            "target_roles": ["comptable"],
            "target_locations": ["lille"],
            "location_area_patterns": [r"\b(lille)\b"],
            "remote_policy": "hybrid",
        })
        score, _, rejections = score_job_opening("Comptable Senior", "Lille CDI", profile=p)
        self.assertFalse(rejections, rejections)
        self.assertGreaterEqual(score, 0.9)

    def test_no_role_no_location_gives_base_score(self):
        p = normalize_profile({
            "target_roles": ["comptable"],
            "target_locations": [],
            "remote_policy": "any",
        })
        score, _, rejections = score_job_opening("Ingénieur XYZ", "Unknown city", profile=p)
        # No rejection (no area constraints), no role hit → base score
        self.assertFalse(rejections, rejections)
        self.assertAlmostEqual(score, 0.45, places=2)

    def test_exclusion_caps_score(self):
        p = _profile(
            target_roles=["developer"],
            excluded_roles=["sales"],
            target_locations=["paris"],
        )
        score, _, _ = score_job_opening("Sales Manager Python", "Paris", profile=p)
        self.assertLess(score, 0.5)

    def test_weight_overrides_applied(self):
        p = normalize_profile({
            "target_roles": ["developer"],
            "target_locations": ["paris"],
            "location_area_patterns": [r"\b(paris)\b"],
            "remote_policy": "hybrid",
            "weight_title_match": 0.5,
            "weight_location_match": 0.1,
        })
        score, _, rejections = score_job_opening("Developer", "Paris", profile=p)
        self.assertFalse(rejections)
        # 0.45 + 0.5 + 0.1 = 1.05 → clamped to 1.0
        self.assertEqual(score, 1.0)


if __name__ == "__main__":
    unittest.main()
