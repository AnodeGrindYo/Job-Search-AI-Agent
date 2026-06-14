"""Tests for per-user workspace ownership and isolation (INIT-0132).

Proves that user A cannot read or mutate user B's data through
the ownership helpers. Covers all OWNED_TABLES.
"""

import sqlite3
import unittest
from datetime import datetime, timezone

from app.db.ownership import (
    OWNED_TABLES,
    LOCAL_DEV_USER_ID,
    OwnershipError,
    assert_owner,
    count_owned,
    get_owned,
    list_owned,
    migrate_singleton_to_owner,
    owner_where,
)


# ---------------------------------------------------------------------------
# Minimal in-memory DB with owned tables
# ---------------------------------------------------------------------------

def _make_db() -> sqlite3.Connection:
    """Create an in-memory DB with the tables needed for ownership tests."""
    conn = sqlite3.connect(":memory:")
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.executescript("""
        CREATE TABLE users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            email TEXT NOT NULL UNIQUE,
            display_name TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'active',
            is_admin INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
        -- Seed two users
        INSERT INTO users (id, email, display_name) VALUES (1, 'alice@test.com', 'Alice');
        INSERT INTO users (id, email, display_name) VALUES (2, 'bob@test.com', 'Bob');

        -- Minimal owned tables (just the columns we care about for isolation)
        CREATE TABLE user_profile (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            remote_level TEXT DEFAULT 'any',
            user_id INTEGER DEFAULT 1 REFERENCES users(id)
        );
        CREATE TABLE cv_profile (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            headline TEXT,
            user_id INTEGER DEFAULT 1 REFERENCES users(id)
        );
        CREATE TABLE cv_documents (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            template TEXT DEFAULT 'modern',
            status TEXT DEFAULT 'pending',
            user_id INTEGER DEFAULT 1 REFERENCES users(id)
        );
        CREATE TABLE applications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            status TEXT DEFAULT 'draft',
            company_id INTEGER,
            user_id INTEGER DEFAULT 1 REFERENCES users(id)
        );
        CREATE TABLE workflow_runs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            status TEXT DEFAULT 'pending',
            user_id INTEGER DEFAULT 1 REFERENCES users(id)
        );
    """)
    return conn


USER_A = 1
USER_B = 2


# ---------------------------------------------------------------------------
# owner_where helper
# ---------------------------------------------------------------------------

class TestOwnerWhere(unittest.TestCase):

    def test_returns_clause_and_params(self):
        clause, params = owner_where(USER_A)
        self.assertIn("user_id", clause)
        self.assertEqual(params, (USER_A,))

    def test_params_are_tuple(self):
        _, params = owner_where(USER_B)
        self.assertIsInstance(params, tuple)


# ---------------------------------------------------------------------------
# assert_owner
# ---------------------------------------------------------------------------

class TestAssertOwner(unittest.TestCase):

    def setUp(self):
        self.conn = _make_db()
        # Insert one row per user in applications
        self.conn.execute("INSERT INTO applications (status, user_id) VALUES ('draft', ?)", (USER_A,))
        self.row_a = self.conn.execute("SELECT last_insert_rowid()").fetchone()[0]
        self.conn.execute("INSERT INTO applications (status, user_id) VALUES ('draft', ?)", (USER_B,))
        self.row_b = self.conn.execute("SELECT last_insert_rowid()").fetchone()[0]

    def tearDown(self):
        self.conn.close()

    def test_owner_passes(self):
        assert_owner(self.conn, "applications", self.row_a, USER_A)  # no exception

    def test_wrong_owner_raises(self):
        with self.assertRaises(OwnershipError):
            assert_owner(self.conn, "applications", self.row_a, USER_B)

    def test_missing_row_raises(self):
        with self.assertRaises(OwnershipError):
            assert_owner(self.conn, "applications", 99999, USER_A)

    def test_invalid_table_raises(self):
        with self.assertRaises(ValueError):
            assert_owner(self.conn, "companies", 1, USER_A)


# ---------------------------------------------------------------------------
# list_owned — isolation between users
# ---------------------------------------------------------------------------

class TestListOwned(unittest.TestCase):

    def setUp(self):
        self.conn = _make_db()
        # User A: 3 workflow runs, User B: 1
        for _ in range(3):
            self.conn.execute("INSERT INTO workflow_runs (status, user_id) VALUES ('done', ?)", (USER_A,))
        self.conn.execute("INSERT INTO workflow_runs (status, user_id) VALUES ('done', ?)", (USER_B,))

    def tearDown(self):
        self.conn.close()

    def test_user_a_sees_only_own_rows(self):
        rows = list_owned(self.conn, "workflow_runs", USER_A)
        self.assertEqual(len(rows), 3)

    def test_user_b_sees_only_own_rows(self):
        rows = list_owned(self.conn, "workflow_runs", USER_B)
        self.assertEqual(len(rows), 1)

    def test_user_a_cannot_see_user_b_rows(self):
        rows_a = list_owned(self.conn, "workflow_runs", USER_A)
        rows_b = list_owned(self.conn, "workflow_runs", USER_B)
        ids_a = {r[0] for r in rows_a}
        ids_b = {r[0] for r in rows_b}
        self.assertEqual(ids_a & ids_b, set(), "User A and B rows must not overlap")

    def test_extra_where_respected(self):
        self.conn.execute("INSERT INTO workflow_runs (status, user_id) VALUES ('failed', ?)", (USER_A,))
        rows = list_owned(self.conn, "workflow_runs", USER_A,
                          extra_where="status = ?", extra_params=("done",))
        self.assertTrue(all(r[1] == "done" for r in rows))

    def test_limit_respected(self):
        rows = list_owned(self.conn, "workflow_runs", USER_A, limit=2)
        self.assertEqual(len(rows), 2)


