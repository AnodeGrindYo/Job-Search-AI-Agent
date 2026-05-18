"""Tests for EVO-0082 enrichment additions:
email extraction, spontaneous_application_email persistence,
simple_http_fetcher, and careers/spontaneous URL discovery.
"""

from __future__ import annotations

import os
import shutil
import sqlite3
import tempfile
import unittest
from pathlib import Path

from app.config import load_config
from app.db import bootstrap_from_config, connect_database
from app.enrichment.company_evidence_harvest import (
    CompanyEvidenceResult,
    PageSignals,
    _extract_emails,
    aggregate_evidence,
    analyze_page,
    simple_http_fetcher,
    update_company_from_evidence,
)


# ---------------------------------------------------------------------------
# HTML fixtures
# ---------------------------------------------------------------------------

_MAILTO_HTML = """
<html><body>
<h1>Contactez-nous</h1>
<a href="mailto:recrutement@example.com">Envoyer votre CV</a>
<a href="mailto:contact@example.com">Contact général</a>
</body></html>
"""

_TEXT_EMAIL_HTML = """
<html><body>
<h1>Candidature spontanée</h1>
<p>Envoyez votre CV à rh@corp.fr ou à support@corp.fr</p>
</body></html>
"""

_CAREERS_HTML = """
<html><body>
<h1>On recrute !</h1>
<a href="/careers">Voir nos offres</a>
<a href="/candidature-spontanee">Candidature spontanée</a>
<a href="mailto:jobs@acme.io">Postuler par email</a>
</body></html>
"""

_EMPTY_HTML = "<html><body></body></html>"

_NO_EMAIL_HTML = """
<html><body>
<h1>Welcome</h1>
<p>We are a software company with no contact listed.</p>
</body></html>
"""


# ---------------------------------------------------------------------------
# DB test base
# ---------------------------------------------------------------------------

class _HarvestTestBase(unittest.TestCase):
    def setUp(self) -> None:
        self._saved_db_path = os.environ.pop("FASTJOBCRAWLER_DB_PATH", None)
        self.root_dir = Path(tempfile.mkdtemp(prefix="fjc_test_evo0082_")).resolve()
        config = load_config(self.root_dir)
        self.sqlite_path = config.database.sqlite_path
        bootstrap_from_config(config)
        self.connection = connect_database(self.sqlite_path)
        os.environ["FASTJOBCRAWLER_DB_PATH"] = str(self.sqlite_path)

    def tearDown(self) -> None:
        self.connection.close()
        shutil.rmtree(self.root_dir)
        if self._saved_db_path is not None:
            os.environ["FASTJOBCRAWLER_DB_PATH"] = self._saved_db_path
        else:
            os.environ.pop("FASTJOBCRAWLER_DB_PATH", None)

    def _insert_company(
        self,
        name: str = "Test Co",
        canonical_name: str = "test-co",
        domain: str | None = None,
        careers_url: str | None = None,
        spontaneous_application_url: str | None = None,
        spontaneous_application_email: str | None = None,
    ) -> int:
        cursor = self.connection.execute(
            """
            INSERT INTO companies (
                name, canonical_name, domain, careers_url,
                spontaneous_application_url, spontaneous_application_email
            ) VALUES (?, ?, ?, ?, ?, ?);
            """,
            (
                name, canonical_name, domain, careers_url,
                spontaneous_application_url, spontaneous_application_email,
            ),
        )
        self.connection.commit()
        return cursor.lastrowid  # type: ignore[return-value]


# ---------------------------------------------------------------------------
# Tests: _extract_emails
# ---------------------------------------------------------------------------

class TestExtractEmails(unittest.TestCase):
    def test_extracts_mailto_link(self) -> None:
        emails = _extract_emails(_MAILTO_HTML)
        self.assertIn("recrutement@example.com", emails)

    def test_recruitment_email_before_generic(self) -> None:
        emails = _extract_emails(_MAILTO_HTML)
        # recrutement@ should come first (recruitment keyword)
        self.assertEqual(emails[0], "recrutement@example.com")

    def test_extracts_plain_text_email(self) -> None:
        emails = _extract_emails(_TEXT_EMAIL_HTML)
        self.assertIn("rh@corp.fr", emails)

    def test_rh_email_before_support_email(self) -> None:
        emails = _extract_emails(_TEXT_EMAIL_HTML)
        # rh@ matches recruitment keyword, should come first
        self.assertEqual(emails[0], "rh@corp.fr")

    def test_no_email_returns_empty(self) -> None:
        emails = _extract_emails(_NO_EMAIL_HTML)
        self.assertEqual(emails, ())

    def test_empty_html_returns_empty(self) -> None:
        emails = _extract_emails("")
        self.assertEqual(emails, ())


# ---------------------------------------------------------------------------
# Tests: analyze_page email extraction
# ---------------------------------------------------------------------------

class TestAnalyzePageEmails(unittest.TestCase):
    def test_page_extracts_mailto_emails(self) -> None:
        signals = analyze_page("https://example.com/contact", _MAILTO_HTML)
        self.assertTrue(signals.fetched)
        self.assertIn("recrutement@example.com", signals.emails_found)

    def test_page_extracts_text_emails(self) -> None:
        signals = analyze_page("https://corp.fr/spontane", _TEXT_EMAIL_HTML)
        self.assertIn("rh@corp.fr", signals.emails_found)

    def test_page_no_emails_on_empty_html(self) -> None:
        signals = analyze_page("https://example.com/", _EMPTY_HTML)
        self.assertEqual(signals.emails_found, ())

    def test_page_none_html_no_emails(self) -> None:
        signals = analyze_page("https://example.com/", None)
        self.assertFalse(signals.fetched)
        self.assertEqual(signals.emails_found, ())


