"""Unit tests for the Remote Rocketship HTML parser."""
import pathlib
import unittest

from app.parsers.remoterocketship import parse_remoterocketship

_FIXTURE = pathlib.Path(__file__).parent / "fixtures" / "remoterocketship_sample.html"


def _load_fixture() -> str:
    return _FIXTURE.read_text(encoding="utf-8")


class TestParseRemoteRocketship(unittest.TestCase):
    def setUp(self):
        self.html = _load_fixture()
        self.jobs = parse_remoterocketship(self.html)

    def test_returns_correct_number_of_jobs(self):
        self.assertEqual(len(self.jobs), 2)

    def test_first_job_title(self):
        self.assertEqual(self.jobs[0]["title"], "AI Engineer")

    def test_first_job_company(self):
        self.assertEqual(self.jobs[0]["company"], "Acme AI")

    def test_first_job_url(self):
        self.assertEqual(
            self.jobs[0]["url"],
            "https://www.remoterocketship.com/jobs/ai-engineer-123",
        )

    def test_remote_location_sets_remote_flag(self):
        self.assertEqual(self.jobs[0]["remote"], "remote")

    def test_non_remote_location_leaves_remote_none(self):
        self.assertIsNone(self.jobs[1]["remote"])

    def test_salary_extracted(self):
        self.assertIn("120k", self.jobs[0]["salary"])

    def test_published_extracted(self):
        self.assertEqual(self.jobs[0]["published"], "2026-03-01")

    def test_snippet_extracted(self):
        self.assertIn("AI", self.jobs[0]["snippet"])

    def test_empty_html_returns_empty_list(self):
        self.assertEqual(parse_remoterocketship("<html></html>"), [])

    def test_missing_optional_fields_do_not_crash(self):
        minimal = '<html><body><div class="job-card"><a href="/job/1">Link</a></div></body></html>'
        jobs = parse_remoterocketship(minimal)
        self.assertEqual(len(jobs), 1)
        self.assertIsNone(jobs[0]["title"])
        self.assertIsNone(jobs[0]["company"])


if __name__ == "__main__":
    unittest.main()
