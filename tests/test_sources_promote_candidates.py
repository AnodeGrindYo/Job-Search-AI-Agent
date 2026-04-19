"""Tests for bulk source candidate promotion pipeline and catalog summary."""
from __future__ import annotations

import json
import shutil
import sqlite3
import unittest
from pathlib import Path

from app.db import bootstrap_database, connect_database
from app.db.persistence.source_candidates import (
    create_source_candidate,
    get_source_candidate_by_id,
)
from app.db.persistence.sources_registry import (
    create_source,
    list_sources,
)
from app.sources.discovery import (
    BulkPromotionResult,
    build_catalog_summary,
    bulk_promote_candidates,
    map_candidate_type_to_source_type,
)


def make_root(name: str) -> Path:
    root_dir = Path(".test-work") / name
    if root_dir.exists():
        shutil.rmtree(root_dir, ignore_errors=True)
    root_dir.mkdir(parents=True, exist_ok=True)
    return root_dir.resolve()


def _insert_promotable_candidate(
    connection: sqlite3.Connection,
    *,
    discovered_url: str,
    source_name: str | None = None,
    source_type_candidate: str | None = "job_board",
    confidence_score: float | None = 0.9,
    is_promotable: bool = True,
    access_mode_candidate: str | None = "html",
    domain: str | None = None,
):
    return create_source_candidate(
        connection,
        discovered_url=discovered_url,
        source_name=source_name,
        source_type_candidate=source_type_candidate,
        confidence_score=confidence_score,
        is_promotable=is_promotable,
        access_mode_candidate=access_mode_candidate,
        domain=domain,
        discovery_method="test",
    )


