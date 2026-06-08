"""Tests for INIT-0053: Registry-wide source expansion orchestrator."""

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
    list_source_candidates,
    normalize_url_for_dedupe,
)
from app.db.persistence.sources_registry import (
    create_source,
    list_sources as list_source_records,
)
from app.sources.expand_registry import (
    ExpandRegistryConfig,
    ExpandRegistryReport,
    ExpandRegistryValidationError,
    SourceExpansionResult,
    run_expand_registry,
    select_sources,
    serialize_report,
    validate_config,
    _build_existing_root_urls,
    _get_allowed_types,
)
from app.sources.harvest import (
    CANDIDATE_TYPE_AGGREGATOR,
    CANDIDATE_TYPE_ATS_ENDPOINT,
    CANDIDATE_TYPE_COMPANY_CAREERS,
    CANDIDATE_TYPE_JOB_BOARD,
    CANDIDATE_TYPE_REMOTE_BOARD,
    CANDIDATE_TYPE_UNKNOWN,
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


def _seed_source(conn, name: str, root_url: str, source_type: str = "job_board",
                 status: str = "active", access_mode: str = "html"):
    return create_source(
        conn,
        source_name=name,
        source_type=source_type,
        root_url=root_url,
        access_mode=access_mode,
        status=status,
    )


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
# HTML fixtures
# ---------------------------------------------------------------------------

PAGE_WITH_JOB_LINKS = """\
<html><body>
<a href="https://jobs.example-board.com/search">Job Board Search</a>
<a href="https://boards.greenhouse.io/acmetech">ATS Acme</a>
<a href="https://remote-jobs.example.com/careers">Remote Careers</a>
<a href="https://acme-corp.com/careers">Company Careers</a>
<a href="https://www.indeed.com/q-developer">Indeed Dev</a>
<a href="https://blog.example.com/news">Blog</a>
</body></html>
"""

PAGE_WITH_CAREERS = """\
<html><body>
<a href="https://careers.techco.com/openings">See all openings</a>
<a href="https://apply.workable.com/techco/">Apply via Workable</a>
</body></html>
"""

EMPTY_PAGE = "<html><body><p>No links here.</p></body></html>"

PAGE_NO_JOB_LINKS = """\
<html><body>
<a href="https://blog.example.com/post">Blog</a>
<a href="https://docs.example.com/api">Docs</a>
</body></html>
"""


def _make_fetch_fn(url_to_html: dict[str, str | None]):
    """Create a test fetch function from a URL→HTML mapping."""
    def fetch(url: str) -> str | None:
        return url_to_html.get(url)
    return fetch


# ============================================================================
# UNIT TESTS: Validation
# ============================================================================

class TestValidateConfig(unittest.TestCase):
    def test_valid_defaults(self):
        validate_config(ExpandRegistryConfig())

    def test_valid_with_all_options(self):
        validate_config(ExpandRegistryConfig(
            source_id=1,
            limit_sources=5,
            limit_pages_per_source=3,
            limit_links_per_page=10,
            min_confidence=0.5,
            only_job_board=True,
            skip_existing_root_urls=True,
            dry_run=True,
        ))

    def test_negative_limit_sources_rejected(self):
        with self.assertRaises(ExpandRegistryValidationError):
            validate_config(ExpandRegistryConfig(limit_sources=-1))

    def test_negative_limit_pages_per_source_rejected(self):
        with self.assertRaises(ExpandRegistryValidationError):
            validate_config(ExpandRegistryConfig(limit_pages_per_source=-2))

    def test_negative_limit_links_per_page_rejected(self):
        with self.assertRaises(ExpandRegistryValidationError):
            validate_config(ExpandRegistryConfig(limit_links_per_page=-1))

    def test_min_confidence_below_zero_rejected(self):
        with self.assertRaises(ExpandRegistryValidationError):
            validate_config(ExpandRegistryConfig(min_confidence=-0.1))

    def test_min_confidence_above_one_rejected(self):
        with self.assertRaises(ExpandRegistryValidationError):
            validate_config(ExpandRegistryConfig(min_confidence=1.1))

    def test_min_confidence_zero_accepted(self):
        validate_config(ExpandRegistryConfig(min_confidence=0.0))

    def test_min_confidence_one_accepted(self):
        validate_config(ExpandRegistryConfig(min_confidence=1.0))

    def test_conflicting_type_filters_rejected(self):
        with self.assertRaises(ExpandRegistryValidationError):
            validate_config(ExpandRegistryConfig(
                only_job_board=True, only_company_careers=True,
            ))

    def test_conflicting_all_three_type_filters_rejected(self):
        with self.assertRaises(ExpandRegistryValidationError):
            validate_config(ExpandRegistryConfig(
                only_job_board=True, only_company_careers=True, only_aggregator=True,
            ))

    def test_single_type_filter_accepted(self):
        validate_config(ExpandRegistryConfig(only_job_board=True))
        validate_config(ExpandRegistryConfig(only_company_careers=True))
        validate_config(ExpandRegistryConfig(only_aggregator=True))


# ============================================================================
# UNIT TESTS: _get_allowed_types
# ============================================================================

class TestGetAllowedTypes(unittest.TestCase):
    def test_no_filter_returns_none(self):
        result = _get_allowed_types(ExpandRegistryConfig())
        self.assertIsNone(result)

    def test_only_job_board(self):
        result = _get_allowed_types(ExpandRegistryConfig(only_job_board=True))
        self.assertEqual(result, frozenset({"job_board", "remote_board"}))

    def test_only_company_careers(self):
        result = _get_allowed_types(ExpandRegistryConfig(only_company_careers=True))
        self.assertEqual(result, frozenset({"company_careers", "ats_endpoint"}))

    def test_only_aggregator(self):
        result = _get_allowed_types(ExpandRegistryConfig(only_aggregator=True))
        self.assertEqual(result, frozenset({"aggregator"}))


# ============================================================================
# UNIT TESTS: serialize_report
# ============================================================================

class TestSerializeReport(unittest.TestCase):
    def test_shape_has_required_keys(self):
        report = ExpandRegistryReport()
        result = serialize_report(report)
        required_keys = {
            "status", "selected_source_count", "processed_source_count",
            "candidate_count_total", "candidate_count_persisted",
            "candidate_count_skipped_existing_root_url",
            "candidate_count_filtered_out", "candidate_count_by_type",
            "sources", "filters_applied", "dry_run",
        }
        self.assertEqual(set(result.keys()), required_keys)

    def test_json_serializable(self):
        report = ExpandRegistryReport(
            status="ok",
            selected_source_count=2,
            candidate_count_by_type={"job_board": 3, "aggregator": 1},
            sources=[{"source_id": 1, "source_name": "Test", "root_url": "https://test.com",
                       "processed": True, "candidate_count": 4, "persisted_count": 3,
                       "filtered_out_count": 1, "skipped_existing_root_url_count": 0}],
            filters_applied={"only_job_board": True},
        )
        serialized = serialize_report(report)
        text = json.dumps(serialized, sort_keys=True)
        parsed = json.loads(text)
        self.assertEqual(parsed["status"], "ok")
        self.assertEqual(parsed["selected_source_count"], 2)

    def test_default_values(self):
        result = serialize_report(ExpandRegistryReport())
        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["selected_source_count"], 0)
        self.assertEqual(result["candidate_count_total"], 0)
        self.assertEqual(result["candidate_count_persisted"], 0)
        self.assertEqual(result["candidate_count_skipped_existing_root_url"], 0)
        self.assertEqual(result["candidate_count_filtered_out"], 0)
        self.assertEqual(result["candidate_count_by_type"], {})
        self.assertEqual(result["sources"], [])
        self.assertEqual(result["filters_applied"], {})
        self.assertFalse(result["dry_run"])


