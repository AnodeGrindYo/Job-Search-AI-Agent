"""Tests for the world state snapshot and LLM cycle planner (INIT-0062j/k)."""

from __future__ import annotations

import json
import sqlite3
import unittest
import unittest.mock

from app.llm.planner import (
    DEFAULT_STEPS,
    _applications_section,
    _candidates_section,
    _companies_section,
    _intelligence_section,
    _openings_section,
    _parse_plan_response,
    _recent_runs_section,
    _sources_section,
    build_world_state,
    plan_cycle,
)


# ---------------------------------------------------------------------------
# DB helper — creates a minimal but complete schema
# ---------------------------------------------------------------------------

_SCHEMA = """\
CREATE TABLE sources_registry (
    id INTEGER PRIMARY KEY,
    source_name TEXT,
    root_url TEXT,
    source_type TEXT,
    status TEXT DEFAULT 'pending',
    yield_score REAL,
    success_rate REAL,
    last_yield_computed_at TEXT,
    openings_extracted_count INTEGER DEFAULT 0,
    openings_relevant_count INTEGER DEFAULT 0,
    consecutive_empty_crawls INTEGER NOT NULL DEFAULT 0,
    last_checked_at TEXT,
    next_check_at TEXT
);

CREATE TABLE source_candidates (
    id INTEGER PRIMARY KEY,
    discovered_url TEXT,
    dedupe_key TEXT,
    is_promotable INTEGER DEFAULT 0,
    confidence_score REAL,
    llm_assessed_at TEXT,
    first_seen_at TEXT DEFAULT CURRENT_TIMESTAMP,
    last_seen_at TEXT DEFAULT CURRENT_TIMESTAMP,
    duplicate_of_candidate_id INTEGER,
    duplicate_of_source_id INTEGER,
    duplicate_match_method TEXT,
    duplicate_match_score REAL,
    discovery_session_id TEXT,
    review_status TEXT DEFAULT 'pending',
    review_notes TEXT,
    reviewed_at TEXT
);

CREATE TABLE companies (
    id INTEGER PRIMARY KEY,
    canonical_name TEXT,
    domain TEXT,
    careers_url TEXT,
    fit_score REAL,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    updated_at TEXT DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE job_openings (
    id INTEGER PRIMARY KEY,
    company_id INTEGER,
    status TEXT DEFAULT 'discovered',
    created_at TEXT DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE company_intelligence (
    id INTEGER PRIMARY KEY,
    company_id INTEGER UNIQUE,
    investigation_status TEXT DEFAULT 'pending',
    investigation_confidence REAL,
    llm_analysis_at TEXT
);

CREATE TABLE applications (
    id INTEGER PRIMARY KEY,
    company_id INTEGER,
    status TEXT DEFAULT 'draft'
);

CREATE TABLE workflow_runs (
    id INTEGER PRIMARY KEY,
    workflow_name TEXT,
    status TEXT DEFAULT 'running',
    started_at TEXT DEFAULT CURRENT_TIMESTAMP,
    finished_at TEXT
);
"""


class _DBTestCase(unittest.TestCase):
    """Base class that creates and closes an in-memory DB with full schema."""

    def setUp(self):
        self.conn = sqlite3.connect(":memory:")
        self.conn.executescript(_SCHEMA)

    def tearDown(self):
        self.conn.close()


# ---------------------------------------------------------------------------
# TestSourcesSection
# ---------------------------------------------------------------------------

class TestSourcesSection(_DBTestCase):
    def test_empty_db(self):
        s = _sources_section(self.conn)
        self.assertEqual(s["total"], 0)
        self.assertEqual(s["by_status"], {})
        self.assertIsNone(s["avg_yield_score"])

    def test_counts_and_averages(self):
        self.conn.execute(
            "INSERT INTO sources_registry (source_name, source_type, status, yield_score, success_rate) "
            "VALUES ('s1', 'job_board', 'ok', 0.8, 0.9);",
        )
        self.conn.execute(
            "INSERT INTO sources_registry (source_name, source_type, status, yield_score, success_rate) "
            "VALUES ('s2', 'job_board', 'ok', 0.4, 0.7);",
        )
        self.conn.execute(
            "INSERT INTO sources_registry (source_name, source_type, status) "
            "VALUES ('s3', 'job_board', 'error');",
        )
        s = _sources_section(self.conn)
        self.assertEqual(s["total"], 3)
        self.assertEqual(s["by_status"]["ok"], 2)
        self.assertEqual(s["by_status"]["error"], 1)
        self.assertAlmostEqual(s["avg_yield_score"], 0.6, places=2)
        self.assertEqual(s["with_yield_score"], 2)

    def test_missing_table(self):
        empty = sqlite3.connect(":memory:")
        self.addCleanup(empty.close)
        self.assertEqual(_sources_section(empty), {})


