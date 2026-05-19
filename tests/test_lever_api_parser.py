"""Offline tests for the Lever Postings API parser."""
from __future__ import annotations

import json
import unittest

from app.parsers.lever_api_parser import parse_lever_api
from app.parsers.registry import get_parser_for_source


class TestLeverApiParser(unittest.TestCase):
    def test_extracts_jobs(self) -> None:
        payload = json.dumps(
            [
                {
                    "text": "Platform Engineer",
                    "categories": {
                        "location": "Paris / Remote",
                        "team": "Infrastructure",
                    },
                    "hostedUrl": "https://jobs.lever.co/acme/abc",
                    "descriptionPlain": "Own the platform.",
                }
            ]
        )

        jobs = parse_lever_api(payload)

        self.assertEqual(len(jobs), 1)
        self.assertEqual(jobs[0]["title"], "Platform Engineer")
        self.assertEqual(jobs[0]["company"], "Infrastructure")
        self.assertEqual(jobs[0]["location"], "Paris / Remote")
        self.assertEqual(jobs[0]["url"], "https://jobs.lever.co/acme/abc")
        self.assertEqual(jobs[0]["remote"], "remote")
        self.assertEqual(jobs[0]["description"], "Own the platform.")

    def test_empty_or_invalid_payload_returns_empty_list(self) -> None:
        self.assertEqual(parse_lever_api(""), [])
        self.assertEqual(parse_lever_api("{not json"), [])
        self.assertEqual(parse_lever_api(json.dumps([{"text": "No URL"}])), [])

    def test_registered_by_parser_name(self) -> None:
        self.assertIs(
            get_parser_for_source("unknown", parser_name="lever_api"),
            parse_lever_api,
        )


if __name__ == "__main__":
    unittest.main()
