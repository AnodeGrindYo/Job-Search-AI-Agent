from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from scripts.validate_tracking_governance import (
    ValidationIssue,
    ensure_master_tracker_is_utf8,
    find_duplicate_tracking_item_ids,
    find_forbidden_live_branches,
    find_unexpected_branch_id_collisions,
    parse_master_execution_authority,
)


class TestEnsureMasterTrackerIsUtf8(unittest.TestCase):
    def test_rejects_utf16_bom(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "EVO-MASTER.md"
            path.write_bytes("# test\n".encode("utf-16"))
            issues = ensure_master_tracker_is_utf8(path)
            self.assertTrue(any(issue.level == "ERROR" for issue in issues))

    def test_accepts_utf8(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "EVO-MASTER.md"
            path.write_text("# test\n", encoding="utf-8")
            issues = ensure_master_tracker_is_utf8(path)
            self.assertEqual(issues, [])


class TestDuplicateTrackingIds(unittest.TestCase):
    def test_detects_duplicate_ids(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "EVO-0006-api-a.md").write_text("", encoding="utf-8")
            (root / "EVO-0006-api-b.md").write_text("", encoding="utf-8")
            issues = find_duplicate_tracking_item_ids(root)
            self.assertTrue(any("duplicate tracking item id EVO-0006" in issue.message for issue in issues))

    def test_ignores_unique_ids(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "EVO-0006-api-a.md").write_text("", encoding="utf-8")
            (root / "EVO-0007-api-b.md").write_text("", encoding="utf-8")
            issues = find_duplicate_tracking_item_ids(root)
            self.assertEqual(issues, [])


class TestMasterExecutionAuthority(unittest.TestCase):
    def test_parses_expected_fields(self):
        parsed = parse_master_execution_authority(
            "\n".join(
                [
                    "- Item en cours (autorité d'exécution) : INIT-0100-A",
                    "- Prochain prompt executable (PRIORITE) : INIT-0100-A",
                    "- Branche autorisée pour l'item en cours : fix/init-0100-tracking-and-branch-governance-repair",
                ]
            )
        )
        self.assertEqual(parsed["current_item"], "INIT-0100-A")
        self.assertEqual(parsed["next_prompt"], "INIT-0100-A")
        self.assertEqual(
            parsed["allowed_branch"],
            "fix/init-0100-tracking-and-branch-governance-repair",
        )


class TestBranchCollisionValidation(unittest.TestCase):
    def test_allows_known_legacy_collision(self):
        refs = [
            "feature/init-0042-universal-onboarding",
            "origin/feature/init-0042-universal-onboarding",
            "feature/init-0042-workflow-opening-to-sheet",
            "origin/feature/init-0042-workflow-opening-to-sheet",
        ]
        issues = find_unexpected_branch_id_collisions(
            refs,
            {
                "INIT-0042": [
                    "feature/init-0042-universal-onboarding",
                    "feature/init-0042-workflow-opening-to-sheet",
                ]
            },
        )
        self.assertEqual(issues, [])

    def test_rejects_unknown_collision(self):
        refs = [
            "feature/init-0099-send-endpoint",
            "feature/init-0099-another-branch",
        ]
        issues = find_unexpected_branch_id_collisions(refs, {})
        self.assertTrue(any(issue.level == "ERROR" for issue in issues))


class TestForbiddenLiveBranches(unittest.TestCase):
    def test_warns_for_forbidden_branch(self):
        issues = find_forbidden_live_branches(
            ["feature/init-0042-universal-onboarding"],
            ["feature/init-0042-universal-onboarding"],
        )
        self.assertEqual(len(issues), 1)
        self.assertEqual(issues[0].level, "WARN")
