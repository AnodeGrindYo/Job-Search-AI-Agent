"""Unit tests for the AIJobs.tech-compatible HTML parser."""
from __future__ import annotations

import pathlib
import unittest

from app.parsers.aijobs_tech import parse_aijobs_tech
from app.parsers.registry import get_parser_for_source

_FIXTURE_DIR = pathlib.Path(__file__).parent / "fixtures"
_AIJOBS_TECH_FIXTURE = _FIXTURE_DIR / "aijobs_tech_sample.html"
_AIJOBS_NET_FIXTURE = _FIXTURE_DIR / "aijobs_net_sample.html"


class TestParseAijobsTechCompatibleListings(unittest.TestCase):
    def test_aijobs_tech_fixture_extracts_listing_fields(self) -> None:
        jobs = parse_aijobs_tech(_AIJOBS_TECH_FIXTURE.read_text(encoding="utf-8"))

        self.assertEqual(len(jobs), 2)
        self.assertEqual(jobs[0]["title"], "AI Engineer")
        self.assertEqual(jobs[0]["company"], "AIJobs Inc")
        self.assertEqual(jobs[0]["url"], "https://aijobs.tech/job/123")
        self.assertEqual(jobs[0]["location"], "Remote")
        self.assertEqual(jobs[0]["remote"], "remote")
        self.assertEqual(jobs[0]["description_source"], "listing_snippet")

    def test_aijobs_net_fixture_uses_compatible_parser(self) -> None:
        parser = get_parser_for_source("AIJobs.net")
        self.assertIs(parser, parse_aijobs_tech)

        jobs = parser(_AIJOBS_NET_FIXTURE.read_text(encoding="utf-8"))

        self.assertEqual(len(jobs), 2)
        self.assertEqual(jobs[0]["title"], "Data Scientist")
        self.assertEqual(jobs[0]["company"], "Net AI Corp")
        self.assertEqual(jobs[0]["url"], "https://aijobs.net/job/789")
        self.assertEqual(jobs[1]["location"], "Remote")
        self.assertEqual(jobs[1]["remote"], "remote")

    def test_empty_html_returns_empty_list(self) -> None:
        self.assertEqual(parse_aijobs_tech("<html></html>"), [])

    def test_missing_optional_fields_do_not_crash(self) -> None:
        minimal = """
        <html><body><div class="job-listing">
          <div class="job-title">Minimal AI Job</div>
        </div></body></html>
        """

        jobs = parse_aijobs_tech(minimal)

        self.assertEqual(len(jobs), 1)
        self.assertEqual(jobs[0]["title"], "Minimal AI Job")
        self.assertIsNone(jobs[0]["company"])
        self.assertIsNone(jobs[0]["remote"])


if __name__ == "__main__":
    unittest.main()
