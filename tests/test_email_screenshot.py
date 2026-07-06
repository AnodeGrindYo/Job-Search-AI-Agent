"""Tests for app.reporting.email_screenshot."""

from __future__ import annotations

import csv
import os
import tempfile
import unittest
from pathlib import Path

from app.reporting.email_screenshot import (
    _format_gmail_date,
    _load_csv_date_map,
    _lookup_date,
    _sanitize_dirname,
    parse_email_from_letter,
    render_email_html,
)


class TestSanitizeDirname(unittest.TestCase):
    def test_lowercase_and_spaces(self):
        self.assertEqual(_sanitize_dirname("Apr Consulting"), "apr_consulting")

    def test_special_chars_removed(self):
        self.assertEqual(_sanitize_dirname("A.B. & Co (Ltd)"), "ab_co_ltd")

    def test_truncation(self):
        long_name = "a" * 200
        self.assertEqual(len(_sanitize_dirname(long_name)), 80)

    def test_empty_string(self):
        self.assertEqual(_sanitize_dirname(""), "unknown")


class TestParseEmailFromLetterFR(unittest.TestCase):
    """Test French-format letter parsing."""

    SAMPLE_FR = """\
# Candidature spontanée — Aareon

## Lettre de motivation

Madame, Monsieur, ...

---

## Email de candidature

Objet: Candidature spontanée pour un poste d'Ingénieur IA chez Aareon

Bonjour,

Je m'appelle Adrien Test et je souhaite vous faire part de ma candidature.

Cordialement,
Adrien Test
adrien@test.fr
Toulouse

[Note : L'email est conçu pour être envoyé en pièce jointe.]
"""

    def test_extracts_subject(self):
        result = parse_email_from_letter(self.SAMPLE_FR)
        self.assertIn("subject", result)
        self.assertIn("Aareon", result["subject"])

    def test_extracts_body(self):
        result = parse_email_from_letter(self.SAMPLE_FR)
        self.assertIn("body", result)
        self.assertIn("Adrien Test", result["body"])

    def test_strips_note_block(self):
        result = parse_email_from_letter(self.SAMPLE_FR)
        self.assertNotIn("[Note", result["body"])


class TestParseEmailFromLetterEN(unittest.TestCase):
    """Test English-format letter parsing."""

    SAMPLE_EN = """\
# Application — APR Consulting — ML Engineer

## Cover Letter

Dear Hiring Manager, ...

---

## Application Email

Subject: Experienced AI Engineer | Expert in Computer Vision & ML

I'm excited to apply for the role at APR Consulting.

Best regards,
Adrien Test
"""

    def test_extracts_subject(self):
        result = parse_email_from_letter(self.SAMPLE_EN)
        self.assertIn("subject", result)
        self.assertIn("AI Engineer", result["subject"])

    def test_extracts_body(self):
        result = parse_email_from_letter(self.SAMPLE_EN)
        self.assertIn("body", result)
        self.assertIn("APR Consulting", result["body"])


class TestParseEmailNoSection(unittest.TestCase):
    def test_returns_empty_if_no_email_section(self):
        md = "# Just a letter\n\nSome content.\n"
        self.assertEqual(parse_email_from_letter(md), {})


class TestFormatGmailDate(unittest.TestCase):
    def test_format_contains_year(self):
        result = _format_gmail_date("2026-03-02")
        self.assertIn("2026", result)

    def test_format_contains_french_month(self):
        result = _format_gmail_date("2026-03-02")
        self.assertIn("mars", result)

    def test_format_contains_day_name(self):
        result = _format_gmail_date("2026-03-02")
        # 2026-03-02 is a Monday
        self.assertIn("lun.", result)

    def test_deterministic(self):
        r1 = _format_gmail_date("2026-03-02")
        r2 = _format_gmail_date("2026-03-02")
        self.assertEqual(r1, r2)

    def test_different_dates_produce_different_times(self):
        r1 = _format_gmail_date("2026-03-02")
        r2 = _format_gmail_date("2026-03-03")
        # They should differ (different day names at minimum)
        self.assertNotEqual(r1, r2)