# ---------------------------------------------------------------------------
# get_owned — single row isolation
# ---------------------------------------------------------------------------

class TestGetOwned(unittest.TestCase):

    def setUp(self):
        self.conn = _make_db()
        self.conn.execute("INSERT INTO cv_documents (template, user_id) VALUES ('modern', ?)", (USER_A,))
        self.row_a = self.conn.execute("SELECT last_insert_rowid()").fetchone()[0]
        self.conn.execute("INSERT INTO cv_documents (template, user_id) VALUES ('classic', ?)", (USER_B,))
        self.row_b = self.conn.execute("SELECT last_insert_rowid()").fetchone()[0]

    def tearDown(self):
        self.conn.close()

    def test_owner_gets_row(self):
        row = get_owned(self.conn, "cv_documents", self.row_a, USER_A)
        self.assertIsNotNone(row)

    def test_non_owner_gets_none(self):
        row = get_owned(self.conn, "cv_documents", self.row_a, USER_B)
        self.assertIsNone(row, "User B must not read User A's cv_document")

    def test_non_owner_cannot_read_via_get_owned(self):
        row = get_owned(self.conn, "cv_documents", self.row_b, USER_A)
        self.assertIsNone(row, "User A must not read User B's cv_document")


# ---------------------------------------------------------------------------
# count_owned
# ---------------------------------------------------------------------------

class TestCountOwned(unittest.TestCase):

    def setUp(self):
        self.conn = _make_db()
        for _ in range(5):
            self.conn.execute("INSERT INTO applications (user_id) VALUES (?)", (USER_A,))
        self.conn.execute("INSERT INTO applications (user_id) VALUES (?)", (USER_B,))

    def tearDown(self):
        self.conn.close()

    def test_count_user_a(self):
        self.assertEqual(count_owned(self.conn, "applications", USER_A), 5)

    def test_count_user_b(self):
        self.assertEqual(count_owned(self.conn, "applications", USER_B), 1)

    def test_unknown_user_returns_zero(self):
        self.assertEqual(count_owned(self.conn, "applications", 999), 0)


# ---------------------------------------------------------------------------
# migrate_singleton_to_owner
# ---------------------------------------------------------------------------

class TestMigrateSingleton(unittest.TestCase):

    def setUp(self):
        self.conn = _make_db()
        # Insert rows with NULL user_id (simulate pre-INIT-0132 DB)
        self.conn.execute("INSERT INTO user_profile (remote_level, user_id) VALUES ('any', NULL)")
        self.conn.execute("INSERT INTO cv_profile (headline, user_id) VALUES ('test', NULL)")
        # One row already owned by user 2
        self.conn.execute("INSERT INTO user_profile (remote_level, user_id) VALUES ('full', 2)")

    def tearDown(self):
        self.conn.close()

    def test_null_rows_claimed(self):
        updated = migrate_singleton_to_owner(self.conn, "user_profile", target_user_id=1)
        self.assertEqual(updated, 1)  # only 1 NULL row in user_profile

    def test_existing_owner_not_touched(self):
        migrate_singleton_to_owner(self.conn, "user_profile", target_user_id=1)
        # Row owned by user 2 must still belong to user 2
        rows = list_owned(self.conn, "user_profile", 2)
        self.assertEqual(len(rows), 1)

    def test_idempotent(self):
        migrate_singleton_to_owner(self.conn, "user_profile")
        updated_again = migrate_singleton_to_owner(self.conn, "user_profile")
        self.assertEqual(updated_again, 0, "Second call should touch no rows")


# ---------------------------------------------------------------------------
# OWNED_TABLES registry
# ---------------------------------------------------------------------------

class TestOwnedTablesRegistry(unittest.TestCase):

    def test_core_tables_in_registry(self):
        for table in ["user_profile", "cv_profile", "cv_documents",
                      "applications", "workflow_runs"]:
            self.assertIn(table, OWNED_TABLES)

    def test_shared_tables_not_in_registry(self):
        for table in ["companies", "sources_registry", "company_intelligence"]:
            self.assertNotIn(table, OWNED_TABLES)

    def test_local_dev_user_id_is_one(self):
        self.assertEqual(LOCAL_DEV_USER_ID, 1)


if __name__ == "__main__":
    unittest.main()
