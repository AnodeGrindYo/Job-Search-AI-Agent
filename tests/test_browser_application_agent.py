from __future__ import annotations

import os
import shutil
import tempfile
import unittest
from pathlib import Path

from app.applier.browser_agent import (
    BrowserField,
    BrowserNavigationTarget,
    SeleniumBrowserSession,
    _javascript_navigation_targets,
    _navigation_reject_reason,
    _selector_for_element,
    _stable_selector_for_element,
    is_browser_agent_ready,
    run_browser_application_proof,
    run_browser_application_proof_batch,
)
from app.config import load_config
from app.db import bootstrap_from_config, connect_database
from app.db.persistence import create_application_target
from app.db.persistence.applications import create_application
from app.qualification.profile import upsert_profile


class BrowserApplicationAgentTests(unittest.TestCase):
    def setUp(self) -> None:
        self._saved_db = os.environ.pop("FASTJOBCRAWLER_DB_PATH", None)
        self.root_dir = Path(tempfile.mkdtemp(prefix="fjc_browser_agent_")).resolve()
        config = load_config(self.root_dir)
        bootstrap_from_config(config)
        self.connection = connect_database(config.database.sqlite_path)
        upsert_profile(
            self.connection,
            first_name="Serge",
            last_name="Molina",
            email="serge@example.test",
        )
        self.connection.execute(
            """
            INSERT INTO companies (id, name, canonical_name)
            VALUES (1, 'Acme', 'acme');
            """
        )
        self.connection.commit()

    def tearDown(self) -> None:
        self.connection.close()
        shutil.rmtree(self.root_dir, ignore_errors=True)
        if self._saved_db is not None:
            os.environ["FASTJOBCRAWLER_DB_PATH"] = self._saved_db

    def _seed_application(self) -> int:
        target = create_application_target(
            self.connection,
            company_id=1,
            apply_type="browser",
            apply_url="https://acme.example.test/apply",
        )
        application = create_application(
            self.connection,
            company_id=1,
            application_target_id=target.id,
            application_type="targeted",
            cover_letter_body="Dear Acme, I would like to apply.",
        )
        self.connection.commit()
        return application.id

    def test_browser_agent_reaches_pre_submit_state_and_writes_artifacts(self) -> None:
        application_id = self._seed_application()
        browser = FakeBrowserSession(
            fields=[
                BrowserField("#first", "First name", required=True),
                BrowserField("#last", "Last name", required=True),
                BrowserField("#email", "Email", field_type="email", required=True),
                BrowserField("#cover", "Cover letter", field_type="textarea", required=True),
            ]
        )
        output_dir = self.root_dir / "proof"

        result = run_browser_application_proof(
            self.connection,
            application_id,
            output_dir=output_dir,
            browser=browser,
        )

        self.assertEqual(result.status, "pre_submit_ready")
        self.assertTrue(result.submit_withheld)
        self.assertEqual(result.fields_seen, 4)
        self.assertEqual(result.fields_filled, 4)
        self.assertEqual(result.blockers, [])
        self.assertTrue(is_browser_agent_ready(result))
        self.assertIn(("open", "https://acme.example.test/apply"), browser.events)
        self.assertNotIn(("submit", None), browser.events)
        for path in result.artifacts.values():
            self.assertTrue(Path(path).exists(), path)

    def test_browser_agent_blocks_required_missing_profile_field(self) -> None:
        application_id = self._seed_application()
        browser = FakeBrowserSession(
            fields=[BrowserField("#linkedin", "LinkedIn", required=True)]
        )

        result = run_browser_application_proof(
            self.connection,
            application_id,
            output_dir=self.root_dir / "proof-missing",
            browser=browser,
        )

        self.assertEqual(result.status, "blocked")
        self.assertEqual(result.fields_filled, 0)
        self.assertEqual(result.blockers, ["#linkedin:missing_linkedin"])
        self.assertTrue(result.submit_withheld)

    def test_browser_agent_blocks_account_password_even_when_not_required(self) -> None:
        application_id = self._seed_application()
        browser = FakeBrowserSession(
            fields=[BrowserField("#password", "Create account password", field_type="password")]
        )

        result = run_browser_application_proof(
            self.connection,
            application_id,
            output_dir=self.root_dir / "proof-password",
            browser=browser,
        )

        self.assertEqual(result.status, "blocked")
        self.assertEqual(result.fields_filled, 0)
        self.assertEqual(result.blockers, ["#password:account_password_required"])
        self.assertFalse(is_browser_agent_ready(result))
        self.assertTrue(result.submit_withheld)

    def test_browser_agent_ready_rejects_skipped_missing_document(self) -> None:
        application_id = self._seed_application()
        browser = FakeBrowserSession(
            fields=[
                BrowserField("#first", "First name", required=True),
                BrowserField("#resume", "Resume", field_type="file"),
            ]
        )

        result = run_browser_application_proof(
            self.connection,
            application_id,
            output_dir=self.root_dir / "proof-missing-document",
            browser=browser,
        )

        self.assertEqual(result.status, "blocked")
        self.assertFalse(is_browser_agent_ready(result))

    def test_browser_agent_does_not_upload_cv_as_cover_letter_file(self) -> None:
        application_id = self._seed_application()
        cv_path = self.root_dir / "cv.pdf"
        cv_path.write_bytes(b"%PDF-1.4")
        browser = FakeBrowserSession(
            fields=[BrowserField("#cover", "Cover letter", field_type="file")]
        )

        result = run_browser_application_proof(
            self.connection,
            application_id,
            output_dir=self.root_dir / "proof-cover-file",
            browser=browser,
            cv_file_path=str(cv_path),
        )

        self.assertEqual(result.status, "blocked")
        self.assertFalse(is_browser_agent_ready(result))
        self.assertEqual(browser.events.count(("attach_file", f"#cover={cv_path}")), 0)

    def test_browser_agent_uploads_explicit_cover_letter_file(self) -> None:
        application_id = self._seed_application()
        cover_letter_path = self.root_dir / "cover-letter.txt"
        cover_letter_path.write_text("Dear Acme", encoding="utf-8")
        browser = FakeBrowserSession(
            fields=[BrowserField("#cover", "Cover letter", field_type="file")]
        )

        result = run_browser_application_proof(
            self.connection,
            application_id,
            output_dir=self.root_dir / "proof-cover-upload",
            browser=browser,
            cover_letter_file_path=str(cover_letter_path),
        )

        self.assertEqual(result.status, "pre_submit_ready")
        self.assertTrue(is_browser_agent_ready(result))
        self.assertIn(
            ("attach_file", f"#cover={cover_letter_path.resolve()}"),
            browser.events,
        )

    def test_browser_agent_batch_counts_ready_and_strict_blocked_proofs(self) -> None:
        ready_application_id = self._seed_application()
        blocked_application_id = self._seed_application()
        fields_by_application_id = {
            ready_application_id: [
                BrowserField("#first", "First name", required=True),
                BrowserField("#last", "Last name", required=True),
                BrowserField("#email", "Email", field_type="email", required=True),
            ],
            blocked_application_id: [
                BrowserField("#password", "Create account password", field_type="password"),
            ],
        }

        def browser_factory(application_id: int) -> FakeBrowserSession:
            return FakeBrowserSession(fields=fields_by_application_id[application_id])

        result = run_browser_application_proof_batch(
            self.connection,
            output_dir=self.root_dir / "batch-proof",
            browser_factory=browser_factory,
        )

        self.assertEqual(result.scanned, 2)
        self.assertEqual(result.browser_agent_ready, 1)
        self.assertEqual(result.blocked, 1)
        self.assertEqual(result.failed, 0)
        self.assertEqual(result.blocker_counts, {"account_password_required": 1})
        self.assertEqual(result.profile_completion_missing, {})
        self.assertEqual(
            [item.status for item in result.results],
            ["pre_submit_ready", "blocked"],
        )
        for proof_result in result.results:
            if proof_result.status == "pre_submit_ready":
                self.assertTrue(is_browser_agent_ready(proof_result))

    def test_browser_agent_batch_retries_transient_browser_failure(self) -> None:
        application_id = self._seed_application()
        attempts = 0

        def browser_factory(_application_id: int) -> FakeBrowserSession:
            nonlocal attempts
            attempts += 1
            if attempts == 1:
                raise RuntimeError("transient driver failure")
            return FakeBrowserSession(fields=[BrowserField("#first", "First name", required=True)])

        result = run_browser_application_proof_batch(
            self.connection,
            output_dir=self.root_dir / "batch-proof-retry",
            browser_factory=browser_factory,
        )

        self.assertEqual(attempts, 2)
        self.assertEqual(result.scanned, 1)
        self.assertEqual(result.failed, 0)
        self.assertEqual(result.browser_agent_ready, 1)
        self.assertEqual(result.results[0].application_id, application_id)

    def test_browser_agent_batch_counts_unfilled_skipped_fields_as_blockers(self) -> None:
        application_id = self._seed_application()

        result = run_browser_application_proof_batch(
            self.connection,
            output_dir=self.root_dir / "batch-proof-missing-doc",
            browser_factory=lambda _application_id: FakeBrowserSession(
                fields=[BrowserField("#resume", "Resume", field_type="file")]
            ),
        )

        self.assertEqual(result.scanned, 1)
        self.assertEqual(result.browser_agent_ready, 0)
        self.assertEqual(result.blocked, 1)
        self.assertEqual(result.blocker_counts, {"missing_cv_file": 1})
        self.assertEqual(result.profile_completion_missing, {})
        self.assertEqual(result.results[0].application_id, application_id)

    def test_browser_agent_resolves_location_github_and_eeo_decline(self) -> None:
        upsert_profile(
            self.connection,
            onsite_zones=["Toulouse", "France", "Remote"],
            github_username="sergemolina",
        )
        application_id = self._seed_application()
        browser = FakeBrowserSession(
            fields=[
                BrowserField("#country", "Country", field_type="select", required=True),
                BrowserField("#location", "Location", required=True),
                BrowserField("#github", "GitHub", required=True),
                BrowserField("#gender", "Gender", field_type="select", required=True),
            ]
        )

        result = run_browser_application_proof(
            self.connection,
            application_id,
            output_dir=self.root_dir / "proof-profile-derived",
            browser=browser,
        )

        self.assertEqual(result.status, "pre_submit_ready")
        self.assertTrue(is_browser_agent_ready(result))
        self.assertIn(("fill", "#country=France"), browser.events)
        self.assertIn(("fill", "#location=Toulouse"), browser.events)
        self.assertIn(("fill", "#github=https://github.com/sergemolina"), browser.events)
        self.assertIn(("fill", "#gender=DECLINE_TO_SELF_IDENTIFY"), browser.events)

    def test_browser_agent_batch_reports_profile_completion_missing(self) -> None:
        self._seed_application()

        result = run_browser_application_proof_batch(
            self.connection,
            output_dir=self.root_dir / "batch-proof-profile-missing",
            browser_factory=lambda _application_id: FakeBrowserSession(
                fields=[BrowserField("#linkedin", "LinkedIn", required=True)]
            ),
        )

        self.assertEqual(result.browser_agent_ready, 0)
        self.assertEqual(result.blocker_counts, {"missing_linkedin": 1})
        self.assertEqual(result.profile_completion_missing, {"missing_linkedin": 1})

    def test_browser_agent_does_not_block_optional_social_profile_fields(self) -> None:
        application_id = self._seed_application()
        browser = FakeBrowserSession(
            fields=[
                BrowserField("#first", "First name", required=True),
                BrowserField("#portfolio", "Portfolio"),
                BrowserField("#twitter", "Twitter"),
            ]
        )

        result = run_browser_application_proof(
            self.connection,
            application_id,
            output_dir=self.root_dir / "proof-optional-social",
            browser=browser,
        )

        self.assertEqual(result.status, "pre_submit_ready")
        self.assertTrue(is_browser_agent_ready(result))
        skipped_details = [
            action.detail for action in result.actions if action.status == "skipped"
        ]
        self.assertIn("optional_unfilled:missing_portfolio", skipped_details)
        self.assertIn("optional_unfilled:manual_required", skipped_details)

    def test_browser_agent_answers_agentic_ai_question_from_application_materials(self) -> None:
        application_id = self._seed_application()
        self.connection.execute(
            """
            UPDATE applications
            SET cover_letter_body = ?
            WHERE id = ?;
            """,
            (
                "I build local-first AI agent automation with LLM tool orchestration.",
                application_id,
            ),
        )
        self.connection.commit()
        browser = FakeBrowserSession(
            fields=[
                BrowserField(
                    "#agentic",
                    "Do you have Agentic AI experience? If yes, have you had the opportunity to build it from scratch?",
                    field_type="textarea",
                    required=True,
                )
            ]
        )

        result = run_browser_application_proof(
            self.connection,
            application_id,
            output_dir=self.root_dir / "proof-agentic-ai",
            browser=browser,
        )

        self.assertEqual(result.status, "pre_submit_ready")
        self.assertTrue(is_browser_agent_ready(result))
        self.assertTrue(
            any(
                event[0] == "fill"
                and str(event[1]).startswith("#agentic=Yes. My application materials")
                for event in browser.events
            )
        )

    def test_browser_agent_answers_safe_work_auth_visa_and_salary_questions(self) -> None:
        upsert_profile(self.connection, onsite_zones=["Toulouse", "France"])
        application_id = self._seed_application()
        browser = FakeBrowserSession(
            fields=[
                BrowserField(
                    '[name="country"]',
                    "In which country are you currently residing?",
                    field_type="select",
                    required=True,
                ),
                BrowserField(
                    '[name="work"][value="Yes"]',
                    "Do you currently have the legal right to work in the country where you reside? Yes",
                    field_type="radio",
                    required=True,
                ),
                BrowserField(
                    '[name="visa"][value="No"]',
                    "Will you require visa sponsorship either now or in the future to work in this country? No",
                    field_type="radio",
                    required=True,
                ),
                BrowserField(
                    '[name="salary"]',
                    "What are your salary expectations for this role?",
                    field_type="textarea",
                    required=True,
                ),
            ]
        )

        result = run_browser_application_proof(
            self.connection,
            application_id,
            output_dir=self.root_dir / "proof-safe-custom-fields",
            browser=browser,
        )

        self.assertEqual(result.status, "pre_submit_ready")
        self.assertTrue(is_browser_agent_ready(result))
        self.assertIn(("fill", '[name="country"]=France'), browser.events)
        self.assertIn(("fill", '[name="work"][value="Yes"]=Yes'), browser.events)
        self.assertIn(("fill", '[name="visa"][value="No"]=No'), browser.events)
        self.assertIn(("fill", '[name="salary"]=Open to discussion'), browser.events)

    def test_browser_agent_skips_non_matching_radio_options_without_blocking(self) -> None:
        application_id = self._seed_application()
        browser = FakeBrowserSession(
            fields=[
                BrowserField(
                    '[name="work"][value="Yes"]',
                    "Do you currently have the legal right to work in the country where you reside?",
                    field_type="radio",
                    required=True,
                    options=("Yes",),
                ),
                BrowserField(
                    '[name="work"][value="No"]',
                    "Do you currently have the legal right to work in the country where you reside?",
                    field_type="radio",
                    required=True,
                    options=("No",),
                ),
            ]
        )

        result = run_browser_application_proof(
            self.connection,
            application_id,
            output_dir=self.root_dir / "proof-radio-group",
            browser=browser,
        )

        self.assertEqual(result.status, "pre_submit_ready")
        self.assertTrue(is_browser_agent_ready(result))
        self.assertIn(("fill", '[name="work"][value="Yes"]=Yes'), browser.events)
        self.assertNotIn(("fill", '[name="work"][value="No"]=Yes'), browser.events)
        self.assertIn(
            ("[name=\"work\"][value=\"No\"]", "skipped", "non_matching_option:Yes"),
            [(action.selector, action.status, action.detail) for action in result.actions],
        )

    def test_browser_agent_fallback_selector_uses_visible_tag_index(self) -> None:
        first_input = FakeElement(tag_name="input", attributes={"type": "text"})
        textarea = FakeElement(tag_name="textarea", attributes={})
        second_input = FakeElement(tag_name="input", attributes={"type": "text"})
        radio = FakeElement(
            tag_name="input",
            attributes={"type": "radio", "name": "choice", "value": "Yes"},
        )

        self.assertEqual(_selector_for_element(first_input, 1), "input:nth-of-type(1)")
        self.assertEqual(_selector_for_element(textarea, 1), "textarea:nth-of-type(1)")
        self.assertEqual(_selector_for_element(second_input, 2), "input:nth-of-type(2)")
        self.assertEqual(
            _selector_for_element(radio, 3),
            '[name="choice"][value="Yes"]',
        )

    def test_browser_agent_stable_selector_marks_unidentified_field(self) -> None:
        driver = FakeSeleniumDriver(FakeSeleniumElement(tag_name="input"))
        element = driver.element

        selector = _stable_selector_for_element(driver, element, 1, 7)

        self.assertEqual(selector, '[data-fjc-browser-field="fjc-field-7"]')
        self.assertIn(
            ("setAttribute", "data-fjc-browser-field", "fjc-field-7"),
            element.events,
        )

    def test_selenium_visible_fields_keeps_file_upload_fallback_selector(self) -> None:
        element = FakeVisibleSeleniumElement(
            tag_name="input",
            attributes={"type": "file"},
        )
        session = SeleniumBrowserSession.__new__(SeleniumBrowserSession)
        session._driver = FakeVisibleSeleniumDriver([element])

        fields = session.visible_fields()

        self.assertEqual(fields[0].selector, "input:nth-of-type(1)")
        self.assertEqual(element.events, [])

    def test_browser_agent_discovers_javascript_navigation_targets(self) -> None:
        driver = FakeJavascriptNavigationDriver(
            [
                {
                    "selector": '[data-fjc-browser-nav="fjc-nav-1"]',
                    "label": "View role Platform Engineer",
                    "url": None,
                }
            ]
        )

        targets = _javascript_navigation_targets(driver, start_index=1)

        self.assertEqual(
            targets,
            [
                BrowserNavigationTarget(
                    selector='[data-fjc-browser-nav="fjc-nav-1"]',
                    label="View role Platform Engineer",
                    url=None,
                )
            ],
        )

    def test_selenium_click_uses_js_fallback_for_clickable_cards(self) -> None:
        element = FakeSeleniumElement(
            tag_name="div",
            click_exception=RuntimeError("intercepted"),
        )
        session = SeleniumBrowserSession.__new__(SeleniumBrowserSession)
        session._driver = FakeSeleniumDriver(element)

        session.click('[data-fjc-browser-nav="fjc-nav-1"]')

        self.assertIn(("click",), element.events)
        self.assertIn("arguments[0].click();", session._driver.scripts[-1])

    def test_selenium_fill_uses_js_click_fallback_for_intercepted_radio(self) -> None:
        element = FakeSeleniumElement(
            tag_name="input",
            attributes={"type": "radio"},
            click_exception=RuntimeError("intercepted"),
        )
        session = SeleniumBrowserSession.__new__(SeleniumBrowserSession)
        session._driver = FakeSeleniumDriver(element)

        session.fill("#radio", "Yes")

        self.assertIn(("click",), element.events)
        self.assertIn("arguments[0].click();", session._driver.scripts[-1])

    def test_selenium_fill_uses_js_value_fallback_for_invalid_text_input(self) -> None:
        element = FakeSeleniumElement(
            tag_name="input",
            attributes={"type": "text"},
            send_keys_exception=RuntimeError("invalid state"),
        )
        session = SeleniumBrowserSession.__new__(SeleniumBrowserSession)
        session._driver = FakeSeleniumDriver(element)

        session.fill("#text", "Serge")

        self.assertIn(("clear",), element.events)
        self.assertIn(("send_keys", "Serge"), element.events)
        self.assertEqual(session._driver.script_arguments[-1], "Serge")

    def test_browser_agent_blocks_missing_apply_url(self) -> None:
        application = create_application(
            self.connection,
            company_id=1,
            application_type="targeted",
            cover_letter_body="Dear Acme.",
        )
        self.connection.commit()
        browser = FakeBrowserSession(fields=[])

        result = run_browser_application_proof(
            self.connection,
            application.id,
            output_dir=self.root_dir / "proof-no-url",
            browser=browser,
        )

        self.assertEqual(result.status, "blocked")
        self.assertEqual(result.blockers, ["missing_apply_url"])
        self.assertEqual(browser.events, [])

    def test_browser_agent_blocks_page_without_visible_fields(self) -> None:
        application_id = self._seed_application()
        browser = FakeBrowserSession(fields=[])

        result = run_browser_application_proof(
            self.connection,
            application_id,
            output_dir=self.root_dir / "proof-no-fields",
            browser=browser,
        )

        self.assertEqual(result.status, "blocked")
        self.assertEqual(result.blockers, ["no_visible_fields"])
        self.assertFalse(is_browser_agent_ready(result))

    def test_browser_agent_navigates_from_careers_page_to_application_form(self) -> None:
        application_id = self._seed_application()
        browser = FakeBrowserSession(
            fields=[],
            navigation_targets=[
                BrowserNavigationTarget("#apply", "Apply now", "https://acme.example.test/apply/form")
            ],
            fields_by_url={
                "https://acme.example.test/apply/form": [
                    BrowserField("#first", "First name", required=True),
                    BrowserField("#last", "Last name", required=True),
                    BrowserField("#email", "Email", field_type="email", required=True),
                ]
            },
        )

        result = run_browser_application_proof(
            self.connection,
            application_id,
            output_dir=self.root_dir / "proof-navigation",
            browser=browser,
        )

        self.assertEqual(result.status, "pre_submit_ready")
        self.assertEqual(result.final_url, "https://acme.example.test/apply/form")
        self.assertTrue(is_browser_agent_ready(result))
        self.assertIn(("open", "https://acme.example.test/apply/form"), browser.events)
        self.assertIn(("fill", "#first=Serge"), browser.events)

    def test_browser_agent_waits_for_dynamic_fields(self) -> None:
        application_id = self._seed_application()
        browser = FakeBrowserSession(
            fields=[],
            delayed_fields=[
                [],
                [BrowserField("#first", "First name", required=True)],
            ],
        )

        result = run_browser_application_proof(
            self.connection,
            application_id,
            output_dir=self.root_dir / "proof-delayed-fields",
            browser=browser,
        )

        self.assertEqual(result.status, "pre_submit_ready")
        self.assertTrue(is_browser_agent_ready(result))
        self.assertIn(("fill", "#first=Serge"), browser.events)

    def test_browser_agent_accepts_known_public_form_navigation_host(self) -> None:
        application_id = self._seed_application()
        browser = FakeBrowserSession(
            fields=[],
            navigation_targets=[
                BrowserNavigationTarget(
                    "#form",
                    "Application form",
                    "https://forms.gle/example",
                )
            ],
            fields_by_url={
                "https://forms.gle/example": [
                    BrowserField("#first", "First name", required=True)
                ]
            },
        )

        result = run_browser_application_proof(
            self.connection,
            application_id,
            output_dir=self.root_dir / "proof-google-form",
            browser=browser,
        )

        self.assertEqual(result.status, "pre_submit_ready")
        self.assertTrue(is_browser_agent_ready(result))
        self.assertIn(("open", "https://forms.gle/example"), browser.events)

    def test_browser_agent_rejects_account_navigation_target(self) -> None:
        application_id = self._seed_application()
        browser = FakeBrowserSession(
            fields=[],
            navigation_targets=[
                BrowserNavigationTarget("#login", "Sign in to apply", "https://acme.example.test/login")
            ],
        )

        result = run_browser_application_proof(
            self.connection,
            application_id,
            output_dir=self.root_dir / "proof-navigation-rejected",
            browser=browser,
        )

        self.assertEqual(result.status, "blocked")
        self.assertEqual(result.blockers, ["no_visible_fields"])
        self.assertIn(
            ("navigation_reject", "navigation_rejected_account_or_policy"),
            [(action.action, action.detail) for action in result.actions],
        )
        self.assertNotIn(("click", "#login"), browser.events)

    def test_browser_agent_rejects_external_non_ats_navigation_target(self) -> None:
        application_id = self._seed_application()
        browser = FakeBrowserSession(
            fields=[],
            navigation_targets=[
                BrowserNavigationTarget("#apply", "Apply now", "https://unrelated.example.test/apply")
            ],
        )

        result = run_browser_application_proof(
            self.connection,
            application_id,
            output_dir=self.root_dir / "proof-navigation-external",
            browser=browser,
        )

        self.assertEqual(result.status, "blocked")
        self.assertEqual(result.blockers, ["no_visible_fields"])
        self.assertIn(
            ("navigation_reject", "navigation_rejected_external_host"),
            [(action.action, action.detail) for action in result.actions],
        )
        self.assertNotIn(("click", "#apply"), browser.events)

    def test_browser_agent_accepts_links_on_current_host_after_redirect(self) -> None:
        target = BrowserNavigationTarget(
            "#careers",
            "Careers",
            "https://www.vintasoftware.com/careers",
        )

        reason = _navigation_reject_reason(
            target,
            current_url="https://www.vintasoftware.com/careers",
            start_url="https://www.vinta.com.br/careers/",
        )

        self.assertIsNone(reason)

    def test_browser_agent_accepts_inhire_vagas_as_known_application_context(self) -> None:
        target = BrowserNavigationTarget(
            "#jobs",
            "Browse Open Positions",
            "https://vinta.inhire.app/vagas",
        )

        reason = _navigation_reject_reason(
            target,
            current_url="https://www.vintasoftware.com/careers",
            start_url="https://www.vinta.com.br/careers/",
        )

        self.assertIsNone(reason)

    def test_browser_agent_records_navigation_click_failure_without_crashing(self) -> None:
        application_id = self._seed_application()
        browser = FakeBrowserSession(
            fields=[],
            navigation_targets=[
                BrowserNavigationTarget("#apply", "Apply now")
            ],
            failing_click_selectors={"#apply"},
        )

        result = run_browser_application_proof(
            self.connection,
            application_id,
            output_dir=self.root_dir / "proof-navigation-click-failure",
            browser=browser,
        )

        self.assertEqual(result.status, "blocked")
        self.assertEqual(result.blockers, ["no_visible_fields"])
        self.assertIn(
            ("navigate", "browser_navigation_failed:RuntimeError"),
            [(action.action, action.detail) for action in result.actions],
        )


