"""Tests for privacy-aware telemetry (INIT-0136).

Covers:
- Consent gate: events not emitted without consent
- PII-free: blocked keys stripped from properties
- Profile segment: anonymized label, no name/email
- Funnel metrics: aggregate counts from events
- Opt-out (consent=False) returns None, no row written
- Retention: user isolation in queries
"""

import json
import sqlite3
import unittest
from datetime import datetime, timedelta, timezone

from app.observability.diagnostics import ensure_diagnostics_table
from app.observability.telemetry import (
    FunnelMetrics,
    TelemetryEvent,
    _TELEMETRY_BLOCKED_KEYS,
    build_profile_segment,
    emit,
    list_event_counts,
    query_funnel_metrics,
)


# ---------------------------------------------------------------------------
# DB fixture
# ---------------------------------------------------------------------------

def _make_db() -> sqlite3.Connection:
    conn = sqlite3.connect(":memory:")
    ensure_diagnostics_table(conn)
    return conn


# ---------------------------------------------------------------------------
# Consent gate
# ---------------------------------------------------------------------------

class TestConsentGate(unittest.TestCase):

    def setUp(self):
        self.conn = _make_db()

    def tearDown(self):
        self.conn.close()

    def test_no_consent_returns_none(self):
        result = emit(
            self.conn,
            user_id=1,
            event=TelemetryEvent.WORKFLOW_STARTED,
            is_consented=False,
        )
        self.assertIsNone(result, "Should return None when not consented")

    def test_no_consent_writes_no_row(self):
        emit(self.conn, user_id=1, event=TelemetryEvent.WORKFLOW_STARTED, is_consented=False)
        rows = self.conn.execute("SELECT COUNT(*) FROM diagnostics_log").fetchone()[0]
        self.assertEqual(rows, 0, "No row should be written without consent")

    def test_with_consent_returns_row_id(self):
        result = emit(
            self.conn,
            user_id=1,
            event=TelemetryEvent.WORKFLOW_STARTED,
            is_consented=True,
        )
        self.assertIsNotNone(result)
        self.assertGreater(result, 0)

    def test_with_consent_writes_row(self):
        emit(self.conn, user_id=1, event=TelemetryEvent.ONBOARDING_COMPLETED, is_consented=True)
        rows = self.conn.execute("SELECT COUNT(*) FROM diagnostics_log WHERE event_type='telemetry'").fetchone()[0]
        self.assertEqual(rows, 1)


# ---------------------------------------------------------------------------
# PII-free properties
# ---------------------------------------------------------------------------

class TestPIIFreeProperties(unittest.TestCase):

    def setUp(self):
        self.conn = _make_db()

    def tearDown(self):
        self.conn.close()

    def _get_detail(self) -> dict:
        row = self.conn.execute(
            "SELECT detail_json FROM diagnostics_log WHERE event_type='telemetry' LIMIT 1"
        ).fetchone()
        self.assertIsNotNone(row)
        return json.loads(row[0])

    def test_blocked_key_email_stripped(self):
        emit(
            self.conn,
            user_id=1,
            event=TelemetryEvent.PROFILE_SAVED,
            is_consented=True,
            properties={"email": "alice@secret.com", "step": "profile"},
        )
        detail = self._get_detail()
        props = detail.get("properties", {})
        self.assertNotIn("email", props)
        self.assertEqual(props.get("step"), "profile")

    def test_blocked_key_cv_text_stripped(self):
        emit(
            self.conn,
            user_id=1,
            event=TelemetryEvent.CV_IMPORTED,
            is_consented=True,
            properties={"cv_text": "John Doe, 5 years exp...", "pages": 2},
        )
        detail = self._get_detail()
        props = detail.get("properties", {})
        self.assertNotIn("cv_text", props)
        self.assertEqual(props.get("pages"), 2)

    def test_all_blocked_keys_are_excluded(self):
        blocked_props = {k: "sensitive" for k in _TELEMETRY_BLOCKED_KEYS}
        blocked_props["safe_metric"] = 42
        emit(
            self.conn,
            user_id=1,
            event=TelemetryEvent.WORKFLOW_STEP_COMPLETED,
            is_consented=True,
            properties=blocked_props,
        )
        detail = self._get_detail()
        props = detail.get("properties", {})
        for key in _TELEMETRY_BLOCKED_KEYS:
            self.assertNotIn(key, props, f"{key} should be stripped")
        self.assertEqual(props.get("safe_metric"), 42)

    def test_redaction_applied_to_content(self):
        # Even safe keys should have PII redacted via redact_dict
        emit(
            self.conn,
            user_id=1,
            event=TelemetryEvent.SCORING_RUN,
            is_consented=True,
            properties={"info": "user alice@test.com scored 0.9", "score": 0.9},
        )
        detail = self._get_detail()
        props = detail.get("properties", {})
        # Email should be redacted by redact_dict
        self.assertNotIn("alice@test.com", str(props))

    def test_safe_metrics_preserved(self):
        emit(
            self.conn,
            user_id=1,
            event=TelemetryEvent.SOURCE_CRAWL_RUN,
            is_consented=True,
            properties={"sources_count": 5, "openings_found": 42, "errors": 0},
        )
        detail = self._get_detail()
        props = detail.get("properties", {})
        self.assertEqual(props["sources_count"], 5)
        self.assertEqual(props["openings_found"], 42)
        self.assertEqual(props["errors"], 0)


# ---------------------------------------------------------------------------
# Profile segment
# ---------------------------------------------------------------------------

