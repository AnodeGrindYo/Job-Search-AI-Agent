from __future__ import annotations

import shutil
import unittest
from pathlib import Path

from app.db import bootstrap_database, connect_database
from app.db.persistence.source_candidates import (
    create_source_candidate,
    update_source_candidate_review,
)
from app.sources.discovery_priority import (
    build_discovery_session_priority_stats,
    compute_discovery_candidate_priority,
    score_source_candidates,
)


def make_root(name: str) -> Path:
    root_dir = Path(".test-work") / name
    if root_dir.exists():
        shutil.rmtree(root_dir, ignore_errors=True)
    root_dir.mkdir(parents=True, exist_ok=True)
    return root_dir.resolve()


class DiscoverySessionPriorityStatsTests(unittest.TestCase):
    def test_builds_session_quality_from_persisted_outcomes(self) -> None:
        root_dir = make_root("discovery-priority-session-stats")
        try:
            connection = connect_database(
                bootstrap_database(root_dir / "test.sqlite3")
            )
            try:
                accepted = create_source_candidate(
                    connection,
                    discovered_url="https://alpha.example.com/jobs",
                    discovery_session_id="session-a",
                    confidence_score=0.8,
                    is_promotable=True,
                )
                update_source_candidate_review(
                    connection,
                    candidate_id=accepted.id,
                    review_status="accepted",
                    review_notes="good",
                )
                create_source_candidate(
                    connection,
                    discovered_url="https://dup.example.com/jobs",
                    discovery_session_id="session-a",
                    confidence_score=0.7,
                    is_promotable=True,
                    duplicate_of_candidate_id=accepted.id,
                    duplicate_match_method="domain_label_candidate_match",
                    duplicate_match_score=0.9,
                )
                create_source_candidate(
                    connection,
                    discovered_url="https://reject.example.com/jobs",
                    discovery_session_id="session-b",
                    confidence_score=0.4,
                    is_promotable=False,
                    review_status="rejected",
                    rejection_reason="bad fit",
                )
                connection.commit()

                stats = build_discovery_session_priority_stats(
                    connection,
                    discovery_session_ids={"session-a", "session-b"},
                )

                self.assertEqual(stats["session-a"].total_candidates, 2)
                self.assertEqual(stats["session-a"].accepted_candidates, 1)
                self.assertEqual(stats["session-a"].duplicate_candidates, 1)
                self.assertGreater(
                    stats["session-a"].session_quality_score,
                    stats["session-b"].session_quality_score,
                )
            finally:
                connection.close()
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)


class DiscoveryCandidatePriorityTests(unittest.TestCase):
    def test_accepted_candidate_scores_above_rejected_peer(self) -> None:
        root_dir = make_root("discovery-priority-review")
        try:
            connection = connect_database(
                bootstrap_database(root_dir / "test.sqlite3")
            )
            try:
                accepted = create_source_candidate(
                    connection,
                    discovered_url="https://accepted.example.com/jobs",
                    confidence_score=0.7,
                    llm_score=0.9,
                    is_promotable=True,
                    review_status="accepted",
                    discovery_session_id="session-review",
                )
                rejected = create_source_candidate(
                    connection,
                    discovered_url="https://rejected.example.com/jobs",
                    confidence_score=0.7,
                    llm_score=0.9,
                    is_promotable=False,
                    review_status="rejected",
                    discovery_session_id="session-review",
                )
                connection.commit()

                scores = score_source_candidates(connection, [accepted, rejected])

                self.assertGreater(
                    scores[accepted.id].priority_score,
                    scores[rejected.id].priority_score,
                )
                self.assertEqual(scores[accepted.id].priority_band, "high")
                self.assertEqual(scores[rejected.id].priority_band, "low")
            finally:
                connection.close()
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_duplicate_penalty_reduces_priority(self) -> None:
        root_dir = make_root("discovery-priority-duplicate")
        try:
            connection = connect_database(
                bootstrap_database(root_dir / "test.sqlite3")
            )
            try:
                canonical = create_source_candidate(
                    connection,
                    discovered_url="https://canonical.example.com/jobs",
                    confidence_score=0.8,
                    llm_score=0.8,
                    is_promotable=True,
                    discovery_session_id="session-dup",
                )
                duplicate = create_source_candidate(
                    connection,
                    discovered_url="https://jobs.canonical.example.com/openings",
                    confidence_score=0.8,
                    llm_score=0.8,
                    is_promotable=True,
                    discovery_session_id="session-dup",
                    duplicate_of_candidate_id=canonical.id,
                    duplicate_match_method="domain_label_candidate_match",
                    duplicate_match_score=0.88,
                )
                connection.commit()

                canonical_priority = compute_discovery_candidate_priority(canonical)
                duplicate_priority = compute_discovery_candidate_priority(duplicate)

                self.assertGreater(
                    canonical_priority.priority_score,
                    duplicate_priority.priority_score,
                )
                self.assertIn("duplicate_of_candidate", duplicate_priority.priority_reasons)
            finally:
                connection.close()
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)