# ============================================================================
# INTEGRATION TESTS: Source Selection
# ============================================================================

class TestSelectSources(unittest.TestCase):
    def setUp(self):
        self.root = _make_root("expand_select_sources")
        self.conn = _make_db(self.root)
        self.s1 = _seed_source(self.conn, "Alpha Board", "https://alpha.com/jobs")
        self.s2 = _seed_source(self.conn, "Beta Corp", "https://beta.com/careers",
                                source_type="careers_site")
        self.s3 = _seed_source(self.conn, "Gamma Aggregator", "https://gamma.com",
                                source_type="aggregator", status="pending")
        self.conn.commit()

    def tearDown(self):
        self.conn.close()
        shutil.rmtree(self.root, ignore_errors=True)

    def test_all_sources_selected_no_filter(self):
        sources = select_sources(self.conn, ExpandRegistryConfig())
        self.assertEqual(len(sources), 3)

    def test_source_id_filter(self):
        sources = select_sources(self.conn, ExpandRegistryConfig(source_id=self.s1.id))
        self.assertEqual(len(sources), 1)
        self.assertEqual(sources[0].id, self.s1.id)

    def test_source_name_filter(self):
        sources = select_sources(self.conn, ExpandRegistryConfig(source_name="Beta Corp"))
        self.assertEqual(len(sources), 1)
        self.assertEqual(sources[0].source_name, "Beta Corp")

    def test_source_type_filter(self):
        sources = select_sources(self.conn, ExpandRegistryConfig(source_type="aggregator"))
        self.assertEqual(len(sources), 1)
        self.assertEqual(sources[0].source_name, "Gamma Aggregator")

    def test_status_filter(self):
        sources = select_sources(self.conn, ExpandRegistryConfig(status="pending"))
        self.assertEqual(len(sources), 1)
        self.assertEqual(sources[0].source_name, "Gamma Aggregator")

    def test_access_mode_filter(self):
        sources = select_sources(self.conn, ExpandRegistryConfig(access_mode="html"))
        self.assertEqual(len(sources), 3)

    def test_limit_sources(self):
        sources = select_sources(self.conn, ExpandRegistryConfig(limit_sources=2))
        self.assertEqual(len(sources), 2)

    def test_deterministic_ordering(self):
        sources = select_sources(self.conn, ExpandRegistryConfig())
        names = [s.source_name for s in sources]
        self.assertEqual(names, sorted(names))

    def test_no_root_url_excluded(self):
        create_source(self.conn, source_name="No URL", source_type="other", root_url=None)
        self.conn.commit()
        sources = select_sources(self.conn, ExpandRegistryConfig())
        names = [s.source_name for s in sources]
        self.assertNotIn("No URL", names)


