from __future__ import annotations

import unittest

from app.cv_rendering.design_profiles import (
    ATS_MINIMAL,
    DESIGN_PROFILES,
    select_design_profile,
)


class CVDesignProfileTests(unittest.TestCase):
    def test_selection_is_deterministic_for_same_seed(self) -> None:
        first = select_design_profile("u1", "j1", target_role="backend engineer")
        second = select_design_profile("u1", "j1", target_role="backend engineer")

        self.assertEqual(first.profile_id, second.profile_id)

    def test_selection_varies_across_seeds(self) -> None:
        selected = {
            select_design_profile(f"user-{idx}", f"job-{idx}", target_role="backend engineer").profile_id
            for idx in range(20)
        }

        self.assertGreater(len(selected), 1)

    def test_strict_ats_uses_safe_profile(self) -> None:
        profile = select_design_profile("u1", "j1", ats_strictness="strict")

        self.assertEqual(profile.profile_id, ATS_MINIMAL)
        self.assertEqual(DESIGN_PROFILES[profile.profile_id].ats_compatibility, "high")

    def test_forced_profile_is_honored(self) -> None:
        profile = select_design_profile("u1", "j1", force_design_profile="dense_one_page")

        self.assertEqual(profile.profile_id, "dense_one_page")

    def test_all_profiles_use_fastjobcrawler_renderer_not_legacy_pdf_engine(self) -> None:
        for profile in DESIGN_PROFILES.values():
            with self.subTest(profile=profile.profile_id):
                self.assertEqual(profile.preferred_engine, "fastjobcrawler_cv_renderer")


if __name__ == "__main__":
    unittest.main()
