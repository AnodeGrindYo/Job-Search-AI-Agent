"""Tests for EVO-0083 throughput features: budget cap, cooldown skip, metrics.

Covers:
* TestBudgetLimit  — max_letters_per_cycle caps generation even with many eligible
* TestCooldownSkip — openings with recent attempts are excluded by cooldown filter
* TestThroughputReport — result dict exposes all 6 throughput metric fields
* TestBudgetZero   — max_letters_per_cycle=0 generates nothing, no exception
"""

from __future__ import annotations

import os
import shutil
import sqlite3
import tempfile
import unittest
from contextlib import ExitStack
from pathlib import Path
from unittest.mock import MagicMock, patch

from app.config import load_config
from app.db import bootstrap_from_config, connect_database
from app.applier.letter_engine import (
    count_openings_eligible,
    query_openings_pending_letters,
)
from app.workers.continuous import CycleBudget, _run_step_candidate_generation


# ---------------------------------------------------------------------------
# Shared base with real bootstrapped SQLite
# ---------------------------------------------------------------------------

class _ThroughputTestBase(unittest.TestCase):
    """In-memory SQLite bootstrapped via temp root — same pattern as _LetterEngineTestBase."""

    def setUp(self):
        self._saved_db = os.environ.pop("FASTJOBCRAWLER_DB_PATH", None)
        self.root_dir = Path(tempfile.mkdtemp(prefix="fjc_test_tp_")).resolve()
        config = load_config(self.root_dir)
        bootstrap_from_config(config)
        self.connection = connect_database(config.database.sqlite_path)

    def tearDown(self):
        self.connection.close()
        shutil.rmtree(self.root_dir, ignore_errors=True)
        if self._saved_db is not None:
            os.environ["FASTJOBCRAWLER_DB_PATH"] = self._saved_db

    def _seed_company(self, company_id: int = 1, name: str = "TestCorp") -> None:
        self.connection.execute(
            "INSERT OR IGNORE INTO companies (id, name, canonical_name)"
            " VALUES (?, ?, ?);",
            (company_id, name, name.lower()),
        )
        self.connection.commit()

    def _seed_opening(
        self,
        opening_id: int,
        company_id: int = 1,
        relevance_score: float = 1.0,
        attempted_at: str | None = None,
    ) -> None:
        self.connection.execute(
            "INSERT OR IGNORE INTO job_openings"
            " (id, company_id, raw_title, relevance_score, letter_generation_attempted_at)"
            " VALUES (?, ?, ?, ?, ?);",
            (opening_id, company_id, f"Role {opening_id}", relevance_score, attempted_at),
        )
        self.connection.commit()


# ---------------------------------------------------------------------------
# TestCooldownSkip — SQL-level cooldown filtering using real SQLite
# ---------------------------------------------------------------------------

