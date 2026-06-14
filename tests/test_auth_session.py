"""Tests for user accounts and session auth (INIT-0131).

Covers:
- Token generation and hashing (never plaintext)
- User creation, lookup, duplicate email rejection
- Session creation, lookup by raw token, revocation
- Local dev mode: is_local_dev_mode() flag
- Auth security boundaries: invalid/revoked/expired tokens
"""

import os
import sqlite3
import unittest
from types import SimpleNamespace
from datetime import datetime, timedelta, timezone
from unittest.mock import patch

from app.db.persistence.users import (
    create_session,
    create_user,
    generate_token,
    get_session_by_token,
    get_user_by_email,
    get_user_by_id,
    hash_token,
    list_users,
    revoke_all_user_sessions,
    revoke_session,
)
from app.auth.session import AuthUser, get_current_user, is_local_dev_mode


# ---------------------------------------------------------------------------
# In-memory DB fixture
# ---------------------------------------------------------------------------

def _make_db() -> sqlite3.Connection:
    conn = sqlite3.connect(":memory:")
    conn.execute("PRAGMA foreign_keys = ON;")
    conn.executescript("""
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
    """)
    return conn


# ---------------------------------------------------------------------------
# Token helpers
# ---------------------------------------------------------------------------

class TestTokenHelpers(unittest.TestCase):

    def test_generate_token_is_string(self):
        t = generate_token()
        self.assertIsInstance(t, str)
        self.assertGreater(len(t), 20)

    def test_tokens_are_unique(self):
        tokens = {generate_token() for _ in range(100)}
        self.assertEqual(len(tokens), 100)

    def test_hash_token_is_hex(self):
        t = generate_token()
        h = hash_token(t)
        self.assertEqual(len(h), 64)  # SHA-256 = 32 bytes = 64 hex chars
        self.assertTrue(all(c in "0123456789abcdef" for c in h))

    def test_hash_is_deterministic(self):
        t = generate_token()
        self.assertEqual(hash_token(t), hash_token(t))

    def test_different_tokens_have_different_hashes(self):
        self.assertNotEqual(hash_token(generate_token()), hash_token(generate_token()))

    def test_raw_token_not_equal_to_hash(self):
        t = generate_token()
        self.assertNotEqual(t, hash_token(t))


# ---------------------------------------------------------------------------
# User CRUD
# ---------------------------------------------------------------------------

class TestUserCrud(unittest.TestCase):

    def setUp(self):
        self.conn = _make_db()

    def tearDown(self):
        self.conn.close()

    def test_create_and_get_user(self):
        u = create_user(self.conn, "alice@example.com", "Alice")
        self.assertEqual(u.email, "alice@example.com")
        self.assertEqual(u.display_name, "Alice")
        self.assertEqual(u.status, "active")
        self.assertFalse(u.is_admin)

    def test_email_normalized_to_lowercase(self):
        u = create_user(self.conn, "BOB@EXAMPLE.COM", "Bob")
        self.assertEqual(u.email, "bob@example.com")

    def test_duplicate_email_raises(self):
        create_user(self.conn, "carol@example.com", "Carol")
        with self.assertRaises(ValueError):
            create_user(self.conn, "carol@example.com", "Carol Again")

    def test_get_by_id(self):
        u = create_user(self.conn, "dave@example.com", "Dave")
        fetched = get_user_by_id(self.conn, u.id)
        self.assertIsNotNone(fetched)
        self.assertEqual(fetched.display_name, "Dave")

    def test_get_by_email(self):
        create_user(self.conn, "eve@example.com", "Eve")
        fetched = get_user_by_email(self.conn, "eve@example.com")
        self.assertIsNotNone(fetched)
        self.assertEqual(fetched.display_name, "Eve")

    def test_get_unknown_id_returns_none(self):
        self.assertIsNone(get_user_by_id(self.conn, 99999))

    def test_get_unknown_email_returns_none(self):
        self.assertIsNone(get_user_by_email(self.conn, "nobody@example.com"))

    def test_admin_flag(self):
        u = create_user(self.conn, "admin@example.com", "Admin", is_admin=True)
        self.assertTrue(u.is_admin)

    def test_list_users(self):
        create_user(self.conn, "a@example.com", "A")
        create_user(self.conn, "b@example.com", "B")
        users = list_users(self.conn)
        self.assertEqual(len(users), 2)


# ---------------------------------------------------------------------------
# Session CRUD
# ---------------------------------------------------------------------------

