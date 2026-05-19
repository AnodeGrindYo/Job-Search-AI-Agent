"""Comprehensive tests for the company evidence harvest pipeline (INIT-0052)."""

from __future__ import annotations

import json
import os
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from app.config import load_config
from app.db import bootstrap_from_config, connect_database
from app.db.persistence.company_intelligence import (
    get_company_intelligence_by_company_id,
    upsert_company_intelligence,
)
from app.enrichment.company_evidence_harvest import (
    ATS_DOMAINS,
    CompanyEvidenceResult,
    FetcherFn,
    PageSignals,
    _dedupe,
    _extract_links,
    _host_of,
    _is_application_url,
    _is_ats_url,
    _is_careers_url,
    _is_contact_url,
    _merge_field,
    _null_fetcher,
    _pick_best,
    _same_domain,
    aggregate_evidence,
    analyze_page,
    collect_candidate_urls,
    harvest_company_evidence,
    persist_evidence,
    run_evidence_harvest_pipeline,
    update_company_from_evidence,
)


# ---------------------------------------------------------------------------
# HTML fixtures for testing
# ---------------------------------------------------------------------------

_CAREERS_HTML = """
<html><body>
<h1>Careers at AcmeCorp</h1>
<p>We're hiring! Join our team in Toulouse. We have remote positions available.</p>
<p>Full-remote possible for backend developers.</p>
<a href="/jobs/software-engineer">Software Engineer - Toulouse</a>
<a href="/jobs/data-engineer">Data Engineer - Full Remote</a>
<a href="/apply">Apply now</a>
<a href="https://boards.greenhouse.io/acme">See all openings</a>
<a href="/candidature-spontanee">Candidature spontanée</a>
<a href="/contact">Contact us</a>
<p>We use machine learning and AI for our products.</p>
<p>Python, Kubernetes, Docker, CI/CD pipeline</p>
</body></html>
"""

_SIMPLE_HTML = """
<html><body>
<h1>Welcome to ExampleCorp</h1>
<p>We are a software company based in Paris, France.</p>
<a href="/careers">Careers</a>
</body></html>
"""

_SPONTANEOUS_HTML = """
<html><body>
<h1>Candidature spontanée</h1>
<p>Envoyez votre CV à recrutement@example.com</p>
<p>Nous recrutons des développeurs backend à Labège (Toulouse).</p>
</body></html>
"""

_ATS_PAGE_HTML = """
<html><body>
<h1>Jobs at AcmeCorp</h1>
<a href="https://jobs.lever.co/acmecorp/123">Backend Developer</a>
<a href="https://jobs.lever.co/acmecorp/456">Frontend Developer</a>
</body></html>
"""

_EMPTY_HTML = "<html><body></body></html>"

_AI_DATA_HTML = """
<html><body>
<h1>Our Technology</h1>
<p>We build deep learning models using PyTorch and TensorFlow.</p>
<p>Our data pipeline uses Spark and Hadoop for big data processing.</p>
<p>Looking for a data scientist to join our NLP team.</p>
</body></html>
"""

_HIRING_TOULOUSE_HTML = """
<html><body>
<h1>On recrute</h1>
<p>Nous recherchons des développeurs à Colomiers, Blagnac et Toulouse.</p>
<p>Postes ouverts en CDI. Télétravail complet possible.</p>
<p>Rejoignez notre équipe cloud engineer / SRE.</p>
</body></html>
"""


# ---------------------------------------------------------------------------
# Mock fetcher for controlled testing
# ---------------------------------------------------------------------------

def _make_fetcher(url_to_html: dict[str, str | None]) -> FetcherFn:
    """Create a test fetcher that returns HTML for known URLs, None otherwise."""
    def fetcher(url: str) -> str | None:
        return url_to_html.get(url)
    return fetcher


# ---------------------------------------------------------------------------
# Base class (same pattern as test_company_intelligence.py)
# ---------------------------------------------------------------------------

class _EvidenceTestBase(unittest.TestCase):
    """Shared setup: temp DB, bootstrap, insert helpers."""

    def setUp(self):
        self._saved_db_path = os.environ.pop("FASTJOBCRAWLER_DB_PATH", None)
        self.root_dir = Path(
            tempfile.mkdtemp(prefix="fjc_test_evharvest_")
        ).resolve()
        config = load_config(self.root_dir)
        self.sqlite_path = config.database.sqlite_path
        bootstrap_from_config(config)
        self.connection = connect_database(self.sqlite_path)
        self.env = os.environ.copy()
        self.env["PYTHONPATH"] = str(Path(__file__).parent.parent / "src")
        self.env["FASTJOBCRAWLER_SKIP_BOOTSTRAP"] = "1"
        self.env["FASTJOBCRAWLER_DB_PATH"] = str(self.sqlite_path)

    def tearDown(self):
        self.connection.close()
        shutil.rmtree(self.root_dir)
        if self._saved_db_path is not None:
            os.environ["FASTJOBCRAWLER_DB_PATH"] = self._saved_db_path
        else:
            os.environ.pop("FASTJOBCRAWLER_DB_PATH", None)

    def _insert_company(
        self,
        name="Test Co",
        canonical_name="test-co",
        domain=None,
        careers_url=None,
        spontaneous_application_possible=False,
        spontaneous_application_url=None,
        has_toulouse_presence=False,
        headquarters_city=None,
        ats_type=None,
    ):
        cursor = self.connection.execute(
            """
            INSERT INTO companies (
                name, canonical_name, domain, careers_url,
                spontaneous_application_possible, spontaneous_application_url,
                has_toulouse_presence, headquarters_city, ats_type
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?);
            """,
            (
                name, canonical_name, domain, careers_url,
                1 if spontaneous_application_possible else 0,
                spontaneous_application_url,
                1 if has_toulouse_presence else 0,
                headquarters_city,
                ats_type,
            ),
        )
        self.connection.commit()
        return cursor.lastrowid

    def _insert_opening(
        self,
        company_id,
        raw_title="Software Engineer",
        posting_url=None,
        canonical_url=None,
        source_id=None,
        status="discovered",
    ):
        cursor = self.connection.execute(
            """
            INSERT INTO job_openings (
                company_id, raw_title, posting_url, canonical_url,
                source_id, status
            ) VALUES (?, ?, ?, ?, ?, ?);
            """,
            (company_id, raw_title, posting_url, canonical_url, source_id, status),
        )
        self.connection.commit()
        return cursor.lastrowid

    def _insert_source(
        self, source_name="TestSource", source_type="job_board", root_url=None
    ):
        cursor = self.connection.execute(
            """
            INSERT INTO sources_registry (source_name, source_type, root_url)
            VALUES (?, ?, ?);
            """,
            (source_name, source_type, root_url),
        )
        self.connection.commit()
        return cursor.lastrowid


# ===================================================================
# Unit tests: helper functions
# ===================================================================

