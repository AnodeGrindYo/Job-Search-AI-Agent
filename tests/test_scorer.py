import unittest
from app.scoring import score_job_opening

class TestScorer(unittest.TestCase):
    def test_positive_python(self):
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

if __name__ == "__main__":
    unittest.main()
