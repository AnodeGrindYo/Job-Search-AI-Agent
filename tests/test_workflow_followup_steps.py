"""Tests for the followup_dispatch and response_detection autopilot steps (EVO-0027-E).

Covers:
- _run_step_followup_dispatch: no candidates, dry_run, budget limit, success, generator failure
- _run_step_response_detection: IMAP not configured, dry_run, success path
"""

from __future__ import annotations

import os
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

from app.config import load_config
from app.db import bootstrap_from_config, connect_database
from app.db.persistence.applications import create_application
from app.followup.generator import FollowupMessage
from app.workers.continuous import CycleBudget, _run_step_followup_dispatch, _run_step_response_detection


# ---------------------------------------------------------------------------
# Shared helpers
# ---------------------------------------------------------------------------

PAST_NOW = "2026-01-01T12:00:00"
PAST_DATE = "2025-12-20T12:00:00"  # before PAST_NOW → due


def _seed_company(conn, company_id: int, name: str = "Acme") -> None:
    conn.execute(
        "INSERT INTO companies (id, name, canonical_name) VALUES (?, ?, ?);",
        (company_id, name, name.lower().replace(" ", "-")),
    )
    conn.commit()


def _seed_due_application(
    conn,
    company_id: int,
    followup_count: int = 0,
    applied_at: str = "2025-12-01T10:00:00",
) -> int:
    """Insert an application that is due for a follow-up."""
    app = create_application(
        conn,
        company_id=company_id,
        application_type="spontaneous",
        status="sent",
        applied_at=applied_at,
        followup_count=followup_count,
        next_followup_at=PAST_DATE,
    )
    return app.id


def _fake_generate(*args, **kwargs) -> FollowupMessage:
    return FollowupMessage(subject="Re: candidature", body="Hello, any news?")


def _blank_budget() -> CycleBudget:
    return CycleBudget()


# ---------------------------------------------------------------------------
# Tests for _run_step_followup_dispatch
# ---------------------------------------------------------------------------


