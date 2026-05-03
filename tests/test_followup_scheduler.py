"""Tests for the follow-up scheduler — EVO-0027-B."""

from __future__ import annotations

import shutil
import tempfile
import unittest
from pathlib import Path

from app.config import load_config
from app.db import bootstrap_from_config, connect_database
from app.db.persistence.applications import create_application
from app.followup.scheduler import (
    MAX_FOLLOWUPS,
    FOLLOWUP_INTERVALS_DAYS,
    list_applications_due_for_followup,
)


class FollowupSchedulerSchemaTests(unittest.TestCase):
    """Verify the new schema columns exist after bootstrap."""

    def setUp(self) -> None:
        self.root_dir = Path(tempfile.mkdtemp(prefix="fjc_test_followup_sched_")).resolve()
        config = load_config(self.root_dir)
        bootstrap_from_config(config)
        self.connection = connect_database(config.database.sqlite_path)

    def tearDown(self) -> None:
        self.connection.close()
        shutil.rmtree(self.root_dir, ignore_errors=True)

    def _get_columns(self, table: str) -> set[str]:
        rows = self.connection.execute(f"PRAGMA table_info({table});").fetchall()
        return {row[1] for row in rows}

    def test_applications_has_followup_columns(self) -> None:
        cols = self._get_columns("applications")
        self.assertIn("followup_count", cols)
        self.assertIn("last_followup_at", cols)
        self.assertIn("response_detected_at", cols)
        self.assertIn("response_channel", cols)

    def test_application_followup_attempts_table_exists(self) -> None:
        rows = self.connection.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='application_followup_attempts';"
        ).fetchall()
        self.assertEqual(len(rows), 1)

    def test_followup_attempts_columns(self) -> None:
        cols = self._get_columns("application_followup_attempts")
        for col in ("id", "application_id", "followup_number", "channel", "message_body", "status", "attempted_at"):
            self.assertIn(col, cols)


class FollowupSchedulerQueryTests(unittest.TestCase):
    """Verify list_applications_due_for_followup returns correct candidates."""

    def setUp(self) -> None:
        self.root_dir = Path(tempfile.mkdtemp(prefix="fjc_test_followup_query_")).resolve()
        config = load_config(self.root_dir)
        bootstrap_from_config(config)
        self.connection = connect_database(config.database.sqlite_path)
        self._seed_company(1)

    def tearDown(self) -> None:
        self.connection.close()
        shutil.rmtree(self.root_dir, ignore_errors=True)

    def _seed_company(self, company_id: int) -> None:
        self.connection.execute(
            "INSERT INTO companies (id, name, canonical_name) VALUES (?, ?, ?);",
            (company_id, f"Company {company_id}", f"company-{company_id}"),
        )
        self.connection.commit()

    def _seed_application(
        self,
        *,
        status: str = "sent",
        followup_count: int = 0,
        next_followup_at: str | None = None,
    ) -> int:
        app = create_application(
            self.connection,
            company_id=1,
            application_type="spontaneous",
            status=status,
            next_followup_at=next_followup_at,
        )
        if followup_count:
            self.connection.execute(
                "UPDATE applications SET followup_count = ? WHERE id = ?;",
                (followup_count, app.id),
            )
        self.connection.commit()
        return app.id

    def test_returns_due_application(self) -> None:
        app_id = self._seed_application(
            status="sent",
            next_followup_at="2024-01-01T00:00:00Z",
        )
        candidates = list_applications_due_for_followup(self.connection, "2024-06-01T00:00:00Z")
        ids = [c.application_id for c in candidates]
        self.assertIn(app_id, ids)

    def test_excludes_future_followup(self) -> None:
        self._seed_application(
            status="sent",
            next_followup_at="2099-01-01T00:00:00Z",
        )
        candidates = list_applications_due_for_followup(self.connection, "2024-06-01T00:00:00Z")
        self.assertEqual(len(candidates), 0)

    def test_excludes_when_no_next_followup_at(self) -> None:
        self._seed_application(status="sent", next_followup_at=None)
        candidates = list_applications_due_for_followup(self.connection, "2024-06-01T00:00:00Z")
        self.assertEqual(len(candidates), 0)

    def test_excludes_max_followups_reached(self) -> None:
        self._seed_application(
            status="sent",
            followup_count=MAX_FOLLOWUPS,
            next_followup_at="2024-01-01T00:00:00Z",
        )
        candidates = list_applications_due_for_followup(self.connection, "2024-06-01T00:00:00Z")
        self.assertEqual(len(candidates), 0)

    def test_excludes_ineligible_status(self) -> None:
        self._seed_application(
            status="draft",
            next_followup_at="2024-01-01T00:00:00Z",
        )
        candidates = list_applications_due_for_followup(self.connection, "2024-06-01T00:00:00Z")
        self.assertEqual(len(candidates), 0)

    def test_includes_awaiting_response_status(self) -> None:
        app_id = self._seed_application(
            status="awaiting_response",
            next_followup_at="2024-01-01T00:00:00Z",
        )
        candidates = list_applications_due_for_followup(self.connection, "2024-06-01T00:00:00Z")
        ids = [c.application_id for c in candidates]
        self.assertIn(app_id, ids)

    def test_scheduler_constants(self) -> None:
        self.assertEqual(MAX_FOLLOWUPS, 2)
        self.assertEqual(len(FOLLOWUP_INTERVALS_DAYS), 2)
        self.assertEqual(FOLLOWUP_INTERVALS_DAYS[0], 7)
        self.assertEqual(FOLLOWUP_INTERVALS_DAYS[1], 14)

    def test_results_ordered_by_next_followup_at(self) -> None:
        id_later = self._seed_application(
            status="sent", next_followup_at="2024-01-10T00:00:00Z"
        )
        id_earlier = self._seed_application(
            status="sent", next_followup_at="2024-01-02T00:00:00Z"
        )
        candidates = list_applications_due_for_followup(self.connection, "2024-06-01T00:00:00Z")
        ids = [c.application_id for c in candidates]
        self.assertLess(ids.index(id_earlier), ids.index(id_later))
