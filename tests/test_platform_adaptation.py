from __future__ import annotations

import shutil
import sqlite3
import unittest
from pathlib import Path

from app.db import bootstrap_database, connect_database
from app.db.persistence.sources_registry import create_source, update_source_yield
from app.sources.platform_adaptation import (
    PARSER_SUPPORT_DETERMINISTIC,
    PARSER_SUPPORT_LLM_ELIGIBLE,
    PARSER_SUPPORT_METADATA_ONLY,
    PARSER_SUPPORT_UNSUPPORTED,
    RECOMMENDATION_COLLECT_EVIDENCE,
    RECOMMENDATION_DEFINE_STRATEGY,
    RECOMMENDATION_HEALTHY,
    RECOMMENDATION_IMPLEMENT_PARSER,
    RECOMMENDATION_REVIEW_LOW_YIELD,
    RECOMMENDATION_USE_LLM,
    build_platform_readiness_profiles,
    build_platform_readiness_snapshot,
    serialize_platform_readiness_profile,
)


def make_root(name: str) -> Path:
    root_dir = Path(".test-work") / name
    if root_dir.exists():
        shutil.rmtree(root_dir, ignore_errors=True)
    root_dir.mkdir(parents=True, exist_ok=True)
    return root_dir.resolve()


def count_rows(connection: sqlite3.Connection, table_name: str) -> int:
    row = connection.execute(f"SELECT COUNT(*) FROM {table_name};").fetchone()
    return int(row[0] or 0)


def insert_company(connection: sqlite3.Connection, name: str = "Example") -> int:
    cursor = connection.execute(
        """
        INSERT INTO companies (name, canonical_name)
        VALUES (?, ?);
        """,
        (name, name.lower()),
    )
    return int(cursor.lastrowid)


def insert_opening(
    connection: sqlite3.Connection,
    *,
    source_id: int,
    relevance_score: float,
) -> None:
    row = connection.execute("SELECT COUNT(*) FROM job_openings;").fetchone()
    opening_index = int(row[0] or 0) if row else 0
    company_id = insert_company(connection, f"Company {source_id}-{opening_index}")
    connection.execute(
        """
        INSERT INTO job_openings (
            company_id,
            source_id,
            raw_title,
            canonical_url,
            relevance_score
        )
        VALUES (?, ?, ?, ?, ?);
        """,
        (
            company_id,
            source_id,
            "Python Developer",
            f"https://example.test/jobs/{source_id}",
            relevance_score,
        ),
    )


class PlatformAdaptationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.root_dir = make_root(self.id().replace(".", "-"))
        self.connection = connect_database(
            bootstrap_database(self.root_dir / "foundation.sqlite3")
        )

    def tearDown(self) -> None:
        self.connection.close()
        shutil.rmtree(self.root_dir, ignore_errors=True)

    def _profiles_by_name(self):
        return {
            profile.evidence.source_name: profile
            for profile in build_platform_readiness_profiles(self.connection)
        }

    def test_parser_support_classification_is_executable_not_metadata_only(self) -> None:
        create_source(
            self.connection,
            source_name="We Work Remotely",
            root_url="https://weworkremotely.com/categories/remote-programming-jobs",
            source_type="job_board",
            parser_name="metadata_alias",
            status="seed",
        )
        create_source(
            self.connection,
            source_name="Company Careers",
            root_url="https://company.example/jobs",
            source_type="company_careers",
            status="active",
        )
        create_source(
            self.connection,
            source_name="Apside",
            root_url="https://apside.example/jobs",
            source_type="careers_site",
            parser_name="apside_careers",
            status="pending",
        )
        create_source(
            self.connection,
            source_name="Unknown Board",
            root_url="https://unknown.example/jobs",
            source_type="job_board",
            status="active",
        )
        self.connection.commit()

        profiles = self._profiles_by_name()

        self.assertEqual(
            profiles["We Work Remotely"].evidence.parser_support_status,
            PARSER_SUPPORT_DETERMINISTIC,
        )
        self.assertEqual(
            profiles["Company Careers"].evidence.parser_support_status,
            PARSER_SUPPORT_LLM_ELIGIBLE,
        )
        self.assertEqual(
            profiles["Apside"].evidence.parser_support_status,
            PARSER_SUPPORT_METADATA_ONLY,
        )
        self.assertIn(
            "careers_site_not_llm_parseable_by_current_contract",
            profiles["Apside"].evidence.evidence_notes,
        )
        self.assertEqual(
            profiles["Unknown Board"].evidence.parser_support_status,
            PARSER_SUPPORT_UNSUPPORTED,
        )

    def test_recommendations_separate_evidence_from_action(self) -> None:
        create_source(
            self.connection,
            source_name="We Work Remotely",
            root_url="https://weworkremotely.com/remote-jobs",
            source_type="job_board",
            parser_name="weworkremotely_all",
            status="seed",
        )
        create_source(
            self.connection,
            source_name="Company Careers",
            root_url="https://company.example/jobs",
            source_type="company_careers",
            status="active",
        )
        create_source(
            self.connection,
            source_name="Metadata Only",
            root_url="https://metadata.example/jobs",
            source_type="job_board",
            parser_name="not_registered",
            status="active",
        )
        create_source(
            self.connection,
            source_name="Unknown Board",
            root_url="https://unknown.example/jobs",
            source_type="job_board",
            status="active",
        )
        self.connection.commit()

        profiles = self._profiles_by_name()

        self.assertEqual(
            profiles["We Work Remotely"].recommendation.status_code,
            RECOMMENDATION_COLLECT_EVIDENCE,
        )
        self.assertEqual(
            profiles["Company Careers"].recommendation.status_code,
            RECOMMENDATION_USE_LLM,
        )
        self.assertEqual(
            profiles["Metadata Only"].recommendation.status_code,
            RECOMMENDATION_IMPLEMENT_PARSER,
        )
        self.assertEqual(
            profiles["Unknown Board"].recommendation.status_code,
            RECOMMENDATION_DEFINE_STRATEGY,
        )

        serialized = serialize_platform_readiness_profile(
            profiles["Metadata Only"]
        )
        self.assertEqual(set(serialized), {"evidence", "recommendation"})
        self.assertEqual(
            serialized["evidence"]["parser_support_status"],
            PARSER_SUPPORT_METADATA_ONLY,
        )
        self.assertEqual(
            serialized["recommendation"]["status_code"],
            RECOMMENDATION_IMPLEMENT_PARSER,
        )

    def test_quality_recommendation_uses_yield_as_signal_not_parser_proof(self) -> None:
        low_yield_source = create_source(
            self.connection,
            source_name="We Work Remotely",
            root_url="https://weworkremotely.com/categories/remote-data-jobs",
            source_type="job_board",
            parser_name="weworkremotely_data",
            status="seed",
        )
        healthy_source = create_source(
            self.connection,
            source_name="AIJobs.com",
            root_url="https://www.aijobs.com/",
            source_type="job_board",
            parser_name="aijobs_com_search",
            status="seed",
        )
        for score in (0.2, 0.1, 0.9):
            insert_opening(
                self.connection,
                source_id=low_yield_source.id,
                relevance_score=score,
            )
        for score in (0.8, 0.9):
            insert_opening(
                self.connection,
                source_id=healthy_source.id,
                relevance_score=score,
            )
        update_source_yield(
            self.connection,
            low_yield_source.id,
            openings_extracted_count=3,
            openings_relevant_count=1,
            yield_score=0.3333,
            last_yield_computed_at="2026-04-22T20:00:00Z",
        )
        update_source_yield(
            self.connection,
            healthy_source.id,
            openings_extracted_count=2,
            openings_relevant_count=2,
            yield_score=1.0,
            last_yield_computed_at="2026-04-22T20:00:00Z",
        )
        self.connection.commit()

        profiles = self._profiles_by_name()

        self.assertEqual(
            profiles["We Work Remotely"].recommendation.status_code,
            RECOMMENDATION_REVIEW_LOW_YIELD,
        )
        self.assertIn("yield alone is not parser failure proof", profiles["We Work Remotely"].recommendation.summary)
        self.assertEqual(
            profiles["We Work Remotely"].evidence.persisted_opening_count,
            3,
        )
        self.assertEqual(
            profiles["AIJobs.com"].recommendation.status_code,
            RECOMMENDATION_HEALTHY,
        )

    def test_discovery_candidate_signals_are_read_from_existing_candidates(self) -> None:
        source = create_source(
            self.connection,
            source_name="Candidate Board",
            root_url="https://candidate.example/jobs",
            source_type="job_board",
            parser_name="candidate_parser",
            status="active",
        )
        self.connection.execute(
            """
            INSERT INTO source_candidates (
                discovered_url,
                dedupe_key,
                root_url,
                source_name,
                source_type_candidate,
                is_promotable,
                promoted_source_id,
                review_status
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?);
            """,
            (
                "https://candidate.example/jobs",
                "candidate-1",
                "https://candidate.example/jobs",
                "Candidate Board",
                "job_board",
                1,
                source.id,
                "accepted",
            ),
        )
        self.connection.execute(
            """
            INSERT INTO source_candidates (
                discovered_url,
                dedupe_key,
                root_url,
                source_name,
                source_type_candidate,
                is_promotable,
                duplicate_of_source_id,
                review_status
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?);
            """,
            (
                "https://candidate.example/jobs/duplicate",
                "candidate-2",
                "https://candidate.example/jobs",
                "Candidate Board",
                "job_board",
                0,
                source.id,
                "pending",
            ),
        )
        self.connection.commit()

        profile = self._profiles_by_name()["Candidate Board"]

        self.assertEqual(profile.evidence.discovery_signals.candidate_mentions, 2)
        self.assertEqual(
            profile.evidence.discovery_signals.promotable_candidate_mentions,
            1,
        )
        self.assertEqual(
            profile.evidence.discovery_signals.accepted_candidate_mentions,
            1,
        )
        self.assertEqual(
            profile.evidence.discovery_signals.pending_candidate_mentions,
            1,
        )

    def test_snapshot_is_read_only_and_summarizes_support_counts(self) -> None:
        create_source(
            self.connection,
            source_name="We Work Remotely",
            root_url="https://weworkremotely.com/remote-jobs",
            source_type="job_board",
            parser_name="weworkremotely_all",
            status="seed",
        )
        create_source(
            self.connection,
            source_name="Metadata Only",
            root_url="https://metadata.example/jobs",
            source_type="job_board",
            parser_name="not_registered",
            status="active",
        )
        self.connection.commit()
        before = {
            table: count_rows(self.connection, table)
            for table in (
                "sources_registry",
                "source_candidates",
                "job_openings",
                "execution_logs",
            )
        }

        snapshot = build_platform_readiness_snapshot(self.connection)

        after = {
            table: count_rows(self.connection, table)
            for table in before
        }
        self.assertEqual(after, before)
        self.assertEqual(snapshot["summary"]["total_sources"], 2)
        self.assertEqual(
            snapshot["summary"]["parser_support_counts"][
                PARSER_SUPPORT_DETERMINISTIC
            ],
            1,
        )
        self.assertEqual(
            snapshot["summary"]["parser_support_counts"][
                PARSER_SUPPORT_METADATA_ONLY
            ],
            1,
        )


if __name__ == "__main__":
    unittest.main()