class TestHostOf(unittest.TestCase):
    def test_simple_url(self):
        self.assertEqual(_host_of("https://example.com/path"), "example.com")

    def test_url_with_port(self):
        self.assertEqual(_host_of("https://example.com:8080/path"), "example.com")

    def test_subdomain(self):
        self.assertEqual(_host_of("https://www.example.com"), "www.example.com")

    def test_empty_string(self):
        self.assertEqual(_host_of(""), "")

    def test_invalid_url(self):
        self.assertEqual(_host_of("not-a-url"), "")


class TestIsAtsUrl(unittest.TestCase):
    def test_greenhouse_url(self):
        self.assertTrue(_is_ats_url("https://boards.greenhouse.io/company/123"))

    def test_lever_url(self):
        self.assertTrue(_is_ats_url("https://jobs.lever.co/company/456"))

    def test_smartrecruiters(self):
        self.assertTrue(_is_ats_url("https://jobs.smartrecruiters.com/Company"))

    def test_welcometothejungle(self):
        self.assertTrue(_is_ats_url("https://welcometothejungle.com/en/companies/x"))

    def test_regular_url(self):
        self.assertFalse(_is_ats_url("https://example.com/careers"))

    def test_greenhouse_subdomain(self):
        self.assertTrue(_is_ats_url("https://app.greenhouse.io/boards"))

    def test_ats_domains_frozenset(self):
        self.assertIsInstance(ATS_DOMAINS, frozenset)
        self.assertIn("greenhouse.io", ATS_DOMAINS)


class TestIsCareersUrl(unittest.TestCase):
    def test_careers_path(self):
        self.assertTrue(_is_careers_url("https://example.com/careers"))

    def test_jobs_path(self):
        self.assertTrue(_is_careers_url("https://example.com/jobs"))

    def test_emploi_path(self):
        self.assertTrue(_is_careers_url("https://example.com/emploi"))

    def test_recrutement(self):
        self.assertTrue(_is_careers_url("https://example.com/recrutement"))

    def test_join_us(self):
        self.assertTrue(_is_careers_url("https://example.com/join-us"))

    def test_regular_path(self):
        self.assertFalse(_is_careers_url("https://example.com/about"))


class TestIsApplicationUrl(unittest.TestCase):
    def test_apply_path(self):
        self.assertTrue(_is_application_url("https://example.com/apply"))

    def test_postuler_path(self):
        self.assertTrue(_is_application_url("https://example.com/postuler"))

    def test_candidature(self):
        self.assertTrue(_is_application_url("https://example.com/candidature"))

    def test_regular_path(self):
        self.assertFalse(_is_application_url("https://example.com/about"))


class TestIsContactUrl(unittest.TestCase):
    def test_contact_path(self):
        self.assertTrue(_is_contact_url("https://example.com/contact"))

    def test_nous_contacter(self):
        self.assertTrue(_is_contact_url("https://example.com/nous-contacter"))

    def test_regular_path(self):
        self.assertFalse(_is_contact_url("https://example.com/about"))


class TestSameDomain(unittest.TestCase):
    def test_exact_match(self):
        self.assertTrue(_same_domain("https://acme.com/page", "acme.com"))

    def test_www_prefix(self):
        self.assertTrue(_same_domain("https://www.acme.com/page", "acme.com"))

    def test_subdomain(self):
        self.assertTrue(_same_domain("https://careers.acme.com/page", "acme.com"))

    def test_different_domain(self):
        self.assertFalse(_same_domain("https://other.com/page", "acme.com"))

    def test_none_domain(self):
        self.assertFalse(_same_domain("https://any.com/page", None))

    def test_www_in_domain(self):
        self.assertTrue(_same_domain("https://acme.com", "www.acme.com"))


class TestPickBest(unittest.TestCase):
    def test_empty_list(self):
        self.assertIsNone(_pick_best([], "acme.com"))

    def test_single_url(self):
        self.assertEqual(
            _pick_best(["https://other.com/jobs"], "acme.com"),
            "https://other.com/jobs",
        )

    def test_prefers_same_domain(self):
        candidates = [
            "https://lever.co/acme",
            "https://acme.com/careers",
            "https://other.com/jobs",
        ]
        self.assertEqual(_pick_best(candidates, "acme.com"), "https://acme.com/careers")

    def test_falls_back_to_first(self):
        candidates = [
            "https://lever.co/acme",
            "https://other.com/jobs",
        ]
        self.assertEqual(_pick_best(candidates, "acme.com"), "https://lever.co/acme")

    def test_none_domain(self):
        self.assertEqual(
            _pick_best(["https://x.com/a"], None),
            "https://x.com/a",
        )


class TestDedupe(unittest.TestCase):
    def test_removes_duplicates(self):
        self.assertEqual(
            _dedupe(["https://A.com", "https://a.com", "https://B.com"]),
            ["https://A.com", "https://B.com"],
        )

    def test_empty_list(self):
        self.assertEqual(_dedupe([]), [])

    def test_preserves_order(self):
        result = _dedupe(["https://b.com", "https://a.com", "https://b.com"])
        self.assertEqual(result, ["https://b.com", "https://a.com"])


class TestMergeField(unittest.TestCase):
    def test_both_none(self):
        self.assertIsNone(_merge_field(None, None))

    def test_existing_none(self):
        self.assertEqual(_merge_field(None, "new_data"), "new_data")

    def test_new_none(self):
        self.assertEqual(_merge_field("existing_data", None), "existing_data")

    def test_additive_merge(self):
        result = _merge_field("part_a", "part_b")
        self.assertIn("part_a", result)
        self.assertIn("part_b", result)

    def test_deduplication(self):
        result = _merge_field("part_a; part_b", "part_a; part_c")
        self.assertIn("part_a", result)
        self.assertIn("part_b", result)
        self.assertIn("part_c", result)
        # part_a should not appear twice
        self.assertEqual(result.count("part_a"), 1)


class TestExtractLinks(unittest.TestCase):
    def test_extracts_hrefs(self):
        html = '<a href="/careers">Careers</a> <a href="/about">About</a>'
        links = _extract_links(html, "https://example.com")
        self.assertEqual(len(links), 2)
        self.assertEqual(links[0][0], "https://example.com/careers")
        self.assertEqual(links[0][1], "Careers")

    def test_resolves_relative_urls(self):
        html = '<a href="/path">Link</a>'
        links = _extract_links(html, "https://example.com/page")
        self.assertEqual(links[0][0], "https://example.com/path")

    def test_deduplicates(self):
        html = '<a href="/x">A</a> <a href="/x">B</a>'
        links = _extract_links(html, "https://example.com")
        self.assertEqual(len(links), 1)

    def test_skips_anchors_and_mailto(self):
        html = '<a href="#top">Top</a> <a href="mailto:x@y.com">Mail</a>'
        links = _extract_links(html, "https://example.com")
        self.assertEqual(len(links), 0)

    def test_respects_limit(self):
        html = "".join(f'<a href="/p{i}">Link {i}</a>' for i in range(50))
        links = _extract_links(html, "https://example.com", limit=10)
        self.assertEqual(len(links), 10)

    def test_strips_html_tags_from_anchor(self):
        html = '<a href="/x"><span>Hello</span></a>'
        links = _extract_links(html, "https://example.com")
        self.assertEqual(links[0][1], "Hello")


