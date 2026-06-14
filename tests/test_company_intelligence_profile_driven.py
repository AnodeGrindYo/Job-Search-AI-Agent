"""Tests for profile-driven company intelligence (INIT-0128).

Covers compute_role_relevance(), compute_location_relevance(),
infer_targeting_bucket() profile path, build_inclusion_reason() profile path.
At least two non-Toulouse profiles are tested as required by INIT-0128 AC.
"""

import unittest

from app.profile.target_profile import COMPATIBILITY_DEFAULT, normalize_profile
from app.enrichment.company_intelligence import (
    compute_role_relevance,
    compute_location_relevance,
    infer_targeting_bucket,
    build_inclusion_reason,
)


def _p(**kwargs):
    base = {"target_roles": ["developer"], "target_locations": ["paris"]}
    base.update(kwargs)
    return normalize_profile(base)


# ---------------------------------------------------------------------------
# compute_role_relevance
# ---------------------------------------------------------------------------

class TestComputeRoleRelevance(unittest.TestCase):

    def test_matching_role_in_titles(self):
        p = _p(target_roles=["comptable", "finance"], required_skills=[])
        score = compute_role_relevance(
            ["Comptable Senior CDI", "Analyste Finance"],
            [None, None], None, None, p,
        )
        self.assertGreater(score, 0.0)

    def test_no_match_returns_zero(self):
        p = _p(target_roles=["comptable"], required_skills=[])
        score = compute_role_relevance(
            ["Data Engineer", "ML Engineer"],
            [None, None], None, None, p,
        )
        self.assertEqual(score, 0.0)

    def test_ai_titles_not_relevant_for_accountant_profile(self):
        p = normalize_profile({
            "target_roles": ["comptable", "contrôleur de gestion"],
            "required_skills": ["excel", "sage"],
            "target_locations": ["lille"],
        })
        score = compute_role_relevance(
            ["Data Engineer AI", "Machine Learning Engineer"],
            ["Paris", "Lyon"], "tech", None, p,
        )
        self.assertEqual(score, 0.0, "AI titles should not match accountant profile")

    def test_skill_match_contributes(self):
        p = normalize_profile({
            "target_roles": [],
            "required_skills": ["python", "fastapi"],
            "target_locations": ["paris"],
        })
        score = compute_role_relevance(
            ["Python Backend Developer"],
            [None], None, None, p,
        )
        self.assertGreater(score, 0.0)

    def test_empty_titles_returns_zero(self):
        p = _p(target_roles=["developer"])
        score = compute_role_relevance([], [], None, None, p)
        self.assertEqual(score, 0.0)

    def test_no_role_constraint_returns_zero(self):
        p = normalize_profile({
            "target_roles": [],
            "required_skills": [],
            "target_locations": ["berlin"],
        })
        score = compute_role_relevance(
            ["Software Engineer"], [None], None, None, p,
        )
        self.assertEqual(score, 0.0)

    def test_sector_contributes_to_score(self):
        p = normalize_profile({
            "target_roles": ["data engineer"],
            "required_skills": [],
            "target_locations": ["paris"],
        })
        score = compute_role_relevance(
            ["Software Engineer"],  # no title match
            [None], "data engineering services", None, p,
        )
        self.assertGreater(score, 0.0, "sector text should contribute")


# ---------------------------------------------------------------------------
# compute_location_relevance
# ---------------------------------------------------------------------------

class TestComputeLocationRelevance(unittest.TestCase):

    def test_hq_in_target_city(self):
        p = normalize_profile({
            "target_roles": ["developer"],
            "target_locations": ["berlin"],
            "location_area_patterns": [r"\b(berlin|potsdam)\b"],
            "remote_policy": "hybrid",
        })
        score = compute_location_relevance("Berlin", ["Berlin Mitte"], p)
        self.assertGreaterEqual(score, 0.8)

    def test_non_matching_city_returns_zero(self):
        p = normalize_profile({
            "target_roles": ["developer"],
            "target_locations": ["lille"],
            "location_area_patterns": [r"\b(lille|roubaix)\b"],
            "remote_policy": "hybrid",
        })
        score = compute_location_relevance("Toulouse", ["Toulouse 31000"], p)
        self.assertEqual(score, 0.0)

    def test_toulouse_not_relevant_for_berlin_profile(self):
        p = normalize_profile({
            "target_roles": ["developer"],
            "target_locations": ["berlin"],
            "location_area_patterns": [r"\b(berlin)\b"],
            "remote_policy": "no_remote",
        })
        score = compute_location_relevance("Toulouse", ["Labège 31400"], p)
        self.assertEqual(score, 0.0)

    def test_remote_mention_gives_partial_score_for_remote_ok_profile(self):
        p = normalize_profile({
            "target_roles": ["developer"],
            "target_locations": ["paris"],
            "remote_policy": "remote_ok",
        })
        score = compute_location_relevance(None, ["télétravail possible"], p)
        self.assertGreater(score, 0.0)

    def test_remote_mention_ignored_for_no_remote_profile(self):
        p = normalize_profile({
            "target_roles": ["developer"],
            "target_locations": ["berlin"],
            "location_area_patterns": [r"\b(berlin)\b"],
            "remote_policy": "no_remote",
        })
        score = compute_location_relevance(None, ["full remote"], p)
        self.assertEqual(score, 0.0)

    def test_no_location_constraint_returns_zero_not_penalty(self):
        p = normalize_profile({
            "target_roles": ["developer"],
            "target_locations": [],
            "remote_policy": "any",
        })
        score = compute_location_relevance("Tokyo", ["Tokyo"], p)
        self.assertEqual(score, 0.0, "No constraint → neutral, not a penalty")


