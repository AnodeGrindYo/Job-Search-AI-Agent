"""Tests for the reference CV PDF builder and endpoint."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from app.cv_pdf import build_reference_cv_document, render_cv_pdf_bytes
from app.cv_profile import upsert_cv_profile
from app.db import connect_database
from app.server import create_app


class BuildReferenceCvDocumentTests(unittest.TestCase):
    def test_maps_profile_fields_onto_render_content(self) -> None:
        document = build_reference_cv_document(
            {
                "headline": "Data Engineer",
                "summary": "Builds pipelines.",
                "target_roles": ["Data Engineer", "Analytics Engineer"],
                "core_skills": ["Python", "SQL"],
                "experiences": [{"title": "DE", "company": "Acme"}],
                "projects": [{"name": "Pipeline"}],
                "education_entries": [{"degree": "MSc"}],
                "certifications": [{"name": "AWS"}],
                "languages": [{"language": "French"}],
            },
            template="modern",
            language="fr",
        )
        self.assertEqual(document.opening_id, 0)
        self.assertEqual(document.status, "reference")
        self.assertEqual(document.content["headline"], "Data Engineer")
        self.assertEqual(
            document.content["target_role"], "Data Engineer / Analytics Engineer"
        )
        self.assertEqual(document.content["skills"], ["Python", "SQL"])
        self.assertEqual(len(document.content["experiences"]), 1)

    def test_empty_profile_still_renders(self) -> None:
        document = build_reference_cv_document({})
        pdf_bytes = render_cv_pdf_bytes(document)
        self.assertTrue(pdf_bytes.startswith(b"%PDF"))


class ReferenceCvPdfEndpointTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmpdir = tempfile.TemporaryDirectory()
        self.app = create_app(root_dir=Path(self.tmpdir.name))
        self.client = TestClient(self.app)
        self.conn = connect_database(self.app.state.sqlite_path)

    def tearDown(self) -> None:
        self.conn.close()
        self.client.close()
        self.tmpdir.cleanup()

    def test_requires_existing_profile(self) -> None:
        response = self.client.get("/api/v1/cv/reference/pdf")
        self.assertEqual(response.status_code, 409)
        self.assertEqual(response.json()["code"], "CV_PROFILE_MISSING")

    def test_returns_pdf_when_profile_exists(self) -> None:
        upsert_cv_profile(
            self.conn,
            headline="Senior Python Engineer",
            summary="Builds local-first automation.",
            target_roles=["Backend Engineer"],
            core_skills=["Python", "FastAPI"],
        )

        response = self.client.get("/api/v1/cv/reference/pdf")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.headers["content-type"], "application/pdf")
        self.assertTrue(response.content.startswith(b"%PDF"))


if __name__ == "__main__":
    unittest.main()