class TestNullFetcher(unittest.TestCase):
    def test_returns_none(self):
        self.assertIsNone(_null_fetcher("https://any-url.com"))


# ===================================================================
# Unit tests: collect_candidate_urls
# ===================================================================

class TestCollectCandidateUrls(unittest.TestCase):
    def test_domain_generates_base_and_paths(self):
        urls = collect_candidate_urls(
            company_domain="acme.com",
            careers_url=None,
            spontaneous_application_url=None,
            opening_urls=[],
            source_urls=[],
        )
        self.assertIn("https://acme.com", urls)
        self.assertIn("https://acme.com/careers", urls)
        self.assertIn("https://acme.com/jobs", urls)

    def test_careers_url_included(self):
        urls = collect_candidate_urls(
            company_domain=None,
            careers_url="https://acme.com/careers",
            spontaneous_application_url=None,
            opening_urls=[],
            source_urls=[],
        )
        self.assertIn("https://acme.com/careers", urls)

    def test_spontaneous_url_included(self):
        urls = collect_candidate_urls(
            company_domain=None,
            careers_url=None,
            spontaneous_application_url="https://acme.com/candidature-spontanee",
            opening_urls=[],
            source_urls=[],
        )
        self.assertIn("https://acme.com/candidature-spontanee", urls)

    def test_opening_urls_included(self):
        urls = collect_candidate_urls(
            company_domain=None,
            careers_url=None,
            spontaneous_application_url=None,
            opening_urls=["https://board.com/job/123"],
            source_urls=[],
        )
        self.assertIn("https://board.com/job/123", urls)

    def test_source_urls_included(self):
        urls = collect_candidate_urls(
            company_domain=None,
            careers_url=None,
            spontaneous_application_url=None,
            opening_urls=[],
            source_urls=["https://source.com"],
        )
        self.assertIn("https://source.com", urls)

    def test_respects_max_pages(self):
        urls = collect_candidate_urls(
            company_domain="acme.com",
            careers_url="https://acme.com/careers",
            spontaneous_application_url=None,
            opening_urls=[f"https://x.com/{i}" for i in range(50)],
            source_urls=[],
            max_pages=5,
        )
        self.assertEqual(len(urls), 5)

    def test_deduplication(self):
        urls = collect_candidate_urls(
            company_domain="acme.com",
            careers_url="https://acme.com/careers",
            spontaneous_application_url=None,
            opening_urls=[],
            source_urls=[],
        )
        self.assertEqual(len(urls), len(set(urls)))

    def test_no_domain_no_urls(self):
        urls = collect_candidate_urls(
            company_domain=None,
            careers_url=None,
            spontaneous_application_url=None,
            opening_urls=[],
            source_urls=[],
        )
        self.assertEqual(len(urls), 0)


# ===================================================================
# Unit tests: analyze_page
# ===================================================================

class TestAnalyzePage(unittest.TestCase):
    def test_none_html_marks_fetch_failed(self):
        signals = analyze_page("https://example.com", None)
        self.assertFalse(signals.fetched)
        self.assertEqual(signals.error, "fetch_failed")

    def test_careers_page_detected(self):
        signals = analyze_page("https://example.com/careers", _CAREERS_HTML)
        self.assertTrue(signals.fetched)
        self.assertTrue(signals.is_careers_page)

    def test_hiring_signals(self):
        signals = analyze_page("https://example.com/about", _CAREERS_HTML)
        self.assertTrue(signals.has_hiring_signal)
        self.assertTrue(len(signals.hiring_matches) > 0)

    def test_remote_signals(self):
        signals = analyze_page("https://example.com", _CAREERS_HTML)
        self.assertTrue(signals.has_remote_signal)
        self.assertTrue(len(signals.remote_matches) > 0)

    def test_toulouse_signals(self):
        signals = analyze_page("https://example.com", _CAREERS_HTML)
        self.assertTrue(signals.has_toulouse_signal)
        self.assertIn("Toulouse", signals.toulouse_matches)

    def test_ai_signals(self):
        signals = analyze_page("https://example.com", _CAREERS_HTML)
        self.assertTrue(signals.has_ai_signal)

    def test_software_signals(self):
        signals = analyze_page("https://example.com", _CAREERS_HTML)
        self.assertTrue(signals.has_software_signal)

    def test_discover_ats_links(self):
        signals = analyze_page("https://example.com/careers", _CAREERS_HTML)
        self.assertTrue(len(signals.discovered_ats_links) > 0)
        self.assertTrue(
            any("greenhouse" in link for link in signals.discovered_ats_links)
        )

    def test_discover_application_links(self):
        signals = analyze_page("https://example.com/careers", _CAREERS_HTML)
        self.assertTrue(len(signals.discovered_application_links) > 0)

    def test_discover_spontaneous_links(self):
        signals = analyze_page("https://example.com/careers", _CAREERS_HTML)
        self.assertTrue(len(signals.discovered_spontaneous_links) > 0)

    def test_discover_contact_links(self):
        signals = analyze_page("https://example.com/careers", _CAREERS_HTML)
        self.assertTrue(len(signals.discovered_contact_links) > 0)

    def test_empty_html(self):
        signals = analyze_page("https://example.com", _EMPTY_HTML)
        self.assertTrue(signals.fetched)
        self.assertFalse(signals.is_careers_page)
        self.assertFalse(signals.has_remote_signal)
        self.assertFalse(signals.has_toulouse_signal)
        self.assertFalse(signals.has_ai_signal)

    def test_ats_url_detected(self):
        signals = analyze_page("https://boards.greenhouse.io/acme", _EMPTY_HTML)
        self.assertTrue(signals.is_ats_page)

    def test_application_url_detected(self):
        signals = analyze_page("https://example.com/apply", _EMPTY_HTML)
        self.assertTrue(signals.is_application_page)

    def test_contact_url_detected(self):
        signals = analyze_page("https://example.com/contact", _EMPTY_HTML)
        self.assertTrue(signals.is_contact_page)

    def test_spontaneous_content_detected(self):
        signals = analyze_page("https://example.com/page", _SPONTANEOUS_HTML)
        self.assertTrue(signals.is_spontaneous_page)

    def test_data_signals_detected(self):
        signals = analyze_page("https://example.com/tech", _AI_DATA_HTML)
        self.assertTrue(signals.has_data_signal)
        self.assertTrue(len(signals.data_matches) > 0)

    def test_ai_deep_learning_detected(self):
        signals = analyze_page("https://example.com/tech", _AI_DATA_HTML)
        self.assertTrue(signals.has_ai_signal)
        self.assertTrue(any("deep learning" in m.lower() for m in signals.ai_matches))

    def test_france_signals(self):
        signals = analyze_page("https://example.com", _SIMPLE_HTML)
        self.assertTrue(signals.has_france_signal)
        self.assertTrue(any("Paris" in m for m in signals.france_matches))

    def test_hiring_toulouse_combined(self):
        signals = analyze_page("https://example.com", _HIRING_TOULOUSE_HTML)
        self.assertTrue(signals.has_hiring_signal)
        self.assertTrue(signals.has_toulouse_signal)
        self.assertTrue(signals.has_remote_signal)
        self.assertTrue(signals.has_software_signal)

    def test_multiple_toulouse_cities(self):
        signals = analyze_page("https://example.com", _HIRING_TOULOUSE_HTML)
        # Should detect Colomiers, Blagnac, Toulouse
        self.assertTrue(len(signals.toulouse_matches) >= 3)

    def test_lever_page(self):
        signals = analyze_page("https://jobs.lever.co/company", _ATS_PAGE_HTML)
        self.assertTrue(signals.is_ats_page)

    def test_discovered_careers_links(self):
        html = '<html><body><a href="/careers">Careers</a><a href="/jobs">Jobs</a></body></html>'
        signals = analyze_page("https://example.com", html)
        self.assertTrue(len(signals.discovered_careers_links) > 0)


