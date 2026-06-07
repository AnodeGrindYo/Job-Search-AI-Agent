"""Tests for LLM integration in the harvest pipeline (INIT-0061b).

Validates that:
- HarvestCandidate carries LLM fields
- _process_links calls LLM classifier when function provided
- LLM enrichment is gated by heuristic confidence threshold
- LLM failures are non-fatal (graceful fallback)
- run_harvest passes LLM function through correctly
- LLM fields are persisted to source_candidates table
"""
from __future__ import annotations

import logging
import sqlite3
import unittest
from dataclasses import dataclass
from unittest.mock import MagicMock

from app.db.bootstrap import bootstrap_database
from app.db.persistence.source_candidates import (
    SourceCandidateRecord,
    create_source_candidate,
    get_source_candidate_by_dedupe_key,
    upsert_source_candidate,
)
from app.sources.harvest import (
    HarvestCandidate,
    _process_links,
    ExtractedLink,
    run_harvest,
)


@dataclass(frozen=True)
class FakeLLMClassification:
    """Mimics LLMSourceClassification for test isolation."""
    site_type: str = "job_board"
    relevance_score: float = 0.85
    geographic_scope: str = "country"
    geographic_focus: str | None = "France"
    resource_focus: str = "multi_profession"
    estimated_volume: str = "medium"
    has_relevant_job_listings: bool = True
    reasoning: str = "Test classification"


class TestHarvestCandidateLLMFields(unittest.TestCase):
    """Verify HarvestCandidate dataclass carries LLM fields."""

    def test_default_llm_fields_are_none(self) -> None:
        c = HarvestCandidate(
            candidate_url="https://example.com/jobs",
            normalized_url="https://example.com/jobs",
            domain="example.com",
            anchor_text="Jobs",
            candidate_type="job_board",
            confidence_score=0.5,
            is_promotable=True,
            discovered_from_url="https://seed.com",
            discovered_from_source_id=None,
            evidence_notes="test",
            looks_like="board_listing",
        )
        self.assertIsNone(c.llm_score)
        self.assertIsNone(c.llm_reasoning)
        self.assertIsNone(c.llm_site_type)
        self.assertIsNone(c.llm_geographic_scope)
        self.assertIsNone(c.llm_geographic_focus)
        self.assertIsNone(c.llm_resource_focus)

    def test_llm_fields_can_be_set(self) -> None:
        c = HarvestCandidate(
            candidate_url="https://example.com/jobs",
            normalized_url="https://example.com/jobs",
            domain="example.com",
            anchor_text="Jobs",
            candidate_type="job_board",
            confidence_score=0.5,
            is_promotable=True,
            discovered_from_url="https://seed.com",
            discovered_from_source_id=None,
            evidence_notes="test",
            looks_like="board_listing",
            llm_score=0.9,
            llm_reasoning="Great site",
            llm_site_type="job_board",
            llm_geographic_scope="country",
            llm_geographic_focus="France",
            llm_resource_focus="multi_profession",
        )
        self.assertEqual(c.llm_score, 0.9)
        self.assertEqual(c.llm_reasoning, "Great site")
        self.assertEqual(c.llm_site_type, "job_board")
        self.assertEqual(c.llm_geographic_scope, "country")
        self.assertEqual(c.llm_geographic_focus, "France")
        self.assertEqual(c.llm_resource_focus, "multi_profession")