class FakeBrowserSession:
    def __init__(
        self,
        *,
        fields: list[BrowserField],
        navigation_targets: list[BrowserNavigationTarget] | None = None,
        fields_by_url: dict[str, list[BrowserField]] | None = None,
        failing_click_selectors: set[str] | None = None,
        delayed_fields: list[list[BrowserField]] | None = None,
    ) -> None:
        self._fields = fields
        self._navigation_targets = navigation_targets or []
        self._fields_by_url = fields_by_url or {}
        self._failing_click_selectors = failing_click_selectors or set()
        self._delayed_fields = list(delayed_fields or [])
        self._current_url = ""
        self.events: list[tuple[str, str | None]] = []

    def open(self, url: str) -> None:
        self._current_url = url
        self.events.append(("open", url))

    def visible_fields(self) -> list[BrowserField]:
        if self._delayed_fields:
            return list(self._delayed_fields.pop(0))
        if self._current_url in self._fields_by_url:
            return list(self._fields_by_url[self._current_url])
        return list(self._fields)

    def visible_navigation_targets(self) -> list[BrowserNavigationTarget]:
        return list(self._navigation_targets)

    def click(self, selector: str) -> None:
        self.events.append(("click", selector))
        if selector in self._failing_click_selectors:
            raise RuntimeError("click failed")
        for target in self._navigation_targets:
            if target.selector == selector and target.url:
                self._current_url = target.url
                return

    def current_url(self) -> str:
        return self._current_url

    def fill(self, selector: str, value: str) -> None:
        self.events.append(("fill", f"{selector}={value}"))

    def attach_file(self, selector: str, path: str) -> None:
        self.events.append(("attach_file", f"{selector}={path}"))

    def snapshot_dom(self) -> str:
        return "<html><body><form></form></body></html>"

    def screenshot(self, path: str) -> None:
        Path(path).write_bytes(b"fake-png")

    def close(self) -> None:
        self.events.append(("close", None))


