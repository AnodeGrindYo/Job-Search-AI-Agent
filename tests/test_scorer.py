import unittest
from app.scoring import score_job_opening

class TestScorer(unittest.TestCase):
    def test_positive_python_toulouse(self):
        score, reasons, rejections = score_job_opening("Python Developer", "Toulouse")
        self.assertGreaterEqual(score, 0.5)
        self.assertIn("Python developer", reasons)
        self.assertIn("Toulouse location", reasons)
        self.assertFalse(rejections)

    def test_negative_sales(self):
        score, reasons, rejections = score_job_opening("Sales Manager", "Paris")
        self.assertLess(score, 0.5)
        self.assertIn("Sales role", rejections)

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

    # --- Location relevance tests -----------------------------------------

    def test_onsite_us_rejected(self):
        """Onsite job in a US city must be rejected."""
        score, reasons, rejections = score_job_opening(
            "Python Developer", "Phoenix, AZ, US",
        )
        self.assertLess(score, 0.5)
        self.assertIn("Onsite/hybrid outside Toulouse area", rejections)

    def test_onsite_paris_rejected(self):
        """Onsite job in Paris (not Toulouse area) must be rejected."""
        score, reasons, rejections = score_job_opening(
            "Backend Developer", "Paris, France",
        )
        self.assertLess(score, 0.5)
        self.assertIn("Onsite/hybrid outside Toulouse area", rejections)

    def test_full_remote_anywhere_ok(self):
        """Full-remote job anywhere must NOT be rejected for location."""
        score, reasons, rejections = score_job_opening(
            "Python Developer", "Remote - US",
        )
        self.assertGreaterEqual(score, 0.5)
        self.assertNotIn("Onsite/hybrid outside Toulouse area", rejections)

    def test_toulouse_periphery_ok(self):
        """Onsite job in Toulouse periphery (Labège) must be accepted."""
        score, reasons, rejections = score_job_opening(
            "Software Engineer", "Labège, France",
        )
        self.assertNotIn("Onsite/hybrid outside Toulouse area", rejections)
        self.assertGreaterEqual(score, 0.45)

    def test_onsite_blagnac_ok(self):
        """Onsite job in Blagnac (Toulouse metro) must be accepted."""
        score, reasons, rejections = score_job_opening(
            "Data Engineer", "Blagnac",
        )
        self.assertNotIn("Onsite/hybrid outside Toulouse area", rejections)

    def test_remote_title_no_location(self):
        """Remote keyword in title with no location should be accepted."""
        score, reasons, rejections = score_job_opening(
            "Remote Python Developer", "",
        )
        self.assertNotIn("Onsite/hybrid outside Toulouse area", rejections)

if __name__ == "__main__":
    unittest.main()
