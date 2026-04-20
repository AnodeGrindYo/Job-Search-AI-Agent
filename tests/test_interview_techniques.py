"""Tests for deterministic interview technique library."""

from __future__ import annotations

import unittest

from app.interview_coach import (
    InterviewTechniqueMissing,
    get_technique,
    list_techniques,
)


class InterviewTechniqueLibraryTests(unittest.TestCase):
    def test_library_contains_required_stable_ids(self) -> None:
        techniques = list_techniques()
        ids = [technique["id"] for technique in techniques]

        self.assertEqual(
            ids,
            [
                "star",
                "storytelling",
                "mirroring",
                "stress_management",
                "trap_questions",
                "salary_negotiation",
            ],
        )

    def test_technique_shape_is_inspectable(self) -> None:
        technique = get_technique("star")

        self.assertEqual(technique["id"], "star")
        self.assertEqual(technique["category"], "behavioral")
        self.assertGreaterEqual(len(technique["steps"]), 4)
        self.assertGreaterEqual(len(technique["usage_guidance"]), 3)
        self.assertGreaterEqual(len(technique["example_prompts"]), 2)
        self.assertGreaterEqual(len(technique["common_pitfalls"]), 3)

    def test_category_filter_is_case_and_space_tolerant(self) -> None:
        techniques = list_techniques(category=" Negotiation ")

        self.assertEqual(len(techniques), 1)
        self.assertEqual(techniques[0]["id"], "salary_negotiation")

    def test_returned_values_are_copies(self) -> None:
        technique = get_technique("star")
        technique["steps"].append("mutated")

        self.assertNotIn("mutated", get_technique("star")["steps"])

    def test_missing_technique_raises_expected_error(self) -> None:
        with self.assertRaises(InterviewTechniqueMissing):
            get_technique("unknown-technique")


if __name__ == "__main__":
    unittest.main()