class TestProcessLinksLLMIntegration(unittest.TestCase):
    """Test _process_links with LLM classifier function."""

    def setUp(self) -> None:
        logging.disable(logging.CRITICAL)

    def tearDown(self) -> None:
        logging.disable(logging.NOTSET)

    def _make_link(self, url: str, anchor: str = "Jobs") -> ExtractedLink:
        from app.sources.harvest import normalize_url_for_dedupe, extract_domain
        return ExtractedLink(
            url=url,
            normalized_url=normalize_url_for_dedupe(url),
            anchor_text=anchor,
            domain=extract_domain(url),
        )

    def test_no_llm_function_leaves_fields_none(self) -> None:
        link = self._make_link("https://jobs.example.com/careers")
        candidates = _process_links(
            links=[link],
            discovered_from_url="https://seed.com",
            discovered_from_source_id=None,
            min_confidence=0.0,
            seen_urls=set(),
            llm_classify_fn=None,
        )
        self.assertEqual(len(candidates), 1)
        self.assertIsNone(candidates[0].llm_score)

    def test_llm_function_called_above_threshold(self) -> None:
        mock_classify = MagicMock(return_value=FakeLLMClassification())
        # Use a URL that gets a high heuristic score (job board pattern)
        link = self._make_link("https://jobs.toulouse.dev/offers", "Offres emploi développeur")
        candidates = _process_links(
            links=[link],
            discovered_from_url="https://seed.com",
            discovered_from_source_id=None,
            min_confidence=0.0,
            seen_urls=set(),
            llm_classify_fn=mock_classify,
            llm_min_heuristic=0.2,
            page_content="<html>job listings</html>",
        )
        self.assertTrue(mock_classify.called)
        self.assertEqual(len(candidates), 1)
        self.assertEqual(candidates[0].llm_score, 0.85)
        self.assertEqual(candidates[0].llm_reasoning, "Test classification")
        self.assertEqual(candidates[0].llm_site_type, "job_board")
        self.assertEqual(candidates[0].llm_geographic_scope, "country")
        self.assertEqual(candidates[0].llm_geographic_focus, "France")
        self.assertEqual(candidates[0].llm_resource_focus, "multi_profession")

    def test_llm_function_not_called_below_threshold(self) -> None:
        mock_classify = MagicMock(return_value=FakeLLMClassification())
        # Use a URL that gets a very low heuristic score (unknown type)
        link = self._make_link("https://blog.random-site.com/article", "Read more")
        candidates = _process_links(
            links=[link],
            discovered_from_url="https://seed.com",
            discovered_from_source_id=None,
            min_confidence=0.0,
            seen_urls=set(),
            llm_classify_fn=mock_classify,
            llm_min_heuristic=0.9,  # very high threshold
        )
        self.assertFalse(mock_classify.called)
        self.assertEqual(len(candidates), 1)
        self.assertIsNone(candidates[0].llm_score)

    def test_llm_failure_is_nonfatal(self) -> None:
        mock_classify = MagicMock(side_effect=RuntimeError("LLM down"))
        link = self._make_link("https://jobs.toulouse.dev/offers", "Emploi dev")
        candidates = _process_links(
            links=[link],
            discovered_from_url="https://seed.com",
            discovered_from_source_id=None,
            min_confidence=0.0,
            seen_urls=set(),
            llm_classify_fn=mock_classify,
            llm_min_heuristic=0.0,
            page_content="<html>jobs</html>",
        )
        # Should still produce a candidate with no LLM data
        self.assertEqual(len(candidates), 1)
        self.assertIsNone(candidates[0].llm_score)
        self.assertIsNotNone(candidates[0].confidence_score)


class TestRunHarvestLLMFunction(unittest.TestCase):
    """Test that run_harvest passes LLM function through."""

    def setUp(self) -> None:
        logging.disable(logging.CRITICAL)

    def tearDown(self) -> None:
        logging.disable(logging.NOTSET)

    def test_run_harvest_with_llm_function(self) -> None:
        mock_classify = MagicMock(return_value=FakeLLMClassification())
        html = '<html><body><a href="https://jobs.toulouse.dev/careers">Emploi dev</a></body></html>'

        def fake_fetch(url: str) -> str | None:
            return html

        def fake_persist(candidate: HarvestCandidate) -> tuple[bool, bool]:
            return (True, candidate.is_promotable)

        report, candidates = run_harvest(
            source_urls=[],
            seed_urls=["https://seed.example.com"],
            fetch_fn=fake_fetch,
            persist_fn=fake_persist,
            llm_classify_fn=mock_classify,
            llm_min_heuristic=0.0,
            limit_pages=1,
        )

        self.assertEqual(report.status, "ok")
        # At least some candidates should have LLM data
        llm_enriched = [c for c in candidates if c.llm_score is not None]
        self.assertGreater(len(llm_enriched), 0)

    def test_run_harvest_without_llm_function(self) -> None:
        html = '<html><body><a href="https://jobs.toulouse.dev/careers">Emploi</a></body></html>'

        def fake_fetch(url: str) -> str | None:
            return html

        def fake_persist(candidate: HarvestCandidate) -> tuple[bool, bool]:
            return (True, candidate.is_promotable)

        report, candidates = run_harvest(
            source_urls=[],
            seed_urls=["https://seed.example.com"],
            fetch_fn=fake_fetch,
            persist_fn=fake_persist,
            limit_pages=1,
        )

        self.assertEqual(report.status, "ok")
        # All candidates should have None LLM fields
        for c in candidates:
            self.assertIsNone(c.llm_score)