class FakeElement:
    def __init__(self, *, tag_name: str, attributes: dict[str, str]) -> None:
        self.tag_name = tag_name
        self._attributes = attributes

    def get_attribute(self, name: str) -> str | None:
        return self._attributes.get(name)


class FakeSeleniumElement:
    def __init__(
        self,
        *,
        tag_name: str,
        attributes: dict[str, str] | None = None,
        click_exception: Exception | None = None,
        send_keys_exception: Exception | None = None,
    ) -> None:
        self.tag_name = tag_name
        self._attributes = attributes or {}
        self._click_exception = click_exception
        self._send_keys_exception = send_keys_exception
        self._selected = False
        self.events: list[tuple[object, ...]] = []

    def get_attribute(self, name: str) -> str | None:
        return self._attributes.get(name)

    def is_selected(self) -> bool:
        return self._selected

    def click(self) -> None:
        self.events.append(("click",))
        if self._click_exception:
            raise self._click_exception
        self._selected = True

    def clear(self) -> None:
        self.events.append(("clear",))

    def send_keys(self, value: str) -> None:
        self.events.append(("send_keys", value))
        if self._send_keys_exception:
            raise self._send_keys_exception


class FakeSeleniumDriver:
    def __init__(self, element: FakeSeleniumElement) -> None:
        self.element = element
        self.scripts: list[str] = []
        self.script_arguments: list[object] = []

    def find_element(self, _by: str, _selector: str) -> FakeSeleniumElement:
        return self.element

    def execute_script(self, script: str, *arguments: object) -> None:
        self.scripts.append(script)
        self.script_arguments.extend(arguments)
        if "setAttribute" in script and len(arguments) >= 2:
            self.element.events.append(
                ("setAttribute", "data-fjc-browser-field", arguments[1])
            )


