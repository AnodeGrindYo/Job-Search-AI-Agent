"""Tests for EVO-0084 Bug 2: per-fetch timeout in run_harvest (Windows-safe)."""

from __future__ import annotations

import logging
import time
import unittest

from app.sources.harvest import HarvestCandidate, run_harvest


def _noop_persist(candidate: HarvestCandidate) -> tuple[bool, bool]:
    return False, False


class TestHarvestSourceTimeout(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        # Suppress expected timeout warnings from harvest.py during tests.
        logging.disable(logging.CRITICAL)

    @classmethod
    def tearDownClass(cls) -> None:
        logging.disable(logging.NOTSET)
    def test_slow_source_records_timeout_error(self) -> None:
        """A fetch that exceeds source_timeout_seconds appends a fetch_timeout error."""

        def _slow_fetch(url: str) -> str | None:
            if "slow" in url:
                time.sleep(10)
            return "<html><body></body></html>"

        report, _ = run_harvest(
            source_urls=[(1, "https://slow.example.com")],
            seed_urls=[],
            fetch_fn=_slow_fetch,
            persist_fn=_noop_persist,
            source_timeout_seconds=1,
        )

        timeout_errors = [e for e in report.errors if "fetch_timeout" in e]
        self.assertGreater(
            len(timeout_errors),
            0,
            "Expected at least one fetch_timeout error for the slow source",
        )
        self.assertTrue(
            any("slow.example.com" in e for e in timeout_errors),
            "fetch_timeout error must reference the slow source URL",
        )

    def test_timeout_does_not_block_remaining_sources(self) -> None:
        """After a source times out, the harvest cycle continues to subsequent sources."""
        fetched: list[str] = []

        def _fetch(url: str) -> str | None:
            if "slow" in url:
                time.sleep(10)
                return "<html><body></body></html>"
            fetched.append(url)
            return "<html><body><a href='https://link.example.com/jobs'>Jobs</a></body></html>"

        run_harvest(
            source_urls=[
                (1, "https://slow.example.com"),
                (2, "https://ok.example.com"),
            ],
            seed_urls=[],
            fetch_fn=_fetch,
            persist_fn=_noop_persist,
            source_timeout_seconds=1,
        )

        self.assertIn(
            "https://ok.example.com",
            fetched,
            "Non-timeout source must still be fetched after the slow one times out",
        )

    def test_no_timeout_param_fetches_normally(self) -> None:
        """With source_timeout_seconds=None, fetch_fn is called directly (no overhead)."""
        calls: list[str] = []

        def _recording_fetch(url: str) -> str | None:
            calls.append(url)
            return "<html><body></body></html>"

        run_harvest(
            source_urls=[(1, "https://source.example.com")],
            seed_urls=[],
            fetch_fn=_recording_fetch,
            persist_fn=_noop_persist,
            source_timeout_seconds=None,
        )

        self.assertIn(
            "https://source.example.com",
            calls,
            "fetch_fn must be called when source_timeout_seconds=None",
        )

    def test_two_slow_sources_both_timeout_gracefully(self) -> None:
        """Multiple slow sources each time out without blocking the pipeline."""

        def _all_slow_fetch(url: str) -> str | None:
            time.sleep(10)
            return "<html><body></body></html>"

        start = time.monotonic()
        report, _ = run_harvest(
            source_urls=[
                (1, "https://slow1.example.com"),
                (2, "https://slow2.example.com"),
            ],
            seed_urls=[],
            fetch_fn=_all_slow_fetch,
            persist_fn=_noop_persist,
            source_timeout_seconds=1,
        )
        elapsed = time.monotonic() - start

        # With 2 sources each timing out at 1s, total should be well under 10s
        self.assertLess(elapsed, 8, "Two 1s timeouts must complete in under 8s total")
        timeout_errors = [e for e in report.errors if "fetch_timeout" in e]
        self.assertEqual(len(timeout_errors), 2)


if __name__ == "__main__":
    unittest.main()
