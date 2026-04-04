"""Unit tests for the We Work Remotely HTML parser."""
import pathlib
import unittest

from app.parsers.weworkremotely import parse_weworkremotely

_FIXTURE = pathlib.Path(__file__).parent / "fixtures" / "weworkremotely_sample.html"


def _load_fixture() -> str:
    return _FIXTURE.read_text(encoding="utf-8")


class TestParseWeWorkRemotely(unittest.TestCase):
    def setUp(self):
        self.html = _load_fixture()
        self.jobs = parse_weworkremotely(self.html)

    def test_returns_correct_number_of_jobs(self):
        # 3 unlocked listings; locked job and view-all are excluded
        self.assertEqual(len(self.jobs), 3)

    def test_first_job_title(self):
        self.assertEqual(self.jobs[0]["title"], "Senior Python Developer")

    def test_first_job_company(self):
        self.assertEqual(self.jobs[0]["company"], "DataCorp")

    def test_first_job_url_prefixed(self):
        self.assertEqual(
            self.jobs[0]["url"],
            "https://weworkremotely.com/remote-jobs/senior-python-developer-123",
        )

    def test_first_job_location(self):
        self.assertEqual(self.jobs[0]["location"], "Anywhere")

    def test_first_job_published(self):
        self.assertEqual(self.jobs[0]["published"], "2d")

    def test_first_job_salary_extracted(self):
        self.assertIn("$120,000", self.jobs[0]["salary"])

    def test_remote_flag_always_set(self):
        for job in self.jobs:
            self.assertEqual(job["remote"], "remote")

    def test_second_job_no_salary(self):
        self.assertIsNone(self.jobs[1]["salary"])

    def test_third_job_euro_salary(self):
        self.assertIn("EUR", self.jobs[2]["salary"])

    def test_absolute_url_preserved(self):
        self.assertEqual(
            self.jobs[2]["url"],
            "https://weworkremotely.com/remote-jobs/devops-789",
        )

    def test_locked_job_excluded(self):
        titles = [j["title"] for j in self.jobs]
        self.assertNotIn("Locked Job", titles)

    def test_empty_html_returns_empty_list(self):
        self.assertEqual(parse_weworkremotely("<html></html>"), [])

    def test_missing_optional_fields_do_not_crash(self):
        minimal = """
        <html><body><section class="jobs"><ul><li>
          <a class="listing-link--unlocked" href="/job/1">
            <span class="new-listing__header__title__text">Minimal Job</span>
          </a>
        </li></ul></section></body></html>
        """
        jobs = parse_weworkremotely(minimal)
        self.assertEqual(len(jobs), 1)
        self.assertEqual(jobs[0]["title"], "Minimal Job")
        self.assertIsNone(jobs[0]["company"])
        self.assertIsNone(jobs[0]["salary"])
        self.assertIsNone(jobs[0]["location"])


if __name__ == "__main__":
    unittest.main()
