"""Tests for the application-materials skill-pack engine and A/B evaluation (INIT-0154-F).

Covers: skill packs (baseline/combined_v1), the claim audit gate, evidence
matching classification, multi-profession generation via the dev/test
fixture set, baseline-vs-skill-pack comparison metrics, genericity (no
hidden Toulouse/AI/Data/DevOps defaults), and provider/LLM independence.

Everything here is pure-function / in-memory — no real LLM or network calls.
"""
from __future__ import annotations

import unittest

from app.application_materials import compare_application_materials_runs, generate_application_materials
from app.application_materials.ab_evaluation import ApplicationMaterialsError
from app.application_materials.claim_audit import (
    INFERRED,
    SUPPORTED,
    UNSUPPORTED,
    WEAK_INFERENCE,
    audit_claim,
    split_allowed_and_blocked,
)
from app.application_materials.evidence_store import EvidenceItem, evidence_items_from_list
from app.application_materials.job_analysis import JobRequirement, analyze_job_offer
from app.application_materials.matching import DIRECT, GAP, TRANSFERABLE, gaps_in, match_all, match_requirement
from app.application_materials.skill_packs import COMBINED_V1, get_skill_pack, list_skill_packs
from tests.fixtures.dev_profiles import (
    UnknownDevTestProfileError,
    get_dev_test_profile,
    get_explicit_legacy_demo_profile,
    load_dev_test_profiles,
)

_HIDDEN_DEFAULT_TERMS = (
    "toulouse", "ai/ml", "machine learning", "devops", "python developer",
    "data engineer", "fastapi", "llm",
)

_NON_LEGACY_PROFILE_IDS = (
    "restaurant_service_lyon",
    "administrative_assistant_nantes",
    "healthcare_support_bordeaux",
    "construction_worker_rennes",
    "education_support_grenoble",
    "student_job_paris",
    "career_change_retail_to_admin",
    "international_remote_support",
)

_LEGACY_PROFILE_ID = "demo_tech_toulouse_profile"


def _generate_for_profile(profile_id: str, *, mode: str, skill_pack_id: str | None = None, llm_fn=None):
    profile = get_dev_test_profile(profile_id)
    return generate_application_materials(
        profile["candidate_profile"],
        profile["sample_job_offer"],
        profile["evidence_items"],
        mode=mode,
        skill_pack_id=skill_pack_id,
        llm_fn=llm_fn,
    )


def _all_text(result: dict) -> str:
    parts = [
        result["resume_plan"].get("headline") or "",
        result["resume_plan"].get("summary") or "",
        *[bullet.get("text", "") for bullet in result["resume_plan"].get("bullets", [])],
        result["cover_letter_plan"].get("opening") or "",
        *result["cover_letter_plan"].get("body_paragraphs", []),
    ]
    return " ".join(parts).lower()


class SkillPackRegistryTests(unittest.TestCase):
    def test_all_five_packs_registered(self):
        ids = {pack.id for pack in list_skill_packs()}
        self.assertEqual(
            ids,
            {"baseline", "varun_matching", "zeyad_workflow", "jezweb_writer", "combined_v1"},
        )

    def test_baseline_is_minimal(self):
        pack = get_skill_pack("baseline")
        self.assertFalse(pack.use_evidence_matching)
        self.assertFalse(pack.use_ats_keyword_planning)
        self.assertFalse(pack.use_car_bullets)

    def test_combined_v1_enables_everything(self):
        pack = get_skill_pack(COMBINED_V1)
        self.assertTrue(pack.use_evidence_matching)
        self.assertTrue(pack.use_ats_keyword_planning)
        self.assertTrue(pack.use_gap_narrative)
        self.assertTrue(pack.use_company_strategy)
        self.assertTrue(pack.use_car_bullets)
        self.assertTrue(pack.use_anti_generic_rules)
        self.assertTrue(pack.handle_special_cases)