class TestLoadCsvDateMap(unittest.TestCase):
    def test_loads_csv(self):
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".csv", delete=False, newline="", encoding="utf-8"
        ) as f:
            writer = csv.writer(f)
            writer.writerow(["company_name", "opening_title", "application_date"])
            writer.writerow(["Apr Consulting", "ML Engineer", "2026-03-02"])
            writer.writerow(["Aareon", "", "2026-03-05"])
            f.flush()
            csv_path = Path(f.name)

        try:
            m = _load_csv_date_map(csv_path)
            self.assertIn("apr_consulting/ml_engineer", m)
            self.assertIn("aareon/", m)
            self.assertEqual(m["aareon/"]["application_date"], "2026-03-05")
        finally:
            os.unlink(csv_path)


class TestLookupDate(unittest.TestCase):
    def setUp(self):
        self.csv_map = {
            "aareon/": {"application_date": "2026-03-05"},
            "apr_consulting/ml_engineer": {"application_date": "2026-03-02"},
        }

    def test_spontaneous_lookup(self):
        self.assertEqual(
            _lookup_date(self.csv_map, "aareon", "candidature_spontanee"),
            "2026-03-05",
        )

    def test_targeted_lookup(self):
        self.assertEqual(
            _lookup_date(self.csv_map, "apr_consulting", "ml_engineer"),
            "2026-03-02",
        )

    def test_fallback_company_match(self):
        # Opening slug doesn't match exactly, but company matches
        result = _lookup_date(self.csv_map, "apr_consulting", "some_other_role")
        self.assertEqual(result, "2026-03-02")

    def test_no_match(self):
        self.assertIsNone(_lookup_date(self.csv_map, "nonexistent", "role"))


class TestRenderEmailHtml(unittest.TestCase):
    def test_contains_subject(self):
        html = render_email_html(
            subject="Candidature spontanée chez Aareon",
            body="Bonjour, je postule.",
            sender_name="Adrien Test",
            sender_email="adrien@test.fr",
        )
        self.assertIn("Candidature spontan", html)

    def test_contains_sender_info(self):
        html = render_email_html(
            subject="Test",
            body="Hello.",
            sender_name="Adrien Test",
            sender_email="adrien@test.fr",
            sender_title="Data Scientist",
            sender_city="Paris",
        )
        self.assertIn("Adrien Test", html)
        self.assertIn("adrien@test.fr", html)
        self.assertIn("Data Scientist", html)
        self.assertIn("Paris", html)

    def test_default_sender_identity_is_profile_neutral(self):
        html = render_email_html(
            subject="Test",
            body="Hello.",
            sender_name="Camille Test",
            sender_email="camille@test.fr",
        )

        self.assertIn("Candidat", html)
        self.assertNotIn("Toulouse", html)
        self.assertNotIn("IngÃ©nieur IA", html)
        self.assertNotIn("Ingénieur IA", html)

    def test_contains_date(self):
        html = render_email_html(
            subject="Test",
            body="Body text.",
            sender_name="Test",
            sender_email="test@test.fr",
            date_str="lun. 2 mars 2026, 9:34",
        )
        self.assertIn("lun. 2 mars 2026, 9:34", html)

    def test_body_becomes_paragraphs(self):
        html = render_email_html(
            subject="Test",
            body="First paragraph.\n\nSecond paragraph.",
            sender_name="Test",
            sender_email="test@test.fr",
        )
        self.assertIn("<p>First paragraph.</p>", html)
        self.assertIn("<p>Second paragraph.</p>", html)

    def test_html_escaping(self):
        html = render_email_html(
            subject='Test <script>alert("xss")</script>',
            body="Body with <b>tags</b>",
            sender_name="Test",
            sender_email="test@test.fr",
        )
        self.assertNotIn("<script>", html)
        self.assertIn("&lt;script&gt;", html)

    def test_cv_filename(self):
        html = render_email_html(
            subject="Test",
            body="Body.",
            sender_name="Test User",
            sender_email="test@test.fr",
            cv_filename="CV_Adrien_Test.pdf",
        )
        self.assertIn("CV_Adrien_Test.pdf", html)

    def test_is_valid_html(self):
        html = render_email_html(
            subject="Test",
            body="Body.",
            sender_name="Test",
            sender_email="test@test.fr",
        )
        self.assertIn("<!DOCTYPE html>", html)
        self.assertIn("</html>", html)


if __name__ == "__main__":
    unittest.main()