class TestProfileSegment(unittest.TestCase):

    def test_fr_tech_hybrid(self):
        seg = build_profile_segment(["fr"], "hybrid", ["tech", "ai"])
        self.assertEqual(seg, "fr_tech_hybrid")

    def test_de_finance_onsite(self):
        seg = build_profile_segment(["de"], "no_remote", ["finance"])
        self.assertEqual(seg, "de_finance_onsite")

    def test_global_remote_only(self):
        seg = build_profile_segment([], "remote_only", [])
        self.assertEqual(seg, "no_country_no_industry_remote_only")

    def test_fr_no_industry_any(self):
        seg = build_profile_segment(["fr"], "any", None)
        self.assertEqual(seg, "fr_no_industry_any")

    def test_segment_contains_no_pii(self):
        seg = build_profile_segment(["fr"], "hybrid", ["tech"])
        self.assertNotIn("@", seg)
        self.assertNotIn("alice", seg.lower())
        self.assertNotIn("bob", seg.lower())
        # Should be safe to log
        self.assertLess(len(seg), 80)

    def test_segment_stored_in_telemetry_detail(self):
        conn = _make_db()
        emit(
            conn,
            user_id=1,
            event=TelemetryEvent.ONBOARDING_COMPLETED,
            is_consented=True,
            profile_segment="fr_tech_hybrid",
        )
        row = conn.execute("SELECT detail_json FROM diagnostics_log LIMIT 1").fetchone()
        detail = json.loads(row[0])
        self.assertEqual(detail["profile_segment"], "fr_tech_hybrid")
        conn.close()


# ---------------------------------------------------------------------------
# Funnel metrics
# ---------------------------------------------------------------------------

class TestFunnelMetrics(unittest.TestCase):

    def setUp(self):
        self.conn = _make_db()

    def tearDown(self):
        self.conn.close()

    def _emit(self, event: TelemetryEvent, user_id: int = 1):
        emit(self.conn, user_id=user_id, event=event, is_consented=True)

    def test_empty_returns_zeros(self):
        m = query_funnel_metrics(self.conn)
        self.assertEqual(m.onboarding_started, 0)
        self.assertEqual(m.sends_attempted, 0)

    def test_counts_correct(self):
        self._emit(TelemetryEvent.ONBOARDING_STARTED)
        self._emit(TelemetryEvent.ONBOARDING_STARTED)
        self._emit(TelemetryEvent.ONBOARDING_COMPLETED)
        self._emit(TelemetryEvent.WORKFLOW_STARTED)
        self._emit(TelemetryEvent.WORKFLOW_COMPLETED)
        self._emit(TelemetryEvent.LETTER_GENERATED)
        self._emit(TelemetryEvent.SEND_ATTEMPTED)
        self._emit(TelemetryEvent.SEND_SUCCEEDED)

        m = query_funnel_metrics(self.conn)
        self.assertEqual(m.onboarding_started, 2)
        self.assertEqual(m.onboarding_completed, 1)
        self.assertEqual(m.workflows_started, 1)
        self.assertEqual(m.workflows_completed, 1)
        self.assertEqual(m.letters_generated, 1)
        self.assertEqual(m.sends_attempted, 1)
        self.assertEqual(m.sends_succeeded, 1)

    def test_user_isolation_in_metrics(self):
        self._emit(TelemetryEvent.WORKFLOW_STARTED, user_id=1)
        self._emit(TelemetryEvent.WORKFLOW_STARTED, user_id=1)
        self._emit(TelemetryEvent.WORKFLOW_STARTED, user_id=2)

        m1 = query_funnel_metrics(self.conn, user_id=1)
        m2 = query_funnel_metrics(self.conn, user_id=2)
        self.assertEqual(m1.workflows_started, 2)
        self.assertEqual(m2.workflows_started, 1)

    def test_no_consent_events_not_counted(self):
        emit(self.conn, user_id=1, event=TelemetryEvent.ONBOARDING_STARTED, is_consented=False)
        m = query_funnel_metrics(self.conn)
        self.assertEqual(m.onboarding_started, 0)

    def test_funnel_is_frozen_dataclass(self):
        m = FunnelMetrics(onboarding_started=3)
        with self.assertRaises(Exception):
            m.onboarding_started = 99  # frozen


# ---------------------------------------------------------------------------
# list_event_counts
# ---------------------------------------------------------------------------

class TestListEventCounts(unittest.TestCase):

    def setUp(self):
        self.conn = _make_db()

    def tearDown(self):
        self.conn.close()

    def test_returns_counts_by_event(self):
        for _ in range(3):
            emit(self.conn, user_id=1, event=TelemetryEvent.WORKFLOW_STARTED, is_consented=True)
        emit(self.conn, user_id=1, event=TelemetryEvent.WORKFLOW_COMPLETED, is_consented=True)

        counts = list_event_counts(self.conn)
        self.assertEqual(counts.get(TelemetryEvent.WORKFLOW_STARTED.value), 3)
        self.assertEqual(counts.get(TelemetryEvent.WORKFLOW_COMPLETED.value), 1)

    def test_no_raw_detail_in_counts(self):
        emit(
            self.conn, user_id=1,
            event=TelemetryEvent.SEND_ATTEMPTED,
            is_consented=True,
            properties={"channel": "email"},
        )
        counts = list_event_counts(self.conn)
        # Returns only counts, no raw content
        for key in counts:
            self.assertIsInstance(key, str)
        for val in counts.values():
            self.assertIsInstance(val, int)

    def test_opt_out_not_counted(self):
        emit(self.conn, user_id=1, event=TelemetryEvent.SEND_ATTEMPTED, is_consented=False)
        counts = list_event_counts(self.conn)
        self.assertEqual(counts.get(TelemetryEvent.SEND_ATTEMPTED.value, 0), 0)


if __name__ == "__main__":
    unittest.main()