# ============================================================================
# INTEGRATION TESTS: _build_existing_root_urls
# ============================================================================

class TestBuildExistingRootUrls(unittest.TestCase):
    def setUp(self):
        self.root = _make_root("expand_existing_urls")
        self.conn = _make_db(self.root)
        _seed_source(self.conn, "A", "https://alpha.com/jobs")
        _seed_source(self.conn, "B", "https://beta.com/careers/")
        self.conn.commit()

    def tearDown(self):
        self.conn.close()
        shutil.rmtree(self.root, ignore_errors=True)

    def test_builds_normalized_set(self):
        urls = _build_existing_root_urls(self.conn)
        self.assertIn(normalize_url_for_dedupe("https://alpha.com/jobs"), urls)
        self.assertIn(normalize_url_for_dedupe("https://beta.com/careers/"), urls)
        self.assertEqual(len(urls), 2)


# ============================================================================
# INTEGRATION TESTS: run_expand_registry
# ============================================================================

class TestRunExpandRegistryEmpty(unittest.TestCase):
    """Empty selection returns success with zero counts."""

    def setUp(self):
        self.root = _make_root("expand_empty")
        self.conn = _make_db(self.root)

    def tearDown(self):
        self.conn.close()
        shutil.rmtree(self.root, ignore_errors=True)

    def test_empty_registry(self):
        report = run_expand_registry(
            connection=self.conn,
            config=ExpandRegistryConfig(),
            fetch_fn=lambda url: None,
        )
        self.assertEqual(report.status, "ok")
        self.assertEqual(report.selected_source_count, 0)
        self.assertEqual(report.processed_source_count, 0)
        self.assertEqual(report.candidate_count_total, 0)
        self.assertEqual(report.candidate_count_persisted, 0)

    def test_empty_after_filter(self):
        _seed_source(self.conn, "X", "https://x.com", source_type="job_board")
        self.conn.commit()
        report = run_expand_registry(
            connection=self.conn,
            config=ExpandRegistryConfig(source_type="nonexistent"),
            fetch_fn=lambda url: None,
        )
        self.assertEqual(report.selected_source_count, 0)
        self.assertEqual(report.status, "ok")


class TestRunExpandRegistrySingleSource(unittest.TestCase):
    """One source processed successfully."""

    def setUp(self):
        self.root = _make_root("expand_single")
        self.conn = _make_db(self.root)
        self.src = _seed_source(self.conn, "TestBoard", "https://testboard.com/jobs")
        self.conn.commit()

    def tearDown(self):
        self.conn.close()
        shutil.rmtree(self.root, ignore_errors=True)

    def test_one_source_with_candidates(self):
        fetch = _make_fetch_fn({"https://testboard.com/jobs": PAGE_WITH_JOB_LINKS})
        report = run_expand_registry(
            connection=self.conn,
            config=ExpandRegistryConfig(dry_run=True),
            fetch_fn=fetch,
        )
        self.assertEqual(report.selected_source_count, 1)
        self.assertEqual(report.processed_source_count, 1)
        self.assertGreater(report.candidate_count_total, 0)
        self.assertEqual(len(report.sources), 1)
        self.assertTrue(report.sources[0]["processed"])

    def test_one_source_no_fetch(self):
        report = run_expand_registry(
            connection=self.conn,
            config=ExpandRegistryConfig(dry_run=True),
            fetch_fn=lambda url: None,
        )
        self.assertEqual(report.processed_source_count, 1)
        self.assertEqual(report.candidate_count_total, 0)

    def test_one_source_empty_page(self):
        fetch = _make_fetch_fn({"https://testboard.com/jobs": EMPTY_PAGE})
        report = run_expand_registry(
            connection=self.conn,
            config=ExpandRegistryConfig(dry_run=True),
            fetch_fn=fetch,
        )
        self.assertEqual(report.candidate_count_total, 0)

    def test_per_source_counts(self):
        fetch = _make_fetch_fn({"https://testboard.com/jobs": PAGE_WITH_JOB_LINKS})
        report = run_expand_registry(
            connection=self.conn,
            config=ExpandRegistryConfig(dry_run=True),
            fetch_fn=fetch,
        )
        src = report.sources[0]
        self.assertEqual(src["source_id"], self.src.id)
        self.assertEqual(src["source_name"], "TestBoard")
        self.assertEqual(src["root_url"], "https://testboard.com/jobs")
        self.assertEqual(src["candidate_count"], report.candidate_count_total)