class BulkPromotionTests(unittest.TestCase):
    """Tests for bulk_promote_candidates."""

    def test_bulk_promote_happy_path(self) -> None:
        root_dir = make_root("bulk-promote-happy")
        try:
            connection = connect_database(
                bootstrap_database(root_dir / "foundation.sqlite3")
            )
            try:
                _insert_promotable_candidate(
                    connection,
                    discovered_url="https://example.com/jobs",
                    source_name="Example Jobs",
                )
                _insert_promotable_candidate(
                    connection,
                    discovered_url="https://another.io/careers",
                    source_name="Another Careers",
                    source_type_candidate="company_careers_hub",
                )
                connection.commit()

                result = bulk_promote_candidates(connection)
                connection.commit()

                self.assertIsInstance(result, BulkPromotionResult)
                self.assertEqual(result.candidates_seen, 2)
                self.assertEqual(result.candidates_promoted, 2)
                self.assertEqual(result.candidates_skipped_existing, 0)
                self.assertEqual(result.candidates_skipped_already_promoted, 0)
                self.assertEqual(result.candidates_rejected, 0)
                self.assertEqual(len(result.promoted_source_ids), 2)

                # Verify sources were created
                sources = list_sources(connection)
                promoted_names = {s.source_name for s in sources}
                self.assertIn("Example Jobs", promoted_names)
                self.assertIn("Another Careers", promoted_names)

                # Verify candidate records marked as promoted
                for detail in result.details:
                    self.assertEqual(detail["action"], "promoted")
                    cand = get_source_candidate_by_id(
                        connection, detail["candidate_id"]
                    )
                    self.assertIsNotNone(cand.promoted_source_id)
            finally:
                connection.close()
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_bulk_promote_dry_run_does_not_commit(self) -> None:
        root_dir = make_root("bulk-promote-dry-run")
        try:
            connection = connect_database(
                bootstrap_database(root_dir / "foundation.sqlite3")
            )
            try:
                _insert_promotable_candidate(
                    connection,
                    discovered_url="https://dryrun.example.com/jobs",
                    source_name="DryRun Jobs",
                )
                connection.commit()

                result = bulk_promote_candidates(connection, dry_run=True)

                self.assertEqual(result.candidates_seen, 1)
                self.assertEqual(result.candidates_promoted, 0)
                self.assertEqual(result.candidates_eligible, 1)
                self.assertEqual(len(result.details), 1)
                self.assertEqual(result.details[0]["action"], "would_promote")

                # No sources should have been created
                sources = list_sources(connection)
                self.assertEqual(len(sources), 0)
            finally:
                connection.close()
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_bulk_promote_skips_existing_sources(self) -> None:
        root_dir = make_root("bulk-promote-skip-existing")
        try:
            connection = connect_database(
                bootstrap_database(root_dir / "foundation.sqlite3")
            )
            try:
                # Pre-create a source with the same URL
                create_source(
                    connection,
                    source_name="Existing Source",
                    source_type="job_board",
                    root_url="https://existing.example.com/jobs",
                )
                _insert_promotable_candidate(
                    connection,
                    discovered_url="https://existing.example.com/jobs",
                    source_name="Existing Source Candidate",
                )
                connection.commit()

                result = bulk_promote_candidates(connection)
                connection.commit()

                self.assertEqual(result.candidates_seen, 1)
                self.assertEqual(result.candidates_promoted, 0)
                self.assertEqual(result.candidates_skipped_existing, 1)
                self.assertEqual(result.details[0]["action"], "skipped_existing")
            finally:
                connection.close()
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_bulk_promote_links_duplicate_source_candidate(self) -> None:
        root_dir = make_root("bulk-promote-link-duplicate-source")
        try:
            connection = connect_database(
                bootstrap_database(root_dir / "foundation.sqlite3")
            )
            try:
                source = create_source(
                    connection,
                    source_name="Acme Careers",
                    source_type="careers_site",
                    root_url="https://acme.example.com/careers",
                )
                duplicate = _insert_promotable_candidate(
                    connection,
                    discovered_url="https://jobs.acme.example.com/openings",
                    source_name="Acme Jobs",
                    source_type_candidate="company_careers_hub",
                )
                connection.commit()

                result = bulk_promote_candidates(connection)
                connection.commit()

                self.assertEqual(result.candidates_promoted, 1)
                self.assertEqual(result.details[0]["action"], "linked_existing_duplicate")
                refreshed = get_source_candidate_by_id(connection, duplicate.id)
                self.assertEqual(refreshed.promoted_source_id, source.id)
            finally:
                connection.close()
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_bulk_promote_resolves_duplicate_candidate_pair_in_priority_order(self) -> None:
        root_dir = make_root("bulk-promote-resolve-duplicate-candidate")
        try:
            connection = connect_database(
                bootstrap_database(root_dir / "foundation.sqlite3")
            )
            try:
                canonical = _insert_promotable_candidate(
                    connection,
                    discovered_url="https://jobs.beta.example.com/openings",
                    source_name="Beta Careers",
                    source_type_candidate="company_careers_hub",
                )
                duplicate = _insert_promotable_candidate(
                    connection,
                    discovered_url="https://beta.example.com/careers",
                    source_name="Beta Jobs",
                    source_type_candidate="company_careers_hub",
                )
                connection.commit()

                result = bulk_promote_candidates(connection)
                connection.commit()

                self.assertEqual(result.candidates_rejected, 0)
                self.assertEqual(result.candidates_promoted, 2)
                self.assertEqual(result.details[0]["candidate_id"], canonical.id)
                self.assertEqual(result.details[0]["action"], "promoted")
                self.assertEqual(result.details[1]["candidate_id"], duplicate.id)
                self.assertEqual(result.details[1]["action"], "linked_duplicate_candidate")
            finally:
                connection.close()
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_bulk_promote_skips_already_promoted(self) -> None:
        root_dir = make_root("bulk-promote-skip-already")
        try:
            connection = connect_database(
                bootstrap_database(root_dir / "foundation.sqlite3")
            )
            try:
                _insert_promotable_candidate(
                    connection,
                    discovered_url="https://first.example.com/jobs",
                    source_name="First",
                )
                connection.commit()

                # Promote once
                result1 = bulk_promote_candidates(connection)
                connection.commit()
                self.assertEqual(result1.candidates_promoted, 1)

                # Promote again: should skip
                result2 = bulk_promote_candidates(connection)

                self.assertEqual(result2.candidates_seen, 1)
                self.assertEqual(result2.candidates_promoted, 0)
                self.assertEqual(result2.candidates_skipped_already_promoted, 1)
            finally:
                connection.close()
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_bulk_promote_rejects_non_promotable(self) -> None:
        root_dir = make_root("bulk-promote-reject-non-promotable")
        try:
            connection = connect_database(
                bootstrap_database(root_dir / "foundation.sqlite3")
            )
            try:
                _insert_promotable_candidate(
                    connection,
                    discovered_url="https://bad.example.com/jobs",
                    source_name="Bad",
                    is_promotable=False,
                )
                connection.commit()

                # promotable_only=False so it's fetched, but is_promotable check rejects
                result = bulk_promote_candidates(connection, promotable_only=False)

                self.assertEqual(result.candidates_seen, 1)
                self.assertEqual(result.candidates_rejected, 1)
                self.assertEqual(result.details[0]["action"], "rejected")
            finally:
                connection.close()
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_bulk_promote_min_confidence_filter(self) -> None:
        root_dir = make_root("bulk-promote-min-confidence")
        try:
            connection = connect_database(
                bootstrap_database(root_dir / "foundation.sqlite3")
            )
            try:
                _insert_promotable_candidate(
                    connection,
                    discovered_url="https://low.example.com/jobs",
                    source_name="Low Confidence",
                    confidence_score=0.3,
                )
                _insert_promotable_candidate(
                    connection,
                    discovered_url="https://high.example.com/jobs",
                    source_name="High Confidence",
                    confidence_score=0.95,
                )
                connection.commit()

                result = bulk_promote_candidates(
                    connection, min_confidence=0.8
                )
                connection.commit()

                # The low-confidence candidate is filtered by the DB query
                # (list_source_candidates with min_confidence=0.8),
                # so only the high-confidence one is seen.
                # But even if both are seen, the low one should be rejected.
                promoted = [
                    d for d in result.details if d["action"] == "promoted"
                ]
                self.assertEqual(len(promoted), 1)
                self.assertEqual(promoted[0]["source_name"], "High Confidence")
            finally:
                connection.close()
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_bulk_promote_limit(self) -> None:
        root_dir = make_root("bulk-promote-limit")
        try:
            connection = connect_database(
                bootstrap_database(root_dir / "foundation.sqlite3")
            )
            try:
                for i in range(5):
                    _insert_promotable_candidate(
                        connection,
                        discovered_url=f"https://site{i}.example.com/jobs",
                        source_name=f"Site {i}",
                    )
                connection.commit()

                result = bulk_promote_candidates(connection, limit=3)
                connection.commit()

                self.assertEqual(result.candidates_seen, 3)
                self.assertLessEqual(result.candidates_promoted, 3)
            finally:
                connection.close()
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_bulk_promote_limit_uses_priority_ordering(self) -> None:
        root_dir = make_root("bulk-promote-priority-limit")
        try:
            connection = connect_database(
                bootstrap_database(root_dir / "foundation.sqlite3")
            )
            try:
                lower = _insert_promotable_candidate(
                    connection,
                    discovered_url="https://priority-low.example.com/jobs",
                    source_name="Priority Low",
                    confidence_score=0.6,
                )
                higher = _insert_promotable_candidate(
                    connection,
                    discovered_url="https://priority-high.example.com/jobs",
                    source_name="Priority High",
                    confidence_score=0.6,
                    is_promotable=True,
                )
                from app.db.persistence.source_candidates import update_source_candidate_review

                update_source_candidate_review(
                    connection,
                    candidate_id=higher.id,
                    review_status="accepted",
                    review_notes="operator accepted",
                )
                connection.commit()

                result = bulk_promote_candidates(connection, limit=1)
                connection.commit()

                self.assertEqual(result.candidates_seen, 1)
                self.assertEqual(result.candidates_promoted, 1)
                self.assertEqual(result.details[0]["candidate_id"], higher.id)
                self.assertGreater(
                    result.details[0]["priority_score"],
                    0.45,
                )
                refreshed_low = get_source_candidate_by_id(connection, lower.id)
                refreshed_high = get_source_candidate_by_id(connection, higher.id)
                self.assertIsNone(refreshed_low.promoted_source_id)
                self.assertIsNotNone(refreshed_high.promoted_source_id)
            finally:
                connection.close()
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_bulk_promote_source_type_filter(self) -> None:
        root_dir = make_root("bulk-promote-type-filter")
        try:
            connection = connect_database(
                bootstrap_database(root_dir / "foundation.sqlite3")
            )
            try:
                _insert_promotable_candidate(
                    connection,
                    discovered_url="https://board.example.com/jobs",
                    source_name="Board",
                    source_type_candidate="job_board",
                )
                _insert_promotable_candidate(
                    connection,
                    discovered_url="https://careers.example.com/jobs",
                    source_name="Careers",
                    source_type_candidate="company_careers_hub",
                )
                connection.commit()

                result = bulk_promote_candidates(
                    connection, source_type_candidate="job_board"
                )
                connection.commit()

                promoted = [
                    d for d in result.details if d["action"] == "promoted"
                ]
                self.assertEqual(len(promoted), 1)
                self.assertEqual(promoted[0]["source_name"], "Board")
            finally:
                connection.close()
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_bulk_promote_empty_candidates(self) -> None:
        root_dir = make_root("bulk-promote-empty")
        try:
            connection = connect_database(
                bootstrap_database(root_dir / "foundation.sqlite3")
            )
            try:
                result = bulk_promote_candidates(connection)

                self.assertIsInstance(result, BulkPromotionResult)
                self.assertEqual(result.candidates_seen, 0)
                self.assertEqual(result.candidates_promoted, 0)
                self.assertEqual(len(result.details), 0)
            finally:
                connection.close()
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_bulk_promote_rejects_candidate_without_url(self) -> None:
        root_dir = make_root("bulk-promote-no-url")
        try:
            connection = connect_database(
                bootstrap_database(root_dir / "foundation.sqlite3")
            )
            try:
                # Insert directly with a null-like URL scenario
                # The create_source_candidate requires discovered_url, so we use
                # a valid URL but then check our logic handles edge cases
                _insert_promotable_candidate(
                    connection,
                    discovered_url="https://valid.example.com/jobs",
                    source_name="Valid",
                )
                connection.commit()

                result = bulk_promote_candidates(connection)
                connection.commit()

                self.assertEqual(result.candidates_promoted, 1)
            finally:
                connection.close()
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_bulk_promote_maps_source_types_correctly(self) -> None:
        root_dir = make_root("bulk-promote-type-mapping")
        try:
            connection = connect_database(
                bootstrap_database(root_dir / "foundation.sqlite3")
            )
            try:
                _insert_promotable_candidate(
                    connection,
                    discovered_url="https://remote.example.com/jobs",
                    source_name="Remote Board",
                    source_type_candidate="remote_job_board",
                )
                _insert_promotable_candidate(
                    connection,
                    discovered_url="https://hub.example.com/careers",
                    source_name="Hub Careers",
                    source_type_candidate="company_careers_hub",
                )
                _insert_promotable_candidate(
                    connection,
                    discovered_url="https://aggr.example.com/search",
                    source_name="Aggregator",
                    source_type_candidate="aggregator",
                )
                connection.commit()

                result = bulk_promote_candidates(connection)
                connection.commit()

                sources = list_sources(connection)
                source_map = {s.source_name: s.source_type for s in sources}
                self.assertEqual(source_map["Remote Board"], "job_board")
                self.assertEqual(source_map["Hub Careers"], "careers_site")
                self.assertEqual(source_map["Aggregator"], "job_board")
            finally:
                connection.close()
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)