# ---------------------------------------------------------------------------
# TestCandidatesSection
# ---------------------------------------------------------------------------

class TestCandidatesSection(_DBTestCase):
    def test_empty_db(self):
        c = _candidates_section(self.conn)
        self.assertEqual(c["total"], 0)
        self.assertEqual(c["promotable"], 0)

    def test_counts(self):
        self.conn.execute(
            "INSERT INTO source_candidates (discovered_url, dedupe_key, is_promotable, llm_assessed_at) "
            "VALUES ('u1', 'k1', 1, '2025-01-01');",
        )
        self.conn.execute(
            "INSERT INTO source_candidates (discovered_url, dedupe_key, is_promotable) "
            "VALUES ('u2', 'k2', 0);",
        )
        c = _candidates_section(self.conn)
        self.assertEqual(c["total"], 2)
        self.assertEqual(c["promotable"], 1)
        self.assertEqual(c["awaiting_llm_assessment"], 1)

    def test_missing_table(self):
        empty = sqlite3.connect(":memory:")
        self.addCleanup(empty.close)
        self.assertEqual(_candidates_section(empty), {})


# ---------------------------------------------------------------------------
# TestCompaniesSection
# ---------------------------------------------------------------------------

class TestCompaniesSection(_DBTestCase):
    def test_empty_db(self):
        c = _companies_section(self.conn)
        self.assertEqual(c["total"], 0)

    def test_counts(self):
        self.conn.execute(
            "INSERT INTO companies (canonical_name, domain, careers_url, fit_score) "
            "VALUES ('A', 'a.com', 'https://a.com/jobs', 0.8);",
        )
        self.conn.execute(
            "INSERT INTO companies (canonical_name, domain, fit_score) "
            "VALUES ('B', 'b.com', 0.4);",
        )
        self.conn.execute(
            "INSERT INTO companies (canonical_name) VALUES ('C');",
        )
        c = _companies_section(self.conn)
        self.assertEqual(c["total"], 3)
        self.assertEqual(c["with_domain"], 2)
        self.assertEqual(c["without_careers_url"], 1)  # B has domain but no careers_url
        self.assertAlmostEqual(c["avg_fit_score"], 0.6, places=2)


# ---------------------------------------------------------------------------
# TestOpeningsSection
# ---------------------------------------------------------------------------

class TestOpeningsSection(_DBTestCase):
    def test_empty_db(self):
        o = _openings_section(self.conn)
        self.assertEqual(o["total"], 0)

    def test_status_counts(self):
        self.conn.execute(
            "INSERT INTO job_openings (company_id, status) VALUES (1, 'discovered');",
        )
        self.conn.execute(
            "INSERT INTO job_openings (company_id, status) VALUES (1, 'discovered');",
        )
        self.conn.execute(
            "INSERT INTO job_openings (company_id, status) VALUES (1, 'relevant');",
        )
        o = _openings_section(self.conn)
        self.assertEqual(o["total"], 3)
        self.assertEqual(o["by_status"]["discovered"], 2)
        self.assertEqual(o["by_status"]["relevant"], 1)


# ---------------------------------------------------------------------------
# TestIntelligenceSection
# ---------------------------------------------------------------------------

class TestIntelligenceSection(_DBTestCase):
    def test_empty_db(self):
        i = _intelligence_section(self.conn)
        self.assertEqual(i["total"], 0)

    def test_llm_analysis_count(self):
        self.conn.execute(
            "INSERT INTO company_intelligence (company_id, investigation_status, llm_analysis_at) "
            "VALUES (1, 'completed', '2025-01-01');",
        )
        self.conn.execute(
            "INSERT INTO company_intelligence (company_id, investigation_status) "
            "VALUES (2, 'pending');",
        )
        i = _intelligence_section(self.conn)
        self.assertEqual(i["total"], 2)
        self.assertEqual(i["with_llm_analysis"], 1)
        self.assertEqual(i["by_status"]["completed"], 1)
        self.assertEqual(i["by_status"]["pending"], 1)


# ---------------------------------------------------------------------------
# TestApplicationsSection
# ---------------------------------------------------------------------------

