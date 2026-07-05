from __future__ import annotations

import tempfile
import unittest
import warnings
from pathlib import Path

from pydantic.warnings import PydanticDeprecatedSince211

from app.application_materials import generate_application_materials
from app.application_materials.skill_packs import COMBINED_V1
from app.security.redaction import PRIVATE_DOCUMENT_REDACTED, REDACTED, redact_value
from app.server import create_app
from app.server.agent_policy import AGENT_MCP_EXCLUDED_PATH_PREFIXES
from tests.fixtures.dev_profiles import get_dev_test_profile, list_dev_test_profile_ids


MATRIX_DOC = Path("docs/commercial_regression_matrix.md")

NON_LEGACY_PROFILE_IDS = {
    "restaurant_service_lyon",
    "administrative_assistant_nantes",
    "healthcare_support_bordeaux",
    "construction_worker_rennes",
    "education_support_grenoble",
    "student_job_paris",
    "career_change_retail_to_admin",
    "international_remote_support",
}

HIDDEN_DEFAULT_TERMS = (
    "toulouse",
    "ai/ml",
    "machine learning",
    "devops",
    "python developer",
    "data engineer",
    "fastapi",
    "llm",
)


def _materials_text(result: dict) -> str:
    resume = result["resume_plan"]
    letter = result["cover_letter_plan"]
    parts = [
        resume.get("headline") or "",
        resume.get("summary") or "",
        *[bullet.get("text", "") for bullet in resume.get("bullets", [])],
        letter.get("opening") or "",
        *letter.get("body_paragraphs", []),
        letter.get("closing") or "",
    ]
    return " ".join(parts).lower()


class CommercialRegressionMatrixDocumentTests(unittest.TestCase):
    def test_matrix_document_exists_and_lists_required_archetypes(self) -> None:
        content = MATRIX_DOC.read_text(encoding="utf-8")

        for profile_id in sorted(NON_LEGACY_PROFILE_IDS):
            with self.subTest(profile_id=profile_id):
                self.assertIn(profile_id, content)
        self.assertIn("Legacy tech/Toulouse", content)
        self.assertIn("explicit id only", content)

    def test_matrix_document_lists_critical_safety_boundaries(self) -> None:
        content = MATRIX_DOC.read_text(encoding="utf-8")

        for boundary in (
            "No auth / invalid token",
            "Wrong tenant",
            "Missing automation consent",
            "Missing send consent",
            "Over quota",
            "Secret leakage",
        ):
            with self.subTest(boundary=boundary):
                self.assertIn(boundary, content)


class CommercialRegressionMatrixFixtureTests(unittest.TestCase):
    def test_horizontal_fixture_ids_match_matrix(self) -> None:
        fixture_ids = set(list_dev_test_profile_ids())
        self.assertEqual(fixture_ids, NON_LEGACY_PROFILE_IDS)

    def test_skill_pack_generation_has_no_hidden_legacy_defaults(self) -> None:
        for profile_id in sorted(NON_LEGACY_PROFILE_IDS):
            with self.subTest(profile_id=profile_id):
                profile = get_dev_test_profile(profile_id)
                result = generate_application_materials(
                    profile["candidate_profile"],
                    profile["sample_job_offer"],
                    profile["evidence_items"],
                    mode="skill_pack",
                    skill_pack_id=COMBINED_V1,
                )
                text = _materials_text(result)
                for term in HIDDEN_DEFAULT_TERMS:
                    self.assertNotIn(term, text)
                self.assertEqual(result["quality_scores"]["generic_phrase_count"], 0)
                for blocked_claim in result["blocked_claims"]:
                    self.assertNotIn(blocked_claim["text"].lower(), text)


class CommercialRegressionMatrixSafetyTests(unittest.TestCase):
    def test_mcp_facade_excludes_admin_operator_surface(self) -> None:
        with tempfile.TemporaryDirectory(prefix="fjc_matrix_mcp_") as tmp:
            with warnings.catch_warnings():
                warnings.filterwarnings("ignore", category=PydanticDeprecatedSince211)
                app = create_app(root_dir=Path(tmp))
            operation_ids = set(app.state.mcp_operation_ids)
            openapi = app.openapi()

        exposed_paths = set()
        excluded_operation_ids = set()
        for path, methods in openapi["paths"].items():
            for operation in methods.values():
                operation_id = operation.get("operationId")
                if not operation_id:
                    continue
                if operation_id in operation_ids:
                    exposed_paths.add(path)
                if path.startswith(AGENT_MCP_EXCLUDED_PATH_PREFIXES):
                    excluded_operation_ids.add(operation_id)

        self.assertIn("/api/v1/profile", exposed_paths)
        self.assertIn("/api/v1/workflow/start", exposed_paths)
        self.assertIn("/api/v1/applications/{application_id}/send", exposed_paths)
        self.assertTrue(operation_ids.isdisjoint(excluded_operation_ids))
        self.assertFalse(any(path.startswith("/api/v1/admin") for path in exposed_paths))
        self.assertFalse(any(path.startswith("/api/v1/infra") for path in exposed_paths))
        self.assertFalse(any(path.startswith("/api/v1/game") for path in exposed_paths))

    def test_redaction_boundary_covers_secrets_and_private_documents(self) -> None:
        payload = {
            "github_token": "ghp_abcdefghijklmnopqrstuvwxyz123456",
            "email": "candidate@example.test",
            "phone": "+33 6 12 34 56 78",
            "cover_letter_body": "Private generated letter content",
            "nested": {
                "authorization": "Bearer very-secret-session-token",
                "message": "Contact candidate@example.test by phone +33 6 12 34 56 78",
            },
        }

        redacted = redact_value(payload)

        self.assertEqual(redacted["github_token"], REDACTED)
        self.assertEqual(redacted["cover_letter_body"], PRIVATE_DOCUMENT_REDACTED)
        self.assertEqual(redacted["nested"]["authorization"], REDACTED)
        self.assertEqual(redacted["email"], REDACTED)
        self.assertEqual(redacted["phone"], REDACTED)
        self.assertNotIn("candidate@example.test", str(redacted))
        self.assertNotIn("Private generated letter content", str(redacted))


if __name__ == "__main__":
    unittest.main()
