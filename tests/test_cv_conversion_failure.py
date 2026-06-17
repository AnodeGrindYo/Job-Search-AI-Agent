from __future__ import annotations

import unittest

from app.profile.cv_importer import classify_cv_conversion_failure


class ClassifyCvConversionFailureTests(unittest.TestCase):
    def test_image_file_when_empty(self) -> None:
        code, message = classify_cv_conversion_failure("photo.png", empty=True)

        self.assertEqual(code, "CV_FILE_IS_IMAGE")
        self.assertIn("image", message.lower())

    def test_pdf_without_text_layer_when_empty(self) -> None:
        code, message = classify_cv_conversion_failure("scan.pdf", empty=True)

        self.assertEqual(code, "CV_FILE_NO_TEXT_LAYER")
        self.assertIn("PDF", message)

    def test_generic_empty_for_other_suffix(self) -> None:
        code, _message = classify_cv_conversion_failure("cv.txt", empty=True)

        self.assertEqual(code, "CV_FILE_CONVERSION_EMPTY")

    def test_missing_dependency_from_import_error(self) -> None:
        code, _message = classify_cv_conversion_failure(
            "cv.pdf",
            empty=False,
            error=ImportError("no module"),
        )

        self.assertEqual(code, "CV_FILE_DEPENDENCY_MISSING")

    def test_missing_dependency_from_not_installed_message(self) -> None:
        code, _message = classify_cv_conversion_failure(
            "cv.pdf",
            empty=False,
            error=RuntimeError("MarkItDown is not installed."),
        )

        self.assertEqual(code, "CV_FILE_DEPENDENCY_MISSING")

    def test_generic_failure_does_not_leak_exception_text(self) -> None:
        secret = "Traceback secret/internal/path.py line 42 boom"
        code, message = classify_cv_conversion_failure(
            "cv.docx",
            empty=False,
            error=RuntimeError(secret),
        )

        self.assertEqual(code, "CV_FILE_CONVERSION_FAILED")
        self.assertNotIn(secret, message)
        self.assertNotIn("Traceback", message)


if __name__ == "__main__":
    unittest.main()