class TestApplicationsSection(_DBTestCase):
    def test_empty_db(self):
        a = _applications_section(self.conn)
        self.assertEqual(a["total"], 0)

    def test_status_counts(self):
        self.conn.execute("INSERT INTO applications (company_id, status) VALUES (1, 'draft');")
        self.conn.execute("INSERT INTO applications (company_id, status) VALUES (1, 'submitted');")
        a = _applications_section(self.conn)
        self.assertEqual(a["total"], 2)
        self.assertEqual(a["by_status"]["draft"], 1)
        self.assertEqual(a["by_status"]["submitted"], 1)


# ---------------------------------------------------------------------------
# TestRecentRunsSection
# ---------------------------------------------------------------------------

class TestRecentRunsSection(_DBTestCase):
    def test_empty_db(self):
        r = _recent_runs_section(self.conn)
        self.assertEqual(r, {})

    def test_latest_per_workflow(self):
        self.conn.execute(
            "INSERT INTO workflow_runs (workflow_name, started_at) VALUES ('crawl', '2025-01-01');",
        )
        self.conn.execute(
            "INSERT INTO workflow_runs (workflow_name, started_at) VALUES ('crawl', '2025-06-01');",
        )
        self.conn.execute(
            "INSERT INTO workflow_runs (workflow_name, started_at) VALUES ('discovery', '2025-05-15');",
        )
        r = _recent_runs_section(self.conn)
        self.assertEqual(r["crawl"], "2025-06-01")
        self.assertEqual(r["discovery"], "2025-05-15")


# ---------------------------------------------------------------------------
# TestBuildWorldState (integration)
# ---------------------------------------------------------------------------

