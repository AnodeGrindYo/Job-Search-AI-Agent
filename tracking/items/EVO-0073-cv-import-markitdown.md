# EVO-0073 - Import CV existant via MarkItDown

## Metadata
- Status: DONE
- Phase: 13
- Branch: feature/evo-0073-cv-import-markitdown
- Depends on: INIT-0098 (user_profile schema avec identite)
- Related docs: docs/github_skills_integration_report.md

## Contexte

Certains utilisateurs disposent deja d'un CV (PDF, Word, HTML, image). Plutot que de repartir de zero via le questionnaire interactif, ils peuvent fournir leur CV existant comme base de pre-remplissage du profil.

Microsoft `markitdown` (https://github.com/microsoft/markitdown) convertit PDF, DOCX, PPTX, HTML, images, CSV, JSON, XML vers Markdown. C'est la brique d'extraction de texte.

## Scope

### Dependance externe
- Ajouter `markitdown` a `requirements.txt` et aux dependances du package.

### Module d'import
- Creer `src/app/profile/cv_importer.py` :
  - `convert_cv_to_markdown(file_path: Path) -> str` - wrapper MarkItDown
  - `extract_profile_fields(markdown_text: str, llm_fn: Callable) -> dict` - LLM extrait les champs structures : `first_name`, `last_name`, `email`, `phone`, `address`, `skills`, `work_history`, `education`
  - `import_cv_to_profile(file_path: Path, connection, llm_fn: Callable) -> ImportResult` - orchestration : conversion -> extraction -> upsert local
- `ImportResult` : dataclass avec `fields_updated: list[str]`, `skills_found: int`, `warnings: list[str]`.

### Formats supportes (via MarkItDown)
- PDF
- DOCX / DOC
- HTML
- Images (JPG, PNG) selon les capacites MarkItDown installees
- Degradation gracieuse si format non reconnu : warning sans crash dans l'orchestrateur.

### Persistance
- Les champs extraits viennent en upsert sur `user_profile` sans ecraser les donnees existantes si la colonne est deja renseignee, sauf `--force`.
- `skills` extraites alimentent les sections skills existantes : `user_profile.skills_required` et `cv_profile.core_skills`.
- Les sections CV extraites alimentent `cv_profile` existant (`headline`, `summary`, `target_roles`, `experiences`, `education_entries`, `languages`, `certifications`, `projects`).
- Aucune nouvelle source de verite externe n'est introduite.

### CLI
- Commande `fastjobcrawler profile import-cv <file>` :
  - Affiche les champs extraits en preview JSON.
  - Demande confirmation avant d'ecrire en DB.
  - Option `--force` pour ecrire sans confirmation et ecraser les valeurs existantes.

### API
- `POST /api/v1/profile/import-cv` est differe hors de cet item.

## Acceptance criteria
- [x] `markitdown` installe et importable dans le venv
- [x] `cv_importer.py` implemente avec les 3 fonctions principales
- [x] Tests unitaires : conversion, extraction (mock LLM), import complet (mock LLM + DB)
- [x] CLI `fastjobcrawler profile import-cv` fonctionnelle avec preview + confirmation
- [x] Degradation gracieuse sur format inconnu (warning, pas crash)
- [x] `python dev.py validate` passe

## Work log
- 2026-05-14 DONE:
  - Dependances ajoutees : `markitdown[all]` dans `pyproject.toml` et `requirements.txt`.
  - Module `src/app/profile/cv_importer.py` ajoute avec conversion MarkItDown, extraction LLM mockable, application DB sans ecrasement par defaut, et warning sur conversion impossible.
  - CLI `fastjobcrawler profile import-cv <file>` ajoute avec preview JSON, confirmation interactive, `--force` pour ecrire sans confirmation et ecraser les valeurs existantes.
  - API HTTP differee.
  - Validation ciblee : `.\.venv\Scripts\python.exe -m unittest tests.test_profile_cv_importer` OK (7 tests).
  - Verification dependance : `.\.venv\Scripts\python.exe -c "from markitdown import MarkItDown; print(MarkItDown.__name__)"` OK.
  - Verification CLI : `.\.venv\Scripts\python.exe -m app.cli.main profile import-cv --help` OK.
  - Validation complete finale : `.\.venv\Scripts\python.exe dev.py validate`.
  - Related commits: c1bee1b.
- 2026-05-14 fixture corpus extension:
  - Added a small French-language PDF fixture corpus under `tests/fixtures/cv_import/fr/` with source provenance.
  - Added MarkItDown-backed integration tests that convert all fixture PDFs through `convert_cv_to_markdown()`.
  - Added an end-to-end import smoke test using an actual fixture PDF, real MarkItDown conversion, mock LLM extraction, and local DB persistence.
  - Related commits: 79a57cd.
- 2026-05-14 manual fixture inspection:
  - Added `scripts/inspect_cv_import_fixtures.py` to inspect the French PDF fixture corpus through real MarkItDown conversion.
  - Supports all fixtures, one `--file`, `--full`, `--json`, `--import-smoke` with deterministic CI-safe LLM stub + temporary local DB, and `--real-llm --real-import` for actual Ollama extraction + temporary DB persistence.
  - Related commits: 7aa681b.
- 2026-05-14 real fixture extraction follow-up:
  - Added a compact synthetic French backend developer PDF fixture for reliable real extraction checks.
  - Added strict CV extraction system prompting for CLI and fixture script Ollama calls.
  - Added `--list-models`, `--real-llm`, and `--real-import` script paths so the fixture corpus can exercise MarkItDown, the local Ollama model, and temporary DB persistence without a deterministic stub.
  - Targeted validation: `.\.venv\Scripts\python.exe -m unittest tests.test_profile_cv_importer tests.test_profile_cv_markitdown_fixtures tests.test_inspect_cv_import_fixtures_script`.
  - Real local check: `.\.venv\Scripts\python.exe scripts\inspect_cv_import_fixtures.py --real-llm --real-import --model qwen3:8b --file tests\fixtures\cv_import\fr\synthetic_developpeur_backend_fr.pdf --chars 500 --timeout 600`.
  - Related commits: pending.