# ===================================================================
# Unit tests: aggregate_evidence
# ===================================================================

class TestAggregateEvidence(unittest.TestCase):
    def test_empty_signals(self):
        result = aggregate_evidence(1, "acme.com", [])
        self.assertEqual(result.company_id, 1)
        self.assertEqual(len(result.evidence_urls_scanned), 0)

    def test_single_page_aggregation(self):
        signals = analyze_page("https://acme.com/careers", _CAREERS_HTML)
        result = aggregate_evidence(1, "acme.com", [signals])
        self.assertEqual(len(result.evidence_urls_scanned), 1)
        self.assertEqual(result.evidence_urls_scanned[0], "https://acme.com/careers")
        self.assertTrue(len(result.careers_pages_found) > 0)
        self.assertTrue(len(result.remote_signals_found) > 0)
        self.assertTrue(len(result.toulouse_signals_found) > 0)
        self.assertTrue(len(result.hiring_signals_found) > 0)

    def test_ats_domain_detection(self):
        signals = analyze_page("https://boards.greenhouse.io/acme", _EMPTY_HTML)
        result = aggregate_evidence(1, "acme.com", [signals])
        self.assertIn("boards.greenhouse.io", result.ats_domains_found)

    def test_ats_from_discovered_links(self):
        signals = analyze_page("https://acme.com/careers", _CAREERS_HTML)
        result = aggregate_evidence(1, "acme.com", [signals])
        self.assertTrue(len(result.ats_domains_found) > 0)

    def test_domain_confirmed_when_fetched(self):
        signals = analyze_page("https://acme.com/page", _SIMPLE_HTML)
        result = aggregate_evidence(1, "acme.com", [signals])
        self.assertTrue(result.official_domain_confirmed)

    def test_domain_not_confirmed_for_different_host(self):
        signals = analyze_page("https://other.com/page", _SIMPLE_HTML)
        result = aggregate_evidence(1, "acme.com", [signals])
        self.assertFalse(result.official_domain_confirmed)

    def test_domain_not_confirmed_when_no_domain(self):
        signals = analyze_page("https://other.com/page", _SIMPLE_HTML)
        result = aggregate_evidence(1, None, [signals])
        self.assertFalse(result.official_domain_confirmed)

    def test_best_careers_url_prefers_same_domain(self):
        s1 = analyze_page("https://lever.co/acme/careers", _CAREERS_HTML)
        s2 = analyze_page("https://acme.com/careers", _CAREERS_HTML)
        result = aggregate_evidence(1, "acme.com", [s1, s2])
        self.assertEqual(result.best_known_careers_url, "https://acme.com/careers")

    def test_best_application_url(self):
        html = '<html><body><h1>Apply</h1></body></html>'
        s = analyze_page("https://acme.com/apply", html)
        result = aggregate_evidence(1, "acme.com", [s])
        self.assertEqual(result.best_known_application_url, "https://acme.com/apply")

    def test_best_spontaneous_url(self):
        s = analyze_page("https://acme.com/candidature-spontanee", _SPONTANEOUS_HTML)
        result = aggregate_evidence(1, "acme.com", [s])
        self.assertIsNotNone(result.best_known_spontaneous_url)

    def test_best_contact_url(self):
        s = analyze_page("https://acme.com/contact", _SIMPLE_HTML)
        result = aggregate_evidence(1, "acme.com", [s])
        self.assertIsNotNone(result.best_known_contact_or_form_url)

    def test_multiple_pages_merge_signals(self):
        s1 = analyze_page("https://acme.com", _CAREERS_HTML)
        s2 = analyze_page("https://acme.com/tech", _AI_DATA_HTML)
        result = aggregate_evidence(1, "acme.com", [s1, s2])
        self.assertTrue(len(result.ai_signals_found) > 0)
        self.assertTrue(len(result.data_signals_found) > 0)
        self.assertTrue(len(result.software_signals_found) > 0)
        self.assertEqual(len(result.evidence_urls_scanned), 2)

    def test_fetch_failed_noted(self):
        s = analyze_page("https://acme.com/down", None)
        result = aggregate_evidence(1, "acme.com", [s])
        self.assertTrue(any("fetch_failed" in n for n in result.extraction_notes))

    def test_harvested_at_set(self):
        result = aggregate_evidence(1, "acme.com", [])
        self.assertTrue(result.harvested_at.endswith("Z"))

    def test_to_dict(self):
        result = aggregate_evidence(1, "acme.com", [])
        d = result.to_dict()
        self.assertIsInstance(d, dict)
        self.assertEqual(d["company_id"], 1)
        self.assertIn("evidence_urls_scanned", d)


# ===================================================================
# CompanyEvidenceResult dataclass tests
# ===================================================================

class TestCompanyEvidenceResult(unittest.TestCase):
    def test_defaults(self):
        r = CompanyEvidenceResult(company_id=42)
        self.assertEqual(r.company_id, 42)
        self.assertEqual(r.evidence_urls_scanned, [])
        self.assertFalse(r.official_domain_confirmed)
        self.assertIsNone(r.best_known_careers_url)

    def test_to_dict(self):
        r = CompanyEvidenceResult(company_id=1, official_domain_confirmed=True)
        d = r.to_dict()
        self.assertTrue(d["official_domain_confirmed"])


# ===================================================================
# Integration tests: harvest_company_evidence (with DB)
# ===================================================================