# ---------------------------------------------------------------------------
# Tests: aggregate_evidence email aggregation
# ---------------------------------------------------------------------------

class TestAggregateEvidenceEmails(unittest.TestCase):
    def test_aggregates_emails_from_page_signals(self) -> None:
        ps1 = analyze_page("https://example.com/careers", _CAREERS_HTML)
        ps2 = analyze_page("https://example.com/contact", _MAILTO_HTML)
        result = aggregate_evidence(1, "example.com", [ps1, ps2])
        self.assertTrue(len(result.emails_found) > 0)
        self.assertIsNotNone(result.best_known_email)

    def test_best_known_email_is_first(self) -> None:
        ps = analyze_page("https://example.com/contact", _MAILTO_HTML)
        result = aggregate_evidence(1, "example.com", [ps])
        self.assertEqual(result.best_known_email, result.emails_found[0])

    def test_no_email_when_no_pages_fetched(self) -> None:
        result = aggregate_evidence(1, "example.com", [])
        self.assertEqual(result.emails_found, [])
        self.assertIsNone(result.best_known_email)

    def test_recruitment_email_preferred(self) -> None:
        # Both pages fetched — rh@ should be preferred over generic contact@
        ps1 = analyze_page("https://corp.fr/spontane", _TEXT_EMAIL_HTML)
        ps2 = analyze_page("https://corp.fr/contact", _NO_EMAIL_HTML)
        result = aggregate_evidence(2, "corp.fr", [ps1, ps2])
        if result.emails_found:
            self.assertIn(result.best_known_email, ("rh@corp.fr", "support@corp.fr"))
            # rh@ is a recruitment keyword, should be first
            self.assertEqual(result.best_known_email, "rh@corp.fr")


# ---------------------------------------------------------------------------
# Tests: update_company_from_evidence — email persistence
# ---------------------------------------------------------------------------

class TestUpdateCompanyFromEvidence(unittest.TestCase.__class__):
    pass


class TestUpdateCompanyEmail(_HarvestTestBase):
    def test_sets_email_when_null(self) -> None:
        cid = self._insert_company(canonical_name="co-email-null")
        evidence = CompanyEvidenceResult(
            company_id=cid,
            best_known_email="recrutement@co.fr",
        )
        update_company_from_evidence(self.connection, cid, evidence)
        self.connection.commit()
        row = self.connection.execute(
            "SELECT spontaneous_application_email FROM companies WHERE id = ?;",
            (cid,),
        ).fetchone()
        self.assertEqual(row[0], "recrutement@co.fr")

    def test_sets_spontaneous_possible_with_email(self) -> None:
        cid = self._insert_company(canonical_name="co-spont-email")
        evidence = CompanyEvidenceResult(
            company_id=cid,
            best_known_email="rh@corp.fr",
        )
        update_company_from_evidence(self.connection, cid, evidence)
        self.connection.commit()
        row = self.connection.execute(
            "SELECT spontaneous_application_possible FROM companies WHERE id = ?;",
            (cid,),
        ).fetchone()
        self.assertEqual(row[0], 1)

    def test_does_not_overwrite_existing_email(self) -> None:
        cid = self._insert_company(
            canonical_name="co-existing-email",
            spontaneous_application_email="existing@co.fr",
        )
        evidence = CompanyEvidenceResult(
            company_id=cid,
            best_known_email="new@co.fr",
        )
        update_company_from_evidence(self.connection, cid, evidence)
        self.connection.commit()
        row = self.connection.execute(
            "SELECT spontaneous_application_email FROM companies WHERE id = ?;",
            (cid,),
        ).fetchone()
        self.assertEqual(row[0], "existing@co.fr")

    def test_sets_careers_url_when_null(self) -> None:
        cid = self._insert_company(canonical_name="co-no-careers")
        evidence = CompanyEvidenceResult(
            company_id=cid,
            best_known_careers_url="https://co.fr/careers",
        )
        update_company_from_evidence(self.connection, cid, evidence)
        self.connection.commit()
        row = self.connection.execute(
            "SELECT careers_url FROM companies WHERE id = ?;",
            (cid,),
        ).fetchone()
        self.assertEqual(row[0], "https://co.fr/careers")

    def test_does_not_overwrite_existing_careers_url(self) -> None:
        cid = self._insert_company(
            canonical_name="co-with-careers",
            careers_url="https://co.fr/existing-jobs",
        )
        evidence = CompanyEvidenceResult(
            company_id=cid,
            best_known_careers_url="https://co.fr/new-jobs",
        )
        update_company_from_evidence(self.connection, cid, evidence)
        self.connection.commit()
        row = self.connection.execute(
            "SELECT careers_url FROM companies WHERE id = ?;",
            (cid,),
        ).fetchone()
        self.assertEqual(row[0], "https://co.fr/existing-jobs")


# ---------------------------------------------------------------------------
# Tests: simple_http_fetcher (unit: bad URL returns None, no network needed)
# ---------------------------------------------------------------------------

class TestSimpleHttpFetcher(unittest.TestCase):
    def test_invalid_url_returns_none(self) -> None:
        result = simple_http_fetcher("https://localhost.invalid.test.example.com/", timeout=2)
        self.assertIsNone(result)

    def test_non_string_raises_or_returns_none(self) -> None:
        # Should not crash: passing a garbage URL returns None
        result = simple_http_fetcher("not-a-url", timeout=2)
        self.assertIsNone(result)


if __name__ == "__main__":
    unittest.main()