class TestBuildWorldState(_DBTestCase):
    def test_all_sections_present(self):
        state = build_world_state(self.conn)
        self.assertIn("snapshot_at", state)
        self.assertIn("sources", state)
        self.assertIn("source_candidates", state)
        self.assertIn("companies", state)
        self.assertIn("openings", state)
        self.assertIn("intelligence", state)
        self.assertIn("applications", state)
        self.assertIn("recent_runs", state)

    def test_snapshot_at_is_iso(self):
        state = build_world_state(self.conn)
        self.assertRegex(state["snapshot_at"], r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z")

    def test_with_populated_data(self):
        self.conn.execute(
            "INSERT INTO sources_registry (source_name, source_type, status, yield_score) "
            "VALUES ('s1', 'job_board', 'ok', 0.7);",
        )
        self.conn.execute(
            "INSERT INTO companies (canonical_name, domain) VALUES ('A', 'a.com');",
        )
        self.conn.execute(
            "INSERT INTO job_openings (company_id, status) VALUES (1, 'discovered');",
        )
        state = build_world_state(self.conn)
        self.assertEqual(state["sources"]["total"], 1)
        self.assertEqual(state["companies"]["total"], 1)
        self.assertEqual(state["openings"]["total"], 1)

    def test_graceful_with_no_tables(self):
        """Works with a completely empty database."""
        empty = sqlite3.connect(":memory:")
        self.addCleanup(empty.close)
        state = build_world_state(empty)
        self.assertEqual(state["sources"], {})
        self.assertEqual(state["companies"], {})
        self.assertIn("snapshot_at", state)

    def test_serializable(self):
        import json
        state = build_world_state(self.conn)
        text = json.dumps(state)
        self.assertIsInstance(text, str)


# ---------------------------------------------------------------------------
# TestParsePlanResponse
# ---------------------------------------------------------------------------

class TestParsePlanResponse(unittest.TestCase):
    def test_valid_json(self):
        resp = json.dumps({
            "steps": list(DEFAULT_STEPS),
            "reasoning": "Default order is fine.",
        })
        result = _parse_plan_response(resp, DEFAULT_STEPS)
        self.assertEqual(result, list(DEFAULT_STEPS))

    def test_reordered(self):
        reordered = list(reversed(DEFAULT_STEPS))
        resp = json.dumps({"steps": reordered, "reasoning": "reversed"})
        result = _parse_plan_response(resp, DEFAULT_STEPS)
        self.assertEqual(result, reordered)

    def test_with_thinking_tags(self):
        resp = "<think>Let me think...</think>" + json.dumps({
            "steps": list(DEFAULT_STEPS),
            "reasoning": "ok",
        })
        result = _parse_plan_response(resp, DEFAULT_STEPS)
        self.assertEqual(result, list(DEFAULT_STEPS))

    def test_with_code_fence(self):
        inner = json.dumps({"steps": list(DEFAULT_STEPS), "reasoning": "ok"})
        resp = f"```json\n{inner}\n```"
        result = _parse_plan_response(resp, DEFAULT_STEPS)
        self.assertEqual(result, list(DEFAULT_STEPS))

    def test_missing_step(self):
        incomplete = list(DEFAULT_STEPS[:-1])
        resp = json.dumps({"steps": incomplete, "reasoning": "oops"})
        result = _parse_plan_response(resp, DEFAULT_STEPS)
        self.assertIsNone(result)

    def test_duplicate_step(self):
        duped = list(DEFAULT_STEPS) + [DEFAULT_STEPS[0]]
        resp = json.dumps({"steps": duped, "reasoning": "bad"})
        result = _parse_plan_response(resp, DEFAULT_STEPS)
        self.assertIsNone(result)

    def test_unknown_step(self):
        bad = list(DEFAULT_STEPS[:-1]) + ["nonexistent_step"]
        resp = json.dumps({"steps": bad, "reasoning": "bad"})
        result = _parse_plan_response(resp, DEFAULT_STEPS)
        self.assertIsNone(result)

    def test_not_json(self):
        result = _parse_plan_response("This is not JSON at all.", DEFAULT_STEPS)
        self.assertIsNone(result)

    def test_json_without_steps_key(self):
        resp = json.dumps({"plan": list(DEFAULT_STEPS)})
        result = _parse_plan_response(resp, DEFAULT_STEPS)
        self.assertIsNone(result)

    def test_steps_not_list(self):
        resp = json.dumps({"steps": "all of them"})
        result = _parse_plan_response(resp, DEFAULT_STEPS)
        self.assertIsNone(result)


# ---------------------------------------------------------------------------
# TestPlanCycle
# ---------------------------------------------------------------------------

class TestPlanCycle(unittest.TestCase):
    def test_no_generate_fn_returns_fallback(self):
        state = {"snapshot_at": "2025-01-01T00:00:00Z"}
        result = plan_cycle(state, generate_fn=None)
        self.assertEqual(result["method"], "fallback")
        self.assertEqual(result["steps"], list(DEFAULT_STEPS))

    def test_valid_llm_response(self):
        reordered = list(reversed(DEFAULT_STEPS))
        llm_response = json.dumps({
            "steps": reordered,
            "reasoning": "Reversed for testing",
        })

        def mock_generate(prompt):
            return llm_response

        state = {"snapshot_at": "2025-01-01T00:00:00Z"}
        result = plan_cycle(state, generate_fn=mock_generate)
        self.assertEqual(result["method"], "llm")
        self.assertEqual(result["steps"], reordered)
        self.assertEqual(result["reasoning"], "Reversed for testing")

    @unittest.mock.patch("app.llm.planner.log")
    def test_llm_exception_falls_back(self, _mock_log):
        def mock_generate(prompt):
            raise ConnectionError("Ollama is down")

        state = {"snapshot_at": "2025-01-01T00:00:00Z"}
        result = plan_cycle(state, generate_fn=mock_generate)
        self.assertEqual(result["method"], "fallback")
        self.assertIn("failed", result["reasoning"])

    @unittest.mock.patch("app.llm.planner.log")
    def test_unparseable_response_falls_back(self, _mock_log):
        def mock_generate(prompt):
            return "I don't know what to do!"

        state = {"snapshot_at": "2025-01-01T00:00:00Z"}
        result = plan_cycle(state, generate_fn=mock_generate)
        self.assertEqual(result["method"], "fallback")
        self.assertIn("parsed", result["reasoning"])

    def test_custom_available_steps(self):
        custom = ["crawl_openings", "sheets_sync"]
        llm_response = json.dumps({
            "steps": ["sheets_sync", "crawl_openings"],
            "reasoning": "Sync first",
        })

        def mock_generate(prompt):
            return llm_response

        result = plan_cycle({}, generate_fn=mock_generate, available_steps=custom)
        self.assertEqual(result["steps"], ["sheets_sync", "crawl_openings"])
        self.assertEqual(result["method"], "llm")

    def test_llm_response_with_thinking_tags(self):
        inner = json.dumps({
            "steps": list(DEFAULT_STEPS),
            "reasoning": "Standard order is fine.",
        })
        llm_response = f"<think>Let me consider the state...</think>{inner}"

        def mock_generate(prompt):
            return llm_response

        result = plan_cycle({}, generate_fn=mock_generate)
        self.assertEqual(result["method"], "llm")
        self.assertEqual(result["steps"], list(DEFAULT_STEPS))


if __name__ == "__main__":
    unittest.main()