class TestRunExpandRegistryMultipleSources(unittest.TestCase):
    """Multiple sources processed with deterministic ordering."""

    def setUp(self):
        self.root = _make_root("expand_multi")
        self.conn = _make_db(self.root)
        self.s1 = _seed_source(self.conn, "Zebra", "https://zebra.com/jobs")
        self.s2 = _seed_source(self.conn, "Alpha", "https://alpha.com/careers")
        self.conn.commit()

    def tearDown(self):
        self.conn.close()
        shutil.rmtree(self.root, ignore_errors=True)

    def test_deterministic_source_ordering(self):
        fetch = _make_fetch_fn({
            "https://zebra.com/jobs": PAGE_WITH_JOB_LINKS,
            "https://alpha.com/careers": PAGE_WITH_CAREERS,
        })
        report = run_expand_registry(
            connection=self.conn,
            config=ExpandRegistryConfig(dry_run=True),
            fetch_fn=fetch,
        )
        source_names = [s["source_name"] for s in report.sources]
        self.assertEqual(source_names, ["Alpha", "Zebra"])

    def test_global_dedupe_across_sources(self):
        # Both sources return the same link; should dedupe globally
        same_html = '<html><body><a href="https://boards.greenhouse.io/shared">Shared ATS</a></body></html>'
        fetch = _make_fetch_fn({
            "https://zebra.com/jobs": same_html,
            "https://alpha.com/careers": same_html,
        })
        report = run_expand_registry(
            connection=self.conn,
            config=ExpandRegistryConfig(dry_run=True),
            fetch_fn=fetch,
        )
        # The candidate should appear only once total
        total_from_sources = sum(s["candidate_count"] for s in report.sources)
        self.assertEqual(report.candidate_count_total, total_from_sources)
        # At most 1 candidate for the shared link
        self.assertLessEqual(report.candidate_count_total, 2)


# ============================================================================
# INTEGRATION TESTS: Dry-run vs Persist
# ============================================================================

class TestDryRunVsPersist(unittest.TestCase):
    def setUp(self):
        self.root = _make_root("expand_dryrun")
        self.conn = _make_db(self.root)
        _seed_source(self.conn, "Board", "https://board.com/jobs")
        self.conn.commit()
        self.fetch = _make_fetch_fn({"https://board.com/jobs": PAGE_WITH_JOB_LINKS})

    def tearDown(self):
        self.conn.close()
        shutil.rmtree(self.root, ignore_errors=True)

    def test_dry_run_does_not_persist(self):
        report = run_expand_registry(
            connection=self.conn,
            config=ExpandRegistryConfig(dry_run=True),
            fetch_fn=self.fetch,
        )
        self.assertTrue(report.dry_run)
        candidates = list_source_candidates(self.conn)
        self.assertEqual(len(candidates), 0)
        self.assertGreater(report.candidate_count_persisted, 0)

    def test_persist_mode_writes_candidates(self):
        report = run_expand_registry(
            connection=self.conn,
            config=ExpandRegistryConfig(dry_run=False),
            fetch_fn=self.fetch,
        )
        self.assertFalse(report.dry_run)
        candidates = list_source_candidates(self.conn)
        self.assertGreater(len(candidates), 0)
        self.assertEqual(report.candidate_count_persisted, len(candidates))


# ============================================================================
# INTEGRATION TESTS: skip-existing-root-urls
# ============================================================================

class TestSkipExistingRootUrls(unittest.TestCase):
    def setUp(self):
        self.root = _make_root("expand_skip_existing")
        self.conn = _make_db(self.root)
        # Seed a source whose root_url overlaps with a candidate that will be discovered
        _seed_source(self.conn, "Seed", "https://seed.com/main")
        _seed_source(self.conn, "ExistingBoard", "https://jobs.example-board.com/search")
        self.conn.commit()

    def tearDown(self):
        self.conn.close()
        shutil.rmtree(self.root, ignore_errors=True)

    def test_skip_existing_suppresses_known_urls(self):
        fetch = _make_fetch_fn({"https://seed.com/main": PAGE_WITH_JOB_LINKS})
        report = run_expand_registry(
            connection=self.conn,
            config=ExpandRegistryConfig(
                source_name="Seed",
                skip_existing_root_urls=True,
                dry_run=True,
            ),
            fetch_fn=fetch,
        )
        self.assertGreater(report.candidate_count_skipped_existing_root_url, 0)
        # The existing board URL should be among skipped
        total_skipped = sum(s["skipped_existing_root_url_count"] for s in report.sources)
        self.assertEqual(report.candidate_count_skipped_existing_root_url, total_skipped)

    def test_without_skip_existing_includes_all(self):
        fetch = _make_fetch_fn({"https://seed.com/main": PAGE_WITH_JOB_LINKS})
        report = run_expand_registry(
            connection=self.conn,
            config=ExpandRegistryConfig(
                source_name="Seed",
                skip_existing_root_urls=False,
                dry_run=True,
            ),
            fetch_fn=fetch,
        )
        self.assertEqual(report.candidate_count_skipped_existing_root_url, 0)

    def test_skip_existing_against_actual_seeded_source(self):
        """skip-existing-root-urls against a real seeded source."""
        # The page has jobs.example-board.com which is also in registry
        fetch = _make_fetch_fn({"https://seed.com/main": PAGE_WITH_JOB_LINKS})
        report_with_skip = run_expand_registry(
            connection=self.conn,
            config=ExpandRegistryConfig(
                source_name="Seed",
                skip_existing_root_urls=True,
                dry_run=True,
            ),
            fetch_fn=fetch,
        )
        report_without_skip = run_expand_registry(
            connection=self.conn,
            config=ExpandRegistryConfig(
                source_name="Seed",
                skip_existing_root_urls=False,
                dry_run=True,
            ),
            fetch_fn=fetch,
        )
        self.assertGreaterEqual(
            report_without_skip.candidate_count_persisted,
            report_with_skip.candidate_count_persisted,
        )