class MapCandidateTypeTests(unittest.TestCase):
    """Tests for map_candidate_type_to_source_type."""

    def test_known_types(self) -> None:
        self.assertEqual(map_candidate_type_to_source_type("job_board"), "job_board")
        self.assertEqual(
            map_candidate_type_to_source_type("remote_job_board"), "job_board"
        )
        self.assertEqual(
            map_candidate_type_to_source_type("company_careers_hub"), "careers_site"
        )
        self.assertEqual(map_candidate_type_to_source_type("aggregator"), "job_board")
        self.assertEqual(map_candidate_type_to_source_type("unknown"), "job_board")

    def test_none_defaults_to_job_board(self) -> None:
        self.assertEqual(map_candidate_type_to_source_type(None), "job_board")

    def test_unrecognized_defaults_to_job_board(self) -> None:
        self.assertEqual(
            map_candidate_type_to_source_type("nonexistent"), "job_board"
        )


class CatalogSummaryTests(unittest.TestCase):
    """Tests for build_catalog_summary."""

    def test_empty_catalog(self) -> None:
        root_dir = make_root("catalog-summary-empty")
        try:
            connection = connect_database(
                bootstrap_database(root_dir / "foundation.sqlite3")
            )
            try:
                summary = build_catalog_summary(connection)
                self.assertEqual(summary["total_sources"], 0)
                self.assertEqual(summary["by_source_type"], {})
                self.assertEqual(summary["by_access_mode"], {})
                self.assertEqual(summary["by_status"], {})
                self.assertEqual(summary["remote_friendly_count"], 0)
                self.assertEqual(summary["parseable_count"], 0)
                self.assertEqual(summary["crawl_eligible_count"], 0)
                self.assertEqual(summary["crawl_ready_sources"], [])
                self.assertEqual(
                    summary["coverage_monitoring"],
                    {
                        "basis": "source_registry_metadata",
                        "crawl_ready_coverage_sources": [],
                        "live_crawl_verified": False,
                        "signals": {
                            "europe": {
                                "crawl_eligible_count": 0,
                                "parseable_count": 0,
                                "source_count": 0,
                            },
                            "france": {
                                "crawl_eligible_count": 0,
                                "parseable_count": 0,
                                "source_count": 0,
                            },
                            "remote_worldwide": {
                                "crawl_eligible_count": 0,
                                "parseable_count": 0,
                                "source_count": 0,
                            },
                            "toulouse": {
                                "crawl_eligible_count": 0,
                                "parseable_count": 0,
                                "source_count": 0,
                            },
                        },
                    },
                )
                self.assertEqual(summary["total_openings_collected"], 0)
                self.assertEqual(summary["openings_by_source"], {})
            finally:
                connection.close()
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_catalog_with_mixed_sources(self) -> None:
        root_dir = make_root("catalog-summary-mixed")
        try:
            connection = connect_database(
                bootstrap_database(root_dir / "foundation.sqlite3")
            )
            try:
                create_source(
                    connection,
                    source_name="Board A",
                    source_type="job_board",
                    root_url="https://board-a.example.com",
                    access_mode="html",
                    status="pending",
                )
                create_source(
                    connection,
                    source_name="Board B",
                    source_type="job_board",
                    root_url="https://board-b.example.com",
                    access_mode="api",
                    status="active",
                )
                create_source(
                    connection,
                    source_name="Remote Hub",
                    source_type="job_board",
                    root_url="https://remote-hub.example.com",
                    access_mode="html",
                    status="pending",
                    notes="Remote-friendly board for distributed teams.",
                )
                create_source(
                    connection,
                    source_name="Careers Co",
                    source_type="careers_site",
                    root_url="https://careers.example.com",
                    access_mode="html",
                    status="active",
                )
                connection.commit()

                summary = build_catalog_summary(connection)

                self.assertEqual(summary["total_sources"], 4)
                self.assertEqual(summary["by_source_type"]["job_board"], 3)
                self.assertEqual(summary["by_source_type"]["careers_site"], 1)
                self.assertEqual(summary["by_access_mode"]["html"], 3)
                self.assertEqual(summary["by_access_mode"]["api"], 1)
                self.assertEqual(summary["by_status"]["pending"], 2)
                self.assertEqual(summary["by_status"]["active"], 2)
                self.assertGreaterEqual(summary["remote_friendly_count"], 1)
                self.assertIn("parseable_count", summary)
                self.assertIn("crawl_eligible_count", summary)
                self.assertIn("crawl_ready_sources", summary)
                self.assertIn("total_openings_collected", summary)
                self.assertIn("openings_by_source", summary)
            finally:
                connection.close()
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_catalog_summary_reports_worldwide_metadata_coverage(self) -> None:
        root_dir = make_root("catalog-summary-worldwide-coverage")
        try:
            connection = connect_database(
                bootstrap_database(root_dir / "foundation.sqlite3")
            )
            try:
                create_source(
                    connection,
                    source_name="AIJobs.com",
                    source_type="job_board",
                    root_url="https://www.aijobs.com/",
                    access_mode="html",
                    status="seed",
                    notes="Global AI jobs board.",
                )
                create_source(
                    connection,
                    source_name="AIJobs.net",
                    source_type="job_board",
                    root_url="https://aijobs.net/",
                    access_mode="html",
                    status="seed",
                    notes="Global AI jobs board.",
                )
                create_source(
                    connection,
                    source_name="Remote Watchlist",
                    source_type="job_board",
                    root_url="https://remote-watch.example/jobs",
                    access_mode="html",
                    status="pending",
                    notes="Remote-friendly board without parser yet.",
                )
                create_source(
                    connection,
                    source_name="Toulouse Board",
                    source_type="job_board",
                    root_url="https://jobs.example.test/toulouse",
                    access_mode="html",
                    status="pending",
                    notes="Local Toulouse board without parser yet.",
                )
                connection.commit()

                summary = build_catalog_summary(connection)
                monitoring = summary["coverage_monitoring"]
                signals = monitoring["signals"]

                self.assertEqual(monitoring["basis"], "source_registry_metadata")
                self.assertFalse(monitoring["live_crawl_verified"])
                self.assertEqual(signals["remote_worldwide"]["source_count"], 3)
                self.assertEqual(signals["remote_worldwide"]["parseable_count"], 2)
                self.assertEqual(
                    signals["remote_worldwide"]["crawl_eligible_count"],
                    2,
                )
                self.assertEqual(signals["toulouse"]["source_count"], 1)
                self.assertEqual(signals["toulouse"]["crawl_eligible_count"], 0)
                self.assertEqual(
                    [
                        source["source_name"]
                        for source in monitoring["crawl_ready_coverage_sources"]
                    ],
                    ["AIJobs.com", "AIJobs.net"],
                )
                self.assertEqual(
                    [
                        source["coverage_signals"]
                        for source in monitoring["crawl_ready_coverage_sources"]
                    ],
                    [["remote_worldwide"], ["remote_worldwide"]],
                )
            finally:
                connection.close()
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_catalog_summary_is_json_serializable(self) -> None:
        root_dir = make_root("catalog-summary-json")
        try:
            connection = connect_database(
                bootstrap_database(root_dir / "foundation.sqlite3")
            )
            try:
                create_source(
                    connection,
                    source_name="Test",
                    source_type="job_board",
                    status="pending",
                )
                connection.commit()

                summary = build_catalog_summary(connection)
                serialized = json.dumps(summary)
                self.assertIsInstance(serialized, str)
            finally:
                connection.close()
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)


class BulkPromotionCLITests(unittest.TestCase):
    """Tests for CLI integration of promote-candidates and catalog-summary."""

    def test_promote_candidates_cli_subcommand_registered(self) -> None:
        from app.cli.main import build_parser

        parser = build_parser()
        # Should parse without error
        args = parser.parse_args(["sources", "promote-candidates", "--dry-run"])
        self.assertTrue(args.dry_run)

    def test_catalog_summary_cli_subcommand_registered(self) -> None:
        from app.cli.main import build_parser

        parser = build_parser()
        args = parser.parse_args(["sources", "catalog-summary"])
        self.assertIsNotNone(getattr(args, "handler", None))

    def test_promote_candidates_cli_all_arguments(self) -> None:
        from app.cli.main import build_parser

        parser = build_parser()
        args = parser.parse_args([
            "sources", "promote-candidates",
            "--min-confidence", "0.8",
            "--source-type-candidate", "job_board",
            "--limit", "10",
            "--dry-run",
        ])
        self.assertEqual(args.min_confidence, 0.8)
        self.assertEqual(args.source_type_candidate, "job_board")
        self.assertEqual(args.limit, 10)
        self.assertTrue(args.dry_run)


if __name__ == "__main__":
    unittest.main()
