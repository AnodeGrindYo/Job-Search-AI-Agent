"""Unit tests for local CV import into profile tables."""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile
import unittest
from io import StringIO
from pathlib import Path
from unittest.mock import patch

from app.config import load_config
from app.cv_profile import get_cv_profile, upsert_cv_profile
from app.db import bootstrap_from_config, connect_database
from app.profile.cv_importer import (
    ImportResult,
    _rapidocr_lines,
    apply_extracted_profile_fields,
    build_import_preview,
    convert_cv_to_markdown,
    extract_profile_fields,
    import_cv_to_profile,
)
from app.qualification.profile import get_profile, upsert_profile


class _FakeConversion:
    text_content = "# CV\n\nPython engineer"


class _FakeMarkItDown:
    def convert(self, path: str) -> _FakeConversion:
        if not path:
            raise AssertionError("path is required")
        return _FakeConversion()


class _FakeEmptyConversion:
    text_content = ""


class _FakeEmptyMarkItDown:
    def convert(self, path: str) -> _FakeEmptyConversion:
        if not path:
            raise AssertionError("path is required")
        return _FakeEmptyConversion()


class TestProfileCVImporter(unittest.TestCase):
    def setUp(self):
        self._saved_db_path = os.environ.pop("FASTJOBCRAWLER_DB_PATH", None)
        self.root_dir = Path(tempfile.mkdtemp(prefix="fjc_test_cv_import_")).resolve()
        config = load_config(self.root_dir)
        bootstrap_from_config(config)
        self.conn = connect_database(config.database.sqlite_path)

    def tearDown(self):
        self.conn.close()
        if self._saved_db_path is not None:
            os.environ["FASTJOBCRAWLER_DB_PATH"] = self._saved_db_path
        elif "FASTJOBCRAWLER_DB_PATH" in os.environ:
            del os.environ["FASTJOBCRAWLER_DB_PATH"]

    def test_convert_cv_to_markdown_uses_markitdown(self):
        cv_file = self.root_dir / "cv.txt"
        cv_file.write_text("plain cv", encoding="utf-8")

        with patch("app.profile.cv_importer._load_markitdown_class", return_value=_FakeMarkItDown):
            markdown = convert_cv_to_markdown(cv_file)

        self.assertEqual(markdown, "# CV\n\nPython engineer")

    def test_convert_cv_to_markdown_uses_pdf_fallback_when_markitdown_is_empty(self):
        cv_file = self.root_dir / "cv.pdf"
        cv_file.write_bytes(b"%PDF-1.4 fake")

        with patch(
            "app.profile.cv_importer._load_markitdown_class",
            return_value=_FakeEmptyMarkItDown,
        ), patch(
            "app.profile.cv_importer._convert_pdf_text_fallback",
            return_value="Fallback PDF text",
        ) as fallback:
            markdown = convert_cv_to_markdown(cv_file)

        self.assertEqual(markdown, "Fallback PDF text")
        fallback.assert_called_once_with(cv_file.resolve())

    def test_rapidocr_lines_sort_reading_order(self):
        result = [
            [[[30, 20], [50, 20], [50, 30], [30, 30]], "second", "0.9"],
            [[[10, 10], [20, 10], [20, 20], [10, 20]], "first", "0.9"],
            [[[10, 40], [20, 40], [20, 50], [10, 50]], "", "0.9"],
            ["invalid"],
        ]

        self.assertEqual(_rapidocr_lines(result), ["first", "second"])

    def test_extract_profile_fields_normalizes_llm_json(self):
        def llm_fn(prompt: str) -> str:
            self.assertIn("CV Markdown", prompt)
            return """```json
{
  "first_name": "Ada",
  "last_name": "Lovelace",
  "email": "ada@example.test",
  "skills": ["Python", "python", "FastAPI"],
  "work_history": [{"title": "Engineer", "company": "Analytical Engines"}]
}
```"""

        fields = extract_profile_fields("# Ada Lovelace", llm_fn)

        self.assertEqual(fields["first_name"], "Ada")
        self.assertEqual(fields["skills"], ["Python", "FastAPI"])
        self.assertEqual(fields["work_history"][0]["company"], "Analytical Engines")

    def test_import_cv_to_profile_persists_identity_cv_and_skills(self):
        result = import_cv_to_profile(
            self.root_dir / "cv.docx",
            self.conn,
            lambda _prompt: json.dumps(
                {
                    "first_name": "Ada",
                    "last_name": "Lovelace",
                    "email": "ada@example.test",
                    "headline": "Backend Engineer",
                    "summary": "Builds local-first automation.",
                    "target_roles": ["Backend Engineer"],
                    "skills": ["Python", "FastAPI"],
                    "education": [{"school": "University of London"}],
                }
            ),
            converter_fn=lambda _path: "# CV",
        )

        self.assertIsInstance(result, ImportResult)
        self.assertEqual(result.warnings, [])
        self.assertIn("user_profile.email", result.fields_updated)
        self.assertIn("cv_profile.core_skills", result.fields_updated)

        profile = get_profile(self.conn)
        cv_profile = get_cv_profile(self.conn)
        self.assertIsNotNone(profile)
        self.assertIsNotNone(cv_profile)
        self.assertEqual(profile.first_name, "Ada")
        self.assertEqual(profile.skills_required, ["Python", "FastAPI"])
        self.assertEqual(cv_profile.headline, "Backend Engineer")
        self.assertEqual(cv_profile.education_entries[0]["school"], "University of London")

    def test_import_cv_to_profile_rejects_sentence_like_skills(self):
        sentence = (
            "Reduction de scripts pour utiliser le modele pre-entraine sur le "
            "cloud pour realiser des predictions a partir de donnees installees"
        )
        result = import_cv_to_profile(
            self.root_dir / "cv.docx",
            self.conn,
            lambda _prompt: json.dumps(
                {
                    "first_name": "Ada",
                    "skills": ["Python", sentence, "SQL."],
                }
            ),
            converter_fn=lambda _path: "# CV",
        )

        self.assertEqual(result.skills_found, 2)
        profile = get_profile(self.conn)
        cv_profile = get_cv_profile(self.conn)
        self.assertEqual(profile.skills_required, ["Python", "SQL"])
        self.assertEqual(cv_profile.core_skills, ["Python", "SQL"])

    def test_import_preserves_existing_values_unless_overwrite(self):
        upsert_profile(self.conn, first_name="Existing", email="old@example.test", skills_required=["SQLite"])
        upsert_cv_profile(self.conn, headline="Existing headline", core_skills=["SQLite"])

        fields = {
            "first_name": "Ada",
            "email": "ada@example.test",
            "headline": "Backend Engineer",
            "skills": ["Python"],
        }
        result = apply_extracted_profile_fields(self.conn, fields, overwrite=False)

        profile = get_profile(self.conn)
        cv_profile = get_cv_profile(self.conn)
        self.assertEqual(profile.first_name, "Existing")
        self.assertEqual(profile.email, "old@example.test")
        self.assertEqual(profile.skills_required, ["SQLite", "Python"])
        self.assertEqual(cv_profile.headline, "Existing headline")
        self.assertEqual(cv_profile.core_skills, ["SQLite", "Python"])
        self.assertNotIn("user_profile.first_name", result.fields_updated)

        apply_extracted_profile_fields(self.conn, fields, overwrite=True)
        profile = get_profile(self.conn)
        cv_profile = get_cv_profile(self.conn)
        self.assertEqual(profile.first_name, "Ada")
        self.assertEqual(profile.skills_required, ["Python"])
        self.assertEqual(cv_profile.headline, "Backend Engineer")

    def test_import_returns_warning_when_conversion_fails(self):
        result = import_cv_to_profile(
            self.root_dir / "cv.unknown",
            self.conn,
            lambda _prompt: "{}",
            converter_fn=lambda _path: (_ for _ in ()).throw(ValueError("unsupported format")),
        )

        self.assertEqual(result.fields_updated, [])
        self.assertEqual(result.skills_found, 0)
        self.assertEqual(result.warnings, ["cv_conversion_failed: unsupported format"])

    def test_build_import_preview_is_stable(self):
        preview = build_import_preview(
            {
                "first_name": "Ada",
                "skills": ["Python", "python"],
                "work_history": [{"title": "Engineer"}],
            }
        )

        self.assertEqual(preview["identity"], {"first_name": "Ada"})
        self.assertEqual(preview["skills"], ["Python"])
        self.assertEqual(preview["work_history"], [{"title": "Engineer"}])


