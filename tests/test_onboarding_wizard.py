"""Tests for beta onboarding wizard and consent gates (INIT-0133).

Covers:
- Fresh onboarding state (all steps incomplete)
- Identity step completion
- Profile step: real profile required, COMPATIBILITY_DEFAULT rejected
- Consent step: flags persisted, timestamp stamped
- Automation gate: blocked at various stages, unblocked when complete
- Consent revocation and re-consent
- is_complete / next_step / target_profile properties
"""

import sqlite3
import unittest

from app.onboarding.wizard import (
    STEP_CONSENT,
    STEP_IDENTITY,
    STEP_PROFILE,
    ConsentFlags,
    OnboardingGate,
    check_automation_gate,
    get_onboarding_state,
    is_automation_allowed,
    revoke_consent,
    save_consent_step,
    save_identity_step,
    save_profile_step,
)
from app.profile.target_profile import COMPATIBILITY_DEFAULT


# ---------------------------------------------------------------------------
# In-memory DB fixture
# ---------------------------------------------------------------------------

def _make_db() -> sqlite3.Connection:
    conn = sqlite3.connect(":memory:")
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
        INSERT INTO users (id, email, display_name) VALUES (1, 'alice@test.com', 'Alice');
        INSERT INTO users (id, email, display_name) VALUES (2, 'bob@test.com', 'Bob');

        CREATE TABLE user_onboarding (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL UNIQUE REFERENCES users(id),
            step_identity_done   INTEGER NOT NULL DEFAULT 0,
            step_profile_done    INTEGER NOT NULL DEFAULT 0,
            step_consent_done    INTEGER NOT NULL DEFAULT 0,
            identity_json        TEXT,
            profile_json         TEXT,
            consent_json         TEXT,
            wizard_started_at    TEXT,
            wizard_completed_at  TEXT,
            created_at           TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
            updated_at           TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
        );
    """)
    return conn


IDENTITY = {"display_name": "Alice", "preferred_language": "fr"}
PROFILE = {
    "target_roles": ["comptable", "contrôleur de gestion"],
    "target_locations": ["lille"],
    "target_countries": ["fr"],
    "remote_policy": "hybrid",
}
CONSENT_FULL = {
    "consent_scraping": True,
    "consent_cv_storage": True,
    "consent_automation_send": True,
    "consent_telemetry": False,
}
CONSENT_NO_SEND = {
    "consent_scraping": True,
    "consent_cv_storage": True,
    "consent_automation_send": False,
    "consent_telemetry": False,
}


# ---------------------------------------------------------------------------
# Fresh state
# ---------------------------------------------------------------------------

class TestFreshOnboardingState(unittest.TestCase):

    def setUp(self):
        self.conn = _make_db()

    def tearDown(self):
        self.conn.close()

    def test_fresh_state_all_steps_incomplete(self):
        state = get_onboarding_state(self.conn, 1)
        self.assertFalse(state.step_identity_done)
        self.assertFalse(state.step_profile_done)
        self.assertFalse(state.step_consent_done)

    def test_fresh_state_not_complete(self):
        state = get_onboarding_state(self.conn, 1)
        self.assertFalse(state.is_complete)

    def test_fresh_state_next_step_is_identity(self):
        state = get_onboarding_state(self.conn, 1)
        self.assertEqual(state.next_step, STEP_IDENTITY)

    def test_fresh_state_target_profile_is_compat_default(self):
        state = get_onboarding_state(self.conn, 1)
        self.assertTrue(state.target_profile.is_compat_default)

    def test_idempotent_get(self):
        # Two calls must not create duplicate rows
        get_onboarding_state(self.conn, 1)
        get_onboarding_state(self.conn, 1)
        count = self.conn.execute(
            "SELECT COUNT(*) FROM user_onboarding WHERE user_id = 1"
        ).fetchone()[0]
        self.assertEqual(count, 1)


# ---------------------------------------------------------------------------
# Identity step
# ---------------------------------------------------------------------------

class TestIdentityStep(unittest.TestCase):

    def setUp(self):
        self.conn = _make_db()

    def tearDown(self):
        self.conn.close()

    def test_save_identity_marks_step_done(self):
        state = save_identity_step(self.conn, 1, IDENTITY)
        self.assertTrue(state.step_identity_done)

    def test_identity_data_persisted(self):
        save_identity_step(self.conn, 1, IDENTITY)
        state = get_onboarding_state(self.conn, 1)
        self.assertEqual(state.identity_data.get("display_name"), "Alice")

    def test_next_step_after_identity_is_profile(self):
        state = save_identity_step(self.conn, 1, IDENTITY)
        self.assertEqual(state.next_step, STEP_PROFILE)

    def test_profile_still_incomplete_after_identity(self):
        state = save_identity_step(self.conn, 1, IDENTITY)
        self.assertFalse(state.step_profile_done)


# ---------------------------------------------------------------------------
# Profile step
# ---------------------------------------------------------------------------

class TestProfileStep(unittest.TestCase):

    def setUp(self):
        self.conn = _make_db()

    def tearDown(self):
        self.conn.close()

    def test_save_profile_marks_step_done(self):
        state = save_profile_step(self.conn, 1, PROFILE)
        self.assertTrue(state.step_profile_done)

    def test_profile_data_persisted(self):
        save_profile_step(self.conn, 1, PROFILE)
        state = get_onboarding_state(self.conn, 1)
        self.assertIn("comptable", state.profile_data.get("target_roles", []))

    def test_target_profile_is_not_compat_default(self):
        save_profile_step(self.conn, 1, PROFILE)
        state = get_onboarding_state(self.conn, 1)
        self.assertFalse(state.target_profile.is_compat_default)

    def test_target_profile_has_correct_roles(self):
        save_profile_step(self.conn, 1, PROFILE)
        state = get_onboarding_state(self.conn, 1)
        self.assertIn("comptable", state.target_profile.target_roles)

    def test_empty_profile_raises(self):
        with self.assertRaises(ValueError):
            save_profile_step(self.conn, 1, {})

    def test_compat_default_data_raises(self):
        # A dict without roles/locations silently becomes compat default → rejected
        with self.assertRaises(ValueError):
            save_profile_step(self.conn, 1, {"display_name": "Alice"})

    def test_toulouse_profile_accepted(self):
        # Toulouse profile is valid as long as it's explicit
        toulouse_profile = {
            "target_roles": ["python developer", "data engineer"],
            "target_locations": ["toulouse"],
            "target_countries": ["fr"],
            "remote_policy": "hybrid",
        }
        state = save_profile_step(self.conn, 1, toulouse_profile)
        self.assertTrue(state.step_profile_done)
        self.assertFalse(state.target_profile.is_compat_default)

    def test_next_step_after_identity_and_profile_is_consent(self):
        save_identity_step(self.conn, 1, IDENTITY)
        state = save_profile_step(self.conn, 1, PROFILE)
        self.assertEqual(state.next_step, STEP_CONSENT)


# ---------------------------------------------------------------------------
# Consent step
# ---------------------------------------------------------------------------

class TestConsentStep(unittest.TestCase):

    def setUp(self):
        self.conn = _make_db()

    def tearDown(self):
        self.conn.close()

    def test_save_consent_marks_step_done(self):
        state = save_consent_step(self.conn, 1, CONSENT_FULL)
        self.assertTrue(state.step_consent_done)

    def test_consent_flags_persisted(self):
        save_consent_step(self.conn, 1, CONSENT_FULL)
        state = get_onboarding_state(self.conn, 1)
        self.assertTrue(state.consent.consent_scraping)
        self.assertTrue(state.consent.consent_automation_send)
        self.assertFalse(state.consent.consent_telemetry)

    def test_consented_at_stamped(self):
        save_consent_step(self.conn, 1, CONSENT_FULL)
        state = get_onboarding_state(self.conn, 1)
        self.assertIsNotNone(state.consent.consented_at)

    def test_next_step_none_when_all_done(self):
        save_identity_step(self.conn, 1, IDENTITY)
        save_profile_step(self.conn, 1, PROFILE)
        state = save_consent_step(self.conn, 1, CONSENT_FULL)
        self.assertIsNone(state.next_step)

    def test_wizard_completed_at_set_when_all_done(self):
        save_identity_step(self.conn, 1, IDENTITY)
        save_profile_step(self.conn, 1, PROFILE)
        state = save_consent_step(self.conn, 1, CONSENT_FULL)
        self.assertTrue(state.is_complete)
        self.assertIsNotNone(state.wizard_completed_at)


# ---------------------------------------------------------------------------
# Automation gate
# ---------------------------------------------------------------------------

class TestAutomationGate(unittest.TestCase):

    def setUp(self):
        self.conn = _make_db()

    def tearDown(self):
        self.conn.close()

    def test_fresh_user_blocked(self):
        gate = is_automation_allowed(self.conn, 1)
        self.assertFalse(gate.allowed)
        self.assertIn(STEP_PROFILE, gate.missing_steps)

    def test_identity_only_blocked(self):
        save_identity_step(self.conn, 1, IDENTITY)
        gate = is_automation_allowed(self.conn, 1)
        self.assertFalse(gate.allowed)

    def test_profile_only_blocked(self):
        save_profile_step(self.conn, 1, PROFILE)
        gate = is_automation_allowed(self.conn, 1)
        self.assertFalse(gate.allowed)
        self.assertIn(STEP_CONSENT, gate.missing_steps)

    def test_consent_without_send_permission_blocked(self):
        save_profile_step(self.conn, 1, PROFILE)
        save_consent_step(self.conn, 1, CONSENT_NO_SEND)
        gate = is_automation_allowed(self.conn, 1)
        self.assertFalse(gate.allowed)
        self.assertIn("consent_automation_send", gate.missing_consents)

    def test_full_onboarding_allows_automation(self):
        save_identity_step(self.conn, 1, IDENTITY)
        save_profile_step(self.conn, 1, PROFILE)
        save_consent_step(self.conn, 1, CONSENT_FULL)
        gate = is_automation_allowed(self.conn, 1)
        self.assertTrue(gate.allowed)
        self.assertEqual(gate.missing_steps, ())
        self.assertEqual(gate.missing_consents, ())

    def test_profile_without_identity_still_allows_if_consent_given(self):
        # Identity is not required for automation gate — only profile + consent
        save_profile_step(self.conn, 1, PROFILE)
        save_consent_step(self.conn, 1, CONSENT_FULL)
        gate = is_automation_allowed(self.conn, 1)
        self.assertTrue(gate.allowed)


# ---------------------------------------------------------------------------
# Consent revocation
# ---------------------------------------------------------------------------

class TestConsentRevocation(unittest.TestCase):

    def setUp(self):
        self.conn = _make_db()
        save_identity_step(self.conn, 1, IDENTITY)
        save_profile_step(self.conn, 1, PROFILE)
        save_consent_step(self.conn, 1, CONSENT_FULL)

    def tearDown(self):
        self.conn.close()

    def test_revoke_blocks_automation(self):
        revoke_consent(self.conn, 1)
        gate = is_automation_allowed(self.conn, 1)
        self.assertFalse(gate.allowed)

    def test_revoke_clears_consent_step(self):
        revoke_consent(self.conn, 1)
        state = get_onboarding_state(self.conn, 1)
        self.assertFalse(state.step_consent_done)
        self.assertFalse(state.consent.any_consent_given)

    def test_revoke_clears_completed_at(self):
        revoke_consent(self.conn, 1)
        state = get_onboarding_state(self.conn, 1)
        self.assertIsNone(state.wizard_completed_at)

    def test_reconsent_re_allows_automation(self):
        revoke_consent(self.conn, 1)
        save_consent_step(self.conn, 1, CONSENT_FULL)
        gate = is_automation_allowed(self.conn, 1)
        self.assertTrue(gate.allowed)

    def test_profile_preserved_after_revoke(self):
        revoke_consent(self.conn, 1)
        state = get_onboarding_state(self.conn, 1)
        # Profile step should still be done — only consent was revoked
        self.assertTrue(state.step_profile_done)

    def test_identity_preserved_after_revoke(self):
        revoke_consent(self.conn, 1)
        state = get_onboarding_state(self.conn, 1)
        self.assertTrue(state.step_identity_done)


# ---------------------------------------------------------------------------
# Two-user isolation
# ---------------------------------------------------------------------------

class TestOnboardingIsolation(unittest.TestCase):

    def setUp(self):
        self.conn = _make_db()

    def tearDown(self):
        self.conn.close()

    def test_users_have_independent_states(self):
        save_profile_step(self.conn, 1, PROFILE)
        save_consent_step(self.conn, 1, CONSENT_FULL)

        state_b = get_onboarding_state(self.conn, 2)
        self.assertFalse(state_b.step_profile_done)
        self.assertFalse(state_b.step_consent_done)

    def test_user_b_blocked_even_if_user_a_complete(self):
        save_identity_step(self.conn, 1, IDENTITY)
        save_profile_step(self.conn, 1, PROFILE)
        save_consent_step(self.conn, 1, CONSENT_FULL)

        gate_b = is_automation_allowed(self.conn, 2)
        self.assertFalse(gate_b.allowed)

    def test_user_b_profile_does_not_affect_user_a(self):
        bob_profile = {
            "target_roles": ["infirmier", "aide-soignant"],
            "target_locations": ["paris"],
            "target_countries": ["fr"],
            "remote_policy": "no_remote",
        }
        save_profile_step(self.conn, 2, bob_profile)
        state_a = get_onboarding_state(self.conn, 1)
        self.assertFalse(state_a.step_profile_done)


if __name__ == "__main__":
    unittest.main()
