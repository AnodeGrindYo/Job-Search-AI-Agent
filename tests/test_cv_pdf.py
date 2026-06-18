"""Tests for persisted CV document PDF rendering."""

from __future__ import annotations

import unittest
from unittest.mock import patch

from app.cv_pdf import _visible_highlights, cv_pdf_filename, render_cv_pdf_bytes
from app.db.persistence.cv_documents import CVDocumentRecord


def _document(*, template: str = "modern", language: str = "fr") -> CVDocumentRecord:
    return CVDocumentRecord(
        id=42,
        opening_id=7,
        template=template,
        language=language,
        profile_snapshot={"headline": "Senior Engineer"},
        opening_snapshot={
            "raw_title": "Ingénieur IA / Python",
            "normalized_title": "Senior Python Engineer",
        },
        content={
            "headline": "Senior Python Engineer",
            "summary": "Builds local-first automation platforms and APIs.",
            "target_role": "Senior Python Engineer",
            "skills": ["Python", "FastAPI", "SQLite", "React"],
            "experiences": [
                {
                    "title": "Lead Engineer",
                    "company": "Acme",
                    "raw_notes": "Delivered Python API automation.",
                }
            ],
            "education_entries": [
                {
                    "degree": "Engineering degree",
                    "school": "INSA",
                    "year": "2018",
                }
            ],
            "languages": [{"name": "French", "level": "Native"}],
            "certifications": [{"name": "Cloud Architect", "issuer": "Example"}],
            "projects": [
                {
                    "name": "FastJobCrawler",
                    "raw_notes": "Local-first LLM workflow for job prospecting.",
                }
            ],
            "highlights": ["ATS matched keywords: Python, FastAPI"],
            "ats": {
                "score": 92.5,
                "keywords": ["python", "fastapi", "sqlite"],
                "missing_keywords": ["docker"],
            },
        },
        ats_score=92.5,
        ats_keywords=["python", "fastapi", "sqlite"],
        ats_missing_keywords=["docker"],
        generation_notes={"llm_used": False},
        status="generated",
        created_at="2026-04-17 20:00:00",
        updated_at="2026-04-17 20:00:00",
    )


class CVPdfRenderingTests(unittest.TestCase):
    def test_render_cv_pdf_returns_pdf_bytes(self) -> None:
        pdf_bytes = render_cv_pdf_bytes(_document())

        self.assertTrue(pdf_bytes.startswith(b"%PDF-"))
        self.assertGreater(len(pdf_bytes), 1000)

    def test_render_supports_all_templates_and_languages(self) -> None:
        for template in ("modern", "classic", "minimal"):
            for language in ("fr", "en", "es"):
                with self.subTest(template=template, language=language):
                    pdf_bytes = render_cv_pdf_bytes(
                        _document(template=template, language=language),
                    )
                    self.assertTrue(pdf_bytes.startswith(b"%PDF-"))
                    self.assertGreater(len(pdf_bytes), 900)

    def test_render_core_font_fallback_handles_accents(self) -> None:
        with patch("app.llm.letter_pdf._register_fonts", return_value="Helvetica"):
            pdf_bytes = render_cv_pdf_bytes(_document(language="es"))

        self.assertTrue(pdf_bytes.startswith(b"%PDF-"))
        self.assertGreater(len(pdf_bytes), 700)

    def test_filename_is_header_safe(self) -> None:
        filename = cv_pdf_filename(_document())

        self.assertTrue(filename.endswith(".pdf"))
        self.assertNotIn(" ", filename)
        self.assertNotIn("/", filename)
        self.assertIn("cv-42-modern-fr", filename)

    def test_reference_preview_skips_ats_section(self) -> None:
        base = _document()
        content = dict(base.content)
        content.pop("ats", None)
        document = CVDocumentRecord(
            id=0,
            opening_id=0,
            template=base.template,
            language=base.language,
            profile_snapshot=base.profile_snapshot,
            opening_snapshot={},
            content=content,
            ats_score=0.0,
            ats_keywords=[],
            ats_missing_keywords=[],
            generation_notes={"preview_kind": "reference_profile", "llm_used": False},
            status="preview",
            created_at=base.created_at,
            updated_at=base.updated_at,
            user_id=base.user_id,
        )

        pdf_bytes = render_cv_pdf_bytes(document)

        self.assertTrue(pdf_bytes.startswith(b"%PDF-"))
        self.assertGreater(len(pdf_bytes), 700)

    def test_internal_highlights_are_not_candidate_visible(self) -> None:
        highlights = _visible_highlights(
            [
                "ATS matched keywords: Python, FastAPI",
                "Template: modern",
                "Skill pack: combined_v1",
                "Impact produit et automatisation",
            ]
        )

        self.assertEqual(highlights, ["Impact produit et automatisation"])


if __name__ == "__main__":
    unittest.main()
