from __future__ import annotations

import shutil
import unittest
from pathlib import Path

from app.db import bootstrap_database, connect_database
from app.sources.discovery_audit import (
    build_discovery_session_id,
    record_discovery_execution,
)


def make_root(name: str) -> Path:
    root_dir = Path(".test-work") / name
    if root_dir.exists():
        shutil.rmtree(root_dir, ignore_errors=True)
    root_dir.mkdir(parents=True, exist_ok=True)
    return root_dir.resolve()


class DiscoveryAuditTests(unittest.TestCase):
    def test_build_discovery_session_id_is_stable_for_given_timestamp(self) -> None:
        session_id = build_discovery_session_id(
            "sources_discover_active",
            now="2026-04-11T12:34:56Z",
        )
        self.assertEqual(
            session_id,
            "sources-discover-active-20260411-123456",
        )

    def test_record_discovery_execution_writes_execution_log(self) -> None:
        root_dir = make_root("discovery-audit-log")
        try:
            connection = connect_database(
                bootstrap_database(root_dir / "test.sqlite3")
            )
            try:
                log_id = record_discovery_execution(
                    connection,
                    run_type="sources_discover_active",
                    discovery_session_id="session-123",
                    started_at="2026-04-11T12:00:00Z",
                    finished_at="2026-04-11T12:05:00Z",
                    sources_checked=4,
                    errors_count=1,
                    summary={"status": "partial", "urls_found": 3},
                    status="partial",
                )
                connection.commit()

                row = connection.execute(
                    "SELECT run_type, sources_checked, errors_count, status, summary "
                    "FROM execution_logs WHERE id = ?;",
                    (log_id,),
                ).fetchone()
                self.assertIsNotNone(row)
                assert row is not None
                self.assertEqual(row[0], "sources_discover_active")
                self.assertEqual(row[1], 4)
                self.assertEqual(row[2], 1)
                self.assertEqual(row[3], "partial")
                self.assertIn('"discovery_session_id": "session-123"', row[4])
            finally:
                connection.close()
        finally:
            shutil.rmtree(root_dir, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
