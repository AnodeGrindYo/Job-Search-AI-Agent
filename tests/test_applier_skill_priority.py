"""Tests for skill-based application priority scoring."""

from __future__ import annotations

import os
import shutil
import tempfile
import unittest
from pathlib import Path

from app.applier.skill_priority import (
    SkillSignal,
    collect_user_skill_signals,
    get_opening_skill_priority,
    score_opening_skill_priority,
)
from app.config import load_config
from app.db import bootstrap_from_config, connect_database
from app.github_skills.persistence import upsert_github_skills
from app.qualification.profile import upsert_profile


class SkillPriorityTests(unittest.TestCase):
    def setUp(self) -> None:
        self._saved_db = os.environ.pop("FASTJOBCRAWLER_DB_PATH", None)
        self.root_dir = Path(tempfile.mkdtemp(prefix="fjc_test_skill_priority_")).resolve()
        config = load_config(self.root_dir)
        bootstrap_from_config(config)
        self.connection = connect_database(config.database.sqlite_path)

    def tearDown(self) -> None:
        self.connection.close()
        shutil.rmtree(self.root_dir, ignore_errors=True)
        if self._saved_db is not None:
            os.environ["FASTJOBCRAWLER_DB_PATH"] = self._saved_db

    def test_collects_and_deduplicates_profile_cv_github_and_user_skills(self) -> None:
        upsert_profile(
            self.connection,
            skills_required=["Python"],
            skills_nice_to_have=["FastAPI"],
        )
        self.connection.execute(
            """
            INSERT OR REPLACE INTO cv_profile (id, core_skills, target_roles)
            VALUES (1, '["SQLite", "fastapi"]', '["Backend Engineer"]');
            """
        )
        upsert_github_skills(
            self.connection,
            [{"skill": "Docker", "score": 0.8, "repo_count": 2}],
        )
        self.connection.execute(
            """
            INSERT INTO user_skills (skill, source, confidence)
            VALUES ('Prompt engineering', 'dialogue', 0.6);
            """
        )
        self.connection.commit()

        signals = collect_user_skill_signals(self.connection)
        by_skill = {signal.skill.casefold(): signal for signal in signals}

        self.assertEqual(by_skill["python"].source, "user_profile.required")
        self.assertEqual(by_skill["fastapi"].source, "cv_profile.core_skills")
        self.assertEqual(by_skill["sqlite"].source, "cv_profile.core_skills")
        self.assertEqual(by_skill["docker"].source, "github_skills")
        self.assertEqual(by_skill["prompt engineering"].source, "user_skills")

    def test_scores_opening_by_weighted_skill_overlap(self) -> None:
        signals = (
            SkillSignal(skill="Python", weight=1.0, source="profile"),
            SkillSignal(skill="FastAPI", weight=0.5, source="cv"),
            SkillSignal(skill="React", weight=0.5, source="github"),
        )

        result = score_opening_skill_priority(
            "Senior Python backend engineer using FastAPI",
            signals,
        )

        self.assertEqual(result.score, 0.75)
        self.assertEqual(result.matched_skills, ("Python", "FastAPI"))
        self.assertIn("matched_skills=Python, FastAPI", result.reasons)

    def test_score_degrades_to_zero_without_skill_signals(self) -> None:
        result = score_opening_skill_priority("Python developer", ())

        self.assertEqual(result.score, 0.0)
        self.assertEqual(result.reasons, ("no_skill_signals_available",))
        self.assertEqual(result.matched_skills, ())

    def test_get_opening_priority_handles_missing_opening_without_blocking(self) -> None:
        result = get_opening_skill_priority(
            self.connection,
            999,
            skill_signals=(SkillSignal(skill="Python", weight=1.0, source="profile"),),
        )

        self.assertEqual(result.score, 0.0)
        self.assertEqual(result.reasons, ("opening_not_found_for_skill_priority",))


if __name__ == "__main__":
    unittest.main()
