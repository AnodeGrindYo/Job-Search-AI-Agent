"""Integration tests for MarkItDown-backed French CV fixtures."""

from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path

from app.config import load_config
from app.db import bootstrap_from_config, connect_database
from app.profile.cv_importer import convert_cv_to_markdown, import_cv_to_profile
from app.qualification.profile import get_profile


FIXTURE_DIR = Path(__file__).resolve().parent / "fixtures" / "cv_import" / "fr"

FRENCH_CV_FIXTURES = (
    {
        "filename": "defense_modele_cv_candidat.pdf",
        "min_chars": 1_500,
        "terms": ("Exemple de CV", "Ecole Centrale", "Stages et experience"),
    },
    {
        "filename": "lefrancaisdesaffaires_creer_cv_fictif.pdf",
        "min_chars": 2_000,
        "terms": ("Creer un CV fictif", "informations", "diplome"),
    },
    {
        "filename": "immigrer_cv_par_competences_fictif.pdf",
        "min_chars": 8_000,
        "terms": ("CURRICULUM VITAE", "competences", "Jean-Sebastien Fictif"),
    },
    {
        "filename": "synthetic_developpeur_backend_fr.pdf",
        "min_chars": 1_000,
        "terms": ("Camille Durand", "FastAPI", "Universite Toulouse III"),
    },
)


def _normalize_text(value: str) -> str:
    return (
        value.replace("é", "e")
        .replace("è", "e")
        .replace("ê", "e")
        .replace("É", "E")
        .replace("à", "a")
        .replace("ç", "c")
        .replace("ô", "o")
    )


class TestFrenchCVMarkItDownFixtures(unittest.TestCase):
    def test_french_pdf_fixtures_convert_to_markdown_text(self):
        for fixture in FRENCH_CV_FIXTURES:
            with self.subTest(fixture=fixture["filename"]):
                path = FIXTURE_DIR / fixture["filename"]
                markdown = convert_cv_to_markdown(path)
                normalized = _normalize_text(markdown)

                self.assertGreaterEqual(len(markdown), fixture["min_chars"])
                for term in fixture["terms"]:
                    self.assertIn(_normalize_text(term), normalized)

    def test_actual_markitdown_conversion_feeds_profile_import(self):
        saved_db_path = os.environ.pop("FASTJOBCRAWLER_DB_PATH", None)
        root_dir = Path(tempfile.mkdtemp(prefix="fjc_test_cv_markitdown_")).resolve()
        config = load_config(root_dir)
        bootstrap_from_config(config)
        connection = connect_database(config.database.sqlite_path)
        try:
            result = import_cv_to_profile(
                FIXTURE_DIR / "defense_modele_cv_candidat.pdf",
                connection,
                lambda prompt: (
                    '{"first_name": "Nom", "last_name": "Prenom", '
                    '"skills": ["physique des solides", "bureau d etudes"], '
                    '"education": [{"school": "Ecole Centrale Paris"}]}'
                    if "Ecole Centrale" in prompt
                    else "{}"
                ),
            )

            profile = get_profile(connection)
            self.assertEqual(result.warnings, [])
            self.assertIn("user_profile.first_name", result.fields_updated)
            self.assertEqual(result.skills_found, 2)
            self.assertEqual(profile.first_name, "Nom")
            self.assertIn("physique des solides", profile.skills_required)
        finally:
            connection.close()
            if saved_db_path is not None:
                os.environ["FASTJOBCRAWLER_DB_PATH"] = saved_db_path
            elif "FASTJOBCRAWLER_DB_PATH" in os.environ:
                del os.environ["FASTJOBCRAWLER_DB_PATH"]


if __name__ == "__main__":
    unittest.main()
