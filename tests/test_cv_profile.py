"""Unit tests for the owner-scoped CV profile persistence module."""

from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path

from app.config import load_config
from app.cv_profile import CVProfileRecord, get_cv_profile, upsert_cv_profile
from app.db import bootstrap_from_config, connect_database
from app.db.persistence.users import create_user


class TestCVProfilePersistence(unittest.TestCase):
    def setUp(self):
        self._saved_db_path = os.environ.pop("FASTJOBCRAWLER_DB_PATH", None)
        self.root_dir = Path(tempfile.mkdtemp(prefix="fjc_test_cv_profile_")).resolve()
        config = load_config(self.root_dir)
        self.sqlite_path = config.database.sqlite_path
        bootstrap_from_config(config)
        self.conn = connect_database(self.sqlite_path)

    def tearDown(self):
        self.conn.close()
        if self._saved_db_path is not None:
            os.environ["FASTJOBCRAWLER_DB_PATH"] = self._saved_db_path
        elif "FASTJOBCRAWLER_DB_PATH" in os.environ:
            del os.environ["FASTJOBCRAWLER_DB_PATH"]

    def test_get_cv_profile_returns_none_when_absent(self):
        self.assertIsNone(get_cv_profile(self.conn))

    def test_upsert_cv_profile_creates_record(self):
        profile = upsert_cv_profile(
            self.conn,
            headline="Senior Python Engineer",
            summary="Distributed systems and AI product delivery.",
            target_roles=["Staff Engineer", "Platform Lead"],
            core_skills=["Python", "LLM", "Distributed Systems"],
            experiences=[
                {
                    "title": "Lead Engineer",
                    "company": "Acme",
                    "raw_notes": "Built the hiring automation stack.",
                    "highlights": ["Reduced manual sourcing time by 60%"],
                }
            ],
            guided_answers={
                "experience_prompt": "Describe your latest role.",
                "experience_answer": "I ran the engineering roadmap and hiring tooling.",
            },
        )

        self.assertIsInstance(profile, CVProfileRecord)
        self.assertEqual(profile.headline, "Senior Python Engineer")
        self.assertEqual(profile.target_roles, ["Staff Engineer", "Platform Lead"])
        self.assertEqual(profile.core_skills, ["Python", "LLM", "Distributed Systems"])
        self.assertEqual(profile.experiences[0]["company"], "Acme")
        self.assertEqual(
            profile.guided_answers["experience_prompt"],
            "Describe your latest role.",
        )

    def test_upsert_cv_profile_partial_update_preserves_existing(self):
        upsert_cv_profile(
            self.conn,
            summary="Initial profile summary.",
            target_roles=["Backend Engineer"],
            guided_answers={"summary_answer": "I build APIs."},
        )

        updated = upsert_cv_profile(
            self.conn,
            headline="Platform Engineer",
            core_skills=["Python", "SQLite"],
        )

        self.assertEqual(updated.headline, "Platform Engineer")
        self.assertEqual(updated.summary, "Initial profile summary.")
        self.assertEqual(updated.target_roles, ["Backend Engineer"])
        self.assertEqual(updated.core_skills, ["Python", "SQLite"])
        self.assertEqual(updated.guided_answers["summary_answer"], "I build APIs.")

    def test_get_cv_profile_returns_stored_record(self):
        upsert_cv_profile(
            self.conn,
            languages=[
                {"language": "French", "level": "native"},
                {"language": "English", "level": "professional"},
            ],
            certifications=[{"name": "AWS SA", "issuer": "Amazon"}],
            projects=[{"name": "FastJobCrawler", "url": "https://example.test"}],
        )

        profile = get_cv_profile(self.conn)

        self.assertIsNotNone(profile)
        self.assertEqual(profile.languages[0]["language"], "French")
        self.assertEqual(profile.certifications[0]["issuer"], "Amazon")
        self.assertEqual(profile.projects[0]["name"], "FastJobCrawler")

    def test_cv_profile_rows_are_scoped_by_user_id_with_legacy_default(self):
        user = create_user(self.conn, "second-cv-profile@example.test", "Second CV")
        self.conn.commit()
        legacy_profile = upsert_cv_profile(
            self.conn,
            headline="Legacy Local User",
            core_skills=["Python"],
        )
        second_profile = upsert_cv_profile(
            self.conn,
            user_id=user.id,
            headline="Second User",
            core_skills=["TypeScript"],
        )

        self.assertEqual(legacy_profile.user_id, 1)
        self.assertEqual(second_profile.user_id, user.id)
        self.assertEqual(get_cv_profile(self.conn).headline, "Legacy Local User")
        self.assertEqual(get_cv_profile(self.conn, user_id=user.id).headline, "Second User")
        self.assertEqual(get_cv_profile(self.conn).core_skills, ["Python"])
        self.assertEqual(get_cv_profile(self.conn, user_id=user.id).core_skills, ["TypeScript"])


if __name__ == "__main__":
    unittest.main()
