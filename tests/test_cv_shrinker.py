from __future__ import annotations

import unittest

from app.cv_rendering.design_profiles import get_design_profile
from app.cv_rendering.models import CVExperience, CVProject, CVSkillGroup, StructuredCV
from app.cv_rendering.shrinker import shrink_structured_cv


class CVShrinkerTests(unittest.TestCase):
    def test_shrinker_preserves_identity_and_limits_secondary_content(self) -> None:
        cv = StructuredCV(
            name="Jane Candidate",
            title="Senior Consultant",
            summary="Long summary. " * 80,
            skills=tuple(CVSkillGroup(label=f"G{i}", skills=(f"S{i}",)) for i in range(5)),
            experiences=tuple(
                CVExperience(title=f"Role {i}", company="Acme", bullets=tuple(f"Bullet {j}. " * 20 for j in range(5)))
                for i in range(5)
            ),
            projects=tuple(CVProject(name=f"Project {i}", summary="Project summary. " * 20) for i in range(3)),
        )

        outcome = shrink_structured_cv(cv, get_design_profile("modern_engineering"), iteration=1)

        self.assertEqual(outcome.structured_cv.name, "Jane Candidate")
        self.assertEqual(outcome.structured_cv.title, "Senior Consultant")
        self.assertLessEqual(len(outcome.structured_cv.experiences), 3)
        self.assertEqual(outcome.design_profile.profile_id, "dense_one_page")
        self.assertTrue(outcome.report)


if __name__ == "__main__":
    unittest.main()