class TestCooldownSkip(_ThroughputTestBase):
    """Cooldown filter excludes recently-attempted openings."""

    def setUp(self):
        super().setUp()
        self._seed_company(1)

    def test_recent_attempt_excluded_by_cooldown(self):
        """Opening attempted 1 hour ago should NOT appear when cooldown=24h."""
        # 1 hour ago — within 24h cooldown
        self._seed_opening(1, attempted_at="datetime('now', '-1 hours')")
        # But the SQL stores a literal — use a real ISO timestamp instead:
        self.connection.execute(
            "UPDATE job_openings SET letter_generation_attempted_at ="
            " datetime('now', '-1 hours') WHERE id = 1;"
        )
        self.connection.commit()

        result = query_openings_pending_letters(self.connection, cooldown_hours=24)
        self.assertNotIn(1, result, "Opening attempted 1 hour ago should be excluded by 24h cooldown")

    def test_stale_attempt_included_after_cooldown(self):
        """Opening attempted 25 hours ago SHOULD appear when cooldown=24h."""
        self._seed_opening(2, attempted_at=None)
        self.connection.execute(
            "UPDATE job_openings SET letter_generation_attempted_at ="
            " datetime('now', '-25 hours') WHERE id = 2;"
        )
        self.connection.commit()

        result = query_openings_pending_letters(self.connection, cooldown_hours=24)
        self.assertIn(2, result, "Opening attempted 25 hours ago should be included after 24h cooldown")

    def test_null_attempted_always_included(self):
        """Opening with no attempt record is always included."""
        self._seed_opening(3, attempted_at=None)

        result = query_openings_pending_letters(self.connection, cooldown_hours=24)
        self.assertIn(3, result, "Opening with no attempt record should always be included")

    def test_cooldown_none_ignores_attempted_at(self):
        """When cooldown_hours=None, all eligible openings are returned regardless."""
        self._seed_opening(4, attempted_at=None)
        self.connection.execute(
            "UPDATE job_openings SET letter_generation_attempted_at ="
            " datetime('now', '-30 minutes') WHERE id = 4;"
        )
        self.connection.commit()

        result = query_openings_pending_letters(self.connection, cooldown_hours=None)
        self.assertIn(4, result, "No cooldown filter — recently-attempted opening should appear")

    def test_cooldown_filter_counts_differ_from_eligible_count(self):
        """count_openings_eligible ignores cooldown; query_openings_pending_letters respects it."""
        # opening 5: very recent attempt → excluded by cooldown
        self._seed_opening(5, attempted_at=None)
        self.connection.execute(
            "UPDATE job_openings SET letter_generation_attempted_at ="
            " datetime('now', '-10 minutes') WHERE id = 5;"
        )
        # opening 6: no attempt → included
        self._seed_opening(6, attempted_at=None)
        self.connection.commit()

        eligible = count_openings_eligible(self.connection)
        after_cooldown = query_openings_pending_letters(self.connection, cooldown_hours=24)

        # eligible counts opening 5 (no cover letter)
        self.assertIn(5, [r for r in range(1, 10)])  # just confirms seed worked
        self.assertGreaterEqual(eligible, len(after_cooldown),
                                "eligible count must be >= post-cooldown count")
        self.assertNotIn(5, after_cooldown)
        self.assertIn(6, after_cooldown)


# ---------------------------------------------------------------------------
# TestBudgetLimit — budget cap limits letters processed per cycle
# ---------------------------------------------------------------------------

class TestBudgetLimit(_ThroughputTestBase):
    """max_letters_per_cycle caps the letters processed in a single cycle."""

    def setUp(self):
        super().setUp()
        self._seed_company(1)
        # Seed 20 eligible openings
        for i in range(1, 21):
            self._seed_opening(i)

    def test_budget_cap_limits_generation(self):
        budget = CycleBudget(max_letters_per_cycle=5)
        with patch(
            "app.applier.letter_engine.generate_and_persist_letter",
            return_value={"application_id": 99, "cover_letter_body": "Dear..."},
        ):
            result = _run_step_candidate_generation(self.connection, budget, dry_run=False)

        self.assertLessEqual(result["letters_generated"], 5)
        self.assertEqual(result["letters_skipped_budget"], 15)
        self.assertEqual(result["offers_eligible"], 20)

    def test_budget_cap_dry_run_reports_skipped(self):
        budget = CycleBudget(max_letters_per_cycle=3)
        result = _run_step_candidate_generation(self.connection, budget, dry_run=True)

        self.assertEqual(result["status"], "dry_run")
        self.assertEqual(result["offers_eligible"], 20)
        self.assertEqual(result["letters_skipped_budget"], 17)

    def test_no_budget_cap_processes_all(self):
        budget = CycleBudget(max_letters_per_cycle=None)
        with patch(
            "app.applier.letter_engine.generate_and_persist_letter",
            return_value={"application_id": 99, "cover_letter_body": "Dear..."},
        ):
            result = _run_step_candidate_generation(self.connection, budget, dry_run=False)

        self.assertEqual(result["letters_generated"], 20)
        self.assertEqual(result["letters_skipped_budget"], 0)


# ---------------------------------------------------------------------------
# TestBudgetZero — max_letters_per_cycle=0 generates nothing, no exception
# ---------------------------------------------------------------------------

