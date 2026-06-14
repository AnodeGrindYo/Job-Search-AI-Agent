"""Tests for graceful CV import: degraded (model-free) extraction and typed
errors when the local model is unavailable (INIT-0161-B).

The product promise: handing over a CV must never dead-end on a raw HTTP 500.
When the local model is down or missing, the user still gets a minimal profile
and a plain-language explanation, and the provided CV text is never lost.
"""

from __future__ import annotations

import tempfile
import unittest
import urllib.error
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from app.profile.cv_importer import (
    describe_extraction_error,
    extract_profile_fields,
    extract_profile_fields_basic,
)
from app.server import create_app


SAMPLE_CV = """\
Jean Dupont
Développeur Python Senior
jean.dupont@example.com
+33 6 12 34 56 78

Compétences: Python, Django, SQL, Docker, AWS

Expérience
ACME — Développeur backend (2019-2024)
"""


class TestBasicExtraction(unittest.TestCase):
    def test_extracts_email(self):
        fields = extract_profile_fields_basic(SAMPLE_CV)
        self.assertEqual(fields["email"], "jean.dupont@example.com")

    def test_extracts_phone(self):
        fields = extract_profile_fields_basic(SAMPLE_CV)
        digits = "".join(ch for ch in fields["phone"] if ch.isdigit())
        self.assertEqual(digits, "33612345678")

    def test_extracts_name(self):
        fields = extract_profile_fields_basic(SAMPLE_CV)
        self.assertEqual(fields["first_name"], "Jean")
        self.assertEqual(fields["last_name"], "Dupont")

    def test_extracts_skills(self):
        fields = extract_profile_fields_basic(SAMPLE_CV)
        self.assertIn("Python", fields["skills"])
        self.assertIn("Docker", fields["skills"])
        self.assertIn("AWS", fields["skills"])

    def test_empty_text_returns_empty(self):
        self.assertEqual(extract_profile_fields_basic("   "), {})

    def test_llm_parse_failure_falls_back_to_basic_extraction(self):
        fields = extract_profile_fields(
            SAMPLE_CV,
            lambda _prompt: "Je ne suis pas un objet JSON.",
        )
        self.assertEqual(fields["email"], "jean.dupont@example.com")
        self.assertIn("Python", fields["skills"])

    def test_project_technologies_are_promoted_to_skills(self):
        fields = extract_profile_fields(
            SAMPLE_CV,
            lambda _prompt: (
                '{"projects": [{"title": "P", "technologies": '
                '["Python", "TensorFlow", "Docker"]}]}'
            ),
        )
        self.assertIn("TensorFlow", fields["skills"])
        self.assertIn("Docker", fields["skills"])

    def test_basic_extraction_reads_pdf_style_skill_sections(self):
        text = """\
PROFIL

Ingénieur IA

COMPÉTENCES

Collecte, analyse et nettoyage des données

Machine Learning / Deep Learning

LANGAGES ET LIBRAIRIES

Langages
Python, NodeJS, C++

Base de données
SQL, SQLite, MySQL

EXPÉRIENCES PROFESSIONNELLES
"""
        fields = extract_profile_fields_basic(text)
        self.assertIn("Python", fields["skills"])
        self.assertIn("SQL", fields["skills"])
        self.assertIn("Machine Learning / Deep Learning", fields["skills"])

    def test_basic_extraction_rebuilds_structured_pdf_cv_sections(self):
        text = """\
PROFIL

Ingénieur en intelligence artificielle et développeur expérimenté.

EXPÉRIENCES PROFESSIONNELLES

Technicien d'études développeur
2018 - 2021
CS Group
Développement et TMA sur la suite d'outils Publishing d'Airbus.

Développeur Web fullstack
2017 - 2018
Domicil'Gym
Interface de gestion dédiée aux coachs.

Développeur Web Stagiaire
MyTeleworker
2017 - 2017
Développement d'un module de social login et d'un chatbot.

COMPÉTENCES
Python, SQL

ADRIEN
GODOY
DATA SCIENTIST
INGÉNIEUR IA
CONTACT

Formation initiale
Année
Intitulé
Etablissement
LieuLieu
De 10/2021 à 01/2023
Titre RNCP Data Scientist
OpenClassrooms
En ligne
De 11/2016 à 07/2017
Formation Développeur Logiciel (Niveau 3)
LDNR
Labège

Licences et certifications
Data Science et Machine Learning
Initiez-vous au Machine Learning
Objectif IA: initiez-vous à l'intelligence artificielle

Langues
Anglais : niveau C2

Projets réalisés pour le titre RNCP de data scientist niveau 7 (Bac+5)
Projet 1 : Réinventons l’expérience client
Objectifs
Détection de la langue parlée par l'utilisateur
Environnement technique Microsoft Azure, Jupyter Notebook, VSCode
Compétences
Utilisation de modèles pré-entraînés sur le cloud
Repository
https://github.com/AnodeGrindYo/OC_IA_P1

Projet 2 : Participez à un concours sur la Smart City
Objectifs
Analyser les données des arbres de la ville de Paris.
Environnement technique Jupyter Notebook, Numpy, Pandas
Repository
https://github.com/AnodeGrindYo/OC_IA_P02

Projets personnels
1. AI-Theremin : Simulateur de theremin en Python avec tracking des mains
Environnement technique Windows, VSCode, Anaconda, Python, Github
"""
        fields = extract_profile_fields_basic(text)

        self.assertEqual(fields["first_name"], "Adrien")
        self.assertEqual(fields["last_name"], "Godoy")
        self.assertEqual(fields["headline"], "Data Scientist / Ingénieur IA")
        self.assertEqual(
            [record["title"] for record in fields["work_history"]],
            [
                "Technicien d'études développeur",
                "Développeur Web fullstack",
                "Développeur Web Stagiaire",
            ],
        )
        self.assertEqual(fields["education"][0]["school"], "OpenClassrooms")
        self.assertEqual(fields["education"][1]["school"], "LDNR")
        self.assertEqual(fields["languages"], [{"language": "Anglais", "level": "niveau C2"}])
        self.assertEqual(
            [project["name"] for project in fields["projects"]],
            [
                "Réinventons l’expérience client",
                "Participez à un concours sur la Smart City",
                "AI-Theremin",
            ],
        )
        self.assertEqual(fields["projects"][0]["technologies"], ["Microsoft Azure", "Jupyter Notebook", "VSCode"])
        self.assertIn("Initiez-vous au Machine Learning", [item["name"] for item in fields["certifications"]])


