"""Tests for _run_step_candidate_generation (EVO-0025-B / EVO-0083).

Verifies the pipeline step in continuous.py that drives DB-backed letter
generation via letter_engine.generate_and_persist_letter.
"""

from __future__ import annotations

import unittest
from unittest.mock import MagicMock, patch

from app.workers.continuous import CycleBudget, _run_step_candidate_generation


def _patch_letter_engine(eligible=0, pending=None):
    """Return a context-manager stack patching count_openings_eligible and
    query_openings_pending_letters with sensible defaults."""
    from contextlib import ExitStack
    stack = ExitStack()
    stack.enter_context(patch(
        "app.applier.letter_engine.count_openings_eligible",
        return_value=eligible,
    ))
    stack.enter_context(patch(
        "app.applier.letter_engine.query_openings_pending_letters",
        return_value=pending if pending is not None else [],
    ))
    return stack


class TestRunStepCandidateGenerationEmpty(unittest.TestCase):
    """No pending openings — step should return ok with zero counts."""

    def test_no_pending_openings_returns_ok(self):
        conn = MagicMock()
        budget = CycleBudget()

        with _patch_letter_engine(eligible=0, pending=[]):
            result = _run_step_candidate_generation(conn, budget, dry_run=False)

        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["offers_eligible"], 0)
        self.assertEqual(result["letters_generated"], 0)
        self.assertEqual(result["letters_failed"], 0)


class TestRunStepCandidateGenerationDryRun(unittest.TestCase):
    """dry_run=True — no letters generated, metrics returned."""

    def test_dry_run_returns_metrics(self):
        conn = MagicMock()
        budget = CycleBudget()

        with _patch_letter_engine(eligible=3, pending=[10, 20, 30]):
            result = _run_step_candidate_generation(conn, budget, dry_run=True)

        self.assertEqual(result["status"], "dry_run")
        self.assertEqual(result["offers_eligible"], 3)
        self.assertEqual(result["letters_generated"], 0)
        self.assertEqual(result["letters_failed"], 0)
        self.assertIn("elapsed_seconds", result)

    def test_dry_run_does_not_call_generate(self):
        conn = MagicMock()
        budget = CycleBudget()

        with _patch_letter_engine(eligible=1, pending=[1]), patch(
            "app.applier.letter_engine.generate_and_persist_letter"
        ) as mock_gen:
            _run_step_candidate_generation(conn, budget, dry_run=True)

        mock_gen.assert_not_called()


class TestRunStepCandidateGenerationSuccess(unittest.TestCase):
    """Happy path — letters generated for each pending opening."""

    def test_generates_for_each_pending_opening(self):
        conn = MagicMock()
        budget = CycleBudget()

        fake_result = {"application_id": 99, "cover_letter_body": "Dear ..."}

        with _patch_letter_engine(eligible=3, pending=[5, 6, 7]), patch(
            "app.applier.letter_engine.generate_and_persist_letter",
            return_value=fake_result,
        ) as mock_gen:
            result = _run_step_candidate_generation(conn, budget, dry_run=False)

        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["offers_eligible"], 3)
        self.assertEqual(result["letters_generated"], 3)
        self.assertEqual(result["letters_failed"], 0)
        self.assertEqual(mock_gen.call_count, 3)

    def test_generate_called_with_correct_opening_ids(self):
        conn = MagicMock()
        budget = CycleBudget()

        with _patch_letter_engine(eligible=2, pending=[42, 43]), patch(
            "app.applier.letter_engine.generate_and_persist_letter",
            return_value={"application_id": 1, "cover_letter_body": "x"},
        ) as mock_gen:
            _run_step_candidate_generation(conn, budget, dry_run=False)

        calls = [c.kwargs["opening_id"] for c in mock_gen.call_args_list]
        self.assertEqual(calls, [42, 43])

    def test_result_has_all_six_throughput_fields(self):
        conn = MagicMock()
        budget = CycleBudget()

        with _patch_letter_engine(eligible=1, pending=[1]), patch(
            "app.applier.letter_engine.generate_and_persist_letter",
            return_value={"application_id": 1, "cover_letter_body": "x"},
        ):
            result = _run_step_candidate_generation(conn, budget, dry_run=False)

        for field in (
            "offers_eligible",
            "letters_generated",
            "letters_failed",
            "letters_skipped_cooldown",
            "letters_skipped_budget",
            "elapsed_seconds",
        ):
            self.assertIn(field, result, f"missing field: {field}")