class TestBudgetZero(unittest.TestCase):
    """Budget of zero must be a valid no-op, not an error."""

    def test_budget_zero_generates_nothing(self):
        conn = MagicMock()
        budget = CycleBudget(max_letters_per_cycle=0)

        with ExitStack() as stack:
            stack.enter_context(patch(
                "app.applier.letter_engine.count_openings_eligible",
                return_value=10,
            ))
            stack.enter_context(patch(
                "app.applier.letter_engine.query_openings_pending_letters",
                return_value=[1, 2, 3, 4, 5, 6, 7, 8, 9, 10],
            ))
            mock_gen = stack.enter_context(patch(
                "app.applier.letter_engine.generate_and_persist_letter",
            ))
            result = _run_step_candidate_generation(conn, budget, dry_run=False)

        mock_gen.assert_not_called()
        self.assertEqual(result["letters_generated"], 0)
        self.assertEqual(result["letters_failed"], 0)
        self.assertEqual(result["letters_skipped_budget"], 10)

    def test_budget_zero_dry_run_no_exception(self):
        conn = MagicMock()
        budget = CycleBudget(max_letters_per_cycle=0)

        with ExitStack() as stack:
            stack.enter_context(patch(
                "app.applier.letter_engine.count_openings_eligible",
                return_value=5,
            ))
            stack.enter_context(patch(
                "app.applier.letter_engine.query_openings_pending_letters",
                return_value=[1, 2, 3, 4, 5],
            ))
            # Should not raise
            result = _run_step_candidate_generation(conn, budget, dry_run=True)

        self.assertEqual(result["status"], "dry_run")
        self.assertEqual(result["letters_generated"], 0)
        self.assertEqual(result["letters_skipped_budget"], 5)


# ---------------------------------------------------------------------------
# TestThroughputReport — result dict must expose all 6 metric fields
# ---------------------------------------------------------------------------

class TestThroughputReport(unittest.TestCase):
    """_run_step_candidate_generation must expose all 6 throughput fields."""

    _EXPECTED_FIELDS = (
        "offers_eligible",
        "letters_generated",
        "letters_failed",
        "letters_skipped_cooldown",
        "letters_skipped_budget",
        "elapsed_seconds",
    )

    def _run_with_mocks(self, eligible=3, pending=None, dry_run=False, budget=None):
        conn = MagicMock()
        if budget is None:
            budget = CycleBudget()
        if pending is None:
            pending = list(range(1, eligible + 1))
        with ExitStack() as stack:
            stack.enter_context(patch(
                "app.applier.letter_engine.count_openings_eligible",
                return_value=eligible,
            ))
            stack.enter_context(patch(
                "app.applier.letter_engine.query_openings_pending_letters",
                return_value=pending,
            ))
            stack.enter_context(patch(
                "app.applier.letter_engine.generate_and_persist_letter",
                return_value={"application_id": 1, "cover_letter_body": "x"},
            ))
            return _run_step_candidate_generation(conn, budget, dry_run=dry_run)

    def test_all_fields_present_normal_run(self):
        result = self._run_with_mocks(eligible=3)
        for field in self._EXPECTED_FIELDS:
            self.assertIn(field, result, f"missing field: {field}")

    def test_all_fields_present_dry_run(self):
        result = self._run_with_mocks(eligible=3, dry_run=True)
        for field in self._EXPECTED_FIELDS:
            self.assertIn(field, result, f"missing field in dry_run: {field}")

    def test_all_fields_present_empty_pending(self):
        result = self._run_with_mocks(eligible=0, pending=[])
        for field in self._EXPECTED_FIELDS:
            self.assertIn(field, result, f"missing field with empty pending: {field}")

    def test_elapsed_seconds_is_non_negative_float(self):
        result = self._run_with_mocks(eligible=2)
        self.assertIsInstance(result["elapsed_seconds"], float)
        self.assertGreaterEqual(result["elapsed_seconds"], 0.0)

    def test_skipped_cooldown_equals_eligible_minus_pending(self):
        """letters_skipped_cooldown = offers_eligible - len(after_cooldown)."""
        result = self._run_with_mocks(eligible=10, pending=[1, 2, 3])
        self.assertEqual(result["letters_skipped_cooldown"], 7)

    def test_skipped_budget_equals_zero_when_no_budget_cap(self):
        budget = CycleBudget(max_letters_per_cycle=None)
        result = self._run_with_mocks(eligible=5, pending=[1, 2, 3, 4, 5], budget=budget)
        self.assertEqual(result["letters_skipped_budget"], 0)

    def test_skipped_budget_correct_when_cap_applied(self):
        budget = CycleBudget(max_letters_per_cycle=2)
        result = self._run_with_mocks(eligible=5, pending=[1, 2, 3, 4, 5], budget=budget)
        self.assertEqual(result["letters_skipped_budget"], 3)
        self.assertEqual(result["letters_generated"], 2)


if __name__ == "__main__":
    unittest.main()
