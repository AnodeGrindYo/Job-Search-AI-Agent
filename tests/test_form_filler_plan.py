"""Tests for deterministic non-submitting form fill plans."""

from __future__ import annotations

import unittest

from app.cv_profile import CVProfileRecord
from app.db.persistence import CVDocumentRecord
from app.form_filler import build_fill_plan
from app.qualification.profile import UserProfileRecord


class FormFillerPlanTests(unittest.TestCase):
    def test_build_fill_plan_resolves_identity_fields_from_user_profile(self) -> None:
        plan = build_fill_plan(
            platform="lever",
            source_url="https://jobs.example.test/apply",
            form_signature="lever:identity",
            form_name="Apply",
            template_id=20,
            template_learned=True,
            fields=[
                {"name": "email", "label": "Email", "input_type": "email"},
                {"name": "first_name", "label": "First name", "input_type": "text"},
                {"name": "phone", "label": "Phone", "input_type": "tel"},
            ],
            mapping={
                "email": {
                    "target_source": "user_profile",
                    "target_path": "email",
                    "confidence_score": 0.95,
                    "reason": "identity_email_field",
                    "requires_manual_input": False,
                },
                "first_name": {
                    "target_source": "user_profile",
                    "target_path": "first_name",
                    "confidence_score": 0.92,
                    "reason": "identity_first_name_field",
                    "requires_manual_input": False,
                },
                "phone": {
                    "target_source": "user_profile",
                    "target_path": "phone",
                    "confidence_score": 0.88,
                    "reason": "identity_phone_field",
                    "requires_manual_input": False,
                },
            },
            cv_profile=None,
            user_profile=UserProfileRecord(
                email="alice@example.test",
                first_name="Alice",
                phone="+33612345678",
            ),
            cv_document=None,
        )

        by_name = {field["field_name"]: field for field in plan.to_dict()["fields"]}

        self.assertEqual(by_name["email"]["status"], "ready")
        self.assertEqual(by_name["email"]["value_preview"], "alice@example.test")
        self.assertEqual(by_name["first_name"]["status"], "ready")
        self.assertEqual(by_name["first_name"]["value_preview"], "Alice")
        self.assertEqual(by_name["phone"]["status"], "ready")
        self.assertEqual(by_name["phone"]["value_preview"], "+33612345678")

    def test_build_fill_plan_marks_missing_identity_when_profile_empty(self) -> None:
        plan = build_fill_plan(
            platform="lever",
            source_url="https://jobs.example.test/apply",
            form_signature="lever:identity-empty",
            fields=[
                {"name": "email", "label": "Email", "input_type": "email"},
            ],
            mapping={
                "email": {
                    "target_source": "user_profile",
                    "target_path": "email",
                    "confidence_score": 0.95,
                    "reason": "identity_email_field",
                },
            },
            cv_profile=None,
            user_profile=UserProfileRecord(),
            cv_document=None,
        )

        by_name = {field.field_name: field for field in plan.fields}
        self.assertEqual(by_name["email"].status, "missing_profile_data")
        self.assertIsNone(by_name["email"].value_preview)

    def test_build_fill_plan_resolves_available_local_values(self) -> None:
        plan = build_fill_plan(
            platform="lever",
            source_url="https://jobs.example.test/apply",
            form_signature="lever:abc",
            form_name="Apply",
            template_id=12,
            template_learned=True,
            fields=[
                {"name": "skills", "label": "Skills", "input_type": "textarea"},
                {"name": "portfolio", "label": "Portfolio", "input_type": "url"},
                {"name": "resume", "label": "Resume", "input_type": "file"},
                {"name": "email", "label": "Email", "input_type": "email"},
            ],
            mapping={
                "skills": {
                    "target_source": "cv_profile",
                    "target_path": "core_skills",
                    "confidence_score": 0.86,
                    "reason": "skills_field",
                },
                "portfolio": {
                    "target_source": "user_profile",
                    "target_path": "portfolio_url",
                    "confidence_score": 0.78,
                    "reason": "portfolio_url_field",
                },
                "resume": {
                    "target_source": "cv_document",
                    "target_path": "pdf",
                    "confidence_score": 0.95,
                    "reason": "resume_upload_field",
                },
                "email": {
                    "target_source": "manual",
                    "target_path": None,
                    "confidence_score": 0.0,
                    "reason": "profile_identity_field_not_available",
                    "requires_manual_input": True,
                },
            },
            cv_profile=CVProfileRecord(core_skills=["Python", "FastAPI"]),
            user_profile=UserProfileRecord(portfolio_url="https://portfolio.example.test"),
            cv_document=CVDocumentRecord(
                id=44,
                opening_id=7,
                template="modern",
                language="fr",
                content={"headline": "Engineer"},
                ats_score=91.0,
            ),
        )

        data = plan.to_dict()
        by_name = {field["field_name"]: field for field in data["fields"]}

        self.assertEqual(data["ready_count"], 3)
        self.assertEqual(data["manual_count"], 1)
        self.assertFalse(data["network_access"])
        self.assertFalse(data["browser_execution"])
        self.assertFalse(data["submission"])
        self.assertEqual(by_name["skills"]["value_preview"], "Python, FastAPI")
        self.assertEqual(
            by_name["portfolio"]["value_preview"],
            "https://portfolio.example.test",
        )
        self.assertEqual(by_name["resume"]["value_preview"], "cv_document:44:pdf")
        self.assertEqual(by_name["email"]["status"], "manual_required")

    def test_build_fill_plan_marks_missing_data_without_inventing_values(self) -> None:
        plan = build_fill_plan(
            platform="custom",
            source_url="https://jobs.example.test/apply",
            form_signature="custom:abc",
            fields=[
                {"name": "summary", "label": "Summary", "input_type": "textarea"},
                {"name": "resume", "label": "Resume", "input_type": "file"},
            ],
            mapping={
                "summary": {
                    "target_source": "cv_profile",
                    "target_path": "summary",
                    "reason": "profile_summary_field",
                },
                "resume": {
                    "target_source": "cv_document",
                    "target_path": "pdf",
                    "reason": "resume_upload_field",
                },
            },
            cv_profile=CVProfileRecord(),
            user_profile=UserProfileRecord(),
            cv_document=None,
        )

        by_name = {field.field_name: field for field in plan.fields}

        self.assertEqual(plan.ready_count, 0)
        self.assertEqual(plan.missing_count, 2)
        self.assertEqual(by_name["summary"].status, "missing_profile_data")
        self.assertIsNone(by_name["summary"].value_preview)
        self.assertEqual(by_name["resume"].status, "missing_cv_document")


if __name__ == "__main__":
    unittest.main()
