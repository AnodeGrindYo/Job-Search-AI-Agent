from __future__ import annotations

import json
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

from app.sources.discovery import (
    DISCOVERY_SEEDS,
    DiscoveryReport,
    ExtractedCandidate,
    classify_candidate_url,
    extract_candidates_from_html,
    extract_links_from_html,
    is_promotable,
    run_discovery,
    score_candidate,
)


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

SAMPLE_HTML = """\
<html><body>
<h1>Awesome Job Boards</h1>
<ul>
<li><a href="https://remotejobs.example.com/careers">Remote Jobs Board</a></li>
<li><a href="https://devjobs.example.com/hiring">DevJobs - Hiring Developers</a></li>
<li><a href="https://github.com/some/repo">GitHub Repo (should be excluded)</a></li>
<li><a href="https://example.com/image.png">An image (should be excluded)</a></li>
<li><a href="mailto:test@example.com">Email (should be excluded)</a></li>
<li><a href="#section">Anchor (should be excluded)</a></li>
<li><a href="/relative/path">Relative (should be resolved)</a></li>
<li><a href="https://aggregator.example.com/meta-search-jobs">Aggregator Jobs</a></li>
<li><a href="https://company.example.com/careers">Company Careers Hub</a></li>
</ul>
</body></html>
"""


# ---------------------------------------------------------------------------
# Classification tests
# ---------------------------------------------------------------------------


class ClassifyCandidateUrlTests(unittest.TestCase):
    def test_job_board_classification(self) -> None:
        self.assertEqual(
            classify_candidate_url(
                "https://example.com/search",
                link_text="Developer Job Search Platform",
            ),
            "job_board",
        )

    def test_remote_job_board_classification(self) -> None:
        self.assertEqual(
            classify_candidate_url(
                "https://remote.example.com/jobs",
                link_text="Remote hiring platform",
            ),
            "remote_job_board",
        )

    def test_aggregator_classification(self) -> None:
        self.assertEqual(
            classify_candidate_url(
                "https://aggregator.example.com/meta-search",
                link_text="Job aggregator",
            ),
            "aggregator",
        )

    def test_company_careers_hub_classification(self) -> None:
        self.assertEqual(
            classify_candidate_url(
                "https://company.example.com/join-us",
                link_text="Acme Corp",
            ),
            "company_careers_hub",
        )

    def test_unknown_classification(self) -> None:
        self.assertEqual(
            classify_candidate_url(
                "https://random.example.com/page",
                link_text="Some page",
            ),
            "unknown",
        )


class ScoreCandidateTests(unittest.TestCase):
    def test_score_is_in_valid_range(self) -> None:
        s = score_candidate(
            "https://remote-jobs.example.com/careers",
            link_text="Remote developer jobs",
            source_type="remote_job_board",
        )
        self.assertGreaterEqual(s, 0.0)
        self.assertLessEqual(s, 1.0)

    def test_job_board_scores_higher_than_unknown(self) -> None:
        board = score_candidate(
            "https://example.com/jobs",
            link_text="Job Board",
            source_type="job_board",
        )
        unknown = score_candidate(
            "https://example.com/page",
            link_text="Some page",
            source_type="unknown",
        )
        self.assertGreater(board, unknown)


class IsPromotableTests(unittest.TestCase):
    def test_promotable_when_sufficient(self) -> None:
        self.assertTrue(is_promotable(0.5, "job_board"))

    def test_not_promotable_when_unknown(self) -> None:
        self.assertFalse(is_promotable(0.5, "unknown"))

    def test_not_promotable_when_low_confidence(self) -> None:
        self.assertFalse(is_promotable(0.1, "job_board"))


# ---------------------------------------------------------------------------
# Extraction tests
# ---------------------------------------------------------------------------


class ExtractLinksFromHtmlTests(unittest.TestCase):
    def test_extracts_links_with_text(self) -> None:
        links = extract_links_from_html(SAMPLE_HTML, "https://hub.example.com")
        urls = [url for url, _ in links]
        texts = [text for _, text in links]

        self.assertIn("https://remotejobs.example.com/careers", urls)
        self.assertIn("https://devjobs.example.com/hiring", texts[urls.index("https://devjobs.example.com/hiring")] and urls)

    def test_excludes_anchors_and_mailto(self) -> None:
        links = extract_links_from_html(SAMPLE_HTML, "https://hub.example.com")
        urls = [url for url, _ in links]

        self.assertFalse(any(u.startswith("mailto:") for u in urls))
        self.assertFalse(any(u == "#section" for u in urls))

    def test_resolves_relative_urls(self) -> None:
        links = extract_links_from_html(SAMPLE_HTML, "https://hub.example.com")
        urls = [url for url, _ in links]

        self.assertIn("https://hub.example.com/relative/path", urls)

    def test_deduplicates_links(self) -> None:
        html = """
        <a href="https://example.com/jobs/">Link 1</a>
        <a href="https://example.com/jobs">Link 2</a>
        """
        links = extract_links_from_html(html, "https://base.example.com")
        urls = [url for url, _ in links]
        # After dedupe normalization, these should be a single entry
        self.assertEqual(len(urls), 1)


