"""Tests for profile-neutral reporting columns (INIT-0130).

Covers:
- New generic columns present in MASTER_TRACKER_COLUMNS and TrackerRow
- _parse_intelligence_scores extracts role/location_relevance
- _infer_targeting_bucket_from_signals uses generic scores when available
- ReportMetadata serialization
- Berlin profile: no toulouse column populated, generic columns used
"""

import unittest

from app.reporting.master_tracker import (
    MASTER_TRACKER_COLUMNS,
    TrackerRow,
    ReportMetadata,
    build_report_metadata,
    _parse_intelligence_scores,
    _infer_targeting_bucket_from_signals,
)
from app.profile.target_profile import COMPATIBILITY_DEFAULT, normalize_profile


class TestGenericColumnsExist(unittest.TestCase):

    def test_role_relevance_in_columns(self):
        self.assertIn("intelligence_role_relevance_score", MASTER_TRACKER_COLUMNS)

    def test_location_relevance_in_columns(self):
        self.assertIn("intelligence_location_relevance_score", MASTER_TRACKER_COLUMNS)

    def test_toulouse_still_in_columns(self):
        # Legacy compat — must not be deleted
        self.assertIn("intelligence_toulouse_relevance_score", MASTER_TRACKER_COLUMNS)

    def test_tracker_row_has_generic_fields(self):
        r = TrackerRow()
        self.assertIsNone(r.intelligence_role_relevance_score)
        self.assertIsNone(r.intelligence_location_relevance_score)

    def test_to_dict_includes_generic_columns(self):
        r = TrackerRow(
            intelligence_role_relevance_score=0.7,
            intelligence_location_relevance_score=0.5,
        )
        d = r.to_dict()
        self.assertEqual(d["intelligence_role_relevance_score"], 0.7)
        self.assertEqual(d["intelligence_location_relevance_score"], 0.5)

    def test_to_dict_keys_match_columns(self):
        r = TrackerRow()
        d = r.to_dict()
        self.assertEqual(set(d.keys()), set(MASTER_TRACKER_COLUMNS))


class TestParseIntelligenceScoresGeneric(unittest.TestCase):

    def test_extracts_role_relevance(self):
        technical = "role_relevance=0.75; remote_friendly=0.4"
        scores = _parse_intelligence_scores(technical, None, None, None, None)
        self.assertAlmostEqual(scores["role_relevance"], 0.75)

    def test_extracts_location_relevance(self):
        local_presence = "location_relevance=0.8; toulouse_relevance=0.0"
        scores = _parse_intelligence_scores(None, None, local_presence, None, None)
        self.assertAlmostEqual(scores["location_relevance"], 0.8)

    def test_extracts_toulouse_compat(self):
        local_presence = "toulouse_relevance=0.9; france_relevance=0.6"
        scores = _parse_intelligence_scores(None, None, local_presence, None, None)
        self.assertAlmostEqual(scores["toulouse_relevance"], 0.9)

    def test_missing_returns_none(self):
        scores = _parse_intelligence_scores(None, None, None, None, None)
        self.assertIsNone(scores["role_relevance"])
        self.assertIsNone(scores["location_relevance"])

    def test_berlin_profile_no_toulouse(self):
        # Signal text produced by a Berlin profile has no toulouse_relevance
        technical = "role_relevance=0.6; remote_friendly=0.3"
        local_presence = "location_relevance=0.8"
        scores = _parse_intelligence_scores(technical, None, local_presence, None, None)
        self.assertIsNone(scores["toulouse_relevance"])
        self.assertAlmostEqual(scores["role_relevance"], 0.6)
        self.assertAlmostEqual(scores["location_relevance"], 0.8)