class TestHarvestCompanyEvidence(_EvidenceTestBase):
    def test_company_not_found_raises(self):
        with self.assertRaises(ValueError):
            harvest_company_evidence(self.connection, 9999)

    def test_company_with_domain_only(self):
        cid = self._insert_company(domain="acme.com")
        fetcher = _make_fetcher({
            "https://acme.com": _SIMPLE_HTML,
            "https://acme.com/careers": _CAREERS_HTML,
            "https://acme.com/jobs": _EMPTY_HTML,
        })
        result = harvest_company_evidence(
            self.connection, cid, fetcher=fetcher
        )
        self.assertEqual(result.company_id, cid)
        self.assertTrue(result.official_domain_confirmed)
        self.assertTrue(len(result.evidence_urls_scanned) > 0)
        self.assertTrue(len(result.careers_pages_found) > 0)
        self.assertTrue(len(result.hiring_signals_found) > 0)

    def test_company_with_careers_url(self):
        cid = self._insert_company(
            domain="acme.com",
            careers_url="https://acme.com/carrieres",
        )
        fetcher = _make_fetcher({
            "https://acme.com": _SIMPLE_HTML,
            "https://acme.com/careers": _EMPTY_HTML,
            "https://acme.com/jobs": _EMPTY_HTML,
            "https://acme.com/carrieres": _CAREERS_HTML,
        })
        result = harvest_company_evidence(
            self.connection, cid, fetcher=fetcher
        )
        self.assertIn("https://acme.com/carrieres", result.evidence_urls_scanned)

    def test_company_with_spontaneous_url(self):
        cid = self._insert_company(
            domain="acme.com",
            spontaneous_application_url="https://acme.com/candidature-spontanee",
        )
        fetcher = _make_fetcher({
            "https://acme.com": _EMPTY_HTML,
            "https://acme.com/careers": _EMPTY_HTML,
            "https://acme.com/jobs": _EMPTY_HTML,
            "https://acme.com/candidature-spontanee": _SPONTANEOUS_HTML,
        })
        result = harvest_company_evidence(
            self.connection, cid, fetcher=fetcher
        )
        self.assertIn(
            "https://acme.com/candidature-spontanee",
            result.evidence_urls_scanned,
        )
        self.assertTrue(len(result.spontaneous_application_pages_found) > 0)

    def test_company_with_no_domain_no_urls(self):
        cid = self._insert_company(domain=None)
        result = harvest_company_evidence(self.connection, cid)
        self.assertEqual(len(result.evidence_urls_scanned), 0)
        self.assertEqual(len(result.careers_pages_found), 0)

    def test_includes_opening_urls(self):
        cid = self._insert_company(domain=None)
        self._insert_opening(
            cid, posting_url="https://board.com/job/123"
        )
        fetcher = _make_fetcher({
            "https://board.com/job/123": _HIRING_TOULOUSE_HTML,
        })
        result = harvest_company_evidence(
            self.connection, cid, fetcher=fetcher, include_opening_urls=True
        )
        self.assertIn("https://board.com/job/123", result.evidence_urls_scanned)
        self.assertTrue(len(result.toulouse_signals_found) > 0)

    def test_includes_source_urls(self):
        cid = self._insert_company(domain=None)
        sid = self._insert_source(
            source_name="RemoteOK",
            source_type="job_board",
            root_url="https://remoteok.com",
        )
        self._insert_opening(
            cid, posting_url="https://remoteok.com/jobs/1", source_id=sid
        )
        fetcher = _make_fetcher({
            "https://remoteok.com/jobs/1": _EMPTY_HTML,
            "https://remoteok.com": _HIRING_TOULOUSE_HTML,
        })
        result = harvest_company_evidence(
            self.connection,
            cid,
            fetcher=fetcher,
            include_opening_urls=True,
            include_source_urls=True,
        )
        self.assertIn("https://remoteok.com", result.evidence_urls_scanned)

    def test_dry_run_no_persist(self):
        cid = self._insert_company(domain="acme.com")
        fetcher = _make_fetcher({
            "https://acme.com": _CAREERS_HTML,
            "https://acme.com/careers": _CAREERS_HTML,
            "https://acme.com/jobs": _EMPTY_HTML,
        })
        result = harvest_company_evidence(
            self.connection, cid, fetcher=fetcher, dry_run=True
        )
        self.assertTrue(len(result.careers_pages_found) > 0)
        # Intelligence should NOT be persisted
        intel = get_company_intelligence_by_company_id(self.connection, cid)
        self.assertIsNone(intel)

    def test_persist_creates_intelligence(self):
        cid = self._insert_company(domain="acme.com")
        fetcher = _make_fetcher({
            "https://acme.com": _CAREERS_HTML,
            "https://acme.com/careers": _CAREERS_HTML,
            "https://acme.com/jobs": _EMPTY_HTML,
        })
        harvest_company_evidence(
            self.connection, cid, fetcher=fetcher, dry_run=False
        )
        intel = get_company_intelligence_by_company_id(self.connection, cid)
        self.assertIsNotNone(intel)
        self.assertIsNotNone(intel.hiring_signals)
        self.assertIsNotNone(intel.technical_signals)

    def test_max_pages_respected(self):
        cid = self._insert_company(domain="acme.com")
        call_count = {"n": 0}

        def counting_fetcher(url):
            call_count["n"] += 1
            return _EMPTY_HTML

        harvest_company_evidence(
            self.connection, cid, fetcher=counting_fetcher,
            max_pages_per_company=2,
        )
        self.assertLessEqual(call_count["n"], 2)

    def test_null_fetcher_all_fail(self):
        cid = self._insert_company(domain="acme.com")
        result = harvest_company_evidence(self.connection, cid)
        # All pages fail with null fetcher
        self.assertTrue(
            all("fetch_failed" in n for n in result.extraction_notes)
        )


# ===================================================================
# Integration tests: persist_evidence
# ===================================================================

class TestPersistEvidence(_EvidenceTestBase):
    def test_creates_new_intelligence(self):
        cid = self._insert_company(domain="acme.com")
        ev = CompanyEvidenceResult(
            company_id=cid,
            ai_signals_found=["machine learning", "AI"],
            software_signals_found=["Python", "backend"],
            hiring_signals_found=["We're hiring!"],
            toulouse_signals_found=["Toulouse"],
            ats_domains_found=["greenhouse.io"],
            best_known_careers_url="https://acme.com/careers",
        )
        persist_evidence(self.connection, ev)
        self.connection.commit()
        intel = get_company_intelligence_by_company_id(self.connection, cid)
        self.assertIsNotNone(intel)
        self.assertIn("greenhouse.io", intel.technical_signals)
        self.assertIn("careers_url=", intel.technical_signals)

    def test_enriches_existing_intelligence(self):
        cid = self._insert_company(domain="acme.com")
        # Pre-existing intelligence
        upsert_company_intelligence(
            self.connection,
            company_id=cid,
            summary_short="A tech company",
            summary_long=None,
            products_or_services=None,
            technical_signals="existing_tech=true",
            ai_signals=None,
            data_signals=None,
            software_signals=None,
            hiring_signals="existing_hiring=true",
            local_presence_details=None,
            why_relevant_for_user=None,
            investigation_status="snapshot_created",
            investigation_confidence=None,
        )
        self.connection.commit()

        ev = CompanyEvidenceResult(
            company_id=cid,
            ai_signals_found=["deep learning"],
            hiring_signals_found=["on recrute"],
            ats_domains_found=["lever.co"],
            best_known_careers_url="https://acme.com/careers",
        )
        persist_evidence(self.connection, ev)
        self.connection.commit()

        intel = get_company_intelligence_by_company_id(self.connection, cid)
        self.assertIsNotNone(intel)
        # Existing data preserved
        self.assertIn("existing_tech=true", intel.technical_signals)
        self.assertIn("lever.co", intel.technical_signals)
        # Summary preserved
        self.assertEqual(intel.summary_short, "A tech company")
        # Status preserved
        self.assertEqual(intel.investigation_status, "snapshot_created")

    def test_no_signals_no_crash(self):
        cid = self._insert_company(domain="acme.com")
        ev = CompanyEvidenceResult(company_id=cid)
        persist_evidence(self.connection, ev)
        self.connection.commit()
        intel = get_company_intelligence_by_company_id(self.connection, cid)
        self.assertIsNotNone(intel)
        self.assertEqual(intel.investigation_status, "evidence_harvested")

    def test_local_presence_persisted(self):
        cid = self._insert_company(domain="acme.com")
        ev = CompanyEvidenceResult(
            company_id=cid,
            toulouse_signals_found=["Toulouse", "Labège"],
            france_signals_found=["France"],
            remote_signals_found=["full-remote", "télétravail"],
        )
        persist_evidence(self.connection, ev)
        self.connection.commit()
        intel = get_company_intelligence_by_company_id(self.connection, cid)
        self.assertIsNotNone(intel.local_presence_details)
        self.assertIn("toulouse_evidence", intel.local_presence_details)
        self.assertIn("france_evidence", intel.local_presence_details)
        self.assertIn("remote_evidence", intel.local_presence_details)

    def test_data_and_software_signals_persisted(self):
        cid = self._insert_company(domain="acme.com")
        ev = CompanyEvidenceResult(
            company_id=cid,
            data_signals_found=["data engineer", "big data"],
            software_signals_found=["Python", "Kubernetes"],
        )
        persist_evidence(self.connection, ev)
        self.connection.commit()
        intel = get_company_intelligence_by_company_id(self.connection, cid)
        self.assertIn("harvest_data_signals", intel.data_signals)
        self.assertIn("harvest_software_signals", intel.software_signals)