class TestRunStepCandidateGenerationErrors(unittest.TestCase):
    """Errors per opening are counted; step continues and reports."""

    def test_partial_errors_counted_correctly(self):
        conn = MagicMock()
        budget = CycleBudget()

        call_count = [0]

        def _gen_side_effect(connection, *, opening_id, user_id=1):
            call_count[0] += 1
            self.assertEqual(user_id, 1)
            if opening_id == 2:
                raise RuntimeError("LLM timeout")
            return {"application_id": opening_id * 10, "cover_letter_body": "ok"}

        with _patch_letter_engine(eligible=3, pending=[1, 2, 3]), patch(
            "app.applier.letter_engine.generate_and_persist_letter",
            side_effect=_gen_side_effect,
        ):
            result = _run_step_candidate_generation(conn, budget, dry_run=False)

        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["offers_eligible"], 3)
        self.assertEqual(result["letters_generated"], 2)
        self.assertEqual(result["letters_failed"], 1)

    def test_all_errors_still_returns_ok_status(self):
        conn = MagicMock()
        budget = CycleBudget()

        with _patch_letter_engine(eligible=1, pending=[1]), patch(
            "app.applier.letter_engine.generate_and_persist_letter",
            side_effect=RuntimeError("connection refused"),
        ):
            result = _run_step_candidate_generation(conn, budget, dry_run=False)

        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["letters_generated"], 0)
        self.assertEqual(result["letters_failed"], 1)

    def test_failed_opening_recorded_as_attempted(self):
        """On failure, letter_generation_attempted_at is written to DB."""
        conn = MagicMock()
        budget = CycleBudget()

        with _patch_letter_engine(eligible=1, pending=[7]), patch(
            "app.applier.letter_engine.generate_and_persist_letter",
            side_effect=RuntimeError("timeout"),
        ):
            _run_step_candidate_generation(conn, budget, dry_run=False)

        # conn.execute should have been called with the UPDATE statement
        calls = [str(c) for c in conn.execute.call_args_list]
        self.assertTrue(
            any("letter_generation_attempted_at" in c for c in calls),
            "Expected UPDATE with letter_generation_attempted_at after failure",
        )


class TestRunStepCandidateGenerationBudgetCap(unittest.TestCase):
    """max_letters_per_cycle caps the number of letters generated."""

    def test_budget_zero_generates_nothing(self):
        conn = MagicMock()
        budget = CycleBudget(max_letters_per_cycle=0)

        with _patch_letter_engine(eligible=5, pending=[1, 2, 3, 4, 5]), patch(
            "app.applier.letter_engine.generate_and_persist_letter",
        ) as mock_gen:
            result = _run_step_candidate_generation(conn, budget, dry_run=False)

        mock_gen.assert_not_called()
        self.assertEqual(result["letters_generated"], 0)
        self.assertEqual(result["letters_skipped_budget"], 5)

    def test_budget_caps_generation(self):
        conn = MagicMock()
        budget = CycleBudget(max_letters_per_cycle=2)

        with _patch_letter_engine(eligible=5, pending=[1, 2, 3, 4, 5]), patch(
            "app.applier.letter_engine.generate_and_persist_letter",
            return_value={"application_id": 1, "cover_letter_body": "x"},
        ) as mock_gen:
            result = _run_step_candidate_generation(conn, budget, dry_run=False)

        self.assertEqual(mock_gen.call_count, 2)
        self.assertEqual(result["letters_generated"], 2)
        self.assertEqual(result["letters_skipped_budget"], 3)

    def test_budget_none_processes_all(self):
        conn = MagicMock()
        budget = CycleBudget(max_letters_per_cycle=None)

        with _patch_letter_engine(eligible=3, pending=[1, 2, 3]), patch(
            "app.applier.letter_engine.generate_and_persist_letter",
            return_value={"application_id": 1, "cover_letter_body": "x"},
        ) as mock_gen:
            result = _run_step_candidate_generation(conn, budget, dry_run=False)

        self.assertEqual(mock_gen.call_count, 3)
        self.assertEqual(result["letters_skipped_budget"], 0)


if __name__ == "__main__":
    unittest.main()
