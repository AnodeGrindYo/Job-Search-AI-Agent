from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from app.cv_rendering.design_profiles import get_design_profile
from app.cv_rendering.errors import RenderCVUnavailableError
from app.cv_rendering.models import CVExperience, CVSkillGroup, StructuredCV
from app.cv_rendering.rendercv_adapter import RenderCVAdapter, to_rendercv_yaml


def _cv() -> StructuredCV:
    return StructuredCV(
        name="Jane Candidate",
        title="Backend Engineer",
        contact=("jane@example.test", "+33000000000"),
        summary="Builds reliable APIs.",
        skills=(CVSkillGroup(label="Core", skills=("Python", "FastAPI")),),
        experiences=(CVExperience(title="Engineer", company="Acme", period="2020", bullets=("Built APIs.",)),),
    )


class CVRenderCVAdapterTests(unittest.TestCase):
    def test_converts_structured_cv_to_rendercv_yaml(self) -> None:
        yaml = to_rendercv_yaml(_cv(), get_design_profile("ats_minimal"))

        self.assertIn('name: "Jane Candidate"', yaml)
        self.assertIn('position: "Engineer"', yaml)
        self.assertIn('theme: "classic"', yaml)

    def test_unavailable_rendercv_raises_clear_error(self) -> None:
        with tempfile.TemporaryDirectory() as tmp, patch.object(RenderCVAdapter, "is_available", return_value=False):
            with self.assertRaises(RenderCVUnavailableError):
                RenderCVAdapter().render(_cv(), get_design_profile("ats_minimal"), Path(tmp))


if __name__ == "__main__":
    unittest.main()
