"""API tests for generated CV document endpoints."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

from app.cv_profile import upsert_cv_profile
from app.db import connect_database
from app.db.persistence import (
    create_company,
    create_cv_document,
    create_job_opening,
    list_cv_documents,
)
from app.db.persistence.users import create_session, create_user
from app.server import create_app


class TestCVGenerationEndpoints(unittest.TestCase):
    def setUp(self) -> None:
        self.tmpdir = tempfile.TemporaryDirectory()
        self.app = create_app(root_dir=Path(self.tmpdir.name))
        self.client = TestClient(self.app)
        self.conn = connect_database(self.app.state.sqlite_path)
        token, _session = create_session(self.conn, 1, label="cv-generation-api-test")
        self.conn.commit()
        self.client.headers.update({"Authorization": f"Bearer {token}"})
        self.company = create_company(
            self.conn,
            name="Example Tech",
            canonical_name="example-tech",
            company_type="software_company",
        )
        self.conn.commit()

    def tearDown(self) -> None:
        self.conn.close()
        self.client.close()
        self.tmpdir.cleanup()

    def _create_opening(self) -> int:
        opening = create_job_opening(
            self.conn,
            company_id=self.company.id,
            raw_title="Python Backend Engineer",
            normalized_title="python backend engineer",
            raw_location="Toulouse",
            normalized_location="Toulouse",
            remote_type="hybrid",
            posting_url="https://example.test/jobs/python-backend",
            description_text="Python FastAPI SQLite backend automation.",
            description_source="test",
            relevance_score=95.0,
            status="qualified",
        )
        self.conn.commit()
        return opening.id

    def _store_profile(
        self,
        *,
        user_id: int = 1,
        headline: str = "Senior Python Engineer",
        skills: list[str] | None = None,
    ) -> None:
        upsert_cv_profile(
            self.conn,
            user_id=user_id,
            headline=headline,
            summary="Builds local-first automation platforms.",
            target_roles=["Backend Engineer"],
            core_skills=skills or ["Python", "FastAPI", "SQLite", "React"],
            experiences=[
                {
                    "title": "Lead Engineer",
                    "company": "Acme",
                    "raw_notes": "Delivered Python API automation.",
                }
            ],
        )

    def _auth_headers_for_new_user(self, email: str, display_name: str) -> dict[str, str]:
        user = create_user(self.conn, email, display_name)
        token, _session = create_session(
            self.conn,
            user.id,
            label=f"cv-generation-api-test-{user.id}",
        )
        self.conn.commit()
        return {"Authorization": f"Bearer {token}"}

    def test_post_generate_cv_requires_authentication(self) -> None:
        with TestClient(self.app) as client:
            response = client.post(
                "/api/v1/cv/generate",
                json={"opening_id": 1},
            )

        self.assertEqual(response.status_code, 401)

    def test_cv_documents_require_authentication(self) -> None:
        with TestClient(self.app) as client:
            list_response = client.get("/api/v1/cv/documents")
            pdf_response = client.get("/api/v1/cv/documents/1/pdf")
            preview_response = client.get("/api/v1/cv/profile/pdf")

        self.assertEqual(list_response.status_code, 401)
        self.assertEqual(pdf_response.status_code, 401)
        self.assertEqual(preview_response.status_code, 401)

    def test_post_generate_cv_requires_existing_profile(self) -> None:
        opening_id = self._create_opening()

        response = self.client.post(
            "/api/v1/cv/generate",
            json={"opening_id": opening_id},
        )

        self.assertEqual(response.status_code, 409)
        self.assertEqual(response.json()["error"]["code"], "CV_PROFILE_MISSING")

    def test_post_generate_cv_uses_authenticated_users_cv_profile(self) -> None:
        self._store_profile()
        opening_id = self._create_opening()
        other_user_headers = self._auth_headers_for_new_user(
            "other-cv-generation@example.test",
            "Other CV Generation",
        )

        response = self.client.post(
            "/api/v1/cv/generate",
            json={"opening_id": opening_id},
            headers=other_user_headers,
        )

        self.assertEqual(response.status_code, 409)
        self.assertEqual(response.json()["error"]["code"], "CV_PROFILE_MISSING")

    def test_post_generate_cv_creates_document_and_list_returns_it(self) -> None:
        self._store_profile()
        opening_id = self._create_opening()

        response = self.client.post(
            "/api/v1/cv/generate",
            json={"opening_id": opening_id, "template": "modern", "language": "fr"},
        )

        self.assertEqual(response.status_code, 200)
        document = response.json()["data"]
        self.assertEqual(document["opening_id"], opening_id)
        self.assertEqual(document["template"], "modern")
        self.assertEqual(document["language"], "fr")
        self.assertGreaterEqual(document["ats_score"], 60.0)
        self.assertIn("Python", document["content"]["skills"])
        self.assertIn("ats_keywords", document)

        list_response = self.client.get(
            "/api/v1/cv/documents",
            params={"opening_id": opening_id},
        )
        self.assertEqual(list_response.status_code, 200)
        listing = list_response.json()
        self.assertEqual(listing["total"], 1)
        self.assertEqual(
            listing["pagination"],
            {"limit": 50, "offset": 0, "total": 1, "has_more": False},
        )
        self.assertEqual(listing["items"], listing["data"])
        self.assertEqual(listing["data"][0]["id"], document["id"])

        documents, total = list_cv_documents(self.conn, opening_id=opening_id)
        self.assertEqual(total, 1)
        self.assertEqual(documents[0].id, document["id"])
        self.assertEqual(documents[0].user_id, 1)

    def test_cv_documents_are_scoped_to_authenticated_user(self) -> None:
        opening_id = self._create_opening()
        user_b = create_user(
            self.conn,
            "cv-document-api-owner-b@example.test",
            "CV Document Owner B",
        )
        token_b, _session_b = create_session(
            self.conn,
            user_b.id,
            label="cv-document-api-owner-b",
        )
        self._store_profile(
            headline="User A Python Engineer",
            skills=["Python", "FastAPI", "SQLite"],
        )
        self._store_profile(
            user_id=user_b.id,
            headline="User B React Engineer",
            skills=["React", "TypeScript", "API"],
        )
        self.conn.commit()
        headers_b = {"Authorization": f"Bearer {token_b}"}

        response_a = self.client.post(
            "/api/v1/cv/generate",
            json={"opening_id": opening_id, "template": "modern", "language": "fr"},
        )
        response_b = self.client.post(
            "/api/v1/cv/generate",
            json={"opening_id": opening_id, "template": "classic", "language": "en"},
            headers=headers_b,
        )

        self.assertEqual(response_a.status_code, 200)
        self.assertEqual(response_b.status_code, 200)
        document_a = response_a.json()["data"]
        document_b = response_b.json()["data"]
        self.assertEqual(document_a["user_id"], 1)
        self.assertEqual(document_b["user_id"], user_b.id)

        list_a = self.client.get("/api/v1/cv/documents").json()
        list_b_response = self.client.get("/api/v1/cv/documents", headers=headers_b)
        self.assertEqual(list_b_response.status_code, 200)
        list_b = list_b_response.json()
        self.assertEqual(list_a["total"], 1)
        self.assertEqual([item["id"] for item in list_a["data"]], [document_a["id"]])
        self.assertEqual(list_b["total"], 1)
        self.assertEqual([item["id"] for item in list_b["data"]], [document_b["id"]])

        own_pdf = self.client.get(f"/api/v1/cv/documents/{document_a['id']}/pdf")
        cross_user_pdf = self.client.get(
            f"/api/v1/cv/documents/{document_a['id']}/pdf",
            headers=headers_b,
        )
        self.assertEqual(own_pdf.status_code, 200)
        self.assertEqual(own_pdf.headers["content-type"], "application/pdf")
        self.assertEqual(cross_user_pdf.status_code, 404)
        self.assertEqual(cross_user_pdf.json()["error"]["code"], "CV_DOCUMENT_NOT_FOUND")

    def test_post_generate_cv_reports_missing_opening(self) -> None:
        self._store_profile()

        response = self.client.post(
            "/api/v1/cv/generate",
            json={"opening_id": 9999},
        )

        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.json()["error"]["code"], "OPENING_NOT_FOUND")

    def test_post_generate_cv_rejects_invalid_option(self) -> None:
        self._store_profile()
        opening_id = self._create_opening()

        response = self.client.post(
            "/api/v1/cv/generate",
            json={"opening_id": opening_id, "template": "unknown"},
        )

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.json()["error"]["code"], "CV_GENERATION_INVALID_OPTION")

    def test_get_cv_document_pdf_returns_pdf_response(self) -> None:
        opening_id = self._create_opening()
        document = create_cv_document(
            self.conn,
            opening_id=opening_id,
            template="classic",
            language="en",
            profile_snapshot={"headline": "Senior Python Engineer"},
            opening_snapshot={"raw_title": "Python Backend Engineer"},
            content={
                "headline": "Senior Python Engineer",
                "summary": "Builds local-first automation platforms.",
                "target_role": "Python Backend Engineer",
                "skills": ["Python", "FastAPI", "SQLite"],
                "experiences": [
                    {
                        "title": "Lead Engineer",
                        "company": "Acme",
                        "raw_notes": "Delivered API automation.",
                    }
                ],
                "ats": {
                    "keywords": ["python", "fastapi"],
                    "missing_keywords": ["docker"],
                },
            },
            ats_score=88.0,
            ats_keywords=["python", "fastapi"],
            ats_missing_keywords=["docker"],
            generation_notes={"llm_used": False},
        )
        self.conn.commit()

        response = self.client.get(f"/api/v1/cv/documents/{document.id}/pdf")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.headers["content-type"], "application/pdf")
        self.assertIn("inline", response.headers["content-disposition"])
        self.assertIn(f"cv-{document.id}-classic-en", response.headers["content-disposition"])
        self.assertTrue(response.content.startswith(b"%PDF-"))
        self.assertGreater(len(response.content), 900)

    def test_get_cv_document_pdf_reports_missing_document(self) -> None:
        response = self.client.get("/api/v1/cv/documents/9999/pdf")

        self.assertEqual(response.status_code, 404)
        self.assertEqual(response.json()["error"]["code"], "CV_DOCUMENT_NOT_FOUND")

    def test_get_cv_profile_pdf_requires_existing_profile(self) -> None:
        response = self.client.get("/api/v1/cv/profile/pdf")

        self.assertEqual(response.status_code, 409)
        self.assertEqual(response.json()["error"]["code"], "CV_PROFILE_MISSING")

    def test_get_cv_profile_pdf_returns_preview_pdf(self) -> None:
        self._store_profile()

        response = self.client.get("/api/v1/cv/profile/pdf")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.headers["content-type"], "application/pdf")
        self.assertIn("cv-reference-modern-fr.pdf", response.headers["content-disposition"])
        self.assertTrue(response.content.startswith(b"%PDF-"))
        self.assertGreater(len(response.content), 900)


if __name__ == "__main__":
    unittest.main()
