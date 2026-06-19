from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from app.cv_rendering.design_profiles import get_design_profile
from app.cv_rendering.models import CVExperience, CVSkillGroup, StructuredCV
from app.cv_rendering.professional_pdf_renderer import ProfessionalPDFCVRenderer


def _cv() -> StructuredCV:
    return StructuredCV(
        name="Jane Candidate",
        title="Senior Product Engineer",
        contact=("jane@example.test", "+33000000000", "Paris"),
        summary="Builds reliable product platforms with clear delivery ownership.",
        skills=(CVSkillGroup(label="Core", skills=("Python", "FastAPI", "SQLite", "React")),),
        experiences=(
            CVExperience(
                title="Lead Engineer",
                company="Acme",
                period="2021-2026",
                bullets=("Delivered resilient APIs.", "Improved operational workflows."),
            ),
        ),
    )


class CVProfessionalPDFRendererTests(unittest.TestCase):
    def test_renderer_records_engine_and_design_in_structured_source(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            output = ProfessionalPDFCVRenderer().render(
                _cv(),
                get_design_profile("modern_engineering"),
                Path(tmp),
            )

            source = json.loads(output.source_path.read_text(encoding="utf-8"))

        self.assertEqual(output.engine, "fastjobcrawler_cv_renderer")
        self.assertEqual(source["renderer"], "fastjobcrawler_cv_renderer")
        self.assertEqual(source["design_profile"], "modern_engineering")

    def test_design_profiles_produce_distinct_structured_sources(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            renderer = ProfessionalPDFCVRenderer()
            modern = renderer.render(_cv(), get_design_profile("modern_engineering"), Path(tmp) / "modern")
            elegant = renderer.render(_cv(), get_design_profile("elegant_professional"), Path(tmp) / "elegant")

            modern_source = modern.source_path.read_text(encoding="utf-8")
            elegant_source = elegant.source_path.read_text(encoding="utf-8")

        self.assertIn("modern_engineering", modern_source)
        self.assertIn("elegant_professional", elegant_source)
        self.assertNotEqual(modern_source, elegant_source)


if __name__ == "__main__":
    unittest.main()