class ExtractCandidatesFromHtmlTests(unittest.TestCase):
    def test_extracts_valid_candidates(self) -> None:
        candidates = extract_candidates_from_html(
            SAMPLE_HTML,
            base_url="https://hub.example.com",
            discovery_method="awesome_list",
        )

        self.assertIsInstance(candidates, list)
        # Should contain remote, devjobs, aggregator, company, relative
        # but exclude github.com, image, mailto, anchor
        urls = [c.url for c in candidates]
        self.assertIn("https://remotejobs.example.com/careers", urls)
        self.assertIn("https://devjobs.example.com/hiring", urls)
        self.assertNotIn("https://github.com/some/repo", urls)

    def test_all_candidates_have_required_fields(self) -> None:
        candidates = extract_candidates_from_html(
            SAMPLE_HTML,
            base_url="https://hub.example.com",
        )

        for c in candidates:
            self.assertIsInstance(c, ExtractedCandidate)
            self.assertTrue(c.url.startswith("http"))
            self.assertIn(c.source_type, (
                "job_board", "remote_job_board",
                "company_careers_hub", "aggregator", "unknown",
            ))
            self.assertGreaterEqual(c.confidence_score, 0.0)
            self.assertLessEqual(c.confidence_score, 1.0)
            self.assertEqual(c.discovered_from_url, "https://hub.example.com")

    def test_empty_html_yields_no_candidates(self) -> None:
        candidates = extract_candidates_from_html(
            "<html><body></body></html>",
            base_url="https://hub.example.com",
        )
        self.assertEqual(candidates, [])


# ---------------------------------------------------------------------------
# run_discovery tests (with mocked fetch/persist)
# ---------------------------------------------------------------------------


class RunDiscoveryTests(unittest.TestCase):
    def test_run_discovery_with_mock_functions(self) -> None:
        seeds = (
            {"url": "https://seed.example.com", "method": "test", "query": "test q"},
        )
        html = """\
        <html><body>
        <a href="https://board-a.example.com/jobs">Board A Jobs</a>
        <a href="https://board-b.example.com/careers">Board B Careers</a>
        </body></html>
        """

        created_candidates: list[ExtractedCandidate] = []

        def mock_fetch(url: str) -> str | None:
            if url == "https://seed.example.com":
                return html
            return None

        def mock_persist(
            candidate: ExtractedCandidate,
            method: str,
            query: str,
        ) -> tuple[bool, bool]:
            created_candidates.append(candidate)
            return (True, candidate.is_promotable)

        report = run_discovery(
            seeds=seeds,
            fetch_fn=mock_fetch,
            persist_fn=mock_persist,
        )

        self.assertIsInstance(report, DiscoveryReport)
        self.assertEqual(report.pages_scanned, 1)
        self.assertEqual(report.candidates_discovered, len(created_candidates))
        self.assertGreater(report.candidates_discovered, 0)
        self.assertEqual(report.candidates_created, report.candidates_discovered)
        self.assertEqual(report.candidates_updated, 0)

    def test_run_discovery_skips_failed_fetches(self) -> None:
        seeds = (
            {"url": "https://fail.example.com", "method": "test", "query": "q"},
        )

        def mock_fetch(url: str) -> str | None:
            return None

        def mock_persist(c, m, q) -> tuple[bool, bool]:
            return (True, False)

        report = run_discovery(
            seeds=seeds,
            fetch_fn=mock_fetch,
            persist_fn=mock_persist,
        )

        self.assertEqual(report.pages_scanned, 0)
        self.assertEqual(report.candidates_discovered, 0)

    def test_discovery_seeds_have_required_keys(self) -> None:
        for seed in DISCOVERY_SEEDS:
            self.assertIn("url", seed)
            self.assertIn("method", seed)
            self.assertIn("query", seed)
            self.assertTrue(seed["url"].startswith("http"))


# ---------------------------------------------------------------------------
# CLI tests (subprocess)
# ---------------------------------------------------------------------------


def _cli(*args: str, root_dir: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, "-m", "app.cli.main", "--root-dir", root_dir, *args],
        capture_output=True,
        text=True,
        timeout=30,
    )