# ===================================================================
# Integration tests: update_company_from_evidence
# ===================================================================

class TestUpdateCompanyFromEvidence(_EvidenceTestBase):
    def test_backfills_careers_url(self):
        cid = self._insert_company(domain="acme.com", careers_url=None)
        ev = CompanyEvidenceResult(
            company_id=cid,
            best_known_careers_url="https://acme.com/careers",
        )
        update_company_from_evidence(self.connection, cid, ev)
        self.connection.commit()
        row = self.connection.execute(
            "SELECT careers_url FROM companies WHERE id = ?;", (cid,)
        ).fetchone()
        self.assertEqual(row[0], "https://acme.com/careers")

    def test_does_not_overwrite_existing_careers_url(self):
        cid = self._insert_company(
            domain="acme.com",
            careers_url="https://acme.com/old-careers",
        )
        ev = CompanyEvidenceResult(
            company_id=cid,
            best_known_careers_url="https://acme.com/new-careers",
        )
        update_company_from_evidence(self.connection, cid, ev)
        self.connection.commit()
        row = self.connection.execute(
            "SELECT careers_url FROM companies WHERE id = ?;", (cid,)
        ).fetchone()
        self.assertEqual(row[0], "https://acme.com/old-careers")

    def test_backfills_spontaneous_url(self):
        cid = self._insert_company(domain="acme.com")
        ev = CompanyEvidenceResult(
            company_id=cid,
            best_known_spontaneous_url="https://acme.com/spontanee",
        )
        update_company_from_evidence(self.connection, cid, ev)
        self.connection.commit()
        row = self.connection.execute(
            "SELECT spontaneous_application_url, spontaneous_application_possible FROM companies WHERE id = ?;",
            (cid,),
        ).fetchone()
        self.assertEqual(row[0], "https://acme.com/spontanee")
        self.assertEqual(row[1], 1)

    def test_backfills_ats_type(self):
        cid = self._insert_company(domain="acme.com", ats_type=None)
        ev = CompanyEvidenceResult(
            company_id=cid,
            ats_domains_found=["lever.co", "greenhouse.io"],
        )
        update_company_from_evidence(self.connection, cid, ev)
        self.connection.commit()
        row = self.connection.execute(
            "SELECT ats_type FROM companies WHERE id = ?;", (cid,)
        ).fetchone()
        self.assertEqual(row[0], "lever.co")

    def test_does_not_overwrite_existing_ats_type(self):
        cid = self._insert_company(domain="acme.com", ats_type="workable.com")
        ev = CompanyEvidenceResult(
            company_id=cid,
            ats_domains_found=["lever.co"],
        )
        update_company_from_evidence(self.connection, cid, ev)
        self.connection.commit()
        row = self.connection.execute(
            "SELECT ats_type FROM companies WHERE id = ?;", (cid,)
        ).fetchone()
        self.assertEqual(row[0], "workable.com")

    def test_no_evidence_no_update(self):
        cid = self._insert_company(domain="acme.com")
        ev = CompanyEvidenceResult(company_id=cid)
        update_company_from_evidence(self.connection, cid, ev)
        self.connection.commit()
        row = self.connection.execute(
            "SELECT careers_url, spontaneous_application_url, ats_type FROM companies WHERE id = ?;",
            (cid,),
        ).fetchone()
        self.assertIsNone(row[0])
        self.assertIsNone(row[1])
        self.assertIsNone(row[2])

    def test_nonexistent_company_no_error(self):
        ev = CompanyEvidenceResult(
            company_id=9999,
            best_known_careers_url="https://example.com",
        )
        # Should not raise
        update_company_from_evidence(self.connection, 9999, ev)


# ===================================================================
# Integration tests: run_evidence_harvest_pipeline
# ===================================================================