class TestProfileImportCLI(unittest.TestCase):
    def setUp(self):
        self._saved_db_path = os.environ.pop("FASTJOBCRAWLER_DB_PATH", None)
        self.root_dir = Path(tempfile.mkdtemp(prefix="fjc_test_profile_cli_")).resolve()

    def tearDown(self):
        if self._saved_db_path is not None:
            os.environ["FASTJOBCRAWLER_DB_PATH"] = self._saved_db_path
        elif "FASTJOBCRAWLER_DB_PATH" in os.environ:
            del os.environ["FASTJOBCRAWLER_DB_PATH"]

    def test_profile_import_cv_force_prints_preview_and_persists(self):
        from app.cli.profile_import import handle_profile_import_cv

        args = argparse.Namespace(
            root_dir=self.root_dir,
            file=str(self.root_dir / "cv.pdf"),
            force=True,
            model=None,
        )
        extracted = {
            "first_name": "Ada",
            "email": "ada@example.test",
            "skills": ["Python"],
        }

        with patch("app.cli.profile_import.convert_cv_to_markdown", return_value="# CV"), patch(
            "app.cli.profile_import.extract_profile_fields",
            return_value=extracted,
        ), patch("sys.stdout", new_callable=StringIO) as stdout:
            code = handle_profile_import_cv(args)

        self.assertEqual(code, 0)
        lines = [json.loads(line) for line in stdout.getvalue().splitlines()]
        self.assertEqual(lines[0]["preview"]["identity"]["email"], "ada@example.test")
        self.assertEqual(lines[1]["fields_updated"], ["cv_profile.core_skills", "user_profile.email", "user_profile.first_name", "user_profile.skills_required"])

        config = load_config(self.root_dir)
        conn = connect_database(config.database.sqlite_path)
        try:
            profile = get_profile(conn)
            self.assertEqual(profile.email, "ada@example.test")
        finally:
            conn.close()

    def test_cli_parser_build_does_not_emit_stderr(self):
        result = subprocess.run(
            [
                sys.executable,
                "-c",
                "from app.cli.main import build_parser; build_parser()",
            ],
            cwd=Path(__file__).resolve().parents[1],
            capture_output=True,
            text=True,
            check=False,
        )

        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stderr, "")

    def test_cost_audit_package_import_is_lazy(self):
        result = subprocess.run(
            [
                sys.executable,
                "-c",
                (
                    "import sys; "
                    "import app.cost_audit; "
                    "print('app.cost_audit.runner' in sys.modules)"
                ),
            ],
            cwd=Path(__file__).resolve().parents[1],
            capture_output=True,
            text=True,
            check=False,
        )

        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout.strip(), "False")
        self.assertEqual(result.stderr, "")


if __name__ == "__main__":
    unittest.main()
