"""Unit tests for the AIJobs.com HTML parser."""
import pathlib
import unittest

from app.parsers.aijobs_com import parse_aijobs_com

_FIXTURE = pathlib.Path(__file__).parent / "fixtures" / "aijobs_com_sample.html"


def _load_fixture() -> str:
    return _FIXTURE.read_text(encoding="utf-8")


class TestParseAijobsCom(unittest.TestCase):
    def setUp(self):
        self.html = _load_fixture()
        self.jobs = parse_aijobs_com(self.html)

    def test_returns_correct_number_of_jobs(self):
        self.assertEqual(len(self.jobs), 2)

    def test_first_job_title(self):
        self.assertEqual(self.jobs[0]["title"], "Senior AI Researcher")

    def test_first_job_company(self):
        self.assertEqual(self.jobs[0]["company"], "Quantum Minds")

    def test_first_job_url(self):
        self.assertEqual(self.jobs[0]["url"], "https://www.aijobs.com/job/789")

    def test_first_job_location(self):
        self.assertEqual(self.jobs[0]["location"], "Remote Worldwide")

    def test_remote_location_sets_remote_flag(self):
        self.assertEqual(self.jobs[0]["remote"], "remote")

    def test_non_remote_location_leaves_remote_none(self):
        self.assertIsNone(self.jobs[1]["remote"])

    def test_salary_extracted(self):
        self.assertIn("150k", self.jobs[0]["salary"])

    def test_published_extracted(self):
        self.assertEqual(self.jobs[0]["published"], "2026-03-05")

    def test_snippet_extracted(self):
        self.assertIn("AI", self.jobs[0]["snippet"])

    def test_empty_html_returns_empty_list(self):
        self.assertEqual(parse_aijobs_com("<html></html>"), [])

    def test_missing_optional_fields_do_not_crash(self):
        minimal = '<html><body><div class="job-listings-item"><a class="job-details-link" href="/job/1"><h3>Test</h3></a></div></body></html>'
        jobs = parse_aijobs_com(minimal)
        self.assertEqual(len(jobs), 1)
        self.assertEqual(jobs[0]["title"], "Test")
        self.assertIsNone(jobs[0]["company"])


if __name__ == "__main__":
    unittest.main()
