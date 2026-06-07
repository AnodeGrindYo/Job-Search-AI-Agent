"""Tests for profile-driven source discovery query building."""

from __future__ import annotations

import unittest

from app.sources.profile_query_builder import build_profile_discovery_queries


# Words that must never appear in profile-driven queries unless the profile
# itself explicitly names them (e.g. an explicit tech/Toulouse demo profile).
HIDDEN_DEFAULT_TERMS = (
    "developer",
    "developpeur",
    "développeur",
    "tech",
    "toulouse",
    "occitanie",
    "software engineer",
    "data engineer",
    "python",
)


def _assert_no_hidden_defaults(test: unittest.TestCase, queries: list[str]) -> None:
    joined = "\n".join(queries).casefold()
    for term in HIDDEN_DEFAULT_TERMS:
        test.assertNotIn(term, joined, f"unexpected hidden default term {term!r} in: {queries}")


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

    def test_skills_generate_skill_driven_queries_without_developer_bias(self) -> None:
        """Skill-derived queries must stay neutral — not assume "developer"/"tech" jobs."""
        queries = build_profile_discovery_queries(
            {"skills_required": ["Pâtisserie", "Service en salle"], "remote_level": "none", "country": "FR"},
            {"target_roles": ["Chef de partie"], "core_skills": ["Cuisine froide"]},
        )

        joined = "\n".join(queries).casefold()
        self.assertIn("pâtisserie jobs board", joined)
        self.assertIn("cuisine froide jobs board", joined)
        self.assertIn("pâtisserie emploi france", joined)
        self.assertNotIn("developer", joined)
        self.assertNotIn("développeur", joined)
        self.assertNotIn("developpeur", joined)
        self.assertNotIn("tech", joined)

    def test_restaurant_service_profile_is_domain_driven_not_tech(self) -> None:
        """A restaurant/service-sector profile must yield restaurant/service queries."""
        queries = build_profile_discovery_queries(
            {
                "onsite_zones": ["Lyon"],
                "country": "FR",
                "remote_level": "none",
                "skills_required": ["Service client"],
                "target_sectors": ["Restauration"],
            },
            {"target_roles": ["Serveur"]},
        )

        joined = "\n".join(queries).casefold()
        self.assertIn("serveur lyon", joined)
        self.assertIn("restauration careers greenhouse", joined)
        _assert_no_hidden_defaults(self, queries)

    def test_administrative_assistant_profile_is_domain_driven(self) -> None:
        """An admin/office profile must yield admin/office queries, not dev defaults."""
        queries = build_profile_discovery_queries(
            {
                "onsite_zones": ["Bordeaux"],
                "country": "FR",
                "remote_level": "partial",
                "skills_required": ["Secretariat", "Gestion administrative"],
            },
            {"target_roles": ["Assistant administratif"]},
        )

        joined = "\n".join(queries).casefold()
        self.assertIn("assistant administratif bordeaux", joined)
        self.assertIn("remote assistant administratif job board", joined)
        self.assertIn("secretariat jobs board", joined)
        _assert_no_hidden_defaults(self, queries)

    def test_healthcare_profile_differs_from_restaurant_and_admin_profiles(self) -> None:
        """A healthcare profile must produce its own domain-specific seeds."""
        healthcare_queries = build_profile_discovery_queries(
            {
                "onsite_zones": ["Nantes"],
                "country": "FR",
                "remote_level": "none",
                "skills_required": ["Soins infirmiers"],
                "target_sectors": ["Sante"],
            },
            {"target_roles": ["Infirmier"]},
        )
        restaurant_queries = build_profile_discovery_queries(
            {"onsite_zones": ["Nantes"], "country": "FR", "remote_level": "none", "target_sectors": ["Restauration"]},
            {"target_roles": ["Cuisinier"]},
        )

        healthcare_joined = "\n".join(healthcare_queries).casefold()
        restaurant_joined = "\n".join(restaurant_queries).casefold()

        self.assertIn("infirmier nantes", healthcare_joined)
        self.assertIn("cuisinier nantes", restaurant_joined)
        self.assertNotIn("infirmier", restaurant_joined)
        self.assertNotIn("cuisinier", healthcare_joined)
        _assert_no_hidden_defaults(self, healthcare_queries)
        _assert_no_hidden_defaults(self, restaurant_queries)

    def test_explicit_tech_toulouse_profile_allowed_only_when_explicit(self) -> None:
        """Tech/Toulouse vocabulary may appear, but only when the profile names it explicitly."""
        queries = build_profile_discovery_queries(
            {
                "onsite_zones": ["Toulouse"],
                "country": "FR",
                "remote_level": "full",
                "skills_required": ["Python"],
            },
            {"target_roles": ["Backend Developer"]},
        )

        joined = "\n".join(queries).casefold()
        self.assertIn("backend developer toulouse", joined)
        self.assertIn("python jobs board", joined)
        # The terms appear ONLY because the profile itself names them — not as
        # unconditional defaults appended regardless of profile content.
        self.assertNotIn("recrutement tech occitanie", joined)
        self.assertNotIn("job board developpeur france", joined)

    def test_empty_profile_returns_no_queries(self) -> None:
        """A missing/empty profile must block cleanly — no generic tech fallback."""
        queries = build_profile_discovery_queries(None, None)

        self.assertEqual(queries, [])

    def test_profile_with_only_country_signal_does_not_invent_tech_titles(self) -> None:
        """Country-only signal must not invent "developer"/"software engineer" titles."""
        queries = build_profile_discovery_queries({"country": "FR"}, None)

        _assert_no_hidden_defaults(self, queries)


if __name__ == "__main__":
    unittest.main()
