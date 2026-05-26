"""Tests for deterministic application form analysis and mapping."""

from __future__ import annotations

import unittest

from app.form_filler import FormAnalysisError, analyze_form_structure, map_form_fields
from app.form_filler.analyzer import FormField


class FormFillerAnalysisTests(unittest.TestCase):
    def test_analyze_form_extracts_supported_fields_and_mappings(self) -> None:
        html = """
        <html>
          <body>
            <h1>Backend Engineer application</h1>
            <form id="apply">
              <label for="first">First name</label>
              <input id="first" name="first_name" required>
              <label for="skills">Core skills</label>
              <textarea id="skills" name="skills"></textarea>
              <label for="resume">Resume</label>
              <input id="resume" name="resume_upload" type="file" required>
              <label for="portfolio">Portfolio URL</label>
              <input id="portfolio" name="portfolio_url" type="url">
              <input name="csrf_token" type="hidden" value="secret">
              <button type="submit">Apply</button>
            </form>
          </body>
        </html>
        """

        result = analyze_form_structure(
            html,
            source_url="https://jobs.example.test/apply",
            platform="greenhouse",
        )

        field_names = [field.name for field in result.fields]
        self.assertEqual(
            field_names,
            ["first_name", "portfolio_url", "resume_upload", "skills"],
        )
        self.assertEqual(result.platform, "greenhouse")
        self.assertEqual(result.form_name, "apply")
        self.assertTrue(result.form_signature.startswith("greenhouse:"))
        self.assertGreater(result.confidence_score, 0)

        mapping = result.mapping_payload()
        self.assertEqual(mapping["resume_upload"]["target_source"], "cv_document")
        self.assertEqual(mapping["resume_upload"]["target_path"], "pdf")
        self.assertEqual(mapping["skills"]["target_source"], "cv_profile")
        self.assertEqual(mapping["skills"]["target_path"], "core_skills")
        self.assertEqual(mapping["portfolio_url"]["target_source"], "user_profile")
        self.assertEqual(mapping["portfolio_url"]["target_path"], "portfolio_url")
        self.assertEqual(mapping["first_name"]["target_source"], "user_profile")
        self.assertEqual(mapping["first_name"]["target_path"], "first_name")
        self.assertFalse(mapping["first_name"]["requires_manual_input"])

    def test_analyze_form_extracts_select_and_grouped_radio_options(self) -> None:
        html = """
        <form aria-label="Application questions">
          <label for="remote">Remote preference</label>
          <select id="remote" name="remote_preference">
            <option value="">Choose</option>
            <option value="full">Full remote</option>
            <option value="hybrid">Hybrid</option>
          </select>
          <fieldset>
            <legend>Work authorization</legend>
            <label><input type="radio" name="work_authorization" value="yes">Yes</label>
            <label><input type="radio" name="work_authorization" value="no">No</label>
          </fieldset>
        </form>
        """

        result = analyze_form_structure(
            html,
            source_url="https://jobs.example.test/questions",
            platform="custom-ats",
        )

        by_name = {field.name: field for field in result.fields}
        self.assertEqual(by_name["remote_preference"].input_type, "select")
        self.assertEqual(
            by_name["remote_preference"].options,
            ["Choose", "Full remote", "Hybrid"],
        )
        self.assertEqual(by_name["work_authorization"].input_type, "radio")
        self.assertEqual(by_name["work_authorization"].options, ["Yes", "No"])
        self.assertEqual(
            result.mapping_payload()["remote_preference"]["target_path"],
            "remote_level",
        )
        self.assertTrue(
            result.mapping_payload()["work_authorization"]["requires_manual_input"]
        )

    def test_analyzer_skips_secret_and_challenge_fields(self) -> None:
        html = """
        <form>
          <label for="email">Email</label>
          <input id="email" name="email" type="email">
          <label for="captcha">Captcha</label>
          <input id="captcha" name="captcha_response" type="text">
          <label for="password">Password</label>
          <input id="password" name="account_password" type="password">
        </form>
        """

        result = analyze_form_structure(
            html,
            source_url="https://jobs.example.test/apply",
            platform="custom",
        )

        self.assertEqual([field.name for field in result.fields], ["email"])
        self.assertEqual(len(result.warnings), 2)
        self.assertIn("captcha_response", " ".join(result.warnings))
        self.assertIn("account_password", " ".join(result.warnings))

    def test_analyzer_skips_hidden_required_react_controls(self) -> None:
        html = """
        <form>
          <label for="email">Email</label>
          <input id="email" name="email" type="email" required>
          <input class="remix-css-requiredInput" required tabindex="-1" aria-hidden="true">
        </form>
        """

        result = analyze_form_structure(
            html,
            source_url="https://jobs.example.test/apply",
            platform="greenhouse",
        )

        self.assertEqual([field.name for field in result.fields], ["email"])

    def test_analyze_form_raises_for_empty_or_unsupported_evidence(self) -> None:
        with self.assertRaises(FormAnalysisError):
            analyze_form_structure(
                "",
                source_url="https://jobs.example.test/apply",
                platform="custom",
            )

        with self.assertRaises(FormAnalysisError):
            analyze_form_structure(
                "<form><input type='hidden' name='csrf'></form>",
                source_url="https://jobs.example.test/apply",
                platform="custom",
            )

    def test_signature_is_deterministic_for_same_evidence(self) -> None:
        html = """
        <form name="apply">
          <label for="resume">CV</label>
          <input id="resume" name="cv" type="file">
        </form>
        """

        first = analyze_form_structure(
            html,
            source_url="https://jobs.example.test/apply",
            platform="lever",
        )
        second = analyze_form_structure(
            html,
            source_url="https://jobs.example.test/apply",
            platform="lever",
        )

        self.assertEqual(first.form_signature, second.form_signature)
        self.assertEqual(first.to_template_payload(), second.to_template_payload())


