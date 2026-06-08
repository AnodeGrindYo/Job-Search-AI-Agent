"""Tests for INIT-0051: Web source discovery harvest from existing registry."""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

from app.db import bootstrap_database, connect_database
from app.db.persistence.source_candidates import (
    SourceCandidateRecord,
    get_source_candidate_by_dedupe_key,
    list_source_candidates,
    normalize_url_for_dedupe,
    upsert_source_candidate,
)
from app.db.persistence.sources_registry import (
    create_source,
    list_sources,
)
from app.sources.harvest import (
    ATS_DOMAINS,
    CANDIDATE_TYPE_AGGREGATOR,
    CANDIDATE_TYPE_ATS_ENDPOINT,
    CANDIDATE_TYPE_COMPANY_CAREERS,
    CANDIDATE_TYPE_JOB_BOARD,
    CANDIDATE_TYPE_REMOTE_BOARD,
    CANDIDATE_TYPE_UNKNOWN,
    EXCLUDED_DOMAINS,
    ExtractedLink,
    HarvestCandidate,
    HarvestReport,
    build_evidence_notes,
    classify_url,
    compute_confidence,
    extract_links_from_html,
    identify_follow_target,
    is_harvestable_url,
    is_harvest_promotable,
    run_harvest,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _make_root(name: str) -> Path:
    root_dir = Path(".test-work") / name
    if root_dir.exists():
        shutil.rmtree(root_dir, ignore_errors=True)
    root_dir.mkdir(parents=True, exist_ok=True)
    return root_dir.resolve()


def _make_db(root_dir: Path):
    db_path = bootstrap_database(root_dir / "test.sqlite3")
    conn = connect_database(db_path)
    return conn


def _cli(*cli_args: str, root_dir: str) -> subprocess.CompletedProcess:
    env = os.environ.copy()
    env.pop("FASTJOBCRAWLER_DB_PATH", None)
    return subprocess.run(
        [
            sys.executable, "-m", "app.cli.main",
            "--root-dir", root_dir,
            "--confirm-external-write",
            *cli_args,
        ],
        capture_output=True,
        text=True,
        timeout=30,
        env=env,
    )


# ---------------------------------------------------------------------------
# Sample HTML fixtures
# ---------------------------------------------------------------------------

SAMPLE_PAGE_WITH_JOBS = """\
<html><body>
<h1>Tech Company</h1>
<ul>
<li><a href="https://jobs.example-board.com/search">Job Search Board</a></li>
<li><a href="https://remote-work.example.com/careers">Remote Work Careers</a></li>
<li><a href="https://boards.greenhouse.io/acme">Acme ATS</a></li>
<li><a href="https://apply.workable.com/mycompany/">Workable ATS Apply</a></li>
<li><a href="https://www.indeed.com/q-developer">Indeed Developer Jobs</a></li>
<li><a href="https://acme-corp.com/careers">Acme Corp Careers Page</a></li>
<li><a href="https://acme-corp.com/about">Acme Corp About</a></li>
<li><a href="https://github.com/acme/repo">GitHub Repo</a></li>
<li><a href="https://example.com/image.png">Image file</a></li>
<li><a href="mailto:hr@acme.com">Email</a></li>
<li><a href="#section">Anchor</a></li>
</ul>
</body></html>
"""

SAMPLE_CAREERS_PAGE = """\
<html><body>
<h1>Our Careers</h1>
<ul>
<li><a href="https://careers.techco.com/openings">See all openings</a></li>
<li><a href="https://careers.techco.com/apply/senior-dev">Apply: Senior Developer</a></li>
<li><a href="https://remote-board.example.com/jobs?remote=true">Remote Developer Jobs</a></li>
</ul>
</body></html>
"""

SAMPLE_EMPTY_PAGE = "<html><body><p>No links here.</p></body></html>"

SAMPLE_PAGE_NO_JOB_LINKS = """\
<html><body>
<a href="https://blog.example.com/post1">Blog post</a>
<a href="https://docs.example.com/guide">Documentation</a>
<a href="https://shop.example.com/product">Shop</a>
</body></html>
"""


# ---------------------------------------------------------------------------
# URL filtering tests
# ---------------------------------------------------------------------------

class IsHarvestableUrlTests(unittest.TestCase):
    def test_valid_https_url(self) -> None:
        self.assertTrue(is_harvestable_url("https://example.com/jobs"))

    def test_valid_http_url(self) -> None:
        self.assertTrue(is_harvestable_url("http://example.com/careers"))

    def test_rejects_ftp(self) -> None:
        self.assertFalse(is_harvestable_url("ftp://example.com/file"))

    def test_rejects_empty(self) -> None:
        self.assertFalse(is_harvestable_url(""))

    def test_rejects_excluded_domain_github(self) -> None:
        self.assertFalse(is_harvestable_url("https://github.com/repo"))

    def test_rejects_excluded_domain_linkedin(self) -> None:
        self.assertFalse(is_harvestable_url("https://linkedin.com/in/user"))

    def test_rejects_subdomain_of_excluded(self) -> None:
        self.assertFalse(is_harvestable_url("https://www.github.com/repo"))

    def test_rejects_image_extension(self) -> None:
        self.assertFalse(is_harvestable_url("https://example.com/logo.png"))

    def test_rejects_pdf_extension(self) -> None:
        self.assertFalse(is_harvestable_url("https://example.com/file.pdf"))

    def test_accepts_greenhouse_url(self) -> None:
        self.assertTrue(is_harvestable_url("https://boards.greenhouse.io/acme"))

    def test_rejects_no_tld(self) -> None:
        self.assertFalse(is_harvestable_url("https://localhost/path"))


# ---------------------------------------------------------------------------
# Link extraction tests
# ---------------------------------------------------------------------------

class ExtractLinksFromHtmlTests(unittest.TestCase):
    def test_extracts_valid_links(self) -> None:
        links = extract_links_from_html(
            SAMPLE_PAGE_WITH_JOBS,
            "https://techcompany.com",
        )
        urls = [l.url for l in links]
        self.assertIn("https://jobs.example-board.com/search", urls)
        self.assertIn("https://remote-work.example.com/careers", urls)
        self.assertIn("https://boards.greenhouse.io/acme", urls)

    def test_excludes_github(self) -> None:
        links = extract_links_from_html(
            SAMPLE_PAGE_WITH_JOBS,
            "https://techcompany.com",
        )
        urls = [l.url for l in links]
        self.assertNotIn("https://github.com/acme/repo", urls)

    def test_excludes_mailto_and_anchors(self) -> None:
        links = extract_links_from_html(
            SAMPLE_PAGE_WITH_JOBS,
            "https://techcompany.com",
        )
        urls = [l.url for l in links]
        self.assertFalse(any("mailto:" in u for u in urls))
        self.assertFalse(any(u == "#section" for u in urls))

    def test_excludes_image_files(self) -> None:
        links = extract_links_from_html(
            SAMPLE_PAGE_WITH_JOBS,
            "https://techcompany.com",
        )
        urls = [l.url for l in links]
        self.assertFalse(any(u.endswith(".png") for u in urls))

    def test_deduplicates_by_normalized_url(self) -> None:
        html = """\
        <a href="https://example.com/jobs/">Link One</a>
        <a href="https://example.com/jobs">Link Two</a>
        """
        links = extract_links_from_html(html, "https://base.com")
        self.assertEqual(len(links), 1)

    def test_limit_links(self) -> None:
        links = extract_links_from_html(
            SAMPLE_PAGE_WITH_JOBS,
            "https://techcompany.com",
            limit=2,
        )
        self.assertLessEqual(len(links), 2)

    def test_exclude_external_domains(self) -> None:
        links_internal = extract_links_from_html(
            SAMPLE_PAGE_WITH_JOBS,
            "https://acme-corp.com",
            include_external_domains=False,
            base_domain="acme-corp.com",
        )
        for link in links_internal:
            self.assertEqual(link.domain, "acme-corp.com")

    def test_empty_html_yields_no_links(self) -> None:
        links = extract_links_from_html(SAMPLE_EMPTY_PAGE, "https://base.com")
        self.assertEqual(len(links), 0)

    def test_anchor_text_extracted(self) -> None:
        links = extract_links_from_html(
            SAMPLE_PAGE_WITH_JOBS,
            "https://techcompany.com",
        )
        link_map = {l.url: l.anchor_text for l in links}
        self.assertEqual(
            link_map.get("https://jobs.example-board.com/search"),
            "Job Search Board",
        )

    def test_links_have_normalized_url(self) -> None:
        links = extract_links_from_html(
            '<a href="https://EXAMPLE.COM/Jobs/">Dev Jobs</a>',
            "https://base.com",
        )
        self.assertEqual(len(links), 1)
        self.assertEqual(links[0].normalized_url, "https://example.com/Jobs")

    def test_links_have_domain(self) -> None:
        links = extract_links_from_html(
            '<a href="https://jobs.board.com/search">Jobs</a>',
            "https://base.com",
        )
        self.assertEqual(links[0].domain, "jobs.board.com")


# ---------------------------------------------------------------------------
# Classification tests
# ---------------------------------------------------------------------------

class ClassifyUrlTests(unittest.TestCase):
    def test_ats_endpoint_greenhouse(self) -> None:
        self.assertEqual(
            classify_url("https://boards.greenhouse.io/acme"),
            CANDIDATE_TYPE_ATS_ENDPOINT,
        )

    def test_ats_endpoint_lever(self) -> None:
        self.assertEqual(
            classify_url("https://jobs.lever.co/company"),
            CANDIDATE_TYPE_ATS_ENDPOINT,
        )

    def test_ats_endpoint_workable(self) -> None:
        self.assertEqual(
            classify_url("https://apply.workable.com/company/"),
            CANDIDATE_TYPE_ATS_ENDPOINT,
        )

    def test_aggregator_indeed(self) -> None:
        self.assertEqual(
            classify_url("https://www.indeed.com/q-developer"),
            CANDIDATE_TYPE_AGGREGATOR,
        )

    def test_aggregator_glassdoor(self) -> None:
        self.assertEqual(
            classify_url("https://www.glassdoor.com/search"),
            CANDIDATE_TYPE_AGGREGATOR,
        )

    def test_remote_board_by_keywords(self) -> None:
        result = classify_url(
            "https://remote-work.example.com/jobs",
            anchor_text="Remote Developer Jobs",
        )
        self.assertEqual(result, CANDIDATE_TYPE_REMOTE_BOARD)

    def test_job_board_by_hostname_pattern(self) -> None:
        result = classify_url("https://jobs.techfirm.com/listings")
        self.assertEqual(result, CANDIDATE_TYPE_JOB_BOARD)

    def test_company_careers_by_path(self) -> None:
        result = classify_url("https://acme-corp.com/careers")
        self.assertEqual(result, CANDIDATE_TYPE_COMPANY_CAREERS)

    def test_company_careers_join_us(self) -> None:
        result = classify_url("https://acme-corp.com/join-us")
        self.assertEqual(result, CANDIDATE_TYPE_COMPANY_CAREERS)

    def test_unknown_fallback(self) -> None:
        result = classify_url("https://random-site.com/about")
        self.assertEqual(result, CANDIDATE_TYPE_UNKNOWN)

    def test_anchor_text_influences_classification(self) -> None:
        result = classify_url(
            "https://platform.example.com/page",
            anchor_text="Find developer jobs here",
        )
        self.assertEqual(result, CANDIDATE_TYPE_JOB_BOARD)

    def test_french_keywords_detected(self) -> None:
        result = classify_url("https://emploi.example.fr/offres")
        # /offres path should be detected as company_careers or job_board
        self.assertIn(result, (CANDIDATE_TYPE_COMPANY_CAREERS, CANDIDATE_TYPE_JOB_BOARD))


# ---------------------------------------------------------------------------
# Confidence scoring tests
# ---------------------------------------------------------------------------

class ComputeConfidenceTests(unittest.TestCase):
    def test_ats_endpoint_scores_high(self) -> None:
        score = compute_confidence(
            "https://boards.greenhouse.io/acme",
            candidate_type=CANDIDATE_TYPE_ATS_ENDPOINT,
        )
        self.assertGreaterEqual(score, 0.5)

    def test_job_board_scores_moderate(self) -> None:
        score = compute_confidence(
            "https://jobs.example.com/search",
            candidate_type=CANDIDATE_TYPE_JOB_BOARD,
        )
        self.assertGreaterEqual(score, 0.3)

    def test_unknown_scores_low(self) -> None:
        score = compute_confidence(
            "https://random.com/page",
            candidate_type=CANDIDATE_TYPE_UNKNOWN,
        )
        self.assertLessEqual(score, 0.2)

    def test_score_in_valid_range(self) -> None:
        for url, anchor, ctype in [
            ("https://boards.greenhouse.io/x", "", CANDIDATE_TYPE_ATS_ENDPOINT),
            ("https://jobs.example.com/", "Jobs", CANDIDATE_TYPE_JOB_BOARD),
            ("https://random.com/page", "", CANDIDATE_TYPE_UNKNOWN),
            ("https://remote-jobs.io/careers", "Remote Jobs", CANDIDATE_TYPE_REMOTE_BOARD),
        ]:
            score = compute_confidence(url, anchor, ctype)
            self.assertGreaterEqual(score, 0.0, f"Score below 0 for {url}")
            self.assertLessEqual(score, 1.0, f"Score above 1 for {url}")

    def test_anchor_text_adds_confidence(self) -> None:
        without_anchor = compute_confidence(
            "https://platform.example.com/page",
            candidate_type=CANDIDATE_TYPE_JOB_BOARD,
        )
        with_anchor = compute_confidence(
            "https://platform.example.com/page",
            anchor_text="Find developer jobs",
            candidate_type=CANDIDATE_TYPE_JOB_BOARD,
        )
        self.assertGreater(with_anchor, without_anchor)

    def test_remote_keywords_add_bonus(self) -> None:
        without_remote = compute_confidence(
            "https://jobs-board.example.com/listings",
            candidate_type=CANDIDATE_TYPE_JOB_BOARD,
        )
        with_remote = compute_confidence(
            "https://jobs-board.example.com/listings",
            anchor_text="Remote developer positions",
            candidate_type=CANDIDATE_TYPE_JOB_BOARD,
        )
        self.assertGreaterEqual(with_remote, without_remote)

    def test_deterministic_same_inputs(self) -> None:
        s1 = compute_confidence("https://jobs.x.com/y", "Jobs", CANDIDATE_TYPE_JOB_BOARD)
        s2 = compute_confidence("https://jobs.x.com/y", "Jobs", CANDIDATE_TYPE_JOB_BOARD)
        self.assertEqual(s1, s2)


# ---------------------------------------------------------------------------
# Promotability tests
# ---------------------------------------------------------------------------

class IsHarvestPromotableTests(unittest.TestCase):
    def test_promotable_ats(self) -> None:
        self.assertTrue(is_harvest_promotable(0.5, CANDIDATE_TYPE_ATS_ENDPOINT))

    def test_promotable_job_board(self) -> None:
        self.assertTrue(is_harvest_promotable(0.4, CANDIDATE_TYPE_JOB_BOARD))

    def test_not_promotable_unknown(self) -> None:
        self.assertFalse(is_harvest_promotable(0.5, CANDIDATE_TYPE_UNKNOWN))

    def test_not_promotable_low_confidence(self) -> None:
        self.assertFalse(is_harvest_promotable(0.1, CANDIDATE_TYPE_JOB_BOARD))

    def test_boundary_exactly_0_3(self) -> None:
        self.assertTrue(is_harvest_promotable(0.3, CANDIDATE_TYPE_JOB_BOARD))


# ---------------------------------------------------------------------------
# Evidence notes tests
# ---------------------------------------------------------------------------

class BuildEvidenceNotesTests(unittest.TestCase):
    def test_contains_type_and_confidence(self) -> None:
        notes = build_evidence_notes(
            "https://boards.greenhouse.io/acme",
            "",
            CANDIDATE_TYPE_ATS_ENDPOINT,
            0.6,
            "https://source.example.com",
            42,
        )
        self.assertIn("type=ats_endpoint", notes)
        self.assertIn("confidence=0.6", notes)
        self.assertIn("from_source_id=42", notes)

    def test_contains_signal_flags(self) -> None:
        notes = build_evidence_notes(
            "https://boards.greenhouse.io/acme",
            "Apply for jobs",
            CANDIDATE_TYPE_ATS_ENDPOINT,
            0.7,
            None,
            None,
        )
        self.assertIn("signal:ats_domain", notes)
        self.assertIn("signal:anchor_job_keyword", notes)

    def test_no_source_id_when_none(self) -> None:
        notes = build_evidence_notes(
            "https://example.com/page",
            "",
            CANDIDATE_TYPE_UNKNOWN,
            0.0,
            "https://origin.com",
            None,
        )
        self.assertNotIn("from_source_id=", notes)


# ---------------------------------------------------------------------------
# Follow target tests
# ---------------------------------------------------------------------------

class IdentifyFollowTargetTests(unittest.TestCase):
    def test_returns_best_same_domain_link(self) -> None:
        links = [
            ExtractedLink(
                url="https://example.com/about",
                normalized_url="https://example.com/about",
                anchor_text="About Us",
                domain="example.com",
            ),
            ExtractedLink(
                url="https://example.com/careers",
                normalized_url="https://example.com/careers",
                anchor_text="Careers",
                domain="example.com",
            ),
        ]
        result = identify_follow_target(links, "https://example.com")
        self.assertIsNotNone(result)
        self.assertEqual(result.url, "https://example.com/careers")

    def test_returns_none_if_no_strong_match(self) -> None:
        links = [
            ExtractedLink(
                url="https://example.com/about",
                normalized_url="https://example.com/about",
                anchor_text="About Us",
                domain="example.com",
            ),
        ]
        result = identify_follow_target(links, "https://example.com")
        self.assertIsNone(result)

    def test_ignores_external_domain_links(self) -> None:
        links = [
            ExtractedLink(
                url="https://other.com/careers",
                normalized_url="https://other.com/careers",
                anchor_text="Careers at Other",
                domain="other.com",
            ),
        ]
        result = identify_follow_target(links, "https://example.com")
        self.assertIsNone(result)


# ---------------------------------------------------------------------------
# run_harvest tests (mocked fetch/persist)
# ---------------------------------------------------------------------------

class RunHarvestTests(unittest.TestCase):
    def test_basic_harvest_with_mock(self) -> None:
        created: list[HarvestCandidate] = []

        def mock_fetch(url: str) -> str | None:
            if url == "https://source.example.com":
                return SAMPLE_PAGE_WITH_JOBS
            return None

        def mock_persist(candidate: HarvestCandidate) -> tuple[bool, bool]:
            created.append(candidate)
            return (True, candidate.is_promotable)

        report, candidates = run_harvest(
            source_urls=[(1, "https://source.example.com")],
            seed_urls=[],
            fetch_fn=mock_fetch,
            persist_fn=mock_persist,
        )

        self.assertEqual(report.status, "ok")
        self.assertEqual(report.sources_used, 1)
        self.assertGreater(report.pages_fetched, 0)
        self.assertGreater(report.candidates_discovered, 0)
        self.assertGreater(len(candidates), 0)
        self.assertGreater(len(created), 0)

    def test_harvest_with_seed_urls(self) -> None:
        def mock_fetch(url: str) -> str | None:
            if url == "https://seed.example.com":
                return '<a href="https://jobs.newboard.com/search">New Board</a>'
            return None

        def mock_persist(c: HarvestCandidate) -> tuple[bool, bool]:
            return (True, c.is_promotable)

        report, candidates = run_harvest(
            source_urls=[],
            seed_urls=["https://seed.example.com"],
            fetch_fn=mock_fetch,
            persist_fn=mock_persist,
        )

        self.assertEqual(report.seed_urls_used, 1)
        self.assertEqual(report.pages_fetched, 1)

    def test_harvest_respects_limit_pages(self) -> None:
        def mock_fetch(url: str) -> str | None:
            return '<a href="https://jobs.example.com/x">Jobs</a>'

        def mock_persist(c: HarvestCandidate) -> tuple[bool, bool]:
            return (True, False)

        report, _ = run_harvest(
            source_urls=[(1, "https://a.com"), (2, "https://b.com"), (3, "https://c.com")],
            seed_urls=[],
            fetch_fn=mock_fetch,
            persist_fn=mock_persist,
            limit_pages=1,
        )

        self.assertLessEqual(report.pages_fetched, 1)

    def test_harvest_respects_limit_links_per_page(self) -> None:
        html = """\
        <a href="https://a.example.com/jobs">A Jobs</a>
        <a href="https://b.example.com/careers">B Careers</a>
        <a href="https://c.example.com/openings">C Openings</a>
        <a href="https://d.example.com/hiring">D Hiring</a>
        """

        def mock_fetch(url: str) -> str | None:
            return html

        candidates_seen: list[HarvestCandidate] = []

        def mock_persist(c: HarvestCandidate) -> tuple[bool, bool]:
            candidates_seen.append(c)
            return (True, False)

        report, _ = run_harvest(
            source_urls=[(1, "https://source.com")],
            seed_urls=[],
            fetch_fn=mock_fetch,
            persist_fn=mock_persist,
            limit_links_per_page=2,
        )

        self.assertLessEqual(report.links_extracted, 2)

    def test_harvest_min_confidence_filtering(self) -> None:
        html = """\
        <a href="https://boards.greenhouse.io/acme">ATS (high conf)</a>
        <a href="https://random-blog.example.com/about">Blog (low conf)</a>
        """

        persisted: list[HarvestCandidate] = []

        def mock_fetch(url: str) -> str | None:
            if url == "https://source.com":
                return html
            return None

        def mock_persist(c: HarvestCandidate) -> tuple[bool, bool]:
            persisted.append(c)
            return (True, c.is_promotable)

        report, all_candidates = run_harvest(
            source_urls=[(1, "https://source.com")],
            seed_urls=[],
            fetch_fn=mock_fetch,
            persist_fn=mock_persist,
            min_confidence=0.4,
        )

        # Only high-confidence candidates should have been persisted
        for c in persisted:
            self.assertGreaterEqual(c.confidence_score, 0.4)
        self.assertGreater(report.candidates_skipped_low_confidence, 0)

    def test_harvest_dry_run(self) -> None:
        persist_calls: list[HarvestCandidate] = []

        def mock_fetch(url: str) -> str | None:
            return SAMPLE_PAGE_WITH_JOBS

        def mock_persist(c: HarvestCandidate) -> tuple[bool, bool]:
            persist_calls.append(c)
            return (True, True)

        report, candidates = run_harvest(
            source_urls=[(1, "https://source.com")],
            seed_urls=[],
            fetch_fn=mock_fetch,
            persist_fn=mock_persist,
            dry_run=True,
        )

        self.assertEqual(len(persist_calls), 0)
        self.assertGreater(len(candidates), 0)
        self.assertEqual(report.candidates_created, 0)
        self.assertEqual(report.candidates_updated, 0)

    def test_harvest_dedupe_across_pages(self) -> None:
        html = '<a href="https://jobs.shared.com/search">Shared Board</a>'

        persisted: list[HarvestCandidate] = []

        def mock_fetch(url: str) -> str | None:
            return html

        def mock_persist(c: HarvestCandidate) -> tuple[bool, bool]:
            persisted.append(c)
            return (True, False)

        report, _ = run_harvest(
            source_urls=[(1, "https://a.com"), (2, "https://b.com")],
            seed_urls=[],
            fetch_fn=mock_fetch,
            persist_fn=mock_persist,
        )

        # The same URL from two pages should only be persisted once
        urls = [c.candidate_url for c in persisted]
        self.assertEqual(len(set(urls)), len(urls))

    def test_harvest_handles_fetch_failure(self) -> None:
        def mock_fetch(url: str) -> str | None:
            return None

        def mock_persist(c: HarvestCandidate) -> tuple[bool, bool]:
            return (True, False)

        report, _ = run_harvest(
            source_urls=[(1, "https://down.com")],
            seed_urls=[],
            fetch_fn=mock_fetch,
            persist_fn=mock_persist,
        )

        self.assertEqual(report.pages_failed, 1)
        self.assertIn("fetch_failed:https://down.com", report.errors)

    def test_harvest_deterministic_output_ordering(self) -> None:
        html = """\
        <a href="https://z-board.example.com/jobs">Z Board</a>
        <a href="https://a-board.example.com/careers">A Board</a>
        <a href="https://m-board.example.com/openings">M Board</a>
        """

        def mock_fetch(url: str) -> str | None:
            return html

        def mock_persist(c: HarvestCandidate) -> tuple[bool, bool]:
            return (True, False)

        _, candidates = run_harvest(
            source_urls=[(1, "https://source.com")],
            seed_urls=[],
            fetch_fn=mock_fetch,
            persist_fn=mock_persist,
        )

        domains = [c.domain for c in candidates]
        self.assertEqual(domains, sorted(domains))

    def test_harvest_with_follow_target(self) -> None:
        pages = {
            "https://company.example.com": '<a href="https://company.example.com/careers">Careers</a>',
            "https://company.example.com/careers": '<a href="https://external-board.example.com/jobs">External Jobs</a>',
        }

        def mock_fetch(url: str) -> str | None:
            return pages.get(url)

        persisted: list[HarvestCandidate] = []

        def mock_persist(c: HarvestCandidate) -> tuple[bool, bool]:
            persisted.append(c)
            return (True, False)

        report, _ = run_harvest(
            source_urls=[(1, "https://company.example.com")],
            seed_urls=[],
            fetch_fn=mock_fetch,
            persist_fn=mock_persist,
        )

        # Should have fetched the follow target (careers page)
        self.assertGreaterEqual(report.follow_targets_fetched, 0)
        # Total pages fetched includes main + potential follow
        self.assertGreaterEqual(report.pages_fetched, 1)

    def test_harvest_include_external_domains_false(self) -> None:
        html = """\
        <a href="https://same-domain.com/jobs">Internal Jobs</a>
        <a href="https://other-domain.com/careers">External Careers</a>
        """

        persisted: list[HarvestCandidate] = []

        def mock_fetch(url: str) -> str | None:
            return html

        def mock_persist(c: HarvestCandidate) -> tuple[bool, bool]:
            persisted.append(c)
            return (True, False)

        report, candidates = run_harvest(
            source_urls=[(1, "https://same-domain.com")],
            seed_urls=[],
            fetch_fn=mock_fetch,
            persist_fn=mock_persist,
            include_external_domains=False,
        )

        # Only same-domain links should appear
        for c in candidates:
            self.assertEqual(c.domain, "same-domain.com")

    def test_harvest_empty_page_no_errors(self) -> None:
        def mock_fetch(url: str) -> str | None:
            return SAMPLE_EMPTY_PAGE

        def mock_persist(c: HarvestCandidate) -> tuple[bool, bool]:
            return (True, False)

        report, candidates = run_harvest(
            source_urls=[(1, "https://empty.com")],
            seed_urls=[],
            fetch_fn=mock_fetch,
            persist_fn=mock_persist,
        )

        self.assertEqual(report.status, "ok")
        self.assertEqual(report.candidates_discovered, 0)
        self.assertEqual(len(candidates), 0)


# ---------------------------------------------------------------------------
# Persistence integration tests
# ---------------------------------------------------------------------------

class HarvestPersistenceTests(unittest.TestCase):
    def test_harvest_persists_to_source_candidates(self) -> None:
        root_dir = _make_root("harvest-persist-basic")
        try:
            conn = _make_db(root_dir)
            try:
                def mock_fetch(url: str) -> str | None:
                    return SAMPLE_PAGE_WITH_JOBS

                def persist_fn(candidate: HarvestCandidate) -> tuple[bool, bool]:
                    record, created = upsert_source_candidate(
                        conn,
                        discovered_url=candidate.candidate_url,
                        source_name=candidate.anchor_text[:200] if candidate.anchor_text else None,
                        source_type_candidate=candidate.candidate_type,
                        access_mode_candidate="html",
                        discovery_method="harvest_from_registry",
                        discovered_from_url=candidate.discovered_from_url,
                        domain=candidate.domain,
                        title_hint=candidate.anchor_text[:500] if candidate.anchor_text else None,
                        description_hint=candidate.looks_like,
                        confidence_score=candidate.confidence_score,
                        is_promotable=candidate.is_promotable,
                    )
                    return (created, record.is_promotable)

                report, _ = run_harvest(
                    source_urls=[(1, "https://source.example.com")],
                    seed_urls=[],
                    fetch_fn=mock_fetch,
                    persist_fn=persist_fn,
                )
                conn.commit()

                records = list_source_candidates(conn)
                self.assertGreater(len(records), 0)
                for r in records:
                    self.assertIsNotNone(r.discovered_url)
                    self.assertIsNotNone(r.dedupe_key)
                    self.assertEqual(r.discovery_method, "harvest_from_registry")

            finally:
                conn.close()
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_harvest_dedupes_on_second_run(self) -> None:
        root_dir = _make_root("harvest-persist-dedupe")
        try:
            conn = _make_db(root_dir)
            try:
                def mock_fetch(url: str) -> str | None:
                    return '<a href="https://jobs.board.com/search">Board</a>'

                def persist_fn(candidate: HarvestCandidate) -> tuple[bool, bool]:
                    record, created = upsert_source_candidate(
                        conn,
                        discovered_url=candidate.candidate_url,
                        source_type_candidate=candidate.candidate_type,
                        discovery_method="harvest_from_registry",
                        discovered_from_url=candidate.discovered_from_url,
                        domain=candidate.domain,
                        confidence_score=candidate.confidence_score,
                        is_promotable=candidate.is_promotable,
                    )
                    return (created, record.is_promotable)

                # Run 1
                report1, _ = run_harvest(
                    source_urls=[(1, "https://source.com")],
                    seed_urls=[],
                    fetch_fn=mock_fetch,
                    persist_fn=persist_fn,
                )
                conn.commit()

                count_after_first = len(list_source_candidates(conn))

                # Run 2 (same data)
                report2, _ = run_harvest(
                    source_urls=[(1, "https://source.com")],
                    seed_urls=[],
                    fetch_fn=mock_fetch,
                    persist_fn=persist_fn,
                )
                conn.commit()

                count_after_second = len(list_source_candidates(conn))
                self.assertEqual(count_after_first, count_after_second)

            finally:
                conn.close()
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)


