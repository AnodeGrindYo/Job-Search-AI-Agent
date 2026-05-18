"""Tests for EVO-0082 build-intelligence fixes:
- Skip with explicit reason when no crawled evidence
- Skip with explicit reason when max heuristic < 0.3
- All 6 evidence fields passed to LLM
- llm_skipped_reason is stripped before persist_snapshot
"""

from __future__ import annotations

import os
import shutil
import sqlite3
import tempfile
import unittest
from dataclasses import dataclass
from pathlib import Path
from unittest.mock import MagicMock, patch

from app.config import load_config
from app.db import bootstrap_from_config, connect_database
from app.enrichment.company_intelligence import (
    CompanyIntelligenceSnapshot,
    _run_llm_analysis,
    run_intelligence_pipeline,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

class _IntelligenceTestBase(unittest.TestCase):
    def setUp(self) -> None:
        self._saved_db_path = os.environ.pop("FASTJOBCRAWLER_DB_PATH", None)
        self.root_dir = Path(tempfile.mkdtemp(prefix="fjc_test_evo0082_intl_")).resolve()
        config = load_config(self.root_dir)
        self.sqlite_path = config.database.sqlite_path
        bootstrap_from_config(config)
        self.connection = connect_database(self.sqlite_path)
        os.environ["FASTJOBCRAWLER_DB_PATH"] = str(self.sqlite_path)

    def tearDown(self) -> None:
        self.connection.close()
        shutil.rmtree(self.root_dir)
        if self._saved_db_path is not None:
            os.environ["FASTJOBCRAWLER_DB_PATH"] = self._saved_db_path
        else:
            os.environ.pop("FASTJOBCRAWLER_DB_PATH", None)

    def _insert_company(self, canonical_name: str = "test-co") -> int:
        cursor = self.connection.execute(
            """
            INSERT INTO companies (name, canonical_name, domain)
            VALUES (?, ?, ?);
            """,
            (canonical_name, canonical_name, f"{canonical_name}.example.com"),
        )
        self.connection.commit()
        return cursor.lastrowid  # type: ignore[return-value]

    def _insert_company_intelligence(
        self,
        company_id: int,
        *,
        technical_signals: str | None = None,
        ai_signals: str | None = None,
        data_signals: str | None = None,
        software_signals: str | None = None,
        hiring_signals: str | None = None,
        local_presence_details: str | None = None,
    ) -> None:
        self.connection.execute(
            """
            INSERT INTO company_intelligence (
                company_id, investigation_status,
                technical_signals, ai_signals, data_signals,
                software_signals, hiring_signals, local_presence_details
            ) VALUES (?, 'stub', ?, ?, ?, ?, ?, ?);
            """,
            (
                company_id, technical_signals, ai_signals, data_signals,
                software_signals, hiring_signals, local_presence_details,
            ),
        )
        self.connection.commit()


def _make_company(
    company_id: int,
    canonical_name: str = "test-co",
    domain: str = "test.example.com",
) -> object:
    """Create a minimal company-like object for _run_llm_analysis."""
    from app.db.persistence.companies import CompanyRecord
    return CompanyRecord(
        id=company_id,
        name=canonical_name,
        canonical_name=canonical_name,
        domain=domain,
        siret_or_identifier=None,
        company_type=None,
        sector=None,
        size_band=None,
        headquarters_city=None,
        has_toulouse_presence=False,
        toulouse_relevance_score=None,
        careers_url=None,
        ats_type=None,
        spontaneous_application_possible=False,
        spontaneous_application_url=None,
        spontaneous_application_email=None,
        best_positioning_angle=None,
        secondary_positioning_angle=None,
        fit_score=None,
        priority_score=None,
        last_investigated_at=None,
        next_refresh_at=None,
        notes=None,
        inclusion_reason=None,
        created_at="2024-01-01T00:00:00",
        updated_at="2024-01-01T00:00:00",
    )


def _make_snapshot(company_id: int, *, max_score: float = 0.5) -> CompanyIntelligenceSnapshot:
    return CompanyIntelligenceSnapshot(
        company_id=company_id,
        canonical_name="test-co",
        ai_data_relevance_score=max_score,
        remote_friendly_score=0.0,
        toulouse_relevance_score=0.0,
        france_relevance_score=0.0,
    )


# ---------------------------------------------------------------------------
# Tests: _run_llm_analysis skip logic
# ---------------------------------------------------------------------------

class TestRunLlmAnalysisNoEvidence(_IntelligenceTestBase):
    def test_returns_skip_reason_when_no_intelligence_row(self) -> None:
        cid = self._insert_company("no-evidence-co")
        company = _make_company(cid)
        snapshot = _make_snapshot(cid, max_score=0.8)
        result = _run_llm_analysis(self.connection, company, snapshot)
        self.assertIn("llm_skipped_reason", result)
        self.assertEqual(result["llm_skipped_reason"], "no_crawled_evidence")

    def test_returns_skip_reason_when_intelligence_row_all_null_fields(self) -> None:
        cid = self._insert_company("null-signals-co")
        # Insert row but all signal fields are NULL
        self._insert_company_intelligence(cid)
        company = _make_company(cid)
        snapshot = _make_snapshot(cid, max_score=0.8)
        result = _run_llm_analysis(self.connection, company, snapshot)
        self.assertIn("llm_skipped_reason", result)
        self.assertEqual(result["llm_skipped_reason"], "no_crawled_evidence")


class TestRunLlmAnalysisLowHeuristic(_IntelligenceTestBase):
    def test_returns_skip_reason_when_max_heuristic_below_threshold(self) -> None:
        cid = self._insert_company("low-score-co")
        self._insert_company_intelligence(cid, technical_signals="Python, Django")
        company = _make_company(cid)
        snapshot = _make_snapshot(cid, max_score=0.2)  # below 0.3 threshold
        result = _run_llm_analysis(self.connection, company, snapshot)
        self.assertIn("llm_skipped_reason", result)
        self.assertTrue(result["llm_skipped_reason"].startswith("low_heuristic:"))

    def test_does_not_skip_when_max_heuristic_above_threshold(self) -> None:
        """With real analyze_company mocked, should NOT return skip reason."""
        cid = self._insert_company("high-score-co")
        self._insert_company_intelligence(
            cid,
            technical_signals="Python, Go, Kubernetes",
        )
        company = _make_company(cid)
        snapshot = _make_snapshot(cid, max_score=0.7)  # above 0.3 threshold

        mock_analysis = MagicMock()
        mock_analysis.summary_activity = "AI software company"
        mock_analysis.best_positioning_angle = "Python expertise"
        mock_analysis.fit_score = 0.8
        mock_analysis.weak_signals = []

        from app.llm import company_analyst as _analyst_mod
        with patch.object(_analyst_mod, "analyze_company", return_value=mock_analysis):
            result = _run_llm_analysis(
                self.connection, company, snapshot,
                generate_fn=lambda *a, **kw: "",
            )
        self.assertNotIn("llm_skipped_reason", result)


# ---------------------------------------------------------------------------
# Tests: all evidence fields passed to analyze_company
# ---------------------------------------------------------------------------

class TestRunLlmAnalysisEvidenceFields(_IntelligenceTestBase):
    def test_all_six_evidence_fields_passed(self) -> None:
        cid = self._insert_company("full-signals-co")
        self._insert_company_intelligence(
            cid,
            technical_signals="Python, Rust",
            ai_signals="LLM, NLP",
            data_signals="Snowflake, dbt",
            software_signals="SaaS, B2B",
            hiring_signals="2 open roles",
            local_presence_details="Toulouse office",
        )
        company = _make_company(cid)
        snapshot = _make_snapshot(cid, max_score=0.9)

        captured_evidence: dict = {}

        def _capture_evidence(company_dict, openings, *, evidence=None, **kw):
            captured_evidence.update(evidence or {})
            m = MagicMock()
            m.summary_activity = None
            m.best_positioning_angle = None
            m.fit_score = 0.0
            m.weak_signals = []
            return m

        from app.llm import company_analyst as _analyst_mod
        with patch.object(_analyst_mod, "analyze_company", side_effect=_capture_evidence):
            _run_llm_analysis(
                self.connection, company, snapshot,
                generate_fn=lambda *a, **kw: "",
            )

        self.assertEqual(captured_evidence.get("technical_signals"), "Python, Rust")
        self.assertEqual(captured_evidence.get("ai_signals"), "LLM, NLP")
        self.assertEqual(captured_evidence.get("data_signals"), "Snowflake, dbt")
        self.assertEqual(captured_evidence.get("software_signals"), "SaaS, B2B")
        self.assertEqual(captured_evidence.get("hiring_signals"), "2 open roles")
        self.assertEqual(captured_evidence.get("local_presence_details"), "Toulouse office")


# ---------------------------------------------------------------------------
# Tests: run_intelligence_pipeline strips llm_skipped_reason before persist
# ---------------------------------------------------------------------------

class TestRunIntelligencePipelineStripsSkipReason(_IntelligenceTestBase):
    def test_skip_reason_not_passed_to_persist(self) -> None:
        """When company has no evidence, pipeline should skip LLM but still
        persist the snapshot without the llm_skipped_reason key."""
        cid = self._insert_company("no-evidence-pipeline")

        from app.enrichment.company_intelligence import persist_snapshot as _persist
        captured_kwargs: list[dict] = []

        def _capture_persist(conn, snap, **kwargs):
            captured_kwargs.append(kwargs)
            return _persist(conn, snap, **kwargs)

        from app.enrichment import company_intelligence as _ci_mod
        with patch.object(_ci_mod, "persist_snapshot", side_effect=_capture_persist):
            run_intelligence_pipeline(
                self.connection,
                company_id=cid,
            )

        self.assertTrue(len(captured_kwargs) > 0, "persist_snapshot should be called once")
        for kw in captured_kwargs:
            self.assertNotIn(
                "llm_skipped_reason", kw,
                "llm_skipped_reason must be stripped before persist_snapshot",
            )


if __name__ == "__main__":
    unittest.main()
