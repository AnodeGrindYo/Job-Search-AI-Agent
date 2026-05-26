from __future__ import annotations

import os
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from app.applier.sendability import (
    acquire_missing_target_company_evidence,
    acquire_official_domains_from_source_candidates,
    build_sendability_audit,
    convert_qualified_openings_to_applications,
    fetch_html_with_urllib_then_crawl4ai,
    harvest_direct_company_links,
    prepare_browser_proof_targets,
    prepare_sendability_targets,
    recover_apply_urls_from_source_candidates,
)
from app.config import load_config
from app.db import bootstrap_from_config, connect_database
from app.db.persistence.applications import create_application
from app.qualification.profile import upsert_profile


JOB_PAGE = """
<html>
  <body>
    <a href="/jobs/99/apply">Apply for another job</a>
    <a href="/jobs/42/apply">Apply for this job</a>
  </body>
</html>
"""

APPLY_FORM = """
<html>
  <body>
    <form>
      <label for="email">Email</label>
      <input id="email" name="email" type="email" required>
      <label for="first_name">First name</label>
      <input id="first_name" name="first_name" type="text" required>
      <label for="resume">CV</label>
      <input id="resume" name="resume" type="file">
    </form>
  </body>
</html>
"""


class SendabilityTargetPreparationTests(unittest.TestCase):
    def setUp(self) -> None:
        self._saved_db_path = os.environ.pop("FASTJOBCRAWLER_DB_PATH", None)
        self.root_dir = Path(tempfile.mkdtemp(prefix="fjc_sendability_")).resolve()
        config = load_config(self.root_dir)
        bootstrap_from_config(config)
        self.connection = connect_database(config.database.sqlite_path)
        upsert_profile(
            self.connection,
            first_name="Serge",
            last_name="Molina",
            email="serge@example.test",
        )

    def tearDown(self) -> None:
        self.connection.close()
        shutil.rmtree(self.root_dir, ignore_errors=True)
        if self._saved_db_path is not None:
            os.environ["FASTJOBCRAWLER_DB_PATH"] = self._saved_db_path

    def _seed_targeted_application(self) -> int:
        self.connection.execute(
            """
            INSERT INTO companies (id, name, canonical_name)
            VALUES (1, 'Acme', 'acme');
            """
        )
        self.connection.execute(
            """
            INSERT INTO job_openings (
                id, company_id, raw_title, canonical_url, relevance_score, status
            )
            VALUES (
                10, 1, 'Python Engineer',
                'https://jobs.example.test/jobs/42',
                1.0, 'qualified'
            );
            """
        )
        application = create_application(
            self.connection,
            company_id=1,
            job_opening_id=10,
            application_type="targeted",
            cover_letter_body="Dear Acme,",
        )
        self.connection.commit()
        return application.id

    def test_prepare_targets_creates_webform_target_and_template(self) -> None:
        application_id = self._seed_targeted_application()

        def fetcher(url: str) -> str:
            if url == "https://jobs.example.test/jobs/42":
                return JOB_PAGE
            if url == "https://jobs.example.test/jobs/42/apply":
                return APPLY_FORM
            raise AssertionError(f"unexpected URL: {url}")

        result = prepare_sendability_targets(
            self.connection,
            html_fetcher=fetcher,
        )

        self.assertEqual(result.scanned, 1)
        self.assertEqual(result.prepared, 1)
        self.assertEqual(result.targets[0].application_id, application_id)
        self.assertEqual(result.targets[0].target_type, "webform")
        self.assertEqual(result.after.auto_apply_selected, 1)
        self.assertEqual(result.after.channels, {"webform": 1})

    def test_dry_run_does_not_create_targets_or_templates(self) -> None:
        self._seed_targeted_application()

        result = prepare_sendability_targets(
            self.connection,
            dry_run=True,
            html_fetcher=lambda _url: JOB_PAGE,
        )

        self.assertTrue(result.dry_run)
        self.assertEqual(result.after.application_targets_total, 0)
        self.assertEqual(result.after.form_templates_total, 0)
        audit = build_sendability_audit(self.connection)
        self.assertEqual(audit.auto_apply_selected, 0)

    def test_audit_can_include_browser_agent_ready_proof_batch(self) -> None:
        application_id = self._seed_targeted_application()
        proof_file = self.root_dir / "browser-proof-batch.json"
        artifact_dir = self.root_dir / "proof-artifacts"
        artifact_dir.mkdir()
        artifacts: dict[str, str] = {}
        for name in (
            "dom_before",
            "screenshot_before",
            "dom_after",
            "screenshot_after",
            "action_log",
            "proof_result",
        ):
            path = artifact_dir / f"{name}.txt"
            path.write_text("ok", encoding="utf-8")
            artifacts[name] = str(path)
        proof_file.write_text(
            json.dumps(
                {
                    "result": {
                        "results": [
                            {
                                "application_id": application_id,
                                "status": "pre_submit_ready",
                                "submit_withheld": True,
                                "fields_seen": 3,
                                "fields_filled": 3,
                                "blockers": [],
                                "artifacts": artifacts,
                                "actions": [
                                    {
                                        "action": "fill",
                                        "selector": "#first",
                                        "status": "ok",
                                        "detail": "Serge",
                                    },
                                    {
                                        "action": "submit",
                                        "selector": None,
                                        "status": "withheld",
                                        "detail": "proof only",
                                    },
                                ],
                            }
                        ]
                    }
                }
            ),
            encoding="utf-8",
        )

        audit = build_sendability_audit(
            self.connection,
            browser_proof_batch_path=proof_file,
        )

        self.assertEqual(audit.auto_apply_selected, 0)
        self.assertEqual(audit.browser_agent_proof_scanned, 1)
        self.assertEqual(audit.browser_agent_ready, 1)
        self.assertEqual(audit.browser_agent_ready_application_ids, (application_id,))
        self.assertEqual(audit.browser_agent_only_ready, 1)
        self.assertEqual(audit.combined_ready, 1)
        self.assertEqual(audit.combined_blocked_applications, 0)
        self.assertEqual(audit.channels, {"browser_agent": 1})

    def test_prepare_targets_ignores_asset_and_accommodation_emails(self) -> None:
        self._seed_targeted_application()
        page = """
        <html>
          <body>
            <img src="logoV1@2x-abcdef.png">
            candidate_accommodations@example.test
            <a href="/jobs/42/apply">Apply</a>
          </body>
        </html>
        """

        def fetcher(url: str) -> str:
            if url == "https://jobs.example.test/jobs/42":
                return page
            if url == "https://jobs.example.test/jobs/42/apply":
                return APPLY_FORM
            raise AssertionError(f"unexpected URL: {url}")

        result = prepare_sendability_targets(
            self.connection,
            html_fetcher=fetcher,
        )

        self.assertEqual(result.prepared, 1)
        self.assertEqual(result.targets[0].target_type, "webform")

    def test_prepare_targets_rejects_external_apply_link_for_different_company(self) -> None:
        self._seed_targeted_application()
        page = """
        <html>
          <body>
            <a href="https://boards.greenhouse.io/otherco/jobs/123">Apply</a>
          </body>
        </html>
        """

        result = prepare_sendability_targets(
            self.connection,
            html_fetcher=lambda _url: page,
        )

        self.assertEqual(result.prepared, 0)
        self.assertEqual(result.skipped, {"form_analysis_failed": 1})

    def test_prepare_targets_reports_account_required_apply_link(self) -> None:
        self._seed_targeted_application()
        page = """
        <html>
          <body>
            <a href="/job-seekers/account/register?alert=Create+an+account">
              Apply now
            </a>
          </body>
        </html>
        """

        result = prepare_sendability_targets(
            self.connection,
            html_fetcher=lambda _url: page,
        )

        self.assertEqual(result.prepared, 0)
        self.assertEqual(result.skipped, {"account_required": 1})

    def test_prepare_targets_prefers_company_careers_link_over_account_gate(self) -> None:
        self._seed_targeted_application()
        page = """
        <html>
          <body>
            <a href="/job-seekers/account/register?alert=Create+an+account">
              Apply now
            </a>
            <a href="https://acme.example.test/careers">acme.example.test/careers</a>
          </body>
        </html>
        """

        def fetcher(url: str) -> str:
            if url == "https://jobs.example.test/jobs/42":
                return page
            if url == "https://acme.example.test/careers":
                return APPLY_FORM
            raise AssertionError(f"unexpected URL: {url}")

        result = prepare_sendability_targets(
            self.connection,
            html_fetcher=fetcher,
        )

        self.assertEqual(result.prepared, 1)
        self.assertEqual(result.targets[0].target_value, "https://acme.example.test/careers")

    def test_prepare_targets_uses_persisted_company_careers_url_as_fallback(self) -> None:
        self._seed_targeted_application()
        self.connection.execute(
            "UPDATE companies SET careers_url = ? WHERE id = 1;",
            ("https://acme.example.test/careers",),
        )
        self.connection.commit()
        page = """
        <html>
          <body>
            <a href="/job-seekers/account/register?alert=Create+an+account">
              Apply now
            </a>
          </body>
        </html>
        """

        def fetcher(url: str) -> str:
            if url == "https://jobs.example.test/jobs/42":
                return page
            if url == "https://acme.example.test/careers":
                return APPLY_FORM
            raise AssertionError(f"unexpected URL: {url}")

        result = prepare_sendability_targets(
            self.connection,
            html_fetcher=fetcher,
        )

        self.assertEqual(result.prepared, 1)
        self.assertEqual(result.targets[0].target_value, "https://acme.example.test/careers")

    def test_prepare_browser_proof_targets_attaches_careers_url_without_template(self) -> None:
        application_id = self._seed_targeted_application()
        self.connection.execute(
            """
            UPDATE companies
            SET domain = 'acme.example.test',
                careers_url = 'https://acme.example.test/careers/apply'
            WHERE id = 1;
            """
        )
        self.connection.commit()

        result = prepare_browser_proof_targets(self.connection)

        self.assertEqual(result.scanned, 1)
        self.assertEqual(result.prepared, 1)
        self.assertEqual(result.targets[0].application_id, application_id)
        self.assertEqual(result.targets[0].target_type, "browser")
        row = self.connection.execute(
            """
            SELECT at.apply_type, at.apply_url
            FROM applications a
            JOIN application_targets at ON at.id = a.application_target_id
            WHERE a.id = ?;
            """,
            (application_id,),
        ).fetchone()
        self.assertEqual(row, ("browser", "https://acme.example.test/careers/apply"))

    def test_prepare_browser_proof_targets_rejects_aggregator_and_account_urls(self) -> None:
        self._seed_targeted_application()
        self.connection.execute(
            """
            UPDATE companies
            SET careers_url = 'https://weworkremotely.com/remote-jobs/acme-python'
            WHERE id = 1;
            """
        )
        self.connection.commit()

        result = prepare_browser_proof_targets(self.connection)

        self.assertEqual(result.prepared, 0)
        self.assertEqual(result.skipped, {"not_browser_proof_target_url": 1})
        self.assertEqual(
            self.connection.execute("SELECT COUNT(*) FROM application_targets;").fetchone()[0],
            0,
        )

    def test_prepare_targets_analyzes_existing_application_target_apply_url(self) -> None:
        application_id = self._seed_targeted_application()
        target_id = self.connection.execute(
            """
            INSERT INTO application_targets (
                company_id,
                job_opening_id,
                apply_type,
                apply_url,
                confidence_score,
                recommended_action
            )
            VALUES (1, 10, 'webform', 'https://acme.example.test/apply', 0.7, 'submit_webform');
            """
        ).lastrowid
        self.connection.execute(
            "UPDATE applications SET application_target_id = ? WHERE id = ?;",
            (target_id, application_id),
        )
        self.connection.commit()

        result = prepare_sendability_targets(
            self.connection,
            html_fetcher=lambda _url: APPLY_FORM,
        )

        self.assertEqual(result.prepared, 1)
        self.assertEqual(result.targets[0].target_value, "https://acme.example.test/apply")
        self.assertEqual(result.after.auto_apply_selected, 1)

    def test_harvest_direct_company_links_updates_company_from_wwr_page(self) -> None:
        self._seed_targeted_application()
        self.connection.execute(
            """
            UPDATE job_openings
            SET canonical_url = 'https://weworkremotely.com/remote-jobs/acme-python-engineer'
            WHERE id = 10;
            """
        )
        self.connection.commit()
        page = """
        <html>
          <body>
            <a href="/job-seekers/account/register?alert=Create+an+account">Apply</a>
            <a href="https://acme.example.test/careers">Acme careers</a>
          </body>
        </html>
        """

        result = harvest_direct_company_links(
            self.connection,
            html_fetcher=lambda _url: page,
        )

        self.assertEqual(result.scanned, 1)
        self.assertEqual(result.found, 1)
        self.assertEqual(result.updated_companies, 1)
        row = self.connection.execute(
            "SELECT domain, careers_url FROM companies WHERE id = 1;"
        ).fetchone()
        self.assertEqual(row, ("acme.example.test", "https://acme.example.test/careers"))

    def test_harvest_direct_company_links_supports_other_aggregators(self) -> None:
        self._seed_targeted_application()
        self.connection.execute(
            """
            UPDATE job_openings
            SET canonical_url = 'https://www.remoterocketship.com/fr/entreprise/acme/emplois/python-engineer/'
            WHERE id = 10;
            """
        )
        self.connection.commit()
        page = """
        <html>
          <body>
            <a href="https://careers.acme.example.test/jobs/python-engineer">
              Postuler maintenant
            </a>
          </body>
        </html>
        """

        result = harvest_direct_company_links(
            self.connection,
            html_fetcher=lambda _url: page,
        )

        self.assertEqual(result.scanned, 1)
        self.assertEqual(result.found, 1)
        self.assertEqual(result.updated_companies, 1)

    def test_harvest_direct_company_links_rejects_social_and_privacy_links(self) -> None:
        self._seed_targeted_application()
        self.connection.execute(
            """
            UPDATE job_openings
            SET canonical_url = 'https://weworkremotely.com/remote-jobs/acme-python-engineer'
            WHERE id = 10;
            """
        )
        self.connection.commit()
        page = """
        <html>
          <body>
            <a href="https://www.instagram.com/acme">Acme Instagram</a>
            <a href="https://acme.example.test/privacy-policy-applicants">Acme privacy</a>
            <a href="https://careers.acme.example.test/cookie-policy/">Acme cookies</a>
          </body>
        </html>
        """

        result = harvest_direct_company_links(
            self.connection,
            html_fetcher=lambda _url: page,
        )

        self.assertEqual(result.scanned, 1)
        self.assertEqual(result.found, 0)
        self.assertEqual(result.updated_companies, 0)

    def test_convert_qualified_openings_to_applications_is_idempotent(self) -> None:
        self.connection.execute(
            """
            INSERT INTO companies (id, name, canonical_name)
            VALUES (1, 'Acme', 'acme');
            """
        )
        self.connection.execute(
            """
            INSERT INTO job_openings (
                id, company_id, raw_title, relevance_score, status
            )
            VALUES (10, 1, 'Python Engineer', 1.0, 'qualified');
            """
        )
        self.connection.commit()

        first = convert_qualified_openings_to_applications(self.connection)
        second = convert_qualified_openings_to_applications(self.connection)

        self.assertEqual(first.created, 1)
        self.assertEqual(len(first.application_ids), 1)
        self.assertEqual(second.created, 0)

    def test_recover_apply_urls_from_source_candidates_updates_company_careers_url(self) -> None:
        self._seed_targeted_application()
        self.connection.execute(
            """
            INSERT INTO source_candidates (
                discovered_url,
                dedupe_key,
                domain,
                title_hint,
                description_hint,
                source_name,
                source_type_candidate
            )
            VALUES (
                'https://jobs.acme.example.test/python-engineer/apply',
                'candidate-acme-apply',
                'jobs.acme.example.test',
                'Acme Python Engineer Apply',
                'Careers application page for Acme',
                'Acme Careers',
                'company_careers'
            );
            """
        )
        self.connection.commit()

        result = recover_apply_urls_from_source_candidates(self.connection)

        self.assertEqual(result.scanned, 1)
        self.assertEqual(result.found, 1)
        self.assertEqual(result.updated_companies, 1)
        row = self.connection.execute(
            "SELECT careers_url FROM companies WHERE id = 1;"
        ).fetchone()
        self.assertEqual(row[0], "https://jobs.acme.example.test/python-engineer/apply")

    def test_recover_apply_urls_rejects_generic_board_match(self) -> None:
        self._seed_targeted_application()
        self.connection.execute(
            """
            INSERT INTO source_candidates (
                discovered_url,
                dedupe_key,
                domain,
                title_hint,
                description_hint,
                source_name,
                source_type_candidate
            )
            VALUES (
                'https://weworkremotely.com/remote-jobs/acme-python-engineer',
                'candidate-acme-board',
                'weworkremotely.com',
                'Acme Python Engineer',
                'Apply through a generic board',
                'We Work Remotely',
                'remote_board'
            );
            """
        )
        self.connection.commit()

        result = recover_apply_urls_from_source_candidates(self.connection)

        self.assertEqual(result.found, 0)
        self.assertEqual(result.updated_companies, 0)
        self.assertEqual(result.skipped["no_strict_candidate_match"], 1)

    def test_recover_apply_urls_rejects_generic_token_only_match(self) -> None:
        self._seed_targeted_application()
        self.connection.execute(
            "UPDATE companies SET name = 'Acme Tech', canonical_name = 'acme-tech' WHERE id = 1;"
        )
        self.connection.execute(
            """
            INSERT INTO source_candidates (
                discovered_url,
                dedupe_key,
                domain,
                title_hint,
                description_hint,
                source_name,
                source_type_candidate
            )
            VALUES (
                'https://www.aijobs.tech/fr/j/hire/',
                'candidate-generic-tech',
                'www.aijobs.tech',
                'Recruter',
                'Generic hiring page',
                'AI Jobs',
                'unknown'
            );
            """
        )
        self.connection.commit()

        result = recover_apply_urls_from_source_candidates(self.connection)

        self.assertEqual(result.found, 0)
        self.assertEqual(result.updated_companies, 0)

    def test_recover_apply_urls_dry_run_does_not_update_company(self) -> None:
        self._seed_targeted_application()
        self.connection.execute(
            """
            INSERT INTO source_candidates (
                discovered_url,
                dedupe_key,
                domain,
                title_hint,
                description_hint,
                source_name,
                source_type_candidate
            )
            VALUES (
                'https://careers.acme.example.test/jobs/python-engineer',
                'candidate-acme-careers',
                'careers.acme.example.test',
                'Acme careers',
                'Job application page',
                'Acme',
                'company_careers'
            );
            """
        )
        self.connection.commit()

        result = recover_apply_urls_from_source_candidates(self.connection, dry_run=True)

        self.assertTrue(result.dry_run)
        self.assertEqual(result.found, 1)
        row = self.connection.execute(
            "SELECT careers_url FROM companies WHERE id = 1;"
        ).fetchone()
        self.assertIsNone(row[0])

    def test_acquire_company_apply_evidence_creates_target_from_official_domain(self) -> None:
        application_id = self._seed_targeted_application()
        self.connection.execute(
            "UPDATE companies SET domain = 'acme.example.test', careers_url = NULL WHERE id = 1;"
        )
        self.connection.commit()
        homepage = """
        <html>
          <body>
            <a href="/careers/python-engineer/apply">Apply now</a>
          </body>
        </html>
        """

        result = acquire_missing_target_company_evidence(
            self.connection,
            html_fetcher=lambda _url: homepage,
        )

        self.assertEqual(result.scanned, 1)
        self.assertEqual(result.found, 1)
        self.assertEqual(result.targets_created, 1)
        row = self.connection.execute(
            "SELECT application_target_id FROM applications WHERE id = ?;",
            (application_id,),
        ).fetchone()
        self.assertIsNotNone(row[0])

    def test_acquire_company_apply_evidence_rejects_unrelated_ats_link(self) -> None:
        self._seed_targeted_application()
        self.connection.execute(
            "UPDATE companies SET domain = 'acme.example.test', careers_url = NULL WHERE id = 1;"
        )
        self.connection.commit()
        homepage = """
        <html>
          <body>
            <a href="https://jobs.ashbyhq.com/otherco/123">Apply now</a>
          </body>
        </html>
        """

        result = acquire_missing_target_company_evidence(
            self.connection,
            html_fetcher=lambda _url: homepage,
        )

        self.assertEqual(result.found, 0)
        self.assertEqual(result.targets_created, 0)
        self.assertGreaterEqual(result.rejected["not_direct_application_endpoint"], 1)

    def test_acquire_company_apply_evidence_dry_run_does_not_create_target(self) -> None:
        self._seed_targeted_application()
        self.connection.execute(
            "UPDATE companies SET domain = 'acme.example.test', careers_url = NULL WHERE id = 1;"
        )
        self.connection.commit()
        homepage = """
        <html>
          <body>
            <a href="/jobs/python-engineer/apply">Apply now</a>
          </body>
        </html>
        """

        result = acquire_missing_target_company_evidence(
            self.connection,
            dry_run=True,
            html_fetcher=lambda _url: homepage,
        )

        self.assertTrue(result.dry_run)
        self.assertEqual(result.found, 1)
        self.assertEqual(result.targets_created, 0)
        self.assertEqual(
            self.connection.execute("SELECT COUNT(*) FROM application_targets;").fetchone()[0],
            0,
        )

    def test_acquire_official_domains_updates_strong_company_host_match(self) -> None:
        self._seed_targeted_application()
        self.connection.execute("UPDATE companies SET domain = NULL, careers_url = NULL WHERE id = 1;")
        self.connection.execute(
            """
            INSERT INTO source_candidates (
                discovered_url,
                dedupe_key,
                domain,
                title_hint,
                source_name,
                source_type_candidate
            )
            VALUES (
                'https://www.acme.example.test/careers',
                'official-acme-domain',
                'acme.example.test',
                'Acme careers',
                'Acme',
                'company_careers'
            );
            """
        )
        self.connection.commit()

        result = acquire_official_domains_from_source_candidates(self.connection)

        self.assertEqual(result.scanned_companies, 1)
        self.assertEqual(result.found, 1)
        self.assertEqual(result.updated_companies, 1)
        row = self.connection.execute(
            "SELECT domain, careers_url FROM companies WHERE id = 1;"
        ).fetchone()
        self.assertEqual(row[0], "acme.example.test")
        self.assertEqual(row[1], "https://www.acme.example.test/careers")

    def test_acquire_official_domains_rejects_generic_token_only_host_match(self) -> None:
        self._seed_targeted_application()
        self.connection.execute(
            "UPDATE companies SET name = 'Acme Cloud', canonical_name = 'acme-cloud', domain = NULL WHERE id = 1;"
        )
        self.connection.execute(
            """
            INSERT INTO source_candidates (
                discovered_url,
                dedupe_key,
                domain,
                title_hint,
                source_name,
                source_type_candidate
            )
            VALUES (
                'https://cloud.example.test/careers',
                'generic-cloud-domain',
                'cloud.example.test',
                'Cloud careers',
                'Cloud',
                'company_careers'
            );
            """
        )
        self.connection.commit()

        result = acquire_official_domains_from_source_candidates(self.connection)

        self.assertEqual(result.found, 0)
        self.assertEqual(result.updated_companies, 0)
        self.assertEqual(result.skipped["no_strict_domain_match"], 1)

    def test_acquire_official_domains_rejects_hosted_app_subdomain(self) -> None:
        self._seed_targeted_application()
        self.connection.execute(
            "UPDATE companies SET name = 'Vercel', canonical_name = 'vercel', domain = NULL WHERE id = 1;"
        )
        self.connection.execute(
            """
            INSERT INTO source_candidates (
                discovered_url,
                dedupe_key,
                domain,
                title_hint,
                source_name,
                source_type_candidate
            )
            VALUES (
                'https://demo.vercel.app/careers',
                'hosted-vercel-app',
                'demo.vercel.app',
                'Hosted app careers',
                'Vercel',
                'company_careers'
            );
            """
        )
        self.connection.commit()

        result = acquire_official_domains_from_source_candidates(self.connection)

        self.assertEqual(result.found, 0)
        self.assertEqual(result.updated_companies, 0)

    def test_acquire_official_domains_dry_run_does_not_update_company(self) -> None:
        self._seed_targeted_application()
        self.connection.execute("UPDATE companies SET domain = NULL, careers_url = NULL WHERE id = 1;")
        self.connection.execute(
            """
            INSERT INTO source_candidates (
                discovered_url,
                dedupe_key,
                domain,
                title_hint,
                source_name,
                source_type_candidate
            )
            VALUES (
                'https://acme.example.test/jobs',
                'official-acme-domain-dry-run',
                'acme.example.test',
                'Acme jobs',
                'Acme',
                'company_careers'
            );
            """
        )
        self.connection.commit()

        result = acquire_official_domains_from_source_candidates(self.connection, dry_run=True)

        self.assertTrue(result.dry_run)
        self.assertEqual(result.found, 1)
        row = self.connection.execute("SELECT domain FROM companies WHERE id = 1;").fetchone()
        self.assertIsNone(row[0])

    def test_auto_fetcher_falls_back_to_crawl4ai(self) -> None:
        calls: list[str] = []

        def failing_fetch(_url: str, *, timeout_seconds: int = 20) -> str:
            calls.append("urllib")
            raise RuntimeError("blocked")

        def browser_fetch(_url: str) -> str:
            calls.append("crawl4ai")
            return "<html>ok</html>"

        from unittest.mock import patch

        with patch("app.applier.sendability.fetch_html", side_effect=failing_fetch):
            with patch("app.applier.sendability.fetch_html_with_crawl4ai", side_effect=browser_fetch):
                html = fetch_html_with_urllib_then_crawl4ai("https://example.test")

        self.assertEqual(html, "<html>ok</html>")
        self.assertEqual(calls, ["urllib", "crawl4ai"])


if __name__ == "__main__":
    unittest.main()
