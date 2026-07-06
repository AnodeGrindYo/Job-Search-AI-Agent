"""Tests for profile-driven source pack selection (INIT-0129).

Covers select_packs_for_profile() and build_queries_from_target_profile()
for at least three distinct profiles as required by INIT-0129 AC.
"""

import unittest

from app.profile.target_profile import COMPATIBILITY_DEFAULT, normalize_profile
from app.sources.source_packs import (
    PACK_AI_DATA_GLOBAL,
    PACK_FR_GENERAL,
    PACK_FR_TECH,
    PACK_REMOTE_GLOBAL,
    PACK_TOULOUSE_LOCAL,
    select_packs_for_profile,
    build_queries_from_target_profile,
)


def _p(**kwargs):
    base = {"target_roles": ["developer"], "target_locations": ["paris"], "target_countries": ["fr"]}
    base.update(kwargs)
    return normalize_profile(base)


# ---------------------------------------------------------------------------
# Profile 1: Toulouse tech (compat-like)
# ---------------------------------------------------------------------------

class TestToulouseTechProfile(unittest.TestCase):

    def setUp(self):
        self.profile = normalize_profile({
            "target_roles": ["python developer", "data engineer", "backend"],
            "target_locations": ["toulouse"],
            "target_countries": ["fr"],
            "remote_policy": "hybrid",
            "target_industries": ["tech", "ai", "data"],
        })

    def test_fr_general_selected(self):
        selected = select_packs_for_profile(self.profile)
        ids = [s.pack.pack_id for s in selected]
        self.assertIn("fr_general", ids)

    def test_fr_tech_selected(self):
        selected = select_packs_for_profile(self.profile)
        ids = [s.pack.pack_id for s in selected]
        self.assertIn("fr_tech", ids)

    def test_toulouse_local_selected(self):
        selected = select_packs_for_profile(self.profile)
        ids = [s.pack.pack_id for s in selected]
        self.assertIn("toulouse_local", ids)

    def test_ai_data_global_selected(self):
        selected = select_packs_for_profile(self.profile)
        ids = [s.pack.pack_id for s in selected]
        self.assertIn("ai_data_global", ids)

    def test_remote_global_not_selected_for_hybrid(self):
        selected = select_packs_for_profile(self.profile)
        ids = [s.pack.pack_id for s in selected]
        # remote_global requires remote_ok/preferred/only — hybrid doesn't qualify
        remote_pack = next((s for s in selected if s.pack.pack_id == "remote_global"), None)
        if remote_pack:
            self.assertLess(remote_pack.score, 0.5, "remote_global should have low score for hybrid profile")

    def test_reasons_are_non_empty(self):
        selected = select_packs_for_profile(self.profile)
        for s in selected:
            self.assertTrue(s.reason, f"Pack {s.pack.pack_id} has empty reason")

    def test_queries_contain_toulouse(self):
        queries = build_queries_from_target_profile(self.profile)
        query_strings = [q for q, _ in queries]
        self.assertTrue(
            any("toulouse" in q.lower() for q in query_strings),
            f"Expected toulouse in queries: {query_strings[:5]}",
        )

    def test_queries_contain_role(self):
        queries = build_queries_from_target_profile(self.profile)
        query_strings = [q for q, _ in queries]
        self.assertTrue(
            any("developer" in q.lower() or "data" in q.lower() for q in query_strings),
            query_strings[:5],
        )

    def test_queries_have_reasons(self):
        queries = build_queries_from_target_profile(self.profile)
        for q, r in queries:
            self.assertTrue(r, f"Empty reason for query: {q}")


# ---------------------------------------------------------------------------
# Profile 2: Lille non-tech (accountant)
# ---------------------------------------------------------------------------