class TestLLMFieldsPersistence(unittest.TestCase):
    """Test LLM fields are stored and retrieved from source_candidates table."""

    def setUp(self) -> None:
        logging.disable(logging.CRITICAL)
        import tempfile
        import os
        self._tmp_dir = tempfile.mkdtemp()
        self._db_path = bootstrap_database(
            __import__("pathlib").Path(os.path.join(self._tmp_dir, "test.db"))
        )
        self._conn = sqlite3.connect(str(self._db_path))
        self._conn.execute("PRAGMA foreign_keys = ON;")

    def tearDown(self) -> None:
        logging.disable(logging.NOTSET)
        self._conn.close()
        import shutil
        shutil.rmtree(self._tmp_dir, ignore_errors=True)

    def test_create_with_llm_fields(self) -> None:
        record = create_source_candidate(
            self._conn,
            discovered_url="https://jobs.example.com",
            llm_score=0.85,
            llm_reasoning="Excellent job board for Toulouse devs",
            llm_site_type="job_board",
            llm_geographic_scope="country",
            llm_geographic_focus="France",
            llm_resource_focus="profession_specific",
            llm_assessed_at="2025-01-15T10:00:00",
        )
        self._conn.commit()

        self.assertEqual(record.llm_score, 0.85)
        self.assertEqual(record.llm_reasoning, "Excellent job board for Toulouse devs")
        self.assertEqual(record.llm_site_type, "job_board")
        self.assertEqual(record.llm_geographic_scope, "country")
        self.assertEqual(record.llm_geographic_focus, "France")
        self.assertEqual(record.llm_resource_focus, "profession_specific")
        self.assertEqual(record.llm_assessed_at, "2025-01-15T10:00:00")

    def test_create_without_llm_fields_defaults_to_none(self) -> None:
        record = create_source_candidate(
            self._conn,
            discovered_url="https://other.example.com",
        )
        self._conn.commit()

        self.assertIsNone(record.llm_score)
        self.assertIsNone(record.llm_reasoning)
        self.assertIsNone(record.llm_site_type)
        self.assertIsNone(record.llm_geographic_scope)
        self.assertIsNone(record.llm_geographic_focus)
        self.assertIsNone(record.llm_resource_focus)
        self.assertIsNone(record.llm_assessed_at)

    def test_upsert_updates_llm_fields(self) -> None:
        # Create without LLM fields
        record, created = upsert_source_candidate(
            self._conn,
            discovered_url="https://jobs.example.com",
        )
        self._conn.commit()
        self.assertTrue(created)
        self.assertIsNone(record.llm_score)

        # Upsert with LLM fields
        record2, created2 = upsert_source_candidate(
            self._conn,
            discovered_url="https://jobs.example.com",
            llm_score=0.75,
            llm_reasoning="Good site",
            llm_site_type="aggregator",
            llm_geographic_scope="region",
            llm_geographic_focus="Europe",
            llm_resource_focus="sector_specific",
            llm_assessed_at="2025-01-15T12:00:00",
        )
        self._conn.commit()
        self.assertFalse(created2)
        self.assertEqual(record2.llm_score, 0.75)
        self.assertEqual(record2.llm_reasoning, "Good site")
        self.assertEqual(record2.llm_site_type, "aggregator")
        self.assertEqual(record2.llm_geographic_scope, "region")
        self.assertEqual(record2.llm_geographic_focus, "Europe")
        self.assertEqual(record2.llm_resource_focus, "sector_specific")
        self.assertEqual(record2.llm_assessed_at, "2025-01-15T12:00:00")

    def test_upsert_preserves_existing_llm_fields_when_none_passed(self) -> None:
        # Create with LLM fields
        record, _ = upsert_source_candidate(
            self._conn,
            discovered_url="https://jobs.example.com",
            llm_score=0.9,
            llm_reasoning="Great board",
            llm_site_type="job_board",
        )
        self._conn.commit()

        # Upsert without LLM fields (should preserve existing via COALESCE)
        record2, _ = upsert_source_candidate(
            self._conn,
            discovered_url="https://jobs.example.com",
        )
        self._conn.commit()
        self.assertEqual(record2.llm_score, 0.9)
        self.assertEqual(record2.llm_reasoning, "Great board")
        self.assertEqual(record2.llm_site_type, "job_board")

    def test_get_by_dedupe_key_returns_llm_fields(self) -> None:
        create_source_candidate(
            self._conn,
            discovered_url="https://jobs.example.com",
            llm_score=0.65,
            llm_site_type="company_careers",
        )
        self._conn.commit()

        from app.db.persistence.source_candidates import normalize_url_for_dedupe
        key = normalize_url_for_dedupe("https://jobs.example.com")
        record = get_source_candidate_by_dedupe_key(self._conn, key)
        self.assertIsNotNone(record)
        self.assertEqual(record.llm_score, 0.65)
        self.assertEqual(record.llm_site_type, "company_careers")


if __name__ == "__main__":
    unittest.main()
