"""Tests for the deterministic job-opening scorer.

Location-based tests use explicit target_locations from a TargetProfile.
Tests without target_locations verify the generic (no-location-assumption) mode.
"""
import unittest
from app.scoring import score_job_opening


class TestScorerStaticMode(unittest.TestCase):
    """Tests for backward-compat static mode (no target_locations/target_roles)."""

    def test_positive_python_no_location(self):
        """Python developer title scores positively even without target locations."""
        score, reasons, rejections = score_job_opening("Python Developer", "")
        self.assertGreaterEqual(score, 0.5)
        self.assertIn("Python developer", reasons)
        self.assertFalse(rejections)

    def test_sales_not_rejected_in_generic_mode(self):
        """In generic mode (no profile) Sales must NOT be rejected by default."""
        score, reasons, rejections = score_job_opening("Sales Manager", "Paris")
        self.assertNotIn("Sales role", rejections)
        self.assertFalse(rejections)

    def test_mixed_signals(self):
        score, reasons, rejections = score_job_opening("Backend Developer", "No remote")
        self.assertLess(score, 0.5)
        self.assertIn("No remote", rejections)
        self.assertIn("Backend", reasons)

    def test_empty(self):
        score, reasons, rejections = score_job_opening("", "")
        self.assertEqual(score, 0.45)
        self.assertFalse(reasons)
        self.assertFalse(rejections)

    def test_full_remote_anywhere_ok(self):
        """Full-remote job anywhere must NOT be rejected."""
        score, reasons, rejections = score_job_opening(
            "Python Developer", "Remote - US",
        )
        self.assertGreaterEqual(score, 0.5)
        self.assertNotIn("Onsite/hybrid outside target area", rejections)

    def test_no_location_rejection_without_profile(self):
        """In generic mode (no target_locations), onsite Paris is NOT rejected."""
        score, reasons, rejections = score_job_opening(
            "Backend Developer", "Paris, France",
        )
        self.assertNotIn("Onsite/hybrid outside target area", rejections)

    def test_no_location_rejection_us_without_profile(self):
        """In generic mode (no target_locations), US onsite is NOT rejected."""
        score, reasons, rejections = score_job_opening(
            "Python Developer", "Phoenix, AZ, US",
        )
        self.assertNotIn("Onsite/hybrid outside target area", rejections)


class TestScorerToulouseProfile(unittest.TestCase):
    """Tests for profile-driven mode with explicit Toulouse target."""

    def test_positive_python_toulouse(self):
        score, reasons, rejections = score_job_opening(
            "Python Developer", "Toulouse",
            target_locations=("toulouse",),
        )
        self.assertGreaterEqual(score, 0.5)
        self.assertIn("Target location match", reasons)
        self.assertFalse(rejections)

    def test_onsite_us_rejected_for_toulouse_profile(self):
        """Onsite US job is rejected when user targets Toulouse."""
        score, reasons, rejections = score_job_opening(
            "Python Developer", "Phoenix, AZ, US",
            target_locations=("toulouse",),
        )
        self.assertLess(score, 0.5)
        self.assertTrue(any(r.startswith("Onsite/hybrid outside target area") for r in rejections))

    def test_onsite_paris_rejected_for_toulouse_profile(self):
        """Onsite Paris job is rejected when user targets Toulouse."""
        score, reasons, rejections = score_job_opening(
            "Backend Developer", "Paris, France",
            target_locations=("toulouse",),
        )
        self.assertLess(score, 0.5)
        self.assertTrue(any(r.startswith("Onsite/hybrid outside target area") for r in rejections))

    def test_toulouse_periphery_ok(self):
        """Labège (Toulouse metro) is NOT rejected for Toulouse-area profile."""
        score, reasons, rejections = score_job_opening(
            "Software Engineer", "Labège, France",
            target_locations=("toulouse",),
        )
        self.assertNotIn("Onsite/hybrid outside target area", rejections)
        self.assertGreaterEqual(score, 0.45)

    def test_onsite_blagnac_ok(self):
        """Blagnac (Toulouse metro) is NOT rejected for Toulouse-area profile."""
        score, reasons, rejections = score_job_opening(
            "Data Engineer", "Blagnac",
            target_locations=("toulouse",),
        )
        self.assertNotIn("Onsite/hybrid outside target area", rejections)

    def test_remote_title_no_location(self):
        """Remote keyword in title with no location should be accepted."""
        score, reasons, rejections = score_job_opening(
            "Remote Python Developer", "",
            target_locations=("toulouse",),
        )
        self.assertNotIn("Onsite/hybrid outside target area", rejections)


