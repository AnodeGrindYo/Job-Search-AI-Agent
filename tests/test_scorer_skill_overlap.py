"""Unit tests for EVO-0070 — GitHub skill overlap scoring signal.

Tests cover:
  - strong overlap: matched skills increase score
  - zero overlap: no matched skills, score unchanged vs baseline
  - empty skills list: graceful degradation, no error
  - None user_skills: full backward compatibility (no regression)
  - rejection gate: overlap bonus is NOT applied when opening is rejected
  - score clamped to 1.0: bonus never causes score > 1.0
"""
import unittest

from app.scoring import score_job_opening
from app.scoring.scorer import _skill_overlap_score


class TestSkillOverlapHelper(unittest.TestCase):
    """Unit tests for the _skill_overlap_score helper directly."""

    def _skills(self, items):
        """Build a user_skills list from (name, score) tuples."""
        return [{"skill": name, "score": s} for name, s in items]

    def test_empty_skills_returns_zero(self):
        result = _skill_overlap_score("Python Developer Toulouse", [])
        self.assertEqual(result, 0.0)

    def test_zero_total_score_returns_zero(self):
        skills = [{"skill": "Python", "score": 0.0}]
        result = _skill_overlap_score("Python Developer", skills)
        self.assertEqual(result, 0.0)

    def test_full_overlap_returns_max_bonus(self):
        skills = self._skills([("python", 5.0), ("django", 3.0)])
        # Both skills appear in text → matched == total → bonus = 0.15
        result = _skill_overlap_score("python django developer", skills)
        self.assertAlmostEqual(result, 0.15)

    def test_partial_overlap_proportional(self):
        skills = self._skills([("python", 5.0), ("django", 5.0)])
        # Only python matches
        result = _skill_overlap_score("python backend developer", skills)
        # matched_score=5, total_score=10 → 0.5 * 0.15 = 0.075
        self.assertAlmostEqual(result, 0.075)

    def test_no_overlap_returns_zero(self):
        skills = self._skills([("rust", 4.0), ("erlang", 2.0)])
        result = _skill_overlap_score("Python Django Developer", skills)
        self.assertEqual(result, 0.0)

    def test_word_boundary_no_false_positive(self):
        # "go" should NOT match "django" (django contains "go" but not as a word)
        skills = self._skills([("go", 3.0)])
        result = _skill_overlap_score("django developer", skills)
        self.assertEqual(result, 0.0)

    def test_word_boundary_matches_standalone(self):
        # "go" should match "go developer"
        skills = self._skills([("go", 3.0)])
        result = _skill_overlap_score("go developer Toulouse", skills)
        self.assertGreater(result, 0.0)

    def test_case_insensitive_match(self):
        skills = self._skills([("Python", 5.0)])
        result = _skill_overlap_score("PYTHON DEVELOPER", skills)
        self.assertGreater(result, 0.0)

    def test_bonus_never_exceeds_max(self):
        # Even with many high-scoring skills all matching, cap at 0.15
        skills = self._skills([
            ("python", 10.0), ("django", 10.0), ("fastapi", 10.0),
        ])
        result = _skill_overlap_score("python django fastapi developer", skills)
        self.assertLessEqual(result, 0.15)


class TestScoreJobOpeningWithSkills(unittest.TestCase):
    """Integration tests for score_job_opening with user_skills parameter."""

    def _skills(self, items):
        return [{"skill": name, "score": s} for name, s in items]

    def test_no_regression_without_user_skills(self):
        """Passing user_skills=None must return the exact same result as before."""
        score_old, reasons_old, rej_old = score_job_opening("Python Developer", "Toulouse")
        score_new, reasons_new, rej_new = score_job_opening(
            "Python Developer", "Toulouse", user_skills=None
        )
        self.assertEqual(score_old, score_new)
        self.assertEqual(reasons_old, reasons_new)
        self.assertEqual(rej_old, rej_new)

    def test_no_regression_with_empty_skills(self):
        """Passing user_skills=[] must return the exact same result as before."""
        score_base, reasons_base, rej_base = score_job_opening(
            "Backend Developer", "Toulouse"
        )
        score_new, reasons_new, rej_new = score_job_opening(
            "Backend Developer", "Toulouse", user_skills=[]
        )
        self.assertEqual(score_base, score_new)
        self.assertEqual(reasons_base, reasons_new)
        self.assertEqual(rej_base, rej_new)

    def test_overlap_strong_increases_score(self):
        """Strong skill overlap (both Python and Django in title) boosts score."""
        skills = self._skills([("python", 5.0), ("django", 3.0)])
        # Use no location so base score is 0.80 (title+no_rejection) — room for bonus
        score_base, _, _ = score_job_opening("Python Django Developer", None)
        score_with, reasons, rejections = score_job_opening(
            "Python Django Developer", None, user_skills=skills
        )
        self.assertGreater(score_with, score_base)
        self.assertFalse(rejections)
        # Reason must mention the overlap
        overlap_reasons = [r for r in reasons if "GitHub skill overlap" in r]
        self.assertEqual(len(overlap_reasons), 1)

    def test_overlap_none_no_change(self):
        """Zero overlap (no matching skills) leaves score unchanged."""
        skills = self._skills([("rust", 4.0), ("erlang", 2.0)])
        score_base, reasons_base, rej_base = score_job_opening(
            "Python Developer", "Toulouse"
        )
        score_with, reasons_with, rej_with = score_job_opening(
            "Python Developer", "Toulouse", user_skills=skills
        )
        self.assertEqual(score_base, score_with)
        self.assertEqual(rej_base, rej_with)
        # No overlap reason added
        self.assertFalse(any("GitHub skill overlap" in r for r in reasons_with))

    def test_rejected_opening_no_overlap_bonus(self):
        """Rejected openings (e.g. sales role) do NOT receive the overlap bonus."""
        skills = self._skills([("python", 5.0), ("django", 3.0)])
        score_base, _, rej_base = score_job_opening("Sales Manager", "Paris")
        score_with, reasons_with, rej_with = score_job_opening(
            "Sales Manager", "Paris", user_skills=skills
        )
        # Score must not increase for rejected openings
        self.assertEqual(score_base, score_with)
        self.assertEqual(rej_base, rej_with)
        self.assertFalse(any("GitHub skill overlap" in r for r in reasons_with))

    def test_score_clamped_to_one(self):
        """The overlap bonus must never push score above 1.0."""
        skills = self._skills([("python", 100.0), ("django", 100.0)])
        score, _, _ = score_job_opening(
            "Python Django Developer", "Toulouse", user_skills=skills
        )
        self.assertLessEqual(score, 1.0)

    def test_partial_overlap_reason_count_correct(self):
        """Reason reports the correct number of matched skills."""
        skills = self._skills([("python", 5.0), ("erlang", 3.0)])
        # Only python matches in the title
        _, reasons, _ = score_job_opening(
            "Python Developer", "Toulouse", user_skills=skills
        )
        overlap_reasons = [r for r in reasons if "GitHub skill overlap" in r]
        self.assertEqual(len(overlap_reasons), 1)
        # The reason message must say "1 skill(s) matched"
        self.assertIn("1 skill(s) matched", overlap_reasons[0])


if __name__ == "__main__":
    unittest.main()
