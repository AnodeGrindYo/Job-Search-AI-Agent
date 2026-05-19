"""Offline tests for the Greenhouse public API parser."""
from __future__ import annotations

import json
import unittest

from app.parsers.greenhouse_api_parser import parse_greenhouse_api
from app.parsers.registry import get_parser_for_source


class TestGreenhouseApiParser(unittest.TestCase):
    def test_extracts_jobs(self) -> None:
        payload = json.dumps(
            {
                "jobs": [
                    {
                        "title": "Senior Backend Engineer",
                        "location": {"name": "Remote - Europe"},
                        "absolute_url": "https://boards.greenhouse.io/acme/jobs/123",
                        "content": "<p>Build APIs &amp; services.</p>",
                        "departments": [{"name": "Engineering"}],
                    }
                ]
            }
        )

        jobs = parse_greenhouse_api(payload)

        self.assertEqual(len(jobs), 1)
        self.assertEqual(jobs[0]["title"], "Senior Backend Engineer")
        self.assertEqual(jobs[0]["company"], "Engineering")
        self.assertEqual(jobs[0]["location"], "Remote - Europe")
        self.assertEqual(jobs[0]["url"], "https://boards.greenhouse.io/acme/jobs/123")
        self.assertEqual(jobs[0]["remote"], "remote")
        self.assertEqual(jobs[0]["description"], "Build APIs & services.")

    def test_empty_or_invalid_payload_returns_empty_list(self) -> None:
        self.assertEqual(parse_greenhouse_api(""), [])
        self.assertEqual(parse_greenhouse_api("<html></html>"), [])
        self.assertEqual(parse_greenhouse_api(json.dumps({"jobs": [{}]})), [])

    def test_registered_by_parser_name(self) -> None:
        self.assertIs(
            get_parser_for_source("unknown", parser_name="greenhouse_api"),
            parse_greenhouse_api,
        )


if __name__ == "__main__":
    unittest.main()
