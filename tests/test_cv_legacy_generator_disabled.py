from __future__ import annotations

import inspect
import unittest

from app.cv_rendering.errors import LegacyCVGeneratorDisabledError
from app.cv_rendering.legacy import render_legacy_final_cv
from app.cv_pdf import _structured_cv_from_document, render_cv_pdf_bytes


class CVLegacyGeneratorDisabledTests(unittest.TestCase):
    def test_legacy_final_renderer_is_disabled(self) -> None:
        with self.assertRaises(LegacyCVGeneratorDisabledError):
            render_legacy_final_cv()

    def test_public_pdf_renderer_uses_structured_pipeline(self) -> None:
        source = inspect.getsource(render_cv_pdf_bytes) + inspect.getsource(_structured_cv_from_document)

        self.assertIn("StructuredCV", source)
        self.assertIn("CVRenderingPipeline", source)


if __name__ == "__main__":
    unittest.main()
