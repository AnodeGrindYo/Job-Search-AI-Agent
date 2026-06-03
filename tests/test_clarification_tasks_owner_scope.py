from __future__ import annotations

import json
import sqlite3
import unittest

from app.db.persistence.applications import create_application
from app.db.persistence.clarification_tasks import (
    answer_clarification_task,
    list_clarification_tasks,
    upsert_clarification_tasks_from_plan,
)


def make_connection() -> sqlite3.Connection:
    connection = sqlite3.connect(":memory:")
    connection.executescript(
        """
        CREATE TABLE companies (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            canonical_name TEXT NOT NULL,
            has_toulouse_presence INTEGER NOT NULL DEFAULT 0,
            spontaneous_application_possible INTEGER NOT NULL DEFAULT 0
        );

        CREATE TABLE users (
            id INTEGER PRIMARY KEY,
            email TEXT NOT NULL UNIQUE,
            display_name TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'active',
            is_admin INTEGER NOT NULL DEFAULT 0
        );

        CREATE TABLE applications (
            id INTEGER PRIMARY KEY,
            user_id INTEGER NOT NULL DEFAULT 1,
            company_id INTEGER NOT NULL,
            job_opening_id INTEGER,
            application_target_id INTEGER,
            applied_at TEXT,
            application_type TEXT NOT NULL,
            cv_version TEXT,
            message_version TEXT,
            contact_used TEXT,
            status TEXT NOT NULL DEFAULT 'draft',
            next_followup_at TEXT,
            followup_count INTEGER NOT NULL DEFAULT 0,
            last_followup_at TEXT,
            response_detected_at TEXT,
            response_channel TEXT,
            result TEXT,
            evidence_path TEXT,
            notes TEXT,
            cover_letter_body TEXT
        );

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

        CREATE UNIQUE INDEX idx_application_clarification_tasks_user_key
        ON application_clarification_tasks(user_id, clarification_key);

        CREATE TABLE user_profile (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL UNIQUE,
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
    connection.execute(
        "INSERT INTO users (id, email, display_name) VALUES (1, 'a@example.test', 'User A');"
    )
    connection.execute(
        "INSERT INTO users (id, email, display_name) VALUES (2, 'b@example.test', 'User B');"
    )
    connection.execute(
        """
        INSERT INTO companies (
            id, name, canonical_name, has_toulouse_presence,
            spontaneous_application_possible
        ) VALUES (1, 'Clarification Co', 'clarification-co', 0, 0);
        """
    )
    return connection


def make_payload(key: str, application_ids: list[int]) -> dict[str, object]:
    return {
        "result": {
            "clarification_questions": [
                {
                    "key": key,
                    "question": "Which value should be used?",
                    "target_field": "profile.linkedin_url",
                    "reason": "missing_linkedin",
                    "application_ids": application_ids,
                    "blocker_count": len(application_ids),
                    "reusable": True,
                    "sensitive": False,
                }
            ]
        }
    }


class ClarificationTaskOwnerScopeTests(unittest.TestCase):
    def setUp(self) -> None:
        self.connection = make_connection()
        self.application_a = create_application(
            self.connection,
            user_id=1,
            company_id=1,
            application_type="spontaneous_application",
        )
        self.application_b = create_application(
            self.connection,
            user_id=2,
            company_id=1,
            application_type="spontaneous_application",
        )

    def tearDown(self) -> None:
        self.connection.close()

    def test_list_tasks_is_scoped_by_owner(self) -> None:
        upsert_clarification_tasks_from_plan(
            self.connection,
            make_payload("missing_linkedin", [self.application_a.id]),
            user_id=1,
        )
        upsert_clarification_tasks_from_plan(
            self.connection,
            make_payload("missing_linkedin", [self.application_b.id]),
            user_id=2,
        )

        tasks_a = list_clarification_tasks(self.connection, user_id=1)
        tasks_b = list_clarification_tasks(self.connection, user_id=2)

        self.assertEqual(len(tasks_a), 1)
        self.assertEqual(len(tasks_b), 1)
        self.assertEqual(tasks_a[0].user_id, 1)
        self.assertEqual(tasks_b[0].user_id, 2)
        self.assertEqual(tasks_a[0].application_ids, (self.application_a.id,))
        self.assertEqual(tasks_b[0].application_ids, (self.application_b.id,))

    def test_user_cannot_create_task_referencing_another_users_application(self) -> None:
        with self.assertRaisesRegex(LookupError, "application not found"):
            upsert_clarification_tasks_from_plan(
                self.connection,
                make_payload("missing_linkedin", [self.application_a.id]),
                user_id=2,
            )

        self.assertEqual(list_clarification_tasks(self.connection, user_id=2), ())

    def test_answer_task_is_scoped_by_owner(self) -> None:
        upsert_clarification_tasks_from_plan(
            self.connection,
            make_payload("missing_linkedin", [self.application_a.id]),
            user_id=1,
        )

        with self.assertRaisesRegex(LookupError, "clarification task not found"):
            answer_clarification_task(
                self.connection,
                clarification_key="missing_linkedin",
                answer_value="https://linkedin.example/user-b",
                user_id=2,
            )

        result = answer_clarification_task(
            self.connection,
            clarification_key="missing_linkedin",
            answer_value="https://linkedin.example/user-a",
            user_id=1,
        )

        self.assertEqual(result.task.status, "answered")
        self.assertEqual(result.task.user_id, 1)

    def test_task_evidence_json_contains_only_owned_application_ids(self) -> None:
        result = upsert_clarification_tasks_from_plan(
            self.connection,
            make_payload("missing_linkedin", [self.application_a.id]),
            user_id=1,
        )

        evidence = json.loads(result.tasks[0].evidence_json or "{}")

        self.assertEqual(evidence["application_ids"], [self.application_a.id])
        self.assertNotIn(self.application_b.id, evidence["application_ids"])

    def test_legacy_default_user_id_one_still_works(self) -> None:
        upsert_clarification_tasks_from_plan(
            self.connection,
            make_payload("missing_linkedin", [self.application_a.id]),
        )

        tasks = list_clarification_tasks(self.connection)

        self.assertEqual(len(tasks), 1)
        self.assertEqual(tasks[0].user_id, 1)


if __name__ == "__main__":
    unittest.main()