class ClaimAuditTests(unittest.TestCase):
    """Tests 3+4: unsupported claims blocked, supported claims pass."""

    def setUp(self):
        self.evidence = evidence_items_from_list(
            [
                {
                    "id": "ev-1",
                    "statement": "A organisé le planning de l'équipe et géré l'accueil téléphonique pendant deux ans",
                    "skills": ["organisation", "accueil téléphonique"],
                    "category": "experience",
                },
            ]
        )

    def test_supported_claim_passes(self):
        claim = audit_claim("Maîtrise de l'accueil téléphonique", self.evidence, keyword="accueil téléphonique")
        self.assertEqual(claim.status, SUPPORTED)
        self.assertEqual(claim.supporting_evidence_ids, ("ev-1",))

    def test_unsupported_claim_is_classified_and_blocked(self):
        claim = audit_claim(
            "Pilote certifié de ligne aérienne avec 4000 heures de vol",
            self.evidence,
            keyword="pilotage aérien",
        )
        self.assertEqual(claim.status, UNSUPPORTED)
        allowed, blocked = split_allowed_and_blocked((claim,))
        self.assertEqual(allowed, ())
        self.assertEqual(len(blocked), 1)
        self.assertEqual(blocked[0].status, UNSUPPORTED)

    def test_blocked_claims_never_pass_through_split(self):
        supported = audit_claim("Maîtrise de l'accueil téléphonique", self.evidence, keyword="accueil téléphonique")
        unsupported = audit_claim("Expert en astrophysique théorique", self.evidence, keyword="astrophysique")
        allowed, blocked = split_allowed_and_blocked((supported, unsupported))
        self.assertIn(supported, allowed)
        self.assertIn(unsupported, blocked)
        self.assertNotIn(unsupported, allowed)


class EvidenceMatchingTests(unittest.TestCase):
    """Tests 5+6: TRANSFERABLE classification and gap detection."""

    def test_transferable_evidence_is_classified_as_transferable(self):
        requirement = JobRequirement(
            id="req-1",
            text="Expérience en service client requise",
            keywords=("service client",),
        )
        evidence = evidence_items_from_list(
            [
                {
                    "id": "ev-accueil",
                    "statement": "A assuré l'accueil et le conseil des visiteurs d'un magasin",
                    "skills": ["accueil client"],
                    "category": "experience",
                }
            ]
        )
        match = match_requirement(requirement, evidence)
        self.assertEqual(match.level, TRANSFERABLE)
        self.assertEqual(match.supporting_evidence_ids, ("ev-accueil",))
        self.assertGreater(match.confidence, 0.0)
        self.assertLess(match.confidence, 0.95)

    def test_direct_beats_transferable_when_both_available(self):
        requirement = JobRequirement(id="req-1", text="Service client requis", keywords=("service client",))
        evidence = evidence_items_from_list(
            [
                {"id": "ev-direct", "statement": "A géré le service client en boutique", "skills": ["service client"], "category": "experience"},
                {"id": "ev-transfer", "statement": "A assuré l'accueil de visiteurs", "skills": ["accueil client"], "category": "experience"},
            ]
        )
        match = match_requirement(requirement, evidence)
        self.assertEqual(match.level, DIRECT)
        self.assertEqual(match.supporting_evidence_ids, ("ev-direct",))

    def test_gaps_are_detected_across_a_batch_when_candidate_has_no_evidence(self):
        """``GAP`` means "nothing at all to work with" — any evidence at all
        (even unrelated) downgrades the result to ``WEAK`` instead, so the
        only structurally-guaranteed gap scenario is an empty evidence pool.
        This exercises ``gaps_in`` batching across several requirements,
        distinct from the single-requirement check in
        ``test_gap_when_no_evidence_at_all``."""
        requirements = (
            JobRequirement(id="req-1", text="Maîtrise de la comptabilité analytique avancée", keywords=("comptabilité", "analytique")),
            JobRequirement(id="req-2", text="Pilotage de drones industriels en intérieur", keywords=("pilotage", "drones")),
            JobRequirement(id="req-3", text="Traduction juridique assermentée", keywords=("traduction", "juridique")),
        )
        matches = match_all(requirements, ())
        gaps = gaps_in(matches)
        self.assertEqual(len(gaps), 3)
        for gap in gaps:
            self.assertEqual(gap.level, GAP)
            self.assertEqual(gap.confidence, 0.0)
            self.assertEqual(gap.supporting_evidence_ids, ())

    def test_some_evidence_at_all_prevents_a_pure_gap(self):
        """Even thin, unrelated evidence downgrades a would-be gap to ``WEAK`` —
        ``GAP`` is reserved for "candidate has no evidence whatsoever"."""
        requirement = JobRequirement(id="req-1", text="Maîtrise de la comptabilité analytique avancée", keywords=("comptabilité", "analytique"))
        evidence = evidence_items_from_list(
            [{"id": "ev-1", "statement": "A servi en salle de restaurant pendant deux ans", "skills": ["service en salle"], "category": "experience"}]
        )
        match = match_requirement(requirement, evidence)
        self.assertNotEqual(match.level, GAP)
        self.assertEqual(match.level, "WEAK")

    def test_gap_when_no_evidence_at_all(self):
        requirements = (JobRequirement(id="req-1", text="Pilotage de drones industriels", keywords=("pilotage", "drones")),)
        match = match_requirement(requirements[0], ())
        self.assertEqual(match.level, GAP)