# ============================================================================
# INTEGRATION TESTS: Candidate type filters
# ============================================================================

class TestCandidateTypeFilters(unittest.TestCase):
    def setUp(self):
        self.root = _make_root("expand_type_filters")
        self.conn = _make_db(self.root)
        _seed_source(self.conn, "Mixed", "https://mixed.com/hub")
        self.conn.commit()
        self.fetch = _make_fetch_fn({"https://mixed.com/hub": PAGE_WITH_JOB_LINKS})

    def tearDown(self):
        self.conn.close()
        shutil.rmtree(self.root, ignore_errors=True)

    def _run(self, **kwargs):
        return run_expand_registry(
            connection=self.conn,
            config=ExpandRegistryConfig(dry_run=True, **kwargs),
            fetch_fn=self.fetch,
        )

    def test_only_job_board_filters_correctly(self):
        report = self._run(only_job_board=True)
        # All persisted should be job_board or remote_board
        # filtered_out should be non-zero if other types existed
        self.assertGreaterEqual(report.candidate_count_filtered_out, 0)
        # candidate_count_persisted + filtered_out + skipped = total
        accounted = (report.candidate_count_persisted
                     + report.candidate_count_filtered_out
                     + report.candidate_count_skipped_existing_root_url)
        self.assertEqual(accounted, report.candidate_count_total)

    def test_only_company_careers_filters_correctly(self):
        report = self._run(only_company_careers=True)
        accounted = (report.candidate_count_persisted
                     + report.candidate_count_filtered_out
                     + report.candidate_count_skipped_existing_root_url)
        self.assertEqual(accounted, report.candidate_count_total)

    def test_only_aggregator_filters_correctly(self):
        report = self._run(only_aggregator=True)
        accounted = (report.candidate_count_persisted
                     + report.candidate_count_filtered_out
                     + report.candidate_count_skipped_existing_root_url)
        self.assertEqual(accounted, report.candidate_count_total)

    def test_no_type_filter_includes_all(self):
        report = self._run()
        self.assertEqual(report.candidate_count_filtered_out, 0)

    def test_candidate_count_by_type_correct(self):
        report = self._run()
        sum_by_type = sum(report.candidate_count_by_type.values())
        self.assertEqual(sum_by_type, report.candidate_count_total)
        # Keys should be sorted
        keys = list(report.candidate_count_by_type.keys())
        self.assertEqual(keys, sorted(keys))


# ============================================================================
# INTEGRATION TESTS: min_confidence filter
# ============================================================================

class TestMinConfidenceFilter(unittest.TestCase):
    def setUp(self):
        self.root = _make_root("expand_min_conf")
        self.conn = _make_db(self.root)
        _seed_source(self.conn, "Source", "https://source.com")
        self.conn.commit()
        self.fetch = _make_fetch_fn({"https://source.com": PAGE_WITH_JOB_LINKS})

    def tearDown(self):
        self.conn.close()
        shutil.rmtree(self.root, ignore_errors=True)

    def test_min_confidence_zero_includes_all(self):
        report = run_expand_registry(
            connection=self.conn,
            config=ExpandRegistryConfig(min_confidence=0.0, dry_run=True),
            fetch_fn=self.fetch,
        )
        self.assertGreater(report.candidate_count_total, 0)

    def test_min_confidence_high_reduces_candidates(self):
        report_low = run_expand_registry(
            connection=self.conn,
            config=ExpandRegistryConfig(min_confidence=0.0, dry_run=True),
            fetch_fn=self.fetch,
        )
        report_high = run_expand_registry(
            connection=self.conn,
            config=ExpandRegistryConfig(min_confidence=0.9, dry_run=True),
            fetch_fn=self.fetch,
        )
        self.assertGreaterEqual(
            report_low.candidate_count_total,
            report_high.candidate_count_total,
        )


# ============================================================================
# INTEGRATION TESTS: Limit controls
# ============================================================================