class TestRunEvidenceHarvestPipeline(_EvidenceTestBase):
    def test_empty_db_no_error(self):
        result = run_evidence_harvest_pipeline(self.connection)
        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["total_selected"], 0)

    def test_single_company_by_id(self):
        cid = self._insert_company(domain="acme.com")
        fetcher = _make_fetcher({
            "https://acme.com": _CAREERS_HTML,
            "https://acme.com/careers": _CAREERS_HTML,
            "https://acme.com/jobs": _EMPTY_HTML,
        })
        result = run_evidence_harvest_pipeline(
            self.connection, company_id=cid, fetcher=fetcher
        )
        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["total_harvested"], 1)
        self.assertIn(cid, result["company_ids_harvested"])

    def test_single_company_by_canonical_name(self):
        cid = self._insert_company(
            name="Acme Corp", canonical_name="acme-corp", domain="acme.com"
        )
        fetcher = _make_fetcher({
            "https://acme.com": _SIMPLE_HTML,
            "https://acme.com/careers": _EMPTY_HTML,
            "https://acme.com/jobs": _EMPTY_HTML,
        })
        result = run_evidence_harvest_pipeline(
            self.connection, canonical_name="acme-corp", fetcher=fetcher
        )
        self.assertEqual(result["total_harvested"], 1)

    def test_company_not_found_by_id_raises(self):
        with self.assertRaises(ValueError):
            run_evidence_harvest_pipeline(self.connection, company_id=9999)

    def test_company_not_found_by_name_raises(self):
        with self.assertRaises(ValueError):
            run_evidence_harvest_pipeline(
                self.connection, canonical_name="nonexistent"
            )

    def test_limit(self):
        for i in range(5):
            self._insert_company(
                name=f"Co{i}", canonical_name=f"co-{i}", domain=f"co{i}.com"
            )
        result = run_evidence_harvest_pipeline(self.connection, limit=2)
        self.assertEqual(result["total_selected"], 2)

    def test_only_missing_skips_harvested(self):
        cid = self._insert_company(domain="acme.com")
        # Pre-set as harvested
        upsert_company_intelligence(
            self.connection,
            company_id=cid,
            summary_short=None,
            summary_long=None,
            products_or_services=None,
            technical_signals=None,
            ai_signals=None,
            data_signals=None,
            software_signals=None,
            hiring_signals=None,
            local_presence_details=None,
            why_relevant_for_user=None,
            investigation_status="evidence_harvested",
            investigation_confidence=None,
        )
        self.connection.commit()
        result = run_evidence_harvest_pipeline(
            self.connection, only_missing=True
        )
        self.assertEqual(result["total_skipped"], 1)
        self.assertEqual(result["total_harvested"], 0)

    def test_only_missing_processes_unharvested(self):
        cid = self._insert_company(domain="acme.com")
        fetcher = _make_fetcher({
            "https://acme.com": _SIMPLE_HTML,
            "https://acme.com/careers": _EMPTY_HTML,
            "https://acme.com/jobs": _EMPTY_HTML,
        })
        result = run_evidence_harvest_pipeline(
            self.connection, only_missing=True, fetcher=fetcher
        )
        self.assertEqual(result["total_harvested"], 1)
        self.assertEqual(result["total_skipped"], 0)

    def test_dry_run(self):
        cid = self._insert_company(domain="acme.com")
        fetcher = _make_fetcher({
            "https://acme.com": _CAREERS_HTML,
            "https://acme.com/careers": _EMPTY_HTML,
            "https://acme.com/jobs": _EMPTY_HTML,
        })
        result = run_evidence_harvest_pipeline(
            self.connection, dry_run=True, fetcher=fetcher
        )
        self.assertEqual(result["total_harvested"], 1)
        self.assertIn("dry_run=true", result["filters_applied"])
        # No intelligence persisted
        intel = get_company_intelligence_by_company_id(self.connection, cid)
        self.assertIsNone(intel)

    def test_multiple_companies(self):
        for i in range(3):
            self._insert_company(
                name=f"Co{i}", canonical_name=f"co-{i}", domain=f"co{i}.com"
            )
        fetcher = _make_fetcher({})  # all fail, but no crash
        result = run_evidence_harvest_pipeline(
            self.connection, fetcher=fetcher
        )
        self.assertEqual(result["total_selected"], 3)
        self.assertEqual(result["total_harvested"], 3)

    def test_filters_reported(self):
        cid = self._insert_company(domain="acme.com")
        result = run_evidence_harvest_pipeline(
            self.connection,
            company_id=cid,
            only_missing=True,
            limit=10,
            dry_run=True,
        )
        self.assertIn(f"company_id={cid}", result["filters_applied"])
        self.assertIn("only_missing=true", result["filters_applied"])
        self.assertIn("limit=10", result["filters_applied"])
        self.assertIn("dry_run=true", result["filters_applied"])

    def test_output_is_json_serializable(self):
        cid = self._insert_company(domain="acme.com")
        result = run_evidence_harvest_pipeline(self.connection)
        # Must not raise
        json.dumps(result)


# ===================================================================
# Integration tests: full pipeline with DB (end to end)
# ===================================================================

class TestEndToEndHarvest(_EvidenceTestBase):
    def _setup_rich_company(self):
        """Set up a company with domain, openings, and sources."""
        cid = self._insert_company(
            name="TechCo",
            canonical_name="techco",
            domain="techco.com",
        )
        sid = self._insert_source(
            source_name="RemoteBoard",
            source_type="job_board",
            root_url="https://remoteboard.io",
        )
        self._insert_opening(
            cid,
            raw_title="ML Engineer",
            posting_url="https://remoteboard.io/jobs/42",
            source_id=sid,
        )
        self._insert_opening(
            cid,
            raw_title="Backend Dev",
            posting_url="https://techco.com/jobs/backend",
        )
        return cid

    def test_rich_company_harvest(self):
        cid = self._setup_rich_company()
        fetcher = _make_fetcher({
            "https://techco.com": _SIMPLE_HTML,
            "https://techco.com/careers": _CAREERS_HTML,
            "https://techco.com/jobs": _ATS_PAGE_HTML,
            "https://remoteboard.io/jobs/42": _AI_DATA_HTML,
            "https://techco.com/jobs/backend": _HIRING_TOULOUSE_HTML,
            "https://remoteboard.io": _EMPTY_HTML,
        })
        result = harvest_company_evidence(
            self.connection,
            cid,
            fetcher=fetcher,
            include_opening_urls=True,
            include_source_urls=True,
        )
        self.assertTrue(result.official_domain_confirmed)
        self.assertTrue(len(result.careers_pages_found) > 0)
        self.assertTrue(len(result.ai_signals_found) > 0)
        self.assertTrue(len(result.software_signals_found) > 0)
        self.assertTrue(len(result.toulouse_signals_found) > 0)
        self.assertTrue(len(result.hiring_signals_found) > 0)
        self.assertTrue(len(result.data_signals_found) > 0)

        # Intelligence persisted
        intel = get_company_intelligence_by_company_id(self.connection, cid)
        self.assertIsNotNone(intel)
        self.assertIsNotNone(intel.technical_signals)
        self.assertIsNotNone(intel.hiring_signals)
        self.assertIsNotNone(intel.local_presence_details)
        self.assertIsNotNone(intel.ai_signals)

    def test_rich_company_backfills_company(self):
        cid = self._setup_rich_company()
        fetcher = _make_fetcher({
            "https://techco.com": _SIMPLE_HTML,
            "https://techco.com/careers": _CAREERS_HTML,
            "https://techco.com/jobs": _ATS_PAGE_HTML,
            "https://remoteboard.io/jobs/42": _EMPTY_HTML,
            "https://techco.com/jobs/backend": _EMPTY_HTML,
        })
        harvest_company_evidence(
            self.connection, cid, fetcher=fetcher,
            include_opening_urls=True,
        )
        row = self.connection.execute(
            "SELECT careers_url FROM companies WHERE id = ?;", (cid,)
        ).fetchone()
        # Should have been backfilled from evidence
        self.assertIsNotNone(row[0])

    def test_harvest_idempotent(self):
        cid = self._insert_company(domain="acme.com")
        fetcher = _make_fetcher({
            "https://acme.com": _CAREERS_HTML,
            "https://acme.com/careers": _CAREERS_HTML,
            "https://acme.com/jobs": _EMPTY_HTML,
        })
        # Harvest twice
        harvest_company_evidence(self.connection, cid, fetcher=fetcher)
        harvest_company_evidence(self.connection, cid, fetcher=fetcher)
        intel = get_company_intelligence_by_company_id(self.connection, cid)
        self.assertIsNotNone(intel)
        # No duplicated signals due to merge
        parts = intel.technical_signals.split(";")
        stripped = [p.strip() for p in parts if p.strip()]
        self.assertEqual(len(stripped), len(set(stripped)))


