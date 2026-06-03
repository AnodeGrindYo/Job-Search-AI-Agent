from __future__ import annotations

import sqlite3
import unittest

from app.db.persistence.clarification_tasks import (
    answer_clarification_task,
    list_clarification_tasks,
    upsert_clarification_tasks_from_plan,
)
from app.qualification.profile import get_profile


def make_connection() -> sqlite3.Connection:
    connection = sqlite3.connect(":memory:")
    connection.execute(
        """
        CREATE TABLE application_clarification_tasks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL DEFAULT 1,
            clarification_key TEXT NOT NULL,
            question TEXT NOT NULL,
            target_field TEXT NOT NULL,
            reason TEXT NOT NULL,
            application_ids_json TEXT NOT NULL,
            blocker_count INTEGER NOT NULL DEFAULT 0,
            reusable INTEGER NOT NULL DEFAULT 1 CHECK(reusable IN (0, 1)),
            sensitive INTEGER NOT NULL DEFAULT 0 CHECK(sensitive IN (0, 1)),
            status TEXT NOT NULL DEFAULT 'open' CHECK(status IN ('open', 'answered', 'dismissed')),
            answer_value TEXT,
            answer_source TEXT,
            evidence_json TEXT,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            answered_at TEXT
        );
        """
    )
    connection.execute(
        """
        CREATE UNIQUE INDEX idx_application_clarification_tasks_user_key
        ON application_clarification_tasks(user_id, clarification_key);
        """
    )
    connection.execute(
        """
        CREATE TABLE user_profile (
            id INTEGER PRIMARY KEY CHECK(id = 1),
            onsite_zones TEXT,
            remote_level TEXT,
            min_salary REAL,
            max_salary REAL,
            salary_currency TEXT NOT NULL DEFAULT 'EUR',
            skills_required TEXT,
            skills_nice_to_have TEXT,
            blacklisted_companies TEXT,
            blacklisted_sectors TEXT,
            blacklisted_keywords TEXT,
            portfolio_url TEXT,
            linkedin_url TEXT,
            first_name TEXT,
            last_name TEXT,
            email TEXT,
            phone TEXT,
            address TEXT,
            github_username TEXT,
            github_token TEXT,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
        """
    )
    return connection


class ClarificationTasksTests(unittest.TestCase):
    def test_imports_model_plan_questions_as_open_tasks(self) -> None:
        connection = make_connection()
        try:
            result = upsert_clarification_tasks_from_plan(
                connection,
                {
                    "status": "browser_agent_model_plan",
                    "result": {
                        "clarification_questions": [
                            {
                                "key": "missing_linkedin",
                                "question": "Quel profil LinkedIn utiliser ?",
                                "target_field": "linkedin_url",
                                "reason": "missing_linkedin",
                                "application_ids": [29, "41"],
                                "blocker_count": 2,
                                "reusable": True,
                                "sensitive": False,
                            },
                            {
                                "key": "manual_required:#custom",
                                "question": "Que répondre au champ personnalisé ?",
                                "target_field": "manual_answer",
                                "reason": "manual_required",
                                "application_ids": [55],
                                "blocker_count": 1,
                                "reusable": False,
                                "sensitive": True,
                            },
                        ]
                    },
                },
            )

            self.assertEqual(result.scanned, 2)
            self.assertEqual(result.upserted, 2)
            self.assertEqual(result.open_tasks, 2)
            self.assertEqual(result.reusable_open_tasks, 1)
            self.assertEqual(result.sensitive_open_tasks, 1)
            self.assertEqual(result.tasks[0].clarification_key, "missing_linkedin")
            self.assertEqual(result.tasks[0].application_ids, (29, 41))
            self.assertTrue(result.tasks[0].reusable)
            self.assertFalse(result.tasks[0].sensitive)
            self.assertFalse(result.tasks[1].reusable)
            self.assertTrue(result.tasks[1].sensitive)
        finally:
            connection.close()

    def test_import_is_idempotent_and_updates_existing_task(self) -> None:
        connection = make_connection()
        try:
            payload = {
                "result": {
                    "clarification_questions": [
                        {
                            "key": "missing_portfolio",
                            "question": "Portfolio ?",
                            "target_field": "portfolio_url",
                            "reason": "missing_portfolio",
                            "application_ids": [1],
                            "blocker_count": 1,
                            "reusable": True,
                            "sensitive": False,
                        }
                    ]
                }
            }
            upsert_clarification_tasks_from_plan(connection, payload)
            payload["result"]["clarification_questions"][0]["question"] = "URL portfolio à utiliser ?"
            payload["result"]["clarification_questions"][0]["application_ids"] = [1, 2, 3]
            payload["result"]["clarification_questions"][0]["blocker_count"] = 3

            result = upsert_clarification_tasks_from_plan(connection, payload)
            rows = connection.execute(
                "SELECT COUNT(*) FROM application_clarification_tasks;"
            ).fetchone()
            tasks = list_clarification_tasks(connection, status="open")

            self.assertEqual(rows[0], 1)
            self.assertEqual(result.scanned, 1)
            self.assertEqual(result.upserted, 1)
            self.assertEqual(tasks[0].question, "URL portfolio à utiliser ?")
            self.assertEqual(tasks[0].application_ids, (1, 2, 3))
            self.assertEqual(tasks[0].blocker_count, 3)
        finally:
            connection.close()

    def test_answer_reusable_profile_task_updates_task_and_profile(self) -> None:
        connection = make_connection()
        try:
            upsert_clarification_tasks_from_plan(
                connection,
                {
                    "result": {
                        "clarification_questions": [
                            {
                                "key": "missing_linkedin",
                                "question": "LinkedIn ?",
                                "target_field": "profile.linkedin_url",
                                "reason": "missing_linkedin",
                                "application_ids": [29],
                                "blocker_count": 1,
                                "reusable": True,
                                "sensitive": False,
                            }
                        ]
                    }
                },
            )

            result = answer_clarification_task(
                connection,
                clarification_key="missing_linkedin",
                answer_value="https://www.linkedin.com/in/serge-molina/",
            )
            profile = get_profile(connection)

            self.assertEqual(result.task.status, "answered")
            self.assertEqual(result.task.answer_value, "https://www.linkedin.com/in/serge-molina/")
            self.assertEqual(
                result.profile_updates,
                {"user_profile.linkedin_url": "https://www.linkedin.com/in/serge-molina/"},
            )
            self.assertIsNotNone(profile)
            self.assertEqual(profile.linkedin_url, "https://www.linkedin.com/in/serge-molina/")
        finally:
            connection.close()

    def test_answer_github_profile_task_normalizes_profile_username(self) -> None:
        connection = make_connection()
        try:
            upsert_clarification_tasks_from_plan(
                connection,
                {
                    "result": {
                        "clarification_questions": [
                            {
                                "key": "missing_github",
                                "question": "GitHub ?",
                                "target_field": "profile.github_username",
                                "reason": "missing_github",
                                "application_ids": [38],
                                "blocker_count": 1,
                                "reusable": True,
                                "sensitive": False,
                            }
                        ]
                    }
                },
            )

            result = answer_clarification_task(
                connection,
                clarification_key="missing_github",
                answer_value="https://github.com/sergemolina",
            )
            profile = get_profile(connection)

            self.assertEqual(result.profile_updates, {"user_profile.github_username": "sergemolina"})
            self.assertIsNotNone(profile)
            self.assertEqual(profile.github_username, "sergemolina")
        finally:
            connection.close()


if __name__ == "__main__":
    unittest.main()