class TestTargetingBucketGenericPath(unittest.TestCase):

    def test_high_priority_with_generic_scores(self):
        scores = {"role_relevance": 0.8, "location_relevance": 0.5,
                  "ai_data_relevance": 0.0, "toulouse_relevance": 0.0}
        bucket = _infer_targeting_bucket_from_signals(scores, has_openings=True, has_applications=False)
        self.assertEqual(bucket, "high_priority")

    def test_medium_priority_with_generic_scores(self):
        scores = {"role_relevance": 0.25, "location_relevance": 0.0,
                  "ai_data_relevance": 0.0, "toulouse_relevance": 0.0}
        bucket = _infer_targeting_bucket_from_signals(scores, has_openings=True, has_applications=False)
        self.assertEqual(bucket, "medium_priority")

    def test_watchlist_no_openings(self):
        scores = {"role_relevance": 0.9, "location_relevance": 0.9,
                  "ai_data_relevance": 0.0, "toulouse_relevance": 0.0}
        bucket = _infer_targeting_bucket_from_signals(scores, has_openings=False, has_applications=False)
        self.assertEqual(bucket, "watchlist")

    def test_compat_path_toulouse_still_works(self):
        scores = {"role_relevance": 0.0, "location_relevance": 0.0,
                  "ai_data_relevance": 0.0, "toulouse_relevance": 0.8}
        bucket = _infer_targeting_bucket_from_signals(scores, has_openings=True, has_applications=False)
        self.assertEqual(bucket, "high_priority")

    def test_applications_always_active_pipeline(self):
        scores = {"role_relevance": 0.0, "location_relevance": 0.0,
                  "ai_data_relevance": 0.0, "toulouse_relevance": 0.0}
        bucket = _infer_targeting_bucket_from_signals(scores, has_openings=True, has_applications=True)
        self.assertEqual(bucket, "active_pipeline")


class TestReportMetadata(unittest.TestCase):

    def test_compat_default_metadata(self):
        meta = build_report_metadata(COMPATIBILITY_DEFAULT)
        self.assertTrue(meta.profile_is_compat_default)
        self.assertIn("compat", meta.profile_display_name)
        self.assertIn("toulouse", meta.profile_target_locations)

    def test_berlin_profile_metadata(self):
        p = normalize_profile({
            "display_name": "Klaus",
            "target_roles": ["software engineer"],
            "target_locations": ["berlin"],
            "target_countries": ["de"],
            "remote_policy": "no_remote",
        })
        meta = build_report_metadata(p)
        self.assertFalse(meta.profile_is_compat_default)
        self.assertEqual(meta.profile_display_name, "Klaus")
        self.assertIn("berlin", meta.profile_target_locations)
        self.assertNotIn("toulouse", meta.profile_target_locations)
        self.assertEqual(meta.profile_remote_policy, "no_remote")

    def test_none_profile_returns_compat(self):
        meta = build_report_metadata(None)
        self.assertTrue(meta.profile_is_compat_default)

    def test_to_dict_serializes_all_fields(self):
        p = normalize_profile({
            "display_name": "Test",
            "target_roles": ["developer"],
            "target_locations": ["paris"],
            "target_countries": ["fr"],
            "remote_policy": "hybrid",
        })
        meta = build_report_metadata(p)
        d = meta.to_dict()
        self.assertIn("profile_display_name", d)
        self.assertIn("profile_is_compat_default", d)
        self.assertIn("profile_target_roles", d)
        self.assertIn("profile_target_locations", d)
        self.assertIn("profile_target_countries", d)
        self.assertIn("profile_remote_policy", d)
        self.assertIn("scoring_version", d)
        self.assertIn("generated_at", d)
        self.assertIsInstance(d["profile_target_roles"], list)

    def test_scoring_version_present(self):
        meta = build_report_metadata()
        self.assertTrue(meta.scoring_version)

    def test_berlin_no_toulouse_in_serialized_locations(self):
        p = normalize_profile({
            "display_name": "Klaus",
            "target_roles": ["developer"],
            "target_locations": ["berlin"],
            "target_countries": ["de"],
            "remote_policy": "hybrid",
        })
        meta = build_report_metadata(p)
        d = meta.to_dict()
        self.assertNotIn("toulouse", d["profile_target_locations"])


if __name__ == "__main__":
    unittest.main()
