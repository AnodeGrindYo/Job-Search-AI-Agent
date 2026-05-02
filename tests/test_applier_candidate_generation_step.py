"""Tests for _run_step_candidate_generation (EVO-0025-B).

Verifies the pipeline step in continuous.py that drives DB-backed letter
generation via letter_engine.generate_and_persist_letter.
"""

from __future__ import annotations

import unittest
from unittest.mock import MagicMock, patch

from app.workers.continuous import CycleBudget, _run_step_candidate_generation


class TestRunStepCandidateGenerationEmpty(unittest.TestCase):
    """No pending openings — step should return ok with zero counts."""

    def test_no_pending_openings_returns_ok(self):
        conn = MagicMock()
        budget = CycleBudget()

        with patch(
            "app.applier.letter_engine.query_openings_pending_letters",
            return_value=[],
        ):
            result = _run_step_candidate_generation(conn, budget, dry_run=False)

        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["pending"], 0)
        self.assertEqual(result["generated"], 0)
        self.assertEqual(result["errors"], 0)


class TestRunStepCandidateGenerationDryRun(unittest.TestCase):
    """dry_run=True — no letters generated, pending count returned."""

    def test_dry_run_returns_pending_count(self):
        conn = MagicMock()
        budget = CycleBudget()

        with patch(
            "app.applier.letter_engine.query_openings_pending_letters",
            return_value=[10, 20, 30],
        ):
            result = _run_step_candidate_generation(conn, budget, dry_run=True)

        self.assertEqual(result["status"], "dry_run")
        self.assertEqual(result["pending"], 3)
        self.assertEqual(result["generated"], 0)

    def test_dry_run_does_not_call_generate(self):
        conn = MagicMock()
        budget = CycleBudget()

        with patch(
            "app.applier.letter_engine.query_openings_pending_letters",
            return_value=[1],
        ), patch(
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

        with patch(
            "app.applier.letter_engine.query_openings_pending_letters",
            return_value=[5, 6, 7],
        ), patch(
            "app.applier.letter_engine.generate_and_persist_letter",
            return_value=fake_result,
        ) as mock_gen:
            result = _run_step_candidate_generation(conn, budget, dry_run=False)

        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["pending"], 3)
        self.assertEqual(result["generated"], 3)
        self.assertEqual(result["errors"], 0)
        self.assertEqual(mock_gen.call_count, 3)

    def test_generate_called_with_correct_opening_ids(self):
        conn = MagicMock()
        budget = CycleBudget()

        with patch(
            "app.applier.letter_engine.query_openings_pending_letters",
            return_value=[42, 43],
        ), patch(
            "app.applier.letter_engine.generate_and_persist_letter",
            return_value={"application_id": 1, "cover_letter_body": "x"},
        ) as mock_gen:
            _run_step_candidate_generation(conn, budget, dry_run=False)

        calls = [c.kwargs["opening_id"] for c in mock_gen.call_args_list]
        self.assertEqual(calls, [42, 43])


class TestRunStepCandidateGenerationErrors(unittest.TestCase):
    """Errors per opening are counted; step continues and reports."""

    def test_partial_errors_counted_correctly(self):
        conn = MagicMock()
        budget = CycleBudget()

        call_count = [0]

        def _gen_side_effect(connection, *, opening_id):
            call_count[0] += 1
            if opening_id == 2:
                raise RuntimeError("LLM timeout")
            return {"application_id": opening_id * 10, "cover_letter_body": "ok"}

        with patch(
            "app.applier.letter_engine.query_openings_pending_letters",
            return_value=[1, 2, 3],
        ), patch(
            "app.applier.letter_engine.generate_and_persist_letter",
            side_effect=_gen_side_effect,
        ):
            result = _run_step_candidate_generation(conn, budget, dry_run=False)

        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["pending"], 3)
        self.assertEqual(result["generated"], 2)
        self.assertEqual(result["errors"], 1)

    def test_all_errors_still_returns_ok_status(self):
        conn = MagicMock()
        budget = CycleBudget()

        with patch(
            "app.applier.letter_engine.query_openings_pending_letters",
            return_value=[1],
        ), patch(
            "app.applier.letter_engine.generate_and_persist_letter",
            side_effect=RuntimeError("connection refused"),
        ):
            result = _run_step_candidate_generation(conn, budget, dry_run=False)

        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["generated"], 0)
        self.assertEqual(result["errors"], 1)


class TestRunStepCandidateGenerationBudget(unittest.TestCase):
    """Budget limit is passed to query_openings_pending_letters."""

    def test_budget_max_passed_to_query(self):
        conn = MagicMock()
        budget = CycleBudget(max_motivation_letters=5)

        with patch(
            "app.applier.letter_engine.query_openings_pending_letters",
            return_value=[],
        ) as mock_query, patch(
            "app.applier.letter_engine.generate_and_persist_letter",
            return_value={"application_id": 1, "cover_letter_body": "x"},
        ):
            _run_step_candidate_generation(conn, budget, dry_run=False)

        mock_query.assert_called_once_with(conn, limit=5)

    def test_budget_none_passed_as_none(self):
        conn = MagicMock()
        budget = CycleBudget(max_motivation_letters=None)

        with patch(
            "app.applier.letter_engine.query_openings_pending_letters",
            return_value=[],
        ) as mock_query:
            _run_step_candidate_generation(conn, budget, dry_run=False)

        mock_query.assert_called_once_with(conn, limit=None)


if __name__ == "__main__":
    unittest.main()