# ===================================================================
# CLI subprocess tests
# ===================================================================

class TestCLIHarvestIntelligence(_EvidenceTestBase):
    """Test the CLI command via subprocess."""

    def _run_cli(self, *args):
        cmd = [
            sys.executable, "-m", "app.cli.main",
            "companies", "harvest-intelligence",
            *args,
        ]
        return subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            env=self.env,
            cwd=str(Path(__file__).parent.parent / "src"),
            timeout=30,
        )

    def test_help_flag(self):
        result = self._run_cli("--help")
        self.assertEqual(result.returncode, 0)
        self.assertIn("harvest-intelligence", result.stdout)

    def test_harvest_single_company(self):
        cid = self._insert_company(domain="acme.com")
        result = self._run_cli(
            "--company-id", str(cid),
            "--max-pages-per-company", "0",
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        output = json.loads(result.stdout)
        self.assertEqual(output["total_harvested"], 1)

    def test_harvest_by_canonical_name(self):
        self._insert_company(
            name="TestCo", canonical_name="test-co", domain="test.com"
        )
        result = self._run_cli(
            "--canonical-name", "test-co",
            "--max-pages-per-company", "0",
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        output = json.loads(result.stdout)
        self.assertEqual(output["total_harvested"], 1)

    def test_nonexistent_company_returns_error(self):
        result = self._run_cli("--company-id", "9999")
        self.assertEqual(result.returncode, 2)
        error_output = json.loads(result.stderr)
        self.assertIn("error", error_output)

    def test_dry_run_flag(self):
        cid = self._insert_company(domain="acme.com")
        result = self._run_cli("--company-id", str(cid), "--dry-run")
        self.assertEqual(result.returncode, 0, result.stderr)
        output = json.loads(result.stdout)
        self.assertIn("dry_run=true", output["filters_applied"])

    def test_limit_flag(self):
        for i in range(5):
            self._insert_company(
                name=f"Co{i}", canonical_name=f"co-{i}", domain=f"co{i}.com"
            )
        result = self._run_cli("--limit", "2", "--dry-run")
        self.assertEqual(result.returncode, 0, result.stderr)
        output = json.loads(result.stdout)
        self.assertEqual(output["total_selected"], 2)

    def test_only_missing_flag(self):
        cid = self._insert_company(domain="acme.com")
        result = self._run_cli("--only-missing", "--max-pages-per-company", "0")
        self.assertEqual(result.returncode, 0, result.stderr)
        output = json.loads(result.stdout)
        self.assertIn("only_missing=true", output["filters_applied"])

    def test_all_companies_no_flags(self):
        self._insert_company(
            name="Co1", canonical_name="co-1", domain="co1.com"
        )
        self._insert_company(
            name="Co2", canonical_name="co-2", domain="co2.com"
        )
        result = self._run_cli("--max-pages-per-company", "0")
        self.assertEqual(result.returncode, 0, result.stderr)
        output = json.loads(result.stdout)
        self.assertEqual(output["total_selected"], 2)


# ===================================================================
# Signal pattern tests (regex validation)
# ===================================================================

class TestSignalPatterns(unittest.TestCase):
    """Test that the regex patterns match expected terms in HTML content."""

    def test_remote_patterns_match(self):
        signals = analyze_page("https://x.com", "<html><body>Full-remote position available</body></html>")
        self.assertTrue(signals.has_remote_signal)

    def test_remote_teletravail(self):
        signals = analyze_page("https://x.com", "<html><body>Télétravail complet</body></html>")
        self.assertTrue(signals.has_remote_signal)

    def test_remote_hybrid(self):
        signals = analyze_page("https://x.com", "<html><body>Mode hybride possible</body></html>")
        self.assertTrue(signals.has_remote_signal)

    def test_toulouse_labege(self):
        signals = analyze_page("https://x.com", "<html><body>Nos bureaux à Labège</body></html>")
        self.assertTrue(signals.has_toulouse_signal)

    def test_toulouse_blagnac(self):
        signals = analyze_page("https://x.com", "<html><body>Centre Blagnac</body></html>")
        self.assertTrue(signals.has_toulouse_signal)

    def test_toulouse_ramonville(self):
        signals = analyze_page("https://x.com", "<html><body>Ramonville centre</body></html>")
        self.assertTrue(signals.has_toulouse_signal)

    def test_france_lyon(self):
        signals = analyze_page("https://x.com", "<html><body>Nos bureaux à Lyon</body></html>")
        self.assertTrue(signals.has_france_signal)

    def test_france_bordeaux(self):
        signals = analyze_page("https://x.com", "<html><body>Bordeaux, France</body></html>")
        self.assertTrue(signals.has_france_signal)

    def test_ai_pattern_llm(self):
        signals = analyze_page("https://x.com", "<html><body>We build LLM applications</body></html>")
        self.assertTrue(signals.has_ai_signal)

    def test_ai_pattern_nlp(self):
        signals = analyze_page("https://x.com", "<html><body>NLP research team</body></html>")
        self.assertTrue(signals.has_ai_signal)

    def test_data_pattern_spark(self):
        signals = analyze_page("https://x.com", "<html><body>Apache Spark cluster management</body></html>")
        self.assertTrue(signals.has_data_signal)

    def test_data_pattern_etl(self):
        signals = analyze_page("https://x.com", "<html><body>Building ETL pipelines</body></html>")
        self.assertTrue(signals.has_data_signal)

    def test_software_python(self):
        signals = analyze_page("https://x.com", "<html><body>Python backend development</body></html>")
        self.assertTrue(signals.has_software_signal)

    def test_software_devops(self):
        signals = analyze_page("https://x.com", "<html><body>DevOps engineer needed</body></html>")
        self.assertTrue(signals.has_software_signal)

    def test_software_kubernetes(self):
        signals = analyze_page("https://x.com", "<html><body>Kubernetes orchestration</body></html>")
        self.assertTrue(signals.has_software_signal)

    def test_hiring_nous_recrutons(self):
        signals = analyze_page("https://x.com", "<html><body>Nous recrutons activement!</body></html>")
        self.assertTrue(signals.has_hiring_signal)

    def test_hiring_join_us(self):
        signals = analyze_page("https://x.com", "<html><body>Join us and grow your career</body></html>")
        self.assertTrue(signals.has_hiring_signal)

    def test_spontaneous_candidature_spontanee(self):
        signals = analyze_page("https://x.com", "<html><body>Candidature spontanée bienvenue</body></html>")
        self.assertTrue(signals.is_spontaneous_page)

    def test_spontaneous_open_application(self):
        signals = analyze_page("https://x.com", "<html><body>Send an open application</body></html>")
        self.assertTrue(signals.is_spontaneous_page)

    def test_no_false_positive_on_clean_text(self):
        signals = analyze_page(
            "https://x.com",
            "<html><body>We sell furniture and home decor in Berlin.</body></html>",
        )
        self.assertFalse(signals.has_ai_signal)
        self.assertFalse(signals.has_data_signal)
        self.assertFalse(signals.has_toulouse_signal)
        self.assertFalse(signals.has_hiring_signal)


if __name__ == "__main__":
    unittest.main()