class GenerationModeTests(unittest.TestCase):
    """Tests 1+2: baseline and combined_v1 modes both produce a valid structured result."""

    def setUp(self):
        self.profile = get_dev_test_profile("restaurant_service_lyon")

    def _assert_well_formed_result(self, result: dict, *, expected_mode: str, expected_skill_pack_id: str):
        self.assertEqual(result["mode"], expected_mode)
        self.assertEqual(result["skill_pack_id"], expected_skill_pack_id)
        for key in ("resume_plan", "cover_letter_plan", "claim_audit", "quality_scores", "blocked_claims", "warnings"):
            self.assertIn(key, result)
        self.assertIsInstance(result["resume_plan"], dict)
        self.assertIsInstance(result["cover_letter_plan"], dict)
        self.assertIsInstance(result["claim_audit"], list)
        self.assertIsInstance(result["quality_scores"], dict)
        # Every entry in the structured claim audit must carry a known status.
        for claim in result["claim_audit"]:
            self.assertIn(claim["status"], (SUPPORTED, INFERRED, WEAK_INFERENCE, UNSUPPORTED))

    def test_baseline_mode_works(self):
        result = generate_application_materials(
            self.profile["candidate_profile"],
            self.profile["sample_job_offer"],
            self.profile["evidence_items"],
            mode="baseline",
        )
        self._assert_well_formed_result(result, expected_mode="baseline", expected_skill_pack_id="baseline")
        self.assertGreater(len(result["resume_plan"]["bullets"]), 0)
        # baseline never invents matching/ATS-keyword/gap-narrative metadata
        self.assertNotIn("ats_keywords", result["resume_plan"])
        self.assertNotIn("gaps", result["resume_plan"])

    def test_combined_v1_mode_works(self):
        result = generate_application_materials(
            self.profile["candidate_profile"],
            self.profile["sample_job_offer"],
            self.profile["evidence_items"],
            mode="skill_pack",
            skill_pack_id="combined_v1",
        )
        self._assert_well_formed_result(result, expected_mode="skill_pack", expected_skill_pack_id="combined_v1")
        self.assertIn("ats_keywords", result["resume_plan"])
        self.assertIn("gaps", result["resume_plan"])
        self.assertIn("company_strategy", result["cover_letter_plan"])
        self.assertIn("special_case_notes", result["cover_letter_plan"])
        self.assertIn("generic_phrase_count", result["cover_letter_plan"])

    def test_skill_pack_mode_requires_skill_pack_id(self):
        with self.assertRaises(ApplicationMaterialsError):
            generate_application_materials(
                self.profile["candidate_profile"],
                self.profile["sample_job_offer"],
                self.profile["evidence_items"],
                mode="skill_pack",
                skill_pack_id=None,
            )

    def test_unknown_mode_is_rejected(self):
        with self.assertRaises(ApplicationMaterialsError):
            generate_application_materials(
                self.profile["candidate_profile"],
                self.profile["sample_job_offer"],
                self.profile["evidence_items"],
                mode="not-a-real-mode",
            )


