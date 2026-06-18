"""Tests for app.llm.letter_pdf — Markdown-to-PDF letter conversion."""

from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from app.llm.letter_pdf import (
    _parse_letter_md,
    convert_letters_dir,
    render_letter_pdf,
)


_SAMPLE_FR = """\
# Candidature — Airbus Toulouse — Ingénieur IA

## Lettre de motivation

Madame, Monsieur,

Je me permets de vous contacter au sujet du poste d'Ingénieur IA.

Cordialement,
Jean Dupont

---

## Email de candidature

Objet: Candidature — Ingénieur IA — Airbus Toulouse

Bonjour, je souhaite postuler.
"""

_SAMPLE_EN = """\
# Application — NVIDIA — Senior AI Engineer

## Cover Letter

Dear Hiring Manager,

I am writing to express my **strong interest** in the position.

Best regards,
Jean Dupont

---

## Application Email

Subject: Application — Senior AI Engineer

Dear Hiring Team, I would like to apply.
"""


class TestParseLetterMd(unittest.TestCase):
    """Tests for the Markdown structure parser."""

    def test_parses_french_letter(self):
        result = _parse_letter_md(_SAMPLE_FR)
        self.assertEqual(result["title"], "Candidature — Airbus Toulouse — Ingénieur IA")
        self.assertEqual(len(result["sections"]), 2)
        self.assertEqual(result["sections"][0]["heading"], "Lettre de motivation")
        self.assertIn("Ingénieur IA", result["sections"][0]["body"])
        self.assertEqual(result["sections"][1]["heading"], "Email de candidature")

    def test_parses_english_letter(self):
        result = _parse_letter_md(_SAMPLE_EN)
        self.assertEqual(result["title"], "Application — NVIDIA — Senior AI Engineer")
        self.assertEqual(len(result["sections"]), 2)
        self.assertEqual(result["sections"][0]["heading"], "Cover Letter")
        self.assertEqual(result["sections"][1]["heading"], "Application Email")

    def test_empty_input(self):
        result = _parse_letter_md("")
        self.assertEqual(result["title"], "")
        self.assertEqual(result["sections"], [])

    def test_no_separator(self):
        md = "# Title\n\n## Section One\n\nSome text.\n\n## Section Two\n\nMore text."
        result = _parse_letter_md(md)
        self.assertEqual(result["title"], "Title")
        self.assertEqual(len(result["sections"]), 2)


class TestRenderLetterPdf(unittest.TestCase):
    """Tests for single-file PDF rendering."""

    def test_renders_french_pdf(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "letter.pdf"
            result = render_letter_pdf(_SAMPLE_FR, out)
            self.assertEqual(result, out)
            self.assertTrue(out.exists())
            self.assertGreater(out.stat().st_size, 1000)
            # PDF magic bytes
            with open(out, "rb") as f:
                self.assertTrue(f.read(5).startswith(b"%PDF-"))

    def test_renders_english_pdf(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "letter_en.pdf"
            render_letter_pdf(_SAMPLE_EN, out)
            self.assertTrue(out.exists())
            self.assertGreater(out.stat().st_size, 1000)

    def test_creates_parent_directory(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "subdir" / "deep" / "letter.pdf"
            render_letter_pdf(_SAMPLE_FR, out)
            self.assertTrue(out.exists())

    def test_return_value_is_path(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "letter.pdf"
            result = render_letter_pdf(_SAMPLE_FR, out)
            self.assertIsInstance(result, Path)
            self.assertEqual(result, out)

    def test_renders_with_core_font_fallback(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "letter_core_font.pdf"
            with patch("app.llm.letter_pdf._register_fonts", return_value="Helvetica"):
                result = render_letter_pdf(_SAMPLE_FR, out)
            self.assertEqual(result, out)
            self.assertTrue(out.exists())
            self.assertGreater(out.stat().st_size, 500)

    def test_plain_markdown_letter_renders_body_text(self):
        try:
            import fitz
        except ImportError as exc:
            self.skipTest(f"PyMuPDF unavailable: {exc}")
        plain = """Madame, Monsieur,

Je vous adresse ma candidature pour le poste de Software Engineer.

Cordialement,
Jean Dupont
"""
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "plain_letter.pdf"
            render_letter_pdf(plain, out)

            doc = fitz.open(out)
            text = "\n".join(page.get_text() for page in doc)
            doc.close()

        self.assertIn("Software Engineer", text)
        self.assertIn("Jean Dupont", text)


class TestConvertLettersDir(unittest.TestCase):
    """Tests for batch directory conversion."""

    def _setup_letters(self, root: Path) -> None:
        """Create a few sample .md files."""
        (root / "company_a").mkdir(parents=True)
        (root / "company_b").mkdir(parents=True)
        (root / "company_a" / "poste_dev.md").write_text(_SAMPLE_FR, encoding="utf-8")
        (root / "company_b" / "senior_engineer.md").write_text(_SAMPLE_EN, encoding="utf-8")

    def test_converts_all_md_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._setup_letters(root)
            result = convert_letters_dir(root)
            self.assertEqual(result["converted"], 2)
            self.assertEqual(result["errors"], 0)
            self.assertTrue((root / "company_a" / "poste_dev.pdf").exists())
            self.assertTrue((root / "company_b" / "senior_engineer.pdf").exists())

    def test_skips_existing_pdfs(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._setup_letters(root)
            # Pre-create one PDF
            (root / "company_a" / "poste_dev.pdf").write_bytes(b"fake")
            result = convert_letters_dir(root)
            self.assertEqual(result["converted"], 1)
            self.assertEqual(result["already_converted"], 1)

    def test_empty_directory(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = convert_letters_dir(Path(tmp))
            self.assertEqual(result["converted"], 0)
            self.assertEqual(result["total_md"], 0)

    def test_progress_callback_called(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._setup_letters(root)
            calls: list[tuple] = []

            def cb(current, total, name, status):
                calls.append((current, total, name, status))

            convert_letters_dir(root, on_progress=cb)
            # start + 2 files
            self.assertEqual(len(calls), 3)
            self.assertEqual(calls[0][3], "start")
            self.assertIn(calls[1][3], ("ok", "error"))

    def test_md_preserved_after_conversion(self):
        """Markdown files must not be altered by PDF conversion."""
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._setup_letters(root)
            md_before = (root / "company_a" / "poste_dev.md").read_text(encoding="utf-8")
            convert_letters_dir(root)
            md_after = (root / "company_a" / "poste_dev.md").read_text(encoding="utf-8")
            self.assertEqual(md_before, md_after)


if __name__ == "__main__":
    unittest.main()