class TestScorerProfileDrivenRoles(unittest.TestCase):
    """Tests for profile-driven role scoring (target_roles provided)."""

    def test_target_role_matches(self):
        """A job title matching target_roles scores positively."""
        score, reasons, rejections = score_job_opening(
            "Cuisinier en restaurant gastronomique", "Lyon",
            target_roles=("cuisinier", "chef de cuisine"),
        )
        self.assertGreaterEqual(score, 0.5)
        self.assertIn("cuisinier", reasons)
        self.assertFalse(rejections)

    def test_irrelevant_job_no_target_match(self):
        """Job with no matching target_role gets neutral score, no rejection."""
        score, reasons, rejections = score_job_opening(
            "Ingénieur logiciel senior", "Paris",
            target_roles=("cuisinier", "serveur"),
        )
        self.assertEqual(score, 0.45)
        self.assertFalse(reasons)
        self.assertFalse(rejections)

    def test_static_negative_skipped_with_target_roles(self):
        """Static negative patterns (Sales role, HR role) are NOT applied when
        target_roles is provided — a sales job seeker should not be rejected."""
        score, reasons, rejections = score_job_opening(
            "Commercial terrain - secteur alimentaire", "Lyon",
            target_roles=("commercial", "vendeur"),
        )
        self.assertNotIn("Sales role", rejections)

    def test_healthcare_profile(self):
        score, reasons, rejections = score_job_opening(
            "Aide-soignant(e) en EHPAD", "Bordeaux",
            target_roles=("aide-soignant", "aide soignant"),
            target_locations=("bordeaux",),
        )
        self.assertGreaterEqual(score, 0.5)
        self.assertFalse(rejections)

    def test_admin_assistant_profile(self):
        score, reasons, rejections = score_job_opening(
            "Assistant(e) administratif(ve)", "Paris",
            target_roles=("assistant administratif", "secrétaire"),
            target_locations=("paris",),
        )
        self.assertGreaterEqual(score, 0.5)
        self.assertFalse(rejections)


class TestScorerMultiProfile(unittest.TestCase):
    """Multi-profile regression matrix: no hardcoded Toulouse/tech assumptions."""

    def _assertNotToulouseBiased(self, title: str, location: str, **kwargs):
        """Helper: score WITHOUT target_locations must not reject for location."""
        _, _, rejections = score_job_opening(title, location, **kwargs)
        self.assertFalse(any("outside Toulouse area" in r for r in rejections))
        self.assertNotIn("Onsite/hybrid outside target area", rejections)

    def test_restaurant_worker_paris_not_rejected(self):
        self._assertNotToulouseBiased("Serveur en salle", "Paris 8e")

    def test_administrative_assistant_lyon_not_rejected(self):
        self._assertNotToulouseBiased("Assistante administrative", "Lyon")

    def test_healthcare_marseille_not_rejected(self):
        self._assertNotToulouseBiased("Aide-soignant", "Marseille")

    def test_construction_worker_lille_not_rejected(self):
        self._assertNotToulouseBiased("Maçon - secteur bâtiment", "Lille")

    def test_teacher_grenoble_not_rejected(self):
        self._assertNotToulouseBiased("Professeur des écoles", "Grenoble")

    def test_student_job_bordeaux_not_rejected(self):
        self._assertNotToulouseBiased("Job étudiant - caissier", "Bordeaux")

    def test_career_change_nantes_not_rejected(self):
        self._assertNotToulouseBiased("Reconversion - assistant RH débutant", "Nantes")

    def test_international_remote_profile(self):
        """International remote job not rejected when no target_locations set."""
        _, _, rejections = score_job_opening(
            "Software Engineer", "Berlin, Germany",
        )
        self.assertNotIn("Onsite/hybrid outside target area", rejections)

    def test_legacy_toulouse_tech_explicit_demo_fixture(self):
        """Legacy Toulouse/tech profile works correctly when passed explicitly."""
        score, reasons, rejections = score_job_opening(
            "Python Developer", "Toulouse",
            target_locations=("toulouse",),
            target_roles=("python developer", "backend developer"),
        )
        self.assertGreaterEqual(score, 0.5)
        self.assertFalse(rejections)
        self.assertIn("Target location match", reasons)


if __name__ == "__main__":
    unittest.main()
