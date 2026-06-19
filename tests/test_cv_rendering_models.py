from __future__ import annotations

import unittest
from pathlib import Path

from app.cv_rendering import (
    CVExperience,
    CVRenderOptions,
    CVRenderRequest,
    CVSkillGroup,
    StructuredCV,
)


class CVRenderingModelsTests(unittest.TestCase):
    def test_structured_cv_is_required_by_render_request(self) -> None:
        cv = StructuredCV(
            name="Jane Candidate",
            title="Operations Manager",
            contact=("jane@example.test",),
            skills=(CVSkillGroup(label="Core", skills=("Planning", "Quality")),),
            experiences=(CVExperience(title="Manager", company="Acme", bullets=("Led operations.",)),),
        )
        request = CVRenderRequest(
            structured_cv=cv,
            user_id="user-1",
            job_id="job-1",
            options=CVRenderOptions(output_dir=Path(".tmp/test-cv-rendering")),
        )

        self.assertEqual(request.structured_cv.name, "Jane Candidate")
        self.assertEqual(request.options.output_dir.name, "test-cv-rendering")


if __name__ == "__main__":
    unittest.main()
