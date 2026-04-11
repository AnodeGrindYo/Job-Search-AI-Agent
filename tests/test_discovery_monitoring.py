from __future__ import annotations

import shutil
import unittest
from pathlib import Path

from app.db import bootstrap_database, connect_database
from app.db.persistence.source_candidates import create_source_candidate
from app.sources.discovery_audit import record_discovery_execution
from app.sources.discovery_monitoring import build_discovery_monitoring_snapshot


def make_root(name: str) -> Path:
    root_dir = Path(".test-work") / name
    if root_dir.exists():
        shutil.rmtree(root_dir, ignore_errors=True)
    root_dir.mkdir(parents=True, exist_ok=True)
    return root_dir.resolve()


class DiscoveryMonitoringTests(unittest.TestCase):
    def test_empty_snapshot_emits_no_recent_discovery_alert(self) -> None:
        root_dir = make_root("discovery-monitoring-empty")
        try:
            connection = connect_database(
                bootstrap_database(root_dir / "test.sqlite3")
            )
            try:
                snapshot = build_discovery_monitoring_snapshot(connection)
                self.assertEqual(snapshot["summary"]["recent_sessions"], 0)
                alert_codes = {alert["alert_code"] for alert in snapshot["alerts"]}
                self.assertIn("no_recent_discovery", alert_codes)
            finally:
                connection.close()
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)

    def test_partial_session_produces_session_stats_and_alerts(self) -> None:
        root_dir = make_root("discovery-monitoring-partial")
        try:
            connection = connect_database(
                bootstrap_database(root_dir / "test.sqlite3")
            )
            try:
                canonical = create_source_candidate(
                    connection,
                    discovered_url="https://alpha.example.com/jobs",
                    discovery_session_id="session-1",
                    confidence_score=0.9,
                    llm_score=0.9,
                    is_promotable=True,
                    review_status="accepted",
                )
                create_source_candidate(
                    connection,
                    discovered_url="https://jobs.alpha.example.com/openings",
                    discovery_session_id="session-1",
                    confidence_score=0.8,
                    llm_score=0.8,
                    is_promotable=True,
                    duplicate_of_candidate_id=canonical.id,
                    duplicate_match_method="domain_label_candidate_match",
                    duplicate_match_score=0.9,
                )
                record_discovery_execution(
                    connection,
                    run_type="sources_discover_active",
                    discovery_session_id="session-1",
                    started_at="2026-04-11T08:00:00Z",
                    finished_at="2026-04-11T08:05:00Z",
                    sources_checked=4,
                    errors_count=2,
                    summary={"candidates_discovered": 2},
                    status="partial",
                )
                connection.commit()

                snapshot = build_discovery_monitoring_snapshot(
                    connection,
                    stale_after_hours=24 * 365,
                )
                self.assertEqual(snapshot["summary"]["recent_sessions"], 1)
                self.assertEqual(snapshot["sessions"][0]["discovery_session_id"], "session-1")
                self.assertEqual(snapshot["sessions"][0]["total_candidates"], 2)
                self.assertEqual(snapshot["sessions"][0]["duplicate_candidates"], 1)
                alert_codes = {alert["alert_code"] for alert in snapshot["alerts"]}
                self.assertIn("discovery_run_partial", alert_codes)
                self.assertIn("duplicate_spike", alert_codes)
            finally:
                connection.close()
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)
