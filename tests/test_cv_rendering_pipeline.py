from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from app.cv_rendering import CVExperience, CVRenderOptions, CVRenderRequest, CVRenderingPipeline, StructuredCV
from app.cv_rendering.design_profiles import get_design_profile
from app.cv_rendering.models import CVLayoutReport
from app.cv_rendering.professional_pdf_renderer import ProfessionalPDFCVRenderer


class CVRenderingPipelineTests(unittest.TestCase):
    def test_pipeline_succeeds_with_professional_renderer(self) -> None:
        cv = StructuredCV(
            name="Jane Candidate",
            title="Backend Engineer",
            summary="Builds local-first services.",
            experiences=(CVExperience(title="Engineer", company="Acme", bullets=("Built APIs.",)),),
        )
        with tempfile.TemporaryDirectory() as tmp:
            result = CVRenderingPipeline().render(
                CVRenderRequest(
                    structured_cv=cv,
                    user_id="u1",
                    job_id="j1",
                    target_role="backend engineer",
                    options=CVRenderOptions(output_dir=Path(tmp)),
                )
            )

        self.assertIn(result.status, {"success", "success_with_warnings"})
        self.assertEqual(result.engine, "fastjobcrawler_cv_renderer")
        self.assertEqual(result.layout_report.page_count, 1)

    def test_pipeline_calls_shrinker_when_pdf_exceeds_one_page(self) -> None:
        cv = StructuredCV(name="Jane Candidate", title="Backend Engineer")
        reports = [
            CVLayoutReport(2, True, 100, True, True),
            CVLayoutReport(1, True, 100, True, True),
        ]

        with tempfile.TemporaryDirectory() as tmp, patch(
            "app.cv_rendering.pipeline.inspect_pdf_layout",
            side_effect=reports,
        ):
            result = CVRenderingPipeline(renderer=ProfessionalPDFCVRenderer()).render(
                CVRenderRequest(
                    structured_cv=cv,
                    user_id="u1",
                    job_id="j1",
                    options=CVRenderOptions(output_dir=Path(tmp), force_design_profile="modern_engineering"),
                )
            )

        self.assertEqual(result.layout_report.page_count, 1)
        self.assertIn("dense_one_page", result.design_profile.profile_id)
        self.assertTrue(result.shrink_report)

    def test_pipeline_stops_after_max_iterations(self) -> None:
        cv = StructuredCV(name="Jane Candidate", title="Backend Engineer")
        with tempfile.TemporaryDirectory() as tmp, patch(
            "app.cv_rendering.pipeline.inspect_pdf_layout",
            return_value=CVLayoutReport(3, True, 100, True, True),
        ):
            with self.assertRaises(Exception):
                CVRenderingPipeline(renderer=ProfessionalPDFCVRenderer()).render(
                    CVRenderRequest(
                        structured_cv=cv,
                        user_id="u1",
                        job_id="j1",
                        options=CVRenderOptions(
                            output_dir=Path(tmp),
                            force_design_profile=get_design_profile("ats_minimal").profile_id,
                            max_shrink_iterations=1,
                        ),
                    )
                )


if __name__ == "__main__":
    unittest.main()
