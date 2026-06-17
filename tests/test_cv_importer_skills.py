from __future__ import annotations

import unittest

from app.profile.cv_importer import _is_plausible_skill, _sanitize_skills


class SanitizeSkillsTests(unittest.TestCase):
    def test_keeps_real_skills_including_dotted_and_symbol_names(self) -> None:
        skills = _sanitize_skills(
            [
                "Python",
                ".NET",
                "C++",
                "C#",
                "Node.js",
                "Machine Learning / Deep Learning",
                "Cloud (Microsoft Azure)",
            ]
        )

        for expected in [
            "Python",
            ".NET",
            "C++",
            "C#",
            "Node.js",
            "Machine Learning / Deep Learning",
            "Cloud (Microsoft Azure)",
        ]:
            self.assertIn(expected, skills)

    def test_rejects_sentence_like_fragments(self) -> None:
        garbage = (
            "Reduction de scripts pour utiliser le modele pre-entraine sur le "
            "cloud pour realiser des predictions a partir de donnees installees"
        )
        skills = _sanitize_skills(["Python", garbage])

        self.assertIn("Python", skills)
        self.assertNotIn(garbage, skills)

    def test_rejects_multi_clause_text(self) -> None:
        self.assertFalse(
            _is_plausible_skill("Analyse des donnees. Mise en place de pipelines")
        )

    def test_strips_trailing_punctuation_and_bullets(self) -> None:
        skills = _sanitize_skills(["- Python.", "SQL;"])

        self.assertIn("Python", skills)
        self.assertIn("SQL", skills)

    def test_deduplicates_and_caps(self) -> None:
        values = [f"Skill{i}" for i in range(200)] + ["Python", "Python"]
        skills = _sanitize_skills(values)

        self.assertLessEqual(len(skills), 80)
        self.assertEqual(len(skills), len(set(skills)))

    def test_non_list_input_is_safe(self) -> None:
        self.assertEqual(_sanitize_skills(None), [])
        self.assertEqual(_sanitize_skills("Python"), [])


if __name__ == "__main__":
    unittest.main()
