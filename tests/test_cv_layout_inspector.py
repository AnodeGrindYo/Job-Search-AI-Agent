from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from app.cv_rendering.design_profiles import get_design_profile
from app.cv_rendering.layout_inspector import inspect_pdf_layout
from app.cv_rendering.professional_pdf_renderer import ProfessionalPDFCVRenderer
from app.cv_rendering.models import CVExperience, StructuredCV


class CVLayoutInspectorTests(unittest.TestCase):
    def test_inspects_page_count_and_extractable_text(self) -> None:
        try:
            import fitz  # noqa: F401
        except ImportError as exc:
            self.skipTest(f"PyMuPDF unavailable: {exc}")
        cv = StructuredCV(
            name="Jane Candidate",
            title="Operations Manager",
            summary="Reliable local operations profile.",
            experiences=(CVExperience(title="Manager", company="Acme", bullets=("Improved planning.",)),),
        )
        with tempfile.TemporaryDirectory() as tmp:
            output = ProfessionalPDFCVRenderer().render(cv, get_design_profile("ats_minimal"), Path(tmp))
            report = inspect_pdf_layout(output.pdf_path, cv)

        self.assertEqual(report.page_count, 1)
        self.assertTrue(report.text_extractable)
        self.assertTrue(report.ats_safe)


if __name__ == "__main__":
    unittest.main()