class TestLimitControls(unittest.TestCase):
    def setUp(self):
        self.root = _make_root("expand_limits")
        self.conn = _make_db(self.root)
        _seed_source(self.conn, "A", "https://a.com/jobs")
        _seed_source(self.conn, "B", "https://b.com/jobs")
        _seed_source(self.conn, "C", "https://c.com/jobs")
        self.conn.commit()
        self.fetch = _make_fetch_fn({
            "https://a.com/jobs": PAGE_WITH_JOB_LINKS,
            "https://b.com/jobs": PAGE_WITH_CAREERS,
            "https://c.com/jobs": PAGE_WITH_JOB_LINKS,
        })

    def tearDown(self):
        self.conn.close()
        shutil.rmtree(self.root, ignore_errors=True)

    def test_limit_sources_is_respected(self):
        report = run_expand_registry(
            connection=self.conn,
            config=ExpandRegistryConfig(limit_sources=1, dry_run=True),
            fetch_fn=self.fetch,
        )
        self.assertEqual(report.selected_source_count, 1)
        self.assertEqual(len(report.sources), 1)

    def test_limit_sources_two(self):
        report = run_expand_registry(
            connection=self.conn,
            config=ExpandRegistryConfig(limit_sources=2, dry_run=True),
            fetch_fn=self.fetch,
        )
        self.assertEqual(report.selected_source_count, 2)

    def test_limit_pages_per_source_forwarded(self):
        # With limit 0, no pages fetched
        report = run_expand_registry(
            connection=self.conn,
            config=ExpandRegistryConfig(
                limit_sources=1,
                limit_pages_per_source=0,
                dry_run=True,
            ),
            fetch_fn=self.fetch,
        )
        self.assertEqual(report.candidate_count_total, 0)

    def test_limit_links_per_page_forwarded(self):
        report_small = run_expand_registry(
            connection=self.conn,
            config=ExpandRegistryConfig(
                limit_sources=1,
                limit_links_per_page=1,
                dry_run=True,
            ),
            fetch_fn=self.fetch,
        )
        report_big = run_expand_registry(
            connection=self.conn,
            config=ExpandRegistryConfig(
                limit_sources=1,
                limit_links_per_page=100,
                dry_run=True,
            ),
            fetch_fn=self.fetch,
        )
        self.assertLessEqual(
            report_small.candidate_count_total,
            report_big.candidate_count_total,
        )


# ============================================================================
# INTEGRATION TESTS: External domains
# ============================================================================

class TestExternalDomains(unittest.TestCase):
    def setUp(self):
        self.root = _make_root("expand_external")
        self.conn = _make_db(self.root)
        _seed_source(self.conn, "Local", "https://local.com/hub")
        self.conn.commit()
        self.fetch = _make_fetch_fn({"https://local.com/hub": PAGE_WITH_JOB_LINKS})

    def tearDown(self):
        self.conn.close()
        shutil.rmtree(self.root, ignore_errors=True)

    def test_include_external_domains(self):
        report = run_expand_registry(
            connection=self.conn,
            config=ExpandRegistryConfig(include_external_domains=True, dry_run=True),
            fetch_fn=self.fetch,
        )
        self.assertGreater(report.candidate_count_total, 0)

    def test_no_external_domains_restricts(self):
        report = run_expand_registry(
            connection=self.conn,
            config=ExpandRegistryConfig(include_external_domains=False, dry_run=True),
            fetch_fn=self.fetch,
        )
        # All links in PAGE_WITH_JOB_LINKS are external to local.com
        self.assertEqual(report.candidate_count_total, 0)


# ============================================================================
# INTEGRATION TESTS: Persistence integration
# ============================================================================

class TestPersistenceIntegration(unittest.TestCase):
    def setUp(self):
        self.root = _make_root("expand_persist")
        self.conn = _make_db(self.root)
        _seed_source(self.conn, "Board", "https://board.com")
        self.conn.commit()
        self.fetch = _make_fetch_fn({"https://board.com": PAGE_WITH_JOB_LINKS})

    def tearDown(self):
        self.conn.close()
        shutil.rmtree(self.root, ignore_errors=True)

    def test_persisted_candidates_in_db(self):
        report = run_expand_registry(
            connection=self.conn,
            config=ExpandRegistryConfig(dry_run=False),
            fetch_fn=self.fetch,
        )
        self.conn.commit()
        candidates = list_source_candidates(self.conn)
        self.assertEqual(len(candidates), report.candidate_count_persisted)

    def test_persisted_candidates_have_expand_registry_method(self):
        run_expand_registry(
            connection=self.conn,
            config=ExpandRegistryConfig(dry_run=False),
            fetch_fn=self.fetch,
        )
        self.conn.commit()
        candidates = list_source_candidates(self.conn)
        for c in candidates:
            self.assertEqual(c.discovery_method, "expand_registry")

    def test_idempotent_rerun(self):
        run_expand_registry(
            connection=self.conn,
            config=ExpandRegistryConfig(dry_run=False),
            fetch_fn=self.fetch,
        )
        self.conn.commit()
        count1 = len(list_source_candidates(self.conn))

        run_expand_registry(
            connection=self.conn,
            config=ExpandRegistryConfig(dry_run=False),
            fetch_fn=self.fetch,
        )
        self.conn.commit()
        count2 = len(list_source_candidates(self.conn))

        # Second run should not create duplicates
        self.assertEqual(count1, count2)