class TestRunStepFollowupDispatch(unittest.TestCase):
    def setUp(self) -> None:
        self._saved_db = os.environ.pop("FASTJOBCRAWLER_DB_PATH", None)
        self.root_dir = Path(tempfile.mkdtemp(prefix="fjc_test_followup_dispatch_")).resolve()
        config = load_config(self.root_dir)
        bootstrap_from_config(config)
        self.connection = connect_database(config.database.sqlite_path)

    def tearDown(self) -> None:
        self.connection.close()
        shutil.rmtree(self.root_dir, ignore_errors=True)
        if self._saved_db is not None:
            os.environ["FASTJOBCRAWLER_DB_PATH"] = self._saved_db

    def test_no_due_candidates_returns_ok_zero(self) -> None:
        """No applications → dispatched=0, failed=0."""
        result = _run_step_followup_dispatch(self.connection, _blank_budget(), dry_run=False)
        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["dispatched"], 0)
        self.assertEqual(result["failed"], 0)
        self.assertFalse(result["dry_run"])

    def test_dry_run_returns_due_count(self) -> None:
        """dry_run=True with two due candidates → due=2, dispatched=0, dry_run=True."""
        _seed_company(self.connection, 1, "Acme")
        _seed_company(self.connection, 2, "Beta Corp")
        _seed_due_application(self.connection, 1)
        _seed_due_application(self.connection, 2)

        result = _run_step_followup_dispatch(self.connection, _blank_budget(), dry_run=True)

        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["dispatched"], 0)
        self.assertEqual(result["due"], 2)
        self.assertTrue(result["dry_run"])

        # No followup_attempt created
        count = self.connection.execute(
            "SELECT COUNT(*) FROM application_followup_attempts;"
        ).fetchone()[0]
        self.assertEqual(count, 0)

    def test_dry_run_no_db_changes_to_applications(self) -> None:
        """dry_run=True must not update followup_count or last_followup_at."""
        _seed_company(self.connection, 1)
        app_id = _seed_due_application(self.connection, 1)

        _run_step_followup_dispatch(self.connection, _blank_budget(), dry_run=True)

        row = self.connection.execute(
            "SELECT followup_count, last_followup_at FROM applications WHERE id = ?;",
            (app_id,),
        ).fetchone()
        self.assertEqual(row[0], 0)
        self.assertIsNone(row[1])

    def test_budget_limits_dispatches(self) -> None:
        """max_followup_dispatches=1 with 3 due candidates → 1 dispatched."""
        for i in range(1, 4):
            _seed_company(self.connection, i, f"Corp{i}")
            _seed_due_application(self.connection, i)

        budget = CycleBudget(max_followup_dispatches=1)

        with patch(
            "app.followup.generator.generate_followup_message",
            side_effect=_fake_generate,
        ):
            result = _run_step_followup_dispatch(self.connection, budget, dry_run=False)

        self.assertEqual(result["dispatched"], 1)
        count = self.connection.execute(
            "SELECT COUNT(*) FROM application_followup_attempts;"
        ).fetchone()[0]
        self.assertEqual(count, 1)

    def test_dispatch_creates_followup_attempt(self) -> None:
        """Successful dispatch creates a followup_attempt with status='pending'."""
        _seed_company(self.connection, 1)
        app_id = _seed_due_application(self.connection, 1)

        with patch(
            "app.followup.generator.generate_followup_message",
            side_effect=_fake_generate,
        ):
            result = _run_step_followup_dispatch(self.connection, _blank_budget(), dry_run=False)

        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["dispatched"], 1)
        self.assertEqual(result["failed"], 0)

        row = self.connection.execute(
            "SELECT followup_number, channel, message_body, status FROM application_followup_attempts WHERE application_id = ?;",
            (app_id,),
        ).fetchone()
        self.assertIsNotNone(row)
        self.assertEqual(row[0], 1)
        self.assertEqual(row[1], "email")
        self.assertEqual(row[2], "Hello, any news?")
        self.assertEqual(row[3], "pending")

    def test_dispatch_updates_application_counters(self) -> None:
        """Dispatching increments followup_count and sets last_followup_at."""
        _seed_company(self.connection, 1)
        app_id = _seed_due_application(self.connection, 1, followup_count=0)

        with patch(
            "app.followup.generator.generate_followup_message",
            side_effect=_fake_generate,
        ):
            _run_step_followup_dispatch(self.connection, _blank_budget(), dry_run=False)

        row = self.connection.execute(
            "SELECT followup_count, last_followup_at FROM applications WHERE id = ?;",
            (app_id,),
        ).fetchone()
        self.assertEqual(row[0], 1)
        self.assertIsNotNone(row[1])

    def test_generator_failure_counted_as_failed(self) -> None:
        """When generate_followup_message raises, the candidate is counted as failed."""
        _seed_company(self.connection, 1)
        _seed_due_application(self.connection, 1)

        def _failing_generate(**kwargs):
            raise RuntimeError("LLM unavailable")

        with patch(
            "app.followup.generator.generate_followup_message",
            side_effect=_failing_generate,
        ):
            result = _run_step_followup_dispatch(self.connection, _blank_budget(), dry_run=False)

        self.assertEqual(result["dispatched"], 0)
        self.assertEqual(result["failed"], 1)
        count = self.connection.execute(
            "SELECT COUNT(*) FROM application_followup_attempts;"
        ).fetchone()[0]
        self.assertEqual(count, 0)

    def test_budget_none_dispatches_all(self) -> None:
        """max_followup_dispatches=None (default) → all due candidates dispatched."""
        for i in range(1, 4):
            _seed_company(self.connection, i, f"Corp{i}")
            _seed_due_application(self.connection, i)

        with patch(
            "app.followup.generator.generate_followup_message",
            side_effect=_fake_generate,
        ):
            result = _run_step_followup_dispatch(self.connection, _blank_budget(), dry_run=False)

        self.assertEqual(result["dispatched"], 3)

    def test_second_followup_sets_next_followup_at_none_after_max(self) -> None:
        """Second follow-up (followup_count=1 → number=2 = MAX) sets next_followup_at=None."""
        _seed_company(self.connection, 1)
        app_id = _seed_due_application(self.connection, 1, followup_count=1)

        with patch(
            "app.followup.generator.generate_followup_message",
            side_effect=_fake_generate,
        ):
            _run_step_followup_dispatch(self.connection, _blank_budget(), dry_run=False)

        row = self.connection.execute(
            "SELECT followup_count, next_followup_at FROM applications WHERE id = ?;",
            (app_id,),
        ).fetchone()
        self.assertEqual(row[0], 2)
        self.assertIsNone(row[1])