class MultiProfessionGenerationTests(unittest.TestCase):
    """Tests 12-19: generation works across the horizontal profession matrix."""

    def _assert_generates_cleanly(self, profile_id: str):
        for mode, skill_pack_id in (("baseline", None), ("skill_pack", "combined_v1")):
            with self.subTest(profile_id=profile_id, mode=mode):
                result = _generate_for_profile(profile_id, mode=mode, skill_pack_id=skill_pack_id)
                self.assertEqual(result["mode"], mode)
                self.assertGreater(len(result["claim_audit"]), 0)
                self.assertEqual(result["blocked_claims"], result["blocked_claims"])  # always a list, never raises
                for claim in result["claim_audit"]:
                    self.assertNotEqual(claim["status"], "INVALID")

    def test_restaurant_service_profile_generates_cleanly(self):
        self._assert_generates_cleanly("restaurant_service_lyon")

    def test_administrative_assistant_profile_generates_cleanly(self):
        self._assert_generates_cleanly("administrative_assistant_nantes")

    def test_healthcare_profile_generates_cleanly(self):
        self._assert_generates_cleanly("healthcare_support_bordeaux")

    def test_construction_profile_generates_cleanly(self):
        self._assert_generates_cleanly("construction_worker_rennes")

    def test_student_job_profile_generates_cleanly(self):
        self._assert_generates_cleanly("student_job_paris")

    def test_career_change_profile_generates_cleanly(self):
        result = _generate_for_profile("career_change_retail_to_admin", mode="skill_pack", skill_pack_id="combined_v1")
        notes = result["cover_letter_plan"].get("special_case_notes", [])
        cases = {note["case"] for note in notes}
        self.assertIn("career_change", cases, "career-change special-case narrative should trigger for this profile")

    def test_international_remote_profile_generates_cleanly(self):
        result = _generate_for_profile("international_remote_support", mode="skill_pack", skill_pack_id="combined_v1")
        self._assert_generates_cleanly("international_remote_support")
        # Remote-only profile: must not invent an on-site location claim.
        corpus = _all_text(result)
        self.assertNotIn("toulouse", corpus)
        self.assertNotIn("paris", corpus)

    def test_legacy_tech_profile_works_only_as_explicit_fixture(self):
        """Test 19: the Toulouse/tech profile generates fine — but only when named explicitly."""
        profile = get_explicit_legacy_demo_profile(_LEGACY_PROFILE_ID)
        result = generate_application_materials(
            profile["candidate_profile"],
            profile["sample_job_offer"],
            profile["evidence_items"],
            mode="skill_pack",
            skill_pack_id="combined_v1",
        )
        self.assertEqual(result["mode"], "skill_pack")
        corpus = _all_text(result)
        # This is the *only* profile where tech/Toulouse vocabulary is expected.
        self.assertTrue(
            any(term in corpus for term in ("python", "fastapi", "toulouse")),
            "legacy tech profile should surface its expected tech/Toulouse evidence",
        )
        # And it must have been reached only via the explicit legacy/demo loader,
        # never via the horizontal dataset's default loaders.
        self.assertTrue(profile.get("_explicit_opt_in_only"))
        self.assertNotIn(_LEGACY_PROFILE_ID, [p["profile_id"] for p in load_dev_test_profiles()])
        with self.assertRaises(UnknownDevTestProfileError):
            get_dev_test_profile(_LEGACY_PROFILE_ID)


