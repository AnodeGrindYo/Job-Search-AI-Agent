"""Offline tests for the Ashby public job posting API parser."""
from __future__ import annotations

import json
import unittest

from app.parsers.ashby_api_parser import parse_ashby_api
from app.parsers.registry import get_parser_for_source


class TestAshbyApiParser(unittest.TestCase):
    def test_extracts_jobs_from_official_jobs_shape(self) -> None:
        payload = json.dumps(
            {
                "apiVersion": "1",
                "jobs": [
                    {
                        "title": "Data Engineer",
                        "location": "Remote",
                        "department": "Data",
                        "team": "Analytics",
                        "isRemote": True,
                        "jobUrl": "https://jobs.ashbyhq.com/acme/42",
                        "description": "<p>Build data products.</p>",
                    }
                ],
            }
        )

        jobs = parse_ashby_api(payload)

        self.assertEqual(len(jobs), 1)
        self.assertEqual(jobs[0]["title"], "Data Engineer")
        self.assertEqual(jobs[0]["company"], "Analytics")
        self.assertEqual(jobs[0]["location"], "Remote")
        self.assertEqual(jobs[0]["url"], "https://jobs.ashbyhq.com/acme/42")
        self.assertEqual(jobs[0]["remote"], "remote")
        self.assertEqual(jobs[0]["description"], "Build data products.")

    def test_extracts_jobs_from_legacy_job_postings_shape(self) -> None:
        payload = json.dumps(
            {
                "jobPostings": [
                    {
                        "title": "ML Engineer",
                        "location": "Toulouse",
                        "department": "AI",
                        "jobUrl": "https://jobs.ashbyhq.com/acme/99",
                    }
                ]
            }
        )

        jobs = parse_ashby_api(payload)

        self.assertEqual(len(jobs), 1)
        self.assertEqual(jobs[0]["title"], "ML Engineer")
        self.assertEqual(jobs[0]["company"], "AI")

    def test_empty_or_invalid_payload_returns_empty_list(self) -> None:
        self.assertEqual(parse_ashby_api(""), [])
        self.assertEqual(parse_ashby_api("not json"), [])
        self.assertEqual(parse_ashby_api(json.dumps({"jobs": [{}]})), [])

    def test_registered_by_parser_name(self) -> None:
        self.assertIs(
            get_parser_for_source("unknown", parser_name="ashby_api"),
            parse_ashby_api,
        )


if __name__ == "__main__":
    unittest.main()