# ---------------------------------------------------------------------------
# infer_targeting_bucket — profile-driven path
# ---------------------------------------------------------------------------

class TestInferTargetingBucketProfileDriven(unittest.TestCase):

    def test_high_priority_with_role_and_live_openings(self):
        bucket = infer_targeting_bucket(
            openings_count=3, applications_count=0,
            ai_data_relevance=0.0, remote_friendly=0.0,
            toulouse_relevance=0.0, has_live_openings=True,
            role_relevance=0.8, location_relevance=0.5,
        )
        self.assertEqual(bucket, "high_priority")

    def test_medium_priority_with_moderate_role(self):
        bucket = infer_targeting_bucket(
            openings_count=2, applications_count=0,
            ai_data_relevance=0.0, remote_friendly=0.0,
            toulouse_relevance=0.0, has_live_openings=False,
            role_relevance=0.4, location_relevance=0.0,
        )
        self.assertEqual(bucket, "medium_priority")

    def test_watchlist_with_no_openings(self):
        bucket = infer_targeting_bucket(
            openings_count=0, applications_count=0,
            ai_data_relevance=0.0, remote_friendly=0.0,
            toulouse_relevance=0.0, has_live_openings=False,
            role_relevance=0.9, location_relevance=0.9,
        )
        self.assertEqual(bucket, "watchlist")

    def test_compat_path_still_works(self):
        # No profile scores → compat path uses toulouse + ai_data
        bucket = infer_targeting_bucket(
            openings_count=3, applications_count=0,
            ai_data_relevance=0.5, remote_friendly=0.3,
            toulouse_relevance=0.8, has_live_openings=True,
        )
        self.assertEqual(bucket, "high_priority")


# ---------------------------------------------------------------------------
# build_inclusion_reason — profile-driven path
# ---------------------------------------------------------------------------

class TestBuildInclusionReasonProfileDriven(unittest.TestCase):

    def test_role_relevance_in_reason(self):
        reason = build_inclusion_reason(
            openings_count=2, applications_count=0,
            ai_data_relevance=0.0, toulouse_relevance=0.0,
            remote_friendly=0.0, company_inclusion_reason=None,
            role_relevance=0.7, location_relevance=0.0,
            profile_display_name="Alice",
        )
        self.assertIn("role match", reason)
        self.assertIn("Alice", reason)

    def test_location_relevance_in_reason(self):
        reason = build_inclusion_reason(
            openings_count=1, applications_count=0,
            ai_data_relevance=0.0, toulouse_relevance=0.0,
            remote_friendly=0.0, company_inclusion_reason=None,
            role_relevance=0.0, location_relevance=0.8,
        )
        self.assertIn("location match", reason)

    def test_compat_path_toulouse_label(self):
        reason = build_inclusion_reason(
            openings_count=2, applications_count=0,
            ai_data_relevance=0.0, toulouse_relevance=0.8,
            remote_friendly=0.0, company_inclusion_reason=None,
        )
        self.assertIn("Toulouse", reason)

    def test_compat_path_ai_label(self):
        reason = build_inclusion_reason(
            openings_count=2, applications_count=0,
            ai_data_relevance=0.5, toulouse_relevance=0.0,
            remote_friendly=0.0, company_inclusion_reason=None,
        )
        self.assertIn("AI/data", reason)

    def test_compat_profile_name_omitted_from_reason(self):
        reason = build_inclusion_reason(
            openings_count=1, applications_count=0,
            ai_data_relevance=0.0, toulouse_relevance=0.0,
            remote_friendly=0.0, company_inclusion_reason=None,
            role_relevance=0.5, location_relevance=0.0,
            profile_display_name="[compat-default]",
        )
        self.assertNotIn("[compat-default]", reason)


if __name__ == "__main__":
    unittest.main()