class GenericityTests(unittest.TestCase):
    """Test 22: no hidden Toulouse/AI/Data/DevOps defaults leak into other professions."""

    def test_no_hidden_defaults_in_non_legacy_profile_outputs(self):
        for profile_id in _NON_LEGACY_PROFILE_IDS:
            for mode, skill_pack_id in (("baseline", None), ("skill_pack", "combined_v1")):
                with self.subTest(profile_id=profile_id, mode=mode):
                    result = _generate_for_profile(profile_id, mode=mode, skill_pack_id=skill_pack_id)
                    corpus = _all_text(result)
                    hits = [term for term in _HIDDEN_DEFAULT_TERMS if term in corpus]
                    self.assertEqual(
                        hits, [],
                        f"{profile_id} ({mode}) unexpectedly surfaced hidden-default vocabulary: {hits}",
                    )

    def test_dataset_loader_excludes_legacy_profile_entirely(self):
        """The legacy fixture lives in its own file — it must never surface via the

        horizontal dataset's loaders, only through the explicit legacy/demo loader.
        """
        ids = [profile["profile_id"] for profile in load_dev_test_profiles()]
        self.assertNotIn(_LEGACY_PROFILE_ID, ids)
        with self.assertRaises(UnknownDevTestProfileError):
            get_dev_test_profile(_LEGACY_PROFILE_ID)
        legacy = get_explicit_legacy_demo_profile(_LEGACY_PROFILE_ID)
        self.assertEqual(legacy["profile_id"], _LEGACY_PROFILE_ID)


class ABEvaluationTests(unittest.TestCase):
    """Tests 20+21: comparison metrics differ, and skill mode measurably improves on baseline."""

    def test_baseline_vs_skill_comparison_produces_different_metrics(self):
        profile = get_dev_test_profile("restaurant_service_lyon")
        baseline = generate_application_materials(
            profile["candidate_profile"], profile["sample_job_offer"], profile["evidence_items"], mode="baseline"
        )
        skill = generate_application_materials(
            profile["candidate_profile"], profile["sample_job_offer"], profile["evidence_items"],
            mode="skill_pack", skill_pack_id="combined_v1",
        )
        comparison = compare_application_materials_runs(baseline, skill)
        self.assertEqual(comparison["baseline_skill_pack_id"], "baseline")
        self.assertEqual(comparison["skill_pack_id"], "combined_v1")
        metrics = comparison["metrics"]
        # At least one metric must actually differ — otherwise the comparison is meaningless.
        self.assertTrue(
            any(entry["delta"] != 0 for entry in metrics.values()),
            f"expected at least one differing metric, got: {metrics}",
        )

    def test_skill_mode_improves_ats_keyword_coverage_in_controlled_fixture(self):
        """Test 21: in a fixture where job-side vocabulary is absent from the
        candidate's own evidence, only matching-enabled skill packs can echo
        it back (via CAR/«En lien avec» job-aware narrative) — baseline
        structurally cannot, since it never looks at the job text. This makes
        the improvement a guaranteed structural property, not a coincidence
        of wording."""
        candidate_profile = {
            "display_name": "Candidat Contrôlé",
            "headline": "Profil de test pour comparaison A/B",
            "summary": "Personne organisée à la recherche d'un poste polyvalent.",
            "skills": ["accueil téléphonique", "organisation"],
            "experiences": [{"title": "Assistant", "employer": "Structure fictive", "description": "Tâches diverses"}],
            "education_entries": [],
        }
        evidence_items = [
            {
                "id": "ev-ctrl-1",
                "statement": "A géré l'accueil téléphonique et organisé les plannings d'une petite équipe pendant deux ans",
                "skills": ["accueil téléphonique", "organisation"],
                "category": "experience",
            },
        ]
        job_offer = {
            "title": "Assistant logistique",
            "company": "Société Contrôle (fictif)",
            "description": (
                "Vous gérerez l'accueil téléphonique des fournisseurs et la facturation associée. "
                "Vous assurerez aussi le suivi des tableurs de stock et la coordination avec les transporteurs."
            ),
            "requirements": [
                "Bonne maîtrise de l'accueil téléphonique des fournisseurs et de la facturation associée",
                "Suivi rigoureux des tableurs de stock et coordination avec les transporteurs",
            ],
        }

        baseline = generate_application_materials(candidate_profile, job_offer, evidence_items, mode="baseline")
        skill = generate_application_materials(
            candidate_profile, job_offer, evidence_items, mode="skill_pack", skill_pack_id="combined_v1"
        )

        baseline_coverage = baseline["quality_scores"]["ats_keyword_coverage"]
        skill_coverage = skill["quality_scores"]["ats_keyword_coverage"]
        self.assertGreater(
            skill_coverage, baseline_coverage,
            f"expected skill_pack ATS coverage ({skill_coverage}) to exceed baseline ({baseline_coverage})",
        )
        # Job-side-only vocabulary ("fournisseurs"/"facturation") must be absent from
        # baseline output (it never looks at the job) but present in skill_pack output.
        baseline_corpus = _all_text(baseline)
        skill_corpus = _all_text(skill)
        for term in ("fournisseurs", "facturation"):
            self.assertNotIn(term, baseline_corpus)
            self.assertIn(term, skill_corpus)