def make_root(name: str) -> Path:
    root_dir = Path(".test-work") / name
    if root_dir.exists():
        shutil.rmtree(root_dir, ignore_errors=True)
    root_dir.mkdir(parents=True, exist_ok=True)
    return root_dir.resolve()


class SourceCandidatesCLITests(unittest.TestCase):
    def test_list_candidates_returns_empty_json(self) -> None:
        root_dir = make_root("sc-cli-list-empty")
        try:
            result = _cli(
                "sources", "list-candidates",
                root_dir=str(root_dir),
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            data = json.loads(result.stdout)
            self.assertEqual(data["count"], 0)
            self.assertEqual(data["candidates"], [])
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_inspect_candidate_not_found(self) -> None:
        root_dir = make_root("sc-cli-inspect-404")
        try:
            result = _cli(
                "sources", "inspect-candidate", "--candidate-id", "999",
                root_dir=str(root_dir),
            )
            self.assertEqual(result.returncode, 1)
            self.assertIn("not found", result.stderr)
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_promote_candidate_not_found(self) -> None:
        root_dir = make_root("sc-cli-promote-404")
        try:
            result = _cli(
                "sources", "promote-candidate", "--candidate-id", "999",
                root_dir=str(root_dir),
            )
            self.assertEqual(result.returncode, 2)
            self.assertIn("Cannot promote", result.stderr)
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_list_candidates_with_seeded_data(self) -> None:
        root_dir = make_root("sc-cli-list-seeded")
        try:
            from app.db import bootstrap_database, connect_database
            from app.db.persistence.source_candidates import create_source_candidate

            var_dir = root_dir / "var"
            var_dir.mkdir(parents=True, exist_ok=True)
            connection = connect_database(
                bootstrap_database(var_dir / "fastjobcrawler.sqlite3")
            )
            try:
                create_source_candidate(
                    connection,
                    discovered_url="https://test-board.example.com/jobs",
                    source_name="Test Board",
                    source_type_candidate="job_board",
                    confidence_score=0.7,
                    is_promotable=True,
                )
                connection.commit()
            finally:
                connection.close()

            result = _cli(
                "sources", "list-candidates",
                root_dir=str(root_dir),
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            data = json.loads(result.stdout)
            self.assertEqual(data["count"], 1)
            self.assertEqual(data["candidates"][0]["source_name"], "Test Board")
            self.assertIn("priority_score", data["candidates"][0])
            self.assertIn("priority_band", data["candidates"][0])
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_inspect_candidate_with_seeded_data(self) -> None:
        root_dir = make_root("sc-cli-inspect-seeded")
        try:
            from app.db import bootstrap_database, connect_database
            from app.db.persistence.source_candidates import create_source_candidate

            var_dir = root_dir / "var"
            var_dir.mkdir(parents=True, exist_ok=True)
            connection = connect_database(
                bootstrap_database(var_dir / "fastjobcrawler.sqlite3")
            )
            try:
                record = create_source_candidate(
                    connection,
                    discovered_url="https://inspect-me.example.com/jobs",
                    source_name="Inspect Me Board",
                    source_type_candidate="job_board",
                    confidence_score=0.5,
                    is_promotable=True,
                )
                connection.commit()
                candidate_id = record.id
            finally:
                connection.close()

            result = _cli(
                "sources", "inspect-candidate",
                "--candidate-id", str(candidate_id),
                root_dir=str(root_dir),
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            data = json.loads(result.stdout)
            self.assertEqual(data["source_name"], "Inspect Me Board")
            self.assertEqual(data["id"], candidate_id)
            self.assertIn("priority_score", data)
            self.assertIn("priority_reasons", data)
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)


# ---------------------------------------------------------------------------
# Promotion integration test
# ---------------------------------------------------------------------------


class PromoteCandidateIntegrationTests(unittest.TestCase):
    def test_promote_creates_source_and_marks_candidate(self) -> None:
        root_dir = make_root("sc-promote-integration")
        try:
            from app.db import bootstrap_database, connect_database
            from app.db.persistence.source_candidates import (
                create_source_candidate,
                get_source_candidate_by_id,
            )
            from app.sources.discovery import promote_candidate_to_source
            from app.sources import seed_curated_sources, SourceRegistryRepository

            connection = connect_database(
                bootstrap_database(root_dir / "test.sqlite3")
            )
            try:
                # Seed sources registry for the FK
                repository = SourceRegistryRepository(connection)
                seed_curated_sources(repository)

                candidate = create_source_candidate(
                    connection,
                    discovered_url="https://new-source.example.com/jobs",
                    source_name="New Source",
                    source_type_candidate="job_board",
                    access_mode_candidate="html",
                    confidence_score=0.6,
                    is_promotable=True,
                )
                connection.commit()

                result = promote_candidate_to_source(connection, candidate.id)
                connection.commit()

                self.assertEqual(result["action"], "promoted")
                self.assertEqual(result["candidate_id"], candidate.id)
                self.assertIn("promoted_source_id", result)

                updated = get_source_candidate_by_id(connection, candidate.id)
                self.assertEqual(updated.promoted_source_id, result["promoted_source_id"])
            finally:
                connection.close()
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_promote_not_promotable_raises(self) -> None:
        root_dir = make_root("sc-promote-reject")
        try:
            from app.db import bootstrap_database, connect_database
            from app.db.persistence.source_candidates import create_source_candidate
            from app.sources.discovery import promote_candidate_to_source

            connection = connect_database(
                bootstrap_database(root_dir / "test.sqlite3")
            )
            try:
                candidate = create_source_candidate(
                    connection,
                    discovered_url="https://not-promotable.example.com/",
                    confidence_score=0.1,
                    is_promotable=False,
                )
                connection.commit()

                with self.assertRaises(ValueError):
                    promote_candidate_to_source(connection, candidate.id)
            finally:
                connection.close()
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_promote_idempotent_when_already_promoted(self) -> None:
        root_dir = make_root("sc-promote-idempotent")
        try:
            from app.db import bootstrap_database, connect_database
            from app.db.persistence.source_candidates import create_source_candidate
            from app.sources.discovery import promote_candidate_to_source
            from app.sources import seed_curated_sources, SourceRegistryRepository

            connection = connect_database(
                bootstrap_database(root_dir / "test.sqlite3")
            )
            try:
                repository = SourceRegistryRepository(connection)
                seed_curated_sources(repository)

                candidate = create_source_candidate(
                    connection,
                    discovered_url="https://promote-twice.example.com/jobs",
                    source_name="Promote Twice",
                    source_type_candidate="job_board",
                    confidence_score=0.7,
                    is_promotable=True,
                )
                connection.commit()

                result1 = promote_candidate_to_source(connection, candidate.id)
                connection.commit()
                result2 = promote_candidate_to_source(connection, candidate.id)

                self.assertEqual(result1["action"], "promoted")
                self.assertEqual(result2["action"], "already_promoted")
                self.assertEqual(
                    result1["promoted_source_id"],
                    result2["promoted_source_id"],
                )
            finally:
                connection.close()
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_promote_duplicate_source_links_existing_source(self) -> None:
        root_dir = make_root("sc-promote-duplicate-source")
        try:
            from app.db import bootstrap_database, connect_database
            from app.db.persistence.source_candidates import create_source_candidate
            from app.db.persistence.sources_registry import create_source
            from app.sources.discovery import promote_candidate_to_source

            connection = connect_database(
                bootstrap_database(root_dir / "test.sqlite3")
            )
            try:
                source = create_source(
                    connection,
                    source_name="Acme Careers",
                    source_type="careers_site",
                    root_url="https://acme.example.com/careers",
                )
                candidate = create_source_candidate(
                    connection,
                    discovered_url="https://jobs.acme.example.com/openings",
                    source_name="Acme Jobs",
                    source_type_candidate="company_careers_hub",
                    is_promotable=True,
                )
                connection.commit()

                result = promote_candidate_to_source(connection, candidate.id)
                connection.commit()

                self.assertEqual(result["action"], "linked_existing_duplicate")
                self.assertEqual(result["promoted_source_id"], source.id)
            finally:
                connection.close()
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_promote_unresolved_duplicate_candidate_raises(self) -> None:
        root_dir = make_root("sc-promote-unresolved-duplicate")
        try:
            from app.db import bootstrap_database, connect_database
            from app.db.persistence.source_candidates import create_source_candidate
            from app.sources.discovery import promote_candidate_to_source

            connection = connect_database(
                bootstrap_database(root_dir / "test.sqlite3")
            )
            try:
                create_source_candidate(
                    connection,
                    discovered_url="https://jobs.beta.example.com/openings",
                    source_name="Beta Careers",
                    source_type_candidate="company_careers_hub",
                    is_promotable=True,
                )
                duplicate = create_source_candidate(
                    connection,
                    discovered_url="https://beta.example.com/careers",
                    source_name="Beta Jobs",
                    source_type_candidate="company_careers_hub",
                    is_promotable=True,
                )
                connection.commit()

                with self.assertRaises(ValueError):
                    promote_candidate_to_source(connection, duplicate.id)
            finally:
                connection.close()
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