class FormFillerMapperTests(unittest.TestCase):
    def test_mapper_maps_identity_to_user_profile_after_init_0098(self) -> None:
        # INIT-0098 added first_name, last_name, email, phone, address to
        # user_profile. The mapper must now route these fields there instead of
        # falling back to manual/profile_identity_field_not_available.
        # Cover letter maps to the application context supplied by fill plans.
        fields = [
            FormField(
                name="email",
                label="Email",
                input_type="email",
                required=True,
            ),
            FormField(
                name="cover_letter",
                label="Cover letter",
                input_type="textarea",
                required=False,
            ),
            FormField(
                name="languages",
                label="Languages",
                input_type="text",
                required=False,
            ),
            FormField(
                name="source",
                label="Where did you hear about this role?",
                input_type="text",
                required=True,
            ),
            FormField(
                name="salary",
                label="What is your expected annual salary for this role?",
                input_type="text",
                required=True,
            ),
            FormField(
                name="country",
                label="What is your current country of residence?",
                input_type="text",
                required=True,
            ),
            FormField(
                name="preferred",
                label="Preferred name",
                input_type="text",
                required=False,
            ),
            FormField(
                name="gender",
                label="Gender",
                input_type="text",
                required=False,
            ),
            FormField(
                name="message",
                label="Message",
                input_type="textarea",
                required=True,
            ),
            FormField(
                name="name",
                label="Name",
                input_type="text",
                required=True,
            ),
            FormField(
                name="question",
                label="Do you have strong proficiency in Python, JavaScript, REST APIs, and GraphQL?",
                input_type="text",
                required=True,
            ),
        ]

        mapping = {item.field_name: item for item in map_form_fields(fields)}

        self.assertEqual(mapping["email"].target_source, "user_profile")
        self.assertEqual(mapping["email"].target_path, "email")
        self.assertFalse(mapping["email"].requires_manual_input)
        self.assertAlmostEqual(mapping["email"].confidence_score, 0.95)
        self.assertEqual(mapping["cover_letter"].target_source, "application")
        self.assertEqual(mapping["cover_letter"].target_path, "cover_letter_body")
        self.assertEqual(mapping["cover_letter"].reason, "cover_letter_field")
        self.assertEqual(mapping["languages"].target_source, "cv_profile")
        self.assertEqual(mapping["languages"].target_path, "languages")
        self.assertEqual(mapping["source"].target_source, "constant")
        self.assertEqual(mapping["source"].target_path, "source_attribution")
        self.assertEqual(mapping["salary"].target_source, "constant")
        self.assertEqual(mapping["salary"].target_path, "compensation_open_to_discussion")
        self.assertEqual(mapping["country"].target_source, "user_profile")
        self.assertEqual(mapping["country"].target_path, "country")
        self.assertEqual(mapping["preferred"].target_source, "user_profile")
        self.assertEqual(mapping["preferred"].target_path, "full_name")
        self.assertEqual(mapping["gender"].target_source, "constant")
        self.assertEqual(mapping["gender"].target_path, "decline_self_identification")
        self.assertEqual(mapping["message"].target_source, "application")
        self.assertEqual(mapping["message"].target_path, "cover_letter_body")
        self.assertEqual(mapping["name"].target_source, "user_profile")
        self.assertEqual(mapping["name"].target_path, "full_name")
        self.assertEqual(mapping["question"].target_source, "cv_profile")
        self.assertEqual(mapping["question"].target_path, "core_skills")


if __name__ == "__main__":
    unittest.main()