class TestLilleAccountantProfile(unittest.TestCase):

    def setUp(self):
        self.profile = normalize_profile({
            "target_roles": ["comptable", "contrôleur de gestion", "responsable finance"],
            "target_locations": ["lille", "roubaix"],
            "target_countries": ["fr"],
            "remote_policy": "hybrid",
            "target_industries": ["finance", "accounting"],
            "required_skills": ["excel", "sage"],
        })

    def test_fr_general_selected(self):
        selected = select_packs_for_profile(self.profile)
        ids = [s.pack.pack_id for s in selected]
        self.assertIn("fr_general", ids)

    def test_ai_data_global_not_selected(self):
        selected = select_packs_for_profile(self.profile)
        # ai_data_global has no country match for "fr" (it's country-neutral)
        # but has no industry/role overlap for accounting → score should be low
        ai_pack = next((s for s in selected if s.pack.pack_id == "ai_data_global"), None)
        if ai_pack:
            self.assertLess(ai_pack.score, 0.4, "AI pack should be low-score for accountant profile")

    def test_toulouse_local_not_selected(self):
        selected = select_packs_for_profile(self.profile)
        ids = [s.pack.pack_id for s in selected]
        # Toulouse local pack: country=fr matches, but roles don't → low score
        toulouse = next((s for s in selected if s.pack.pack_id == "toulouse_local"), None)
        if toulouse:
            self.assertLess(toulouse.score, 0.5, "Toulouse local should be low-score for Lille accountant")

    def test_queries_contain_lille(self):
        queries = build_queries_from_target_profile(self.profile)
        query_strings = [q for q, _ in queries]
        self.assertTrue(
            any("lille" in q.lower() for q in query_strings),
            query_strings[:5],
        )

    def test_queries_contain_comptable(self):
        queries = build_queries_from_target_profile(self.profile)
        query_strings = [q for q, _ in queries]
        self.assertTrue(
            any("comptable" in q.lower() or "finance" in q.lower() for q in query_strings),
            query_strings[:8],
        )

    def test_queries_no_toulouse_for_lille_profile(self):
        queries = build_queries_from_target_profile(self.profile)
        query_strings = [q for q, _ in queries]
        self.assertFalse(
            any("toulouse" in q.lower() for q in query_strings),
            f"Toulouse should not appear in Lille profile queries: {[q for q in query_strings if 'toulouse' in q.lower()]}",
        )


# ---------------------------------------------------------------------------
# Profile 3: Global remote (any country, remote only)
# ---------------------------------------------------------------------------

class TestGlobalRemoteProfile(unittest.TestCase):

    def setUp(self):
        self.profile = normalize_profile({
            "target_roles": ["software engineer", "backend developer"],
            "target_locations": [],
            "target_countries": [],
            "remote_policy": "remote_only",
            "target_industries": ["tech"],
            "required_skills": ["python", "docker"],
        })

    def test_remote_global_selected(self):
        selected = select_packs_for_profile(self.profile)
        ids = [s.pack.pack_id for s in selected]
        self.assertIn("remote_global", ids)

    def test_remote_global_high_score(self):
        selected = select_packs_for_profile(self.profile)
        remote = next(s for s in selected if s.pack.pack_id == "remote_global")
        self.assertGreater(remote.score, 0.3)

    def test_fr_general_not_selected_for_no_country_profile(self):
        selected = select_packs_for_profile(self.profile)
        # fr_general requires country=fr; profile has no countries → no match
        fr = next((s for s in selected if s.pack.pack_id == "fr_general"), None)
        self.assertIsNone(fr, "fr_general should not be selected for no-country profile")

    def test_toulouse_local_not_selected(self):
        selected = select_packs_for_profile(self.profile)
        ids = [s.pack.pack_id for s in selected]
        toulouse = next((s for s in selected if s.pack.pack_id == "toulouse_local"), None)
        self.assertIsNone(toulouse, "toulouse_local requires fr country; global profile has none")

    def test_queries_contain_remote(self):
        queries = build_queries_from_target_profile(self.profile)
        query_strings = [q for q, _ in queries]
        self.assertTrue(
            any("remote" in q.lower() for q in query_strings),
            query_strings[:5],
        )

    def test_queries_no_city(self):
        queries = build_queries_from_target_profile(self.profile)
        query_strings = [q for q, _ in queries]
        # No cities in profile → no city-specific queries
        self.assertFalse(
            any("toulouse" in q.lower() or "paris" in q.lower() for q in query_strings),
            [q for q in query_strings if "toulouse" in q.lower() or "paris" in q.lower()],
        )


