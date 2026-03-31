import unittest
from app.scoring import normalize_title, normalize_location, infer_remote_type, infer_seniority

class TestNormalizer(unittest.TestCase):
    def test_normalize_title(self):
        self.assertEqual(normalize_title("Développeur Python (H/F)"), "Développeur Python")
        self.assertEqual(normalize_title("Lead Data Engineer H/F"), "Lead Data Engineer")
        self.assertEqual(normalize_title("Senior Backend Developer"), "Senior Backend Developer")

    def test_normalize_location(self):
        self.assertEqual(normalize_location("Toulouse, France"), "Toulouse")
        self.assertEqual(normalize_location("Remote"), "Remote")
        self.assertEqual(normalize_location("Paris"), "Paris")
        self.assertEqual(normalize_location(None), None)

    def test_infer_remote_type(self):
        self.assertEqual(infer_remote_type("Python Developer", "Remote"), "full")
        self.assertEqual(infer_remote_type("Python Developer", "Hybrid, Paris"), "hybrid")
        self.assertEqual(infer_remote_type("Python Developer", "Toulouse"), "onsite")
        self.assertEqual(infer_remote_type("Python Developer", None), None)

    def test_infer_seniority(self):
        self.assertEqual(infer_seniority("Senior Python Developer"), "senior")
        self.assertEqual(infer_seniority("Lead Data Engineer"), "lead")
        self.assertEqual(infer_seniority("Junior Backend Developer"), "junior")
        self.assertEqual(infer_seniority("Python Developer"), None)

if __name__ == "__main__":
    unittest.main()