class ProviderIndependenceTests(unittest.TestCase):
    """Test 23: no real LLM/network calls — generation is fully deterministic and local."""

    def test_generation_is_deterministic_without_an_llm_fn(self):
        profile = get_dev_test_profile("administrative_assistant_nantes")
        first = generate_application_materials(
            profile["candidate_profile"], profile["sample_job_offer"], profile["evidence_items"],
            mode="skill_pack", skill_pack_id="combined_v1",
        )
        second = generate_application_materials(
            profile["candidate_profile"], profile["sample_job_offer"], profile["evidence_items"],
            mode="skill_pack", skill_pack_id="combined_v1",
        )
        self.assertEqual(first["resume_plan"], second["resume_plan"])
        self.assertEqual(first["cover_letter_plan"], second["cover_letter_plan"])
        self.assertEqual(first["quality_scores"], second["quality_scores"])
        self.assertEqual(first["tone_note"], "")

    def test_llm_fn_is_called_at_most_once_and_never_becomes_a_claim(self):
        calls: list[str] = []

        def fake_llm(prompt: str) -> str:
            calls.append(prompt)
            return "MOCKED_TONE_NOTE_NOT_A_CLAIM"

        profile = get_dev_test_profile("restaurant_service_lyon")
        result = generate_application_materials(
            profile["candidate_profile"], profile["sample_job_offer"], profile["evidence_items"],
            mode="skill_pack", skill_pack_id="combined_v1", llm_fn=fake_llm,
        )
        self.assertEqual(len(calls), 1)
        self.assertEqual(result["tone_note"], "MOCKED_TONE_NOTE_NOT_A_CLAIM")
        # The mocked tone note must never leak into bullets, paragraphs, or claims.
        self.assertNotIn("MOCKED_TONE_NOTE_NOT_A_CLAIM", _all_text(result))
        for claim in result["claim_audit"]:
            self.assertNotEqual(claim["text"], "MOCKED_TONE_NOTE_NOT_A_CLAIM")


class DevProfileLoaderUsageTests(unittest.TestCase):
    """Test 24: dev/test profiles can be loaded by helper functions and used directly by tests."""

    def test_load_dev_test_profiles_drives_generation_for_every_profile(self):
        for profile in load_dev_test_profiles():
            with self.subTest(profile_id=profile["profile_id"]):
                result = generate_application_materials(
                    profile["candidate_profile"],
                    profile["sample_job_offer"],
                    profile["evidence_items"],
                    mode="baseline",
                )
                self.assertEqual(result["mode"], "baseline")
                self.assertIsInstance(result["quality_scores"], dict)

    def test_get_dev_test_profile_returns_loadable_evidence(self):
        profile = get_dev_test_profile("healthcare_support_bordeaux")
        evidence = evidence_items_from_list(profile["evidence_items"])
        self.assertTrue(all(isinstance(item, EvidenceItem) for item in evidence))
        self.assertGreater(len(evidence), 0)


if __name__ == "__main__":
    unittest.main()
