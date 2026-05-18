"""Tests for profile-driven source discovery query building."""

from __future__ import annotations

import unittest

from app.sources.profile_query_builder import (
    GENERIC_DISCOVERY_QUERIES,
    build_profile_discovery_queries,
)


class TestProfileQueryBuilder(unittest.TestCase):
    def test_france_city_remote_generates_geographic_and_remote_queries(self) -> None:
        queries = build_profile_discovery_queries(
            {
                "onsite_zones": ["Toulouse"],
                "country": "FR",
                "remote_level": "full",
                "skills_required": ["Python"],
            },
            {"target_roles": ["Backend Engineer"]},
        )

        joined = "\n".join(queries).casefold()
        self.assertIn("backend engineer toulouse", joined)
        self.assertIn("remote backend engineer job board", joined)
        self.assertIn("site:indeed.fr", joined)

    def test_profile_without_city_omits_geographic_city_queries(self) -> None:
        queries = build_profile_discovery_queries(
            {"remote_level": "none", "skills_required": ["Python"]},
            {"target_roles": ["Data Engineer"]},
        )

        joined = "\n".join(queries).casefold()
        self.assertIn("data engineer job board", joined)
        self.assertNotIn("toulouse", joined)
        self.assertNotIn("site:indeed.fr", joined)

    def test_profile_without_remote_omits_remote_queries(self) -> None:
        queries = build_profile_discovery_queries(
            {"onsite_zones": ["Toulouse"], "remote_level": "none"},
            {"target_roles": ["Python Developer"]},
        )

        joined = "\n".join(queries).casefold()
        self.assertIn("python developer toulouse", joined)
        self.assertNotIn("remote python developer", joined)
        self.assertNotIn("full remote python developer", joined)

    def test_skills_generate_technology_queries(self) -> None:
        queries = build_profile_discovery_queries(
            {"skills_required": ["Python", "AI ML"], "remote_level": "none"},
            {"target_roles": ["ML Engineer"], "core_skills": ["FastAPI"]},
        )

        joined = "\n".join(queries).casefold()
        self.assertIn("python developer jobs board", joined)
        self.assertIn("ai ml developer jobs board", joined)
        self.assertIn("fastapi developer jobs board", joined)

    def test_empty_profile_returns_generic_queries(self) -> None:
        queries = build_profile_discovery_queries(None, None)

        self.assertGreater(len(queries), 0)
        self.assertEqual(queries, list(GENERIC_DISCOVERY_QUERIES))


if __name__ == "__main__":
    unittest.main()