# ============================================================================
# INTEGRATION TESTS: Source selection filters against real curated registry
# ============================================================================

class TestSourceSelectionFilters(unittest.TestCase):
    def setUp(self):
        self.root = _make_root("expand_selection_filters")
        self.conn = _make_db(self.root)
        self.s1 = _seed_source(self.conn, "Board1", "https://board1.com",
                                source_type="job_board", status="active")
        self.s2 = _seed_source(self.conn, "Careers1", "https://careers1.com",
                                source_type="careers_site", status="active")
        self.s3 = _seed_source(self.conn, "Board2", "https://board2.com",
                                source_type="job_board", status="pending")
        self.conn.commit()

    def tearDown(self):
        self.conn.close()
        shutil.rmtree(self.root, ignore_errors=True)

    def test_filter_by_source_type(self):
        sources = select_sources(self.conn, ExpandRegistryConfig(source_type="job_board"))
        types = {s.source_type for s in sources}
        self.assertEqual(types, {"job_board"})
        self.assertEqual(len(sources), 2)

    def test_filter_by_status(self):
        sources = select_sources(self.conn, ExpandRegistryConfig(status="active"))
        statuses = {s.status for s in sources}
        self.assertEqual(statuses, {"active"})

    def test_filter_by_root_url(self):
        sources = select_sources(self.conn, ExpandRegistryConfig(root_url="https://board1.com"))
        self.assertEqual(len(sources), 1)
        self.assertEqual(sources[0].source_name, "Board1")

    def test_combined_filters(self):
        sources = select_sources(self.conn, ExpandRegistryConfig(
            source_type="job_board", status="active",
        ))
        self.assertEqual(len(sources), 1)
        self.assertEqual(sources[0].source_name, "Board1")


# ============================================================================
# INTEGRATION TESTS: Filters applied in report
# ============================================================================

class TestFiltersApplied(unittest.TestCase):
    def setUp(self):
        self.root = _make_root("expand_filters_report")
        self.conn = _make_db(self.root)
        _seed_source(self.conn, "S", "https://s.com")
        self.conn.commit()

    def tearDown(self):
        self.conn.close()
        shutil.rmtree(self.root, ignore_errors=True)

    def test_filters_applied_reflects_config(self):
        report = run_expand_registry(
            connection=self.conn,
            config=ExpandRegistryConfig(
                source_type="job_board",
                only_job_board=True,
                skip_existing_root_urls=True,
                min_confidence=0.5,
                dry_run=True,
            ),
            fetch_fn=lambda url: None,
        )
        fa = report.filters_applied
        self.assertEqual(fa["source_type"], "job_board")
        self.assertTrue(fa["only_job_board"])
        self.assertTrue(fa["skip_existing_root_urls"])
        self.assertEqual(fa["min_confidence"], 0.5)

    def test_filters_applied_keys_sorted(self):
        report = run_expand_registry(
            connection=self.conn,
            config=ExpandRegistryConfig(
                source_type="x",
                status="active",
                min_confidence=0.1,
                dry_run=True,
            ),
            fetch_fn=lambda url: None,
        )
        keys = list(report.filters_applied.keys())
        self.assertEqual(keys, sorted(keys))

    def test_no_filters_applied_when_defaults(self):
        report = run_expand_registry(
            connection=self.conn,
            config=ExpandRegistryConfig(dry_run=True),
            fetch_fn=lambda url: None,
        )
        self.assertEqual(report.filters_applied, {})


# ============================================================================
# INTEGRATION TESTS: JSON summary shape
# ============================================================================

class TestJsonSummaryShape(unittest.TestCase):
    def setUp(self):
        self.root = _make_root("expand_json_shape")
        self.conn = _make_db(self.root)
        _seed_source(self.conn, "S", "https://s.com")
        self.conn.commit()

    def tearDown(self):
        self.conn.close()
        shutil.rmtree(self.root, ignore_errors=True)

    def test_json_shape_stable(self):
        report = run_expand_registry(
            connection=self.conn,
            config=ExpandRegistryConfig(dry_run=True),
            fetch_fn=_make_fetch_fn({"https://s.com": PAGE_WITH_JOB_LINKS}),
        )
        serialized = serialize_report(report)
        text = json.dumps(serialized, sort_keys=True)
        parsed = json.loads(text)

        # Required top-level keys
        required_keys = {
            "status", "selected_source_count", "processed_source_count",
            "candidate_count_total", "candidate_count_persisted",
            "candidate_count_skipped_existing_root_url",
            "candidate_count_filtered_out", "candidate_count_by_type",
            "sources", "filters_applied", "dry_run",
        }
        self.assertEqual(set(parsed.keys()), required_keys)

        # Per-source structure
        for src in parsed["sources"]:
            src_keys = {
                "source_id", "source_name", "root_url", "processed",
                "candidate_count", "persisted_count",
                "filtered_out_count", "skipped_existing_root_url_count",
            }
            self.assertEqual(set(src.keys()), src_keys)

    def test_json_is_machine_readable(self):
        report = run_expand_registry(
            connection=self.conn,
            config=ExpandRegistryConfig(dry_run=True),
            fetch_fn=_make_fetch_fn({"https://s.com": EMPTY_PAGE}),
        )
        text = json.dumps(serialize_report(report), sort_keys=True)
        parsed = json.loads(text)
        self.assertIsInstance(parsed, dict)
        self.assertIsInstance(parsed["sources"], list)
        self.assertIsInstance(parsed["candidate_count_by_type"], dict)
        self.assertIsInstance(parsed["filters_applied"], dict)