class TestSessionCrud(unittest.TestCase):

    def setUp(self):
        self.conn = _make_db()
        self.user = create_user(self.conn, "frank@example.com", "Frank")

    def tearDown(self):
        self.conn.close()

    def test_create_session_returns_raw_token(self):
        raw_token, session = create_session(self.conn, self.user.id)
        self.assertIsInstance(raw_token, str)
        self.assertGreater(len(raw_token), 20)

    def test_session_token_not_stored_plaintext(self):
        raw_token, session = create_session(self.conn, self.user.id)
        # The hash stored must differ from the raw token
        self.assertNotEqual(raw_token, session.token_hash)
        # The stored hash must equal sha256 of the raw token
        self.assertEqual(hash_token(raw_token), session.token_hash)

    def test_lookup_by_raw_token(self):
        raw_token, _ = create_session(self.conn, self.user.id)
        found = get_session_by_token(self.conn, raw_token)
        self.assertIsNotNone(found)
        self.assertEqual(found.user_id, self.user.id)

    def test_unknown_token_returns_none(self):
        self.assertIsNone(get_session_by_token(self.conn, "not-a-real-token"))

    def test_revoke_session(self):
        raw_token, session = create_session(self.conn, self.user.id)
        revoke_session(self.conn, session.id)
        found = get_session_by_token(self.conn, raw_token)
        self.assertTrue(found.revoked)

    def test_revoke_all_user_sessions(self):
        token1, s1 = create_session(self.conn, self.user.id, label="browser")
        token2, s2 = create_session(self.conn, self.user.id, label="cli")
        revoke_all_user_sessions(self.conn, self.user.id)
        self.assertTrue(get_session_by_token(self.conn, token1).revoked)
        self.assertTrue(get_session_by_token(self.conn, token2).revoked)

    def test_session_with_label(self):
        _, session = create_session(self.conn, self.user.id, label="my-cli")
        found = get_session_by_token(self.conn, _)
        self.assertEqual(found.label, "my-cli")

    def test_multiple_users_have_isolated_sessions(self):
        user2 = create_user(self.conn, "grace@example.com", "Grace")
        token1, s1 = create_session(self.conn, self.user.id)
        token2, s2 = create_session(self.conn, user2.id)
        self.assertEqual(get_session_by_token(self.conn, token1).user_id, self.user.id)
        self.assertEqual(get_session_by_token(self.conn, token2).user_id, user2.id)


# ---------------------------------------------------------------------------
# Local dev mode flag
# ---------------------------------------------------------------------------

class TestLocalDevMode(unittest.TestCase):

    def test_off_by_default(self):
        with patch.dict(os.environ, {}, clear=True):
            os.environ.pop("FASTJOBCRAWLER_LOCAL_DEV_MODE", None)
            self.assertFalse(is_local_dev_mode())

    def test_enabled_by_1(self):
        with patch.dict(os.environ, {"FASTJOBCRAWLER_LOCAL_DEV_MODE": "1"}):
            self.assertTrue(is_local_dev_mode())

    def test_enabled_by_true(self):
        with patch.dict(os.environ, {"FASTJOBCRAWLER_LOCAL_DEV_MODE": "true"}):
            self.assertTrue(is_local_dev_mode())

    def test_disabled_by_0(self):
        with patch.dict(os.environ, {"FASTJOBCRAWLER_LOCAL_DEV_MODE": "0"}):
            self.assertFalse(is_local_dev_mode())

    def test_disabled_by_false(self):
        with patch.dict(os.environ, {"FASTJOBCRAWLER_LOCAL_DEV_MODE": "false"}):
            self.assertFalse(is_local_dev_mode())

    def test_local_dev_fallback_is_not_admin(self):
        request = SimpleNamespace(app=SimpleNamespace(state=SimpleNamespace()))

        with patch.dict(os.environ, {"FASTJOBCRAWLER_LOCAL_DEV_MODE": "1"}):
            user = get_current_user(request)

        self.assertTrue(user.is_local_dev)
        self.assertFalse(user.is_admin)


# ---------------------------------------------------------------------------
# Auth security boundaries (unit-level, without live FastAPI server)
# ---------------------------------------------------------------------------

class TestAuthUserDataclass(unittest.TestCase):

    def test_auth_user_is_immutable(self):
        u = AuthUser(id=1, email="a@b.com", display_name="A",
                     is_admin=False, is_local_dev=False)
        with self.assertRaises(Exception):
            u.id = 999  # frozen dataclass

    def test_auth_user_local_dev_flag(self):
        u = AuthUser(id=1, email="local@dev", display_name="Local Dev User",
                     is_admin=True, is_local_dev=True)
        self.assertTrue(u.is_local_dev)


class TestTokenSecurity(unittest.TestCase):
    """Verify token handling meets basic security invariants."""

    def test_plaintext_never_retrievable(self):
        conn = _make_db()
        user = create_user(conn, "h@example.com", "H")
        raw_token, session = create_session(conn, user.id)

        # Verify the raw token cannot be retrieved from the DB row
        row = conn.execute(
            "SELECT token_hash FROM user_sessions WHERE id = ?;",
            (session.id,),
        ).fetchone()
        stored = row[0]
        self.assertNotEqual(stored, raw_token, "Raw token must never be stored")
        self.assertEqual(stored, hash_token(raw_token), "Only hash should be stored")
        conn.close()

    def test_expired_session_detection(self):
        """Sessions with a past expires_at should be rejected by the auth layer."""
        conn = _make_db()
        user = create_user(conn, "i@example.com", "I")
        raw_token, session = create_session(conn, user.id)

        # Manually set expiry in the past
        past = (datetime.now(timezone.utc) - timedelta(hours=1)).isoformat()
        conn.execute(
            "UPDATE user_sessions SET expires_at = ? WHERE id = ?;",
            (past, session.id),
        )

        found = get_session_by_token(conn, raw_token)
        self.assertIsNotNone(found)
        self.assertIsNotNone(found.expires_at)
        # Auth layer (get_current_user) checks expiry — we verify the data is there
        expiry_dt = datetime.fromisoformat(found.expires_at).replace(tzinfo=timezone.utc)
        self.assertLess(expiry_dt, datetime.now(timezone.utc))
        conn.close()


if __name__ == "__main__":
    unittest.main()
