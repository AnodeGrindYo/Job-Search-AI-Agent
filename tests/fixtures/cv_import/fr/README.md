# French CV import fixtures

These PDF fixtures are intentionally versioned to exercise `MarkItDown` conversion on real French-language CV-like documents without relying on live network access during tests.

## Files

- `defense_modele_cv_candidat.pdf`
  - Source: Ministere des Armees / defense.gouv.fr
  - URL: https://www.defense.gouv.fr/sites/default/files/aid/Mod%C3%A8le%20CV-candidat.pdf
  - Purpose: compact French university/engineering CV model.

- `lefrancaisdesaffaires_creer_cv_fictif.pdf`
  - Source: Le francais des affaires
  - URL: https://www.lefrancaisdesaffaires.fr/wp-content/uploads/2025/04/creer-cv-fictif.pdf
  - Purpose: pedagogical material explicitly about creating fictional CV data.

- `immigrer_cv_par_competences_fictif.pdf`
  - Source: immigrer.eu, document authored as an employment guidance PDF
  - URL: https://immigrer.eu/wp-content/uploads/2013/01/Le-CV-pas-comp%C3%A9tences-et-exemple-de-CV1.pdf
  - Purpose: French-language competency-based CV example with a fictional candidate.

- `synthetic_developpeur_backend_fr.pdf`
  - Source: repository-generated synthetic fixture.
  - Purpose: compact, fully fictional French backend developer CV designed for real end-to-end extraction with local LLMs.

## Use constraints

These fixtures are for parser/conversion regression tests only. They must not be used as model training data or as a representative benchmark of real candidates. If the corpus is expanded later, prefer fictional, public-domain, or institutionally published examples over real personal resumes.

## Manual inspection

From the repository root:

```powershell
.\.venv\Scripts\python.exe scripts\inspect_cv_import_fixtures.py
```

Useful options:

```powershell
.\.venv\Scripts\python.exe scripts\inspect_cv_import_fixtures.py --full
.\.venv\Scripts\python.exe scripts\inspect_cv_import_fixtures.py --json
.\.venv\Scripts\python.exe scripts\inspect_cv_import_fixtures.py --import-smoke
.\.venv\Scripts\python.exe scripts\inspect_cv_import_fixtures.py --file tests\fixtures\cv_import\fr\defense_modele_cv_candidat.pdf
```

To call the real local Ollama model and inspect structured extraction:

```powershell
.\.venv\Scripts\python.exe scripts\inspect_cv_import_fixtures.py --real-llm --file tests\fixtures\cv_import\fr\defense_modele_cv_candidat.pdf
```

To run real extraction and then write the extracted fields to a temporary local DB:

```powershell
.\.venv\Scripts\python.exe scripts\inspect_cv_import_fixtures.py --real-llm --real-import --file tests\fixtures\cv_import\fr\defense_modele_cv_candidat.pdf
```

The most reliable real-LLM smoke fixture is:

```powershell
.\.venv\Scripts\python.exe scripts\inspect_cv_import_fixtures.py --real-llm --real-import --model qwen3:8b --file tests\fixtures\cv_import\fr\synthetic_developpeur_backend_fr.pdf
```

This requires a running local Ollama server and the configured model, or pass `--model`.

List installed Ollama models:

```powershell
.\.venv\Scripts\python.exe scripts\inspect_cv_import_fixtures.py --list-models
```