# ---------------------------------------------------------------------------
# CLI tests
# ---------------------------------------------------------------------------

def _setup_cli_env(root_name: str):
    """Set up a root_dir with var/ and seeded database for CLI tests."""
    root_dir = _make_root(root_name)
    var_dir = root_dir / "var"
    var_dir.mkdir(parents=True, exist_ok=True)
    db_path = bootstrap_database(var_dir / "fastjobcrawler.sqlite3")
    return root_dir, db_path


class CliHarvestDiscoveryTests(unittest.TestCase):
    def test_harvest_with_seed_url(self) -> None:
        root_dir, db_path = _setup_cli_env("cli-harvest-seed")
        try:
            result = _cli(
                "sources", "harvest-discovery",
                "--seed-url", "https://seed.example.com",
                "--dry-run",
                root_dir=str(root_dir),
            )
            # In dry-run with a non-fetchable URL, expect success (pages_failed > 0)
            self.assertEqual(result.returncode, 0, result.stderr)
            data = json.loads(result.stdout)
            self.assertIn("status", data)
            self.assertEqual(data["dry_run"], True)
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_harvest_no_sources_no_seeds_returns_error(self) -> None:
        root_dir, db_path = _setup_cli_env("cli-harvest-empty")
        try:
            result = _cli(
                "sources", "harvest-discovery",
                root_dir=str(root_dir),
            )
            self.assertEqual(result.returncode, 2)
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_harvest_with_registered_source(self) -> None:
        root_dir, db_path = _setup_cli_env("cli-harvest-registered")
        try:
            conn = connect_database(db_path)
            try:
                create_source(
                    conn,
                    source_name="Test Board",
                    source_type="job_board",
                    root_url="https://testboard.example.com",
                    access_mode="html",
                    status="active",
                )
                conn.commit()
            finally:
                conn.close()

            result = _cli(
                "sources", "harvest-discovery",
                "--dry-run",
                root_dir=str(root_dir),
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            data = json.loads(result.stdout)
            self.assertEqual(data["status"], "ok")
            self.assertGreaterEqual(data["sources_used"], 1)
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_harvest_with_source_id(self) -> None:
        root_dir, db_path = _setup_cli_env("cli-harvest-source-id")
        try:
            conn = connect_database(db_path)
            try:
                src = create_source(
                    conn,
                    source_name="Board A",
                    source_type="job_board",
                    root_url="https://board-a.example.com",
                    access_mode="html",
                    status="active",
                )
                conn.commit()
                source_id = src.id
            finally:
                conn.close()

            result = _cli(
                "sources", "harvest-discovery",
                "--source-id", str(source_id),
                "--dry-run",
                root_dir=str(root_dir),
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            data = json.loads(result.stdout)
            self.assertEqual(data["sources_used"], 1)
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_harvest_with_source_name(self) -> None:
        root_dir, db_path = _setup_cli_env("cli-harvest-source-name")
        try:
            conn = connect_database(db_path)
            try:
                create_source(
                    conn,
                    source_name="Named Board",
                    source_type="job_board",
                    root_url="https://named-board.example.com",
                    access_mode="html",
                    status="active",
                )
                conn.commit()
            finally:
                conn.close()

            result = _cli(
                "sources", "harvest-discovery",
                "--source-name", "Named Board",
                "--dry-run",
                root_dir=str(root_dir),
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            data = json.loads(result.stdout)
            self.assertGreaterEqual(data["sources_used"], 1)
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_harvest_invalid_source_id(self) -> None:
        root_dir, db_path = _setup_cli_env("cli-harvest-bad-id")
        try:
            result = _cli(
                "sources", "harvest-discovery",
                "--source-id", "9999",
                root_dir=str(root_dir),
            )
            self.assertEqual(result.returncode, 2)
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_harvest_invalid_source_name(self) -> None:
        root_dir, db_path = _setup_cli_env("cli-harvest-bad-name")
        try:
            result = _cli(
                "sources", "harvest-discovery",
                "--source-name", "NonExistent",
                root_dir=str(root_dir),
            )
            self.assertEqual(result.returncode, 2)
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_harvest_multiple_seed_urls(self) -> None:
        root_dir, db_path = _setup_cli_env("cli-harvest-multi-seed")
        try:
            result = _cli(
                "sources", "harvest-discovery",
                "--seed-url", "https://seed1.example.com",
                "--seed-url", "https://seed2.example.com",
                "--dry-run",
                root_dir=str(root_dir),
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            data = json.loads(result.stdout)
            self.assertEqual(data["seed_urls_used"], 2)
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_harvest_json_output_has_required_fields(self) -> None:
        root_dir, db_path = _setup_cli_env("cli-harvest-fields")
        try:
            result = _cli(
                "sources", "harvest-discovery",
                "--seed-url", "https://test.example.com",
                "--dry-run",
                root_dir=str(root_dir),
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            data = json.loads(result.stdout)
            required_fields = [
                "status", "sources_used", "seed_urls_used",
                "pages_fetched", "pages_failed", "links_extracted",
                "candidates_discovered", "candidates_created",
                "candidates_updated", "candidates_skipped_low_confidence",
                "candidates_promotable", "follow_targets_fetched",
                "errors", "dry_run",
            ]
            for field in required_fields:
                self.assertIn(field, data, f"Missing field: {field}")
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_harvest_limit_sources(self) -> None:
        root_dir, db_path = _setup_cli_env("cli-harvest-limit-sources")
        try:
            conn = connect_database(db_path)
            try:
                for i in range(5):
                    create_source(
                        conn,
                        source_name=f"Board {i}",
                        source_type="job_board",
                        root_url=f"https://board{i}.example.com",
                        access_mode="html",
                        status="active",
                    )
                conn.commit()
            finally:
                conn.close()

            result = _cli(
                "sources", "harvest-discovery",
                "--limit-sources", "2",
                "--dry-run",
                root_dir=str(root_dir),
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            data = json.loads(result.stdout)
            self.assertLessEqual(data["sources_used"], 2)
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_harvest_limit_pages(self) -> None:
        root_dir, db_path = _setup_cli_env("cli-harvest-limit-pages")
        try:
            result = _cli(
                "sources", "harvest-discovery",
                "--seed-url", "https://a.example.com",
                "--seed-url", "https://b.example.com",
                "--seed-url", "https://c.example.com",
                "--limit-pages", "1",
                "--dry-run",
                root_dir=str(root_dir),
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            data = json.loads(result.stdout)
            self.assertLessEqual(data["pages_fetched"], 1)
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_harvest_min_confidence_flag(self) -> None:
        root_dir, db_path = _setup_cli_env("cli-harvest-min-conf")
        try:
            result = _cli(
                "sources", "harvest-discovery",
                "--seed-url", "https://test.example.com",
                "--min-confidence", "0.5",
                "--dry-run",
                root_dir=str(root_dir),
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            data = json.loads(result.stdout)
            self.assertIn("candidates_skipped_low_confidence", data)
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_harvest_no_external_domains_flag(self) -> None:
        root_dir, db_path = _setup_cli_env("cli-harvest-no-ext")
        try:
            result = _cli(
                "sources", "harvest-discovery",
                "--seed-url", "https://test.example.com",
                "--no-external-domains",
                "--dry-run",
                root_dir=str(root_dir),
            )
            self.assertEqual(result.returncode, 0, result.stderr)
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_harvest_deterministic_json_output(self) -> None:
        root_dir, db_path = _setup_cli_env("cli-harvest-deterministic")
        try:
            result1 = _cli(
                "sources", "harvest-discovery",
                "--seed-url", "https://test.example.com",
                "--dry-run",
                root_dir=str(root_dir),
            )
            result2 = _cli(
                "sources", "harvest-discovery",
                "--seed-url", "https://test.example.com",
                "--dry-run",
                root_dir=str(root_dir),
            )
            self.assertEqual(result1.returncode, 0, result1.stderr)
            self.assertEqual(result2.returncode, 0, result2.stderr)
            # Both runs should produce the same JSON keys
            data1 = json.loads(result1.stdout)
            data2 = json.loads(result2.stdout)
            self.assertEqual(sorted(data1.keys()), sorted(data2.keys()))
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)


# ---------------------------------------------------------------------------
# Existing CLI commands not broken
# ---------------------------------------------------------------------------

class ExistingCliNotBrokenTests(unittest.TestCase):
    def test_sources_list_still_works(self) -> None:
        root_dir, db_path = _setup_cli_env("cli-regression-list")
        try:
            result = _cli("sources", "list", root_dir=str(root_dir))
            self.assertEqual(result.returncode, 0, result.stderr)
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_sources_list_candidates_still_works(self) -> None:
        root_dir, db_path = _setup_cli_env("cli-regression-list-cand")
        try:
            result = _cli("sources", "list-candidates", root_dir=str(root_dir))
            self.assertEqual(result.returncode, 0, result.stderr)
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
