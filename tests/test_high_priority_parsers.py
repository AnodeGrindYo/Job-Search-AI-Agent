"""Offline tests for high-priority HTML source parsers."""

from __future__ import annotations

import unittest

from app.parsers.aijobs_tech import parse_aijobs_tech
from app.parsers.indeed_fr_parser import parse_indeed_fr
from app.parsers.registry import get_parser_for_source
from app.parsers.remoteok_parser import parse_remoteok
from app.parsers.remotive_parser import parse_remotive
from app.parsers.wttj_parser import parse_wttj


class TestRemoteOKParser(unittest.TestCase):
    def test_extracts_jobs(self) -> None:
        html = """
        <table><tr class="job" data-slug="senior-python-dev-123" data-date="2026-05-19">
          <td class="company"><h3>Remote Corp</h3></td>
          <td class="position"><h2>Senior Python Developer</h2><div class="tags">Python APIs</div></td>
          <td class="location">Worldwide</td><td class="salary">$120k</td>
        </tr></table>
        """
        jobs = parse_remoteok(html)
        self.assertEqual(len(jobs), 1)
        self.assertEqual(jobs[0]["title"], "Senior Python Developer")
        self.assertEqual(jobs[0]["company"], "Remote Corp")
        self.assertEqual(jobs[0]["url"], "https://remoteok.com/remote-jobs/senior-python-dev-123")
        self.assertEqual(jobs[0]["remote"], "remote")

    def test_empty_or_malformed_html_returns_empty_list(self) -> None:
        self.assertEqual(parse_remoteok("<html></html>"), [])
        self.assertEqual(parse_remoteok("<tr class='job'><td></td>"), [])


class TestRemotiveParser(unittest.TestCase):
    def test_extracts_jobs(self) -> None:
        html = """
        <article>
          <a href="/remote-jobs/software-dev/backend-engineer-42"><h2>Backend Engineer</h2></a>
          <span class="company">Remotive Labs</span>
          <span class="location">Europe</span>
          <span class="salary">EUR 90k</span>
          <p class="description">Build remote APIs.</p>
        </article>
        """
        jobs = parse_remotive(html)
        self.assertEqual(len(jobs), 1)
        self.assertEqual(jobs[0]["company"], "Remotive Labs")
        self.assertEqual(jobs[0]["url"], "https://remotive.com/remote-jobs/software-dev/backend-engineer-42")
        self.assertEqual(jobs[0]["remote"], "remote")

    def test_empty_or_malformed_html_returns_empty_list(self) -> None:
        self.assertEqual(parse_remotive("<html></html>"), [])
        self.assertEqual(parse_remotive("<article><span>No title</span>"), [])


class TestIndeedFrParser(unittest.TestCase):
    def test_extracts_jobs(self) -> None:
        html = """
        <div class="job_seen_beacon">
          <h2><a href="/rc/clk?jk=abc"><span class="jobTitle">Developpeur Python</span></a></h2>
          <span class="companyName">Indeed ESN</span>
          <div class="companyLocation">Toulouse (31)</div>
          <div class="salary-snippet-container">45 000 EUR</div>
          <div class="job-snippet">APIs et data.</div>
        </div>
        """
        jobs = parse_indeed_fr(html)
        self.assertEqual(len(jobs), 1)
        self.assertEqual(jobs[0]["title"], "Developpeur Python")
        self.assertEqual(jobs[0]["company"], "Indeed ESN")
        self.assertEqual(jobs[0]["url"], "https://fr.indeed.com/rc/clk?jk=abc")

    def test_blocked_or_malformed_html_returns_empty_list(self) -> None:
        self.assertEqual(parse_indeed_fr("<html><title>Access denied</title></html>"), [])
        self.assertEqual(parse_indeed_fr("<div class='job_seen_beacon'></div>"), [])


class TestWttjParser(unittest.TestCase):
    def test_extracts_jobs(self) -> None:
        html = """
        <article data-testid="job-list-item-wrapper">
          <a href="/fr/companies/wttj/jobs/software-engineer_paris"><h4>Software Engineer</h4></a>
          <span data-testid="company-name">WTTJ Startup</span>
          <span data-testid="job-location">Paris / Remote</span>
          <p>Build product features.</p>
        </article>
        """
        jobs = parse_wttj(html)
        self.assertEqual(len(jobs), 1)
        self.assertEqual(jobs[0]["title"], "Software Engineer")
        self.assertEqual(jobs[0]["company"], "WTTJ Startup")
        self.assertEqual(
            jobs[0]["url"],
            "https://www.welcometothejungle.com/fr/companies/wttj/jobs/software-engineer_paris",
        )
        self.assertEqual(jobs[0]["remote"], "remote")

    def test_empty_or_malformed_html_returns_empty_list(self) -> None:
        self.assertEqual(parse_wttj("<html></html>"), [])
        self.assertEqual(parse_wttj("<article><span>No title</span>"), [])


class TestHighPriorityParserRegistry(unittest.TestCase):
    def test_new_parsers_are_registered(self) -> None:
        self.assertIs(get_parser_for_source("RemoteOK"), parse_remoteok)
        self.assertIs(get_parser_for_source("Remotive"), parse_remotive)
        self.assertIs(get_parser_for_source("Indeed France"), parse_indeed_fr)
        self.assertIs(get_parser_for_source("Welcome to the Jungle"), parse_wttj)

    def test_parser_name_aliases_are_registered(self) -> None:
        self.assertIs(get_parser_for_source("unknown", parser_name="remoteok"), parse_remoteok)
        self.assertIs(get_parser_for_source("unknown", parser_name="remotive"), parse_remotive)
        self.assertIs(get_parser_for_source("unknown", parser_name="indeed_fr"), parse_indeed_fr)
        self.assertIs(get_parser_for_source("unknown", parser_name="welcometothejungle"), parse_wttj)
        self.assertIs(get_parser_for_source("unknown", parser_name="ai_jobs_net"), parse_aijobs_tech)

    def test_ai_jobs_net_alias_uses_aijobs_tech_parser(self) -> None:
        self.assertIs(get_parser_for_source("AI-Jobs.net"), parse_aijobs_tech)


if __name__ == "__main__":
    unittest.main()