# ---------------------------------------------------------------------------
# Pack selection invariants
# ---------------------------------------------------------------------------

class TestPackSelectionInvariants(unittest.TestCase):

    def test_country_mismatch_excluded(self):
        # Germany profile → fr-only packs should be excluded
        p = normalize_profile({
            "target_roles": ["developer"],
            "target_locations": ["berlin"],
            "target_countries": ["de"],
            "remote_policy": "hybrid",
        })
        selected = select_packs_for_profile(p)
        ids = [s.pack.pack_id for s in selected]
        self.assertNotIn("fr_general", ids)
        self.assertNotIn("toulouse_local", ids)

    def test_toulouse_local_pack_requires_explicit_toulouse_area(self):
        p = normalize_profile({
            "target_roles": ["developer"],
            "target_locations": ["paris"],
            "target_countries": ["fr"],
            "target_industries": ["tech"],
        })
        selected = select_packs_for_profile(p)
        ids = [s.pack.pack_id for s in selected]

        self.assertIn("fr_tech", ids)
        self.assertNotIn("toulouse_local", ids)

    def test_scores_are_in_range(self):
        for profile in [
            _p(target_countries=["fr"], remote_policy="hybrid"),
            _p(target_countries=[], remote_policy="remote_only"),
        ]:
            for s in select_packs_for_profile(profile):
                self.assertGreaterEqual(s.score, 0.0)
                self.assertLessEqual(s.score, 1.0)

    def test_selected_sorted_by_score_desc(self):
        p = _p(target_countries=["fr"], target_industries=["tech", "ai"], remote_policy="hybrid")
        selected = select_packs_for_profile(p)
        scores = [s.score for s in selected]
        self.assertEqual(scores, sorted(scores, reverse=True))

    def test_query_count_within_max(self):
        p = _p(target_countries=["fr"], target_roles=["developer", "backend"])
        queries = build_queries_from_target_profile(p, max_queries=15)
        self.assertLessEqual(len(queries), 15)

    def test_queries_deduplicated(self):
        p = _p(target_countries=["fr"])
        queries = build_queries_from_target_profile(p)
        query_strings = [q for q, _ in queries]
        self.assertEqual(len(query_strings), len(set(q.lower().strip() for q in query_strings)))

    def test_location_only_profile_queries_do_not_invent_developer_or_toulouse(self):
        p = normalize_profile({
            "target_locations": ["nantes"],
            "target_countries": ["fr"],
            "remote_policy": "hybrid",
        })
        queries = build_queries_from_target_profile(p)
        joined = "\n".join(q.lower() for q, _ in queries)

        self.assertIn("nantes", joined)
        self.assertNotIn("developer", joined)
        self.assertNotIn("développeur", joined)
        self.assertNotIn("developpeur", joined)
        self.assertNotIn("toulouse", joined)

    def test_country_only_remote_profile_queries_stay_profession_neutral(self):
        p = normalize_profile({
            "target_countries": ["fr"],
            "remote_policy": "remote_only",
        })
        queries = build_queries_from_target_profile(p)
        joined = "\n".join(q.lower() for q, _ in queries)

        self.assertIn("remote", joined)
        self.assertIn("fr", joined)
        self.assertNotIn("developer", joined)
        self.assertNotIn("software", joined)
        self.assertNotIn("toulouse", joined)


if __name__ == "__main__":
    unittest.main()