class TestErrorClassification(unittest.TestCase):
    def test_http_404_is_model_unavailable(self):
        exc = urllib.error.HTTPError("http://x", 404, "Not Found", {}, None)
        code, message = describe_extraction_error(exc)
        self.assertEqual(code, "LOCAL_MODEL_UNAVAILABLE")
        self.assertTrue(message)

    def test_http_500_is_model_error(self):
        exc = urllib.error.HTTPError("http://x", 500, "Server Error", {}, None)
        code, _ = describe_extraction_error(exc)
        self.assertEqual(code, "LOCAL_MODEL_ERROR")

    def test_url_error_is_offline(self):
        code, _ = describe_extraction_error(urllib.error.URLError("refused"))
        self.assertEqual(code, "LOCAL_MODEL_OFFLINE")

    def test_timeout_is_timeout(self):
        code, _ = describe_extraction_error(TimeoutError("slow"))
        self.assertEqual(code, "LOCAL_MODEL_TIMEOUT")

    def test_generic_is_extraction_failed(self):
        code, _ = describe_extraction_error(ValueError("bad json"))
        self.assertEqual(code, "CV_EXTRACTION_FAILED")


class TestImportCvRoute(unittest.TestCase):
    def setUp(self):
        self.tmpdir = tempfile.TemporaryDirectory()
        self.app = create_app(root_dir=Path(self.tmpdir.name))
        self.client = TestClient(self.app)

    def tearDown(self):
        self.tmpdir.cleanup()

    def test_model_404_returns_typed_error_not_500(self):
        def _raise(*args, **kwargs):
            raise urllib.error.HTTPError("http://x", 404, "Not Found", {}, None)

        with patch("app.llm.ollama_client.generate", _raise):
            response = self.client.post(
                "/api/v1/profile/import-cv",
                json={"cv_text": SAMPLE_CV, "skip_llm": False, "confirm": True},
            )
        self.assertEqual(response.status_code, 503)
        data = response.json()
        self.assertEqual(data["code"], "LOCAL_MODEL_UNAVAILABLE")
        # The CV text must never be lost, and a degraded preview is offered.
        self.assertEqual(data["cv_text"], SAMPLE_CV)
        self.assertTrue(data["degraded_available"])
        self.assertEqual(
            data["degraded_preview"]["identity"]["email"],
            "jean.dupont@example.com",
        )

    def test_degraded_flag_persists_minimal_profile_without_model(self):
        def _fail(*args, **kwargs):
            raise AssertionError("LLM must not be called in degraded mode")

        with patch("app.llm.ollama_client.generate", _fail):
            response = self.client.post(
                "/api/v1/profile/import-cv",
                json={"cv_text": SAMPLE_CV, "degraded": True},
            )
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data["degraded"])
        self.assertIn("user_profile.email", data["fields_updated"])

        profile = self.client.get("/api/v1/profile").json()
        self.assertEqual(profile["email"], "jean.dupont@example.com")


if __name__ == "__main__":
    unittest.main()