class FakeVisibleSeleniumElement(FakeSeleniumElement):
    def __init__(
        self,
        *,
        tag_name: str,
        attributes: dict[str, str] | None = None,
    ) -> None:
        super().__init__(tag_name=tag_name, attributes=attributes)

    def is_displayed(self) -> bool:
        return True

    def is_enabled(self) -> bool:
        return True

    def find_elements(self, _by: str, _selector: str) -> list[object]:
        return []


class FakeVisibleSeleniumDriver:
    def __init__(self, elements: list[FakeVisibleSeleniumElement]) -> None:
        self.elements = elements

    def find_elements(self, _by: str, _selector: str) -> list[FakeVisibleSeleniumElement]:
        return self.elements

    def find_element(self, _by: str, _selector: str) -> FakeVisibleSeleniumElement:
        raise LookupError(_selector)

    def execute_script(self, script: str, *arguments: object) -> str:
        if "setAttribute" in script and len(arguments) >= 2:
            arguments[0].events.append(
                ("setAttribute", "data-fjc-browser-field", arguments[1])
            )
        return ""


class FakeJavascriptNavigationDriver:
    def __init__(self, targets: list[dict[str, object]]) -> None:
        self.targets = targets

    def execute_script(self, _script: str, *_arguments: object) -> list[dict[str, object]]:
        return self.targets


if __name__ == "__main__":
    unittest.main()