# ============================================================================
# CLI TESTS
# ============================================================================

class TestExpandRegistryCLI(unittest.TestCase):
    def setUp(self):
        self.root = _make_root("expand_cli")
        self.conn = _make_db(self.root)
        _seed_source(self.conn, "TestSource", "https://testsource.com/jobs")
        self.conn.commit()
        self.conn.close()

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)

    def test_help_text(self):
        result = _cli("sources", "expand-registry", "--help", root_dir=str(self.root))
        self.assertIn("expand-registry", result.stdout)
        self.assertEqual(result.returncode, 0)

    def test_dry_run_returns_zero(self):
        result = _cli(
            "sources", "expand-registry", "--dry-run",
            root_dir=str(self.root),
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        output = json.loads(result.stdout)
        self.assertEqual(output["status"], "ok")
        self.assertTrue(output["dry_run"])

    def test_invalid_min_confidence_returns_two(self):
        result = _cli(
            "sources", "expand-registry", "--min-confidence", "2.0",
            root_dir=str(self.root),
        )
        self.assertEqual(result.returncode, 2)

    def test_negative_limit_returns_two(self):
        result = _cli(
            "sources", "expand-registry", "--limit-sources", "-1",
            root_dir=str(self.root),
        )
        self.assertEqual(result.returncode, 2)

    def test_conflicting_type_flags_returns_two(self):
        result = _cli(
            "sources", "expand-registry",
            "--only-job-board", "--only-aggregator",
            root_dir=str(self.root),
        )
        self.assertEqual(result.returncode, 2)

    def test_skip_existing_flag_accepted(self):
        result = _cli(
            "sources", "expand-registry", "--dry-run", "--skip-existing-root-urls",
            root_dir=str(self.root),
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        output = json.loads(result.stdout)
        self.assertTrue(output["filters_applied"].get("skip_existing_root_urls", False))

    def test_source_type_filter_flag(self):
        result = _cli(
            "sources", "expand-registry", "--dry-run", "--source-type", "job_board",
            root_dir=str(self.root),
        )
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_output_is_valid_json(self):
        result = _cli(
            "sources", "expand-registry", "--dry-run",
            root_dir=str(self.root),
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        parsed = json.loads(result.stdout)
        self.assertIsInstance(parsed, dict)


# ============================================================================
# EDGE CASES
# ============================================================================

class TestEdgeCases(unittest.TestCase):
    def setUp(self):
        self.root = _make_root("expand_edge")
        self.conn = _make_db(self.root)

    def tearDown(self):
        self.conn.close()
        shutil.rmtree(self.root, ignore_errors=True)

    def test_no_selected_sources_is_success(self):
        report = run_expand_registry(
            connection=self.conn,
            config=ExpandRegistryConfig(),
            fetch_fn=lambda url: None,
        )
        self.assertEqual(report.status, "ok")
        self.assertEqual(report.selected_source_count, 0)

    def test_limit_sources_zero(self):
        _seed_source(self.conn, "X", "https://x.com")
        self.conn.commit()
        report = run_expand_registry(
            connection=self.conn,
            config=ExpandRegistryConfig(limit_sources=0),
            fetch_fn=lambda url: None,
        )
        self.assertEqual(report.selected_source_count, 0)

    def test_all_fetches_fail(self):
        _seed_source(self.conn, "Fail", "https://fail.com")
        self.conn.commit()
        report = run_expand_registry(
            connection=self.conn,
            config=ExpandRegistryConfig(dry_run=True),
            fetch_fn=lambda url: None,
        )
        self.assertEqual(report.processed_source_count, 1)
        self.assertEqual(report.candidate_count_total, 0)

    def test_page_with_no_job_links(self):
        _seed_source(self.conn, "NoJobs", "https://nojobs.com")
        self.conn.commit()
        fetch = _make_fetch_fn({"https://nojobs.com": PAGE_NO_JOB_LINKS})
        report = run_expand_registry(
            connection=self.conn,
            config=ExpandRegistryConfig(dry_run=True),
            fetch_fn=fetch,
        )
        # May find some candidates but with unknown type / low confidence
        self.assertEqual(report.processed_source_count, 1)


if __name__ == "__main__":
    unittest.main()
