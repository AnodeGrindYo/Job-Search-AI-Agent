"""Tests for user workspace lifecycle routes."""

import sqlite3
import unittest

from fastapi import HTTPException

from app.auth.session import AuthUser
from app.server.routes.workspace import WorkspaceResetPayload, reset_workspace


def _make_db() -> sqlite3.Connection:
    conn = sqlite3.connect(":memory:")
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.executescript(
        """
        CREATE TABLE users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT NOT NULL UNIQUE,
            display_name TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'active',
            is_admin INTEGER NOT NULL DEFAULT 0,
            account_kind TEXT NOT NULL DEFAULT 'tester',
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE user_sessions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
            token_hash TEXT NOT NULL UNIQUE,
            label TEXT,
            expires_at TEXT,
            revoked INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE user_profile (
            id INTEGER PRIMARY KEY,
            first_name TEXT,
            user_id INTEGER DEFAULT 1 REFERENCES users(id)
        );
        CREATE TABLE cv_profile (
            id INTEGER PRIMARY KEY,
            headline TEXT,
            user_id INTEGER DEFAULT 1 REFERENCES users(id)
        );
        CREATE TABLE applications (
            id INTEGER PRIMARY KEY,
            status TEXT DEFAULT 'draft',
            user_id INTEGER DEFAULT 1 REFERENCES users(id)
        );
        CREATE TABLE user_onboarding (
            user_id INTEGER PRIMARY KEY REFERENCES users(id),
            completed INTEGER NOT NULL DEFAULT 1
        );
        INSERT INTO users (id, email, display_name)
        VALUES (1, 'alice@test.com', 'Alice');
        INSERT INTO user_sessions (user_id, token_hash)
        VALUES (1, 'hash');
        INSERT INTO user_profile (id, first_name, user_id)
        VALUES (1, 'Alice', 1);
        INSERT INTO cv_profile (id, headline, user_id)
        VALUES (1, 'Data analyst', 1);
        INSERT INTO applications (status, user_id)
        VALUES ('draft', 1);
        INSERT INTO user_onboarding (user_id, completed)
        VALUES (1, 1);
        """
    )
    return conn


class TestWorkspaceReset(unittest.TestCase):
    def setUp(self) -> None:
        self.conn = _make_db()
        self.user = AuthUser(
            id=1,
            email="alice@test.com",
            display_name="Alice",
            is_admin=False,
            is_local_dev=False,
        )

    def tearDown(self) -> None:
        self.conn.close()

    def test_confirm_required(self) -> None:
        with self.assertRaises(HTTPException) as ctx:
            reset_workspace(
                WorkspaceResetPayload(confirm=False),
                connection=self.conn,
                user=self.user,
            )

        self.assertEqual(ctx.exception.status_code, 422)

    def test_reset_clears_content_and_keeps_user_logged_in(self) -> None:
        result = reset_workspace(
            WorkspaceResetPayload(confirm=True),
            connection=self.conn,
            user=self.user,
        )

        self.assertTrue(result["reset"])
        self.assertGreaterEqual(result["rows_affected"], 3)

        profile_count = self.conn.execute("SELECT COUNT(*) FROM user_profile").fetchone()[0]
        cv_count = self.conn.execute("SELECT COUNT(*) FROM cv_profile").fetchone()[0]
        app_count = self.conn.execute("SELECT COUNT(*) FROM applications").fetchone()[0]
        onboarding_count = self.conn.execute(
            "SELECT COUNT(*) FROM user_onboarding WHERE user_id = 1"
        ).fetchone()[0]
        session_revoked = self.conn.execute(
            "SELECT revoked FROM user_sessions WHERE user_id = 1"
        ).fetchone()[0]
        user_row = self.conn.execute(
            "SELECT email, display_name, status FROM users WHERE id = 1"
        ).fetchone()

        # Content is wiped and onboarding restarts...
        self.assertEqual(profile_count, 0)
        self.assertEqual(cv_count, 0)
        self.assertEqual(app_count, 0)
        self.assertEqual(onboarding_count, 0)
        # ...but the user stays logged in (not anonymized, session not revoked).
        self.assertEqual(session_revoked, 0)
        self.assertEqual(user_row[0], "alice@test.com")
        self.assertEqual(user_row[1], "Alice")
        self.assertEqual(user_row[2], "active")


if __name__ == "__main__":
    unittest.main()