# ---------------------------------------------------------------------------
# Tests for _run_step_response_detection
# ---------------------------------------------------------------------------


class TestRunStepResponseDetection(unittest.TestCase):
    def setUp(self) -> None:
        self._saved_db = os.environ.pop("FASTJOBCRAWLER_DB_PATH", None)
        self.root_dir = Path(tempfile.mkdtemp(prefix="fjc_test_response_det_")).resolve()
        config = load_config(self.root_dir)
        bootstrap_from_config(config)
        self.connection = connect_database(config.database.sqlite_path)

    def tearDown(self) -> None:
        self.connection.close()
        shutil.rmtree(self.root_dir, ignore_errors=True)
        if self._saved_db is not None:
            os.environ["FASTJOBCRAWLER_DB_PATH"] = self._saved_db

    def test_no_imap_config_returns_skipped(self) -> None:
        """No imap_settings.json → step returns skipped."""
        with patch(
            "app.workers.continuous._resolve_user_data_dir",
            return_value=self.root_dir / "empty_user_data",
        ):
            result = _run_step_response_detection(self.connection, _blank_budget(), dry_run=False)

        self.assertEqual(result["status"], "skipped")
        self.assertEqual(result["reason"], "imap not configured")

    def test_dry_run_with_imap_returns_skipped(self) -> None:
        """IMAP configured but dry_run=True → step returns skipped."""
        fake_config = MagicMock()

        with patch(
            "app.workers.continuous._resolve_user_data_dir",
            return_value=self.root_dir,
        ), patch(
            "app.followup.response_detector.load_imap_config",
            return_value=fake_config,
        ):
            result = _run_step_response_detection(self.connection, _blank_budget(), dry_run=True)

        self.assertEqual(result["status"], "skipped")
        self.assertEqual(result["reason"], "dry_run")

    def test_imap_configured_calls_detect_responses(self) -> None:
        """IMAP configured, dry_run=False → detect_responses called, result returned."""
        fake_config = MagicMock()

        with patch(
            "app.workers.continuous._resolve_user_data_dir",
            return_value=self.root_dir,
        ), patch(
            "app.followup.response_detector.load_imap_config",
            return_value=fake_config,
        ), patch(
            "app.followup.response_detector.detect_responses",
            return_value=[10, 20],
        ):
            result = _run_step_response_detection(self.connection, _blank_budget(), dry_run=False)

        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["responded"], 2)
        self.assertEqual(result["application_ids"], [10, 20])

    def test_imap_configured_zero_responses(self) -> None:
        """IMAP configured but no replies found → responded=0."""
        fake_config = MagicMock()

        with patch(
            "app.workers.continuous._resolve_user_data_dir",
            return_value=self.root_dir,
        ), patch(
            "app.followup.response_detector.load_imap_config",
            return_value=fake_config,
        ), patch(
            "app.followup.response_detector.detect_responses",
            return_value=[],
        ):
            result = _run_step_response_detection(self.connection, _blank_budget(), dry_run=False)

        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["responded"], 0)
        self.assertEqual(result["application_ids"], [])


if __name__ == "__main__":
    unittest.main()
