# EVO-0073 — Import CV existant via markitdown

## Metadata
- Status: PLANNED
- Phase: 13
- Branch: feature/evo-0073-cv-import-markitdown
- Depends on: INIT-0098 (user_profile schema avec identité)
- Related docs: docs/github_skills_integration_report.md

## Contexte

Certains utilisateurs disposent déjà d'un CV (PDF, Word, HTML, image). Plutôt que de repartir de zéro via le questionnaire interactif, ils peuvent fournir leur CV existant comme base de pré-remplissage du profil.

Microsoft `markitdown` (https://github.com/microsoft/markitdown) convertit PDF, DOCX, PPTX, HTML, images (avec OCR), CSV, JSON, XML → Markdown. C'est la brique d'extraction de texte.

## Scope

### Dépendance externe
- Ajouter `markitdown` à `requirements.txt`

### Module d'import
- Créer `src/app/profile/cv_importer.py` :
  - `convert_cv_to_markdown(file_path: Path) -> str` — wrapper markitdown
  - `extract_profile_fields(markdown_text: str, llm_fn: Callable) -> dict` — LLM extrait les champs structurés : `first_name`, `last_name`, `email`, `phone`, `address`, `skills` (liste), `work_history` (liste), `education` (liste)
  - `import_cv_to_profile(file_path: Path, connection, llm_fn: Callable) -> ImportResult` — orchestration : conversion → extraction → upsert `user_profile` + skills
- `ImportResult` : dataclass avec `fields_updated: list[str]`, `skills_found: int`, `warnings: list[str]`

### Formats supportés (via markitdown)
- PDF (texte natif et scanné via OCR)
- DOCX / DOC
- HTML
- Images (JPG, PNG) via OCR
- Dégradation gracieuse si format non reconnu : retourner warning sans crash

### Persistance
- Les champs extraits viennent en *upsert* sur `user_profile` — ils n'écrasent pas les données existantes si la colonne est déjà renseignée, sauf si l'utilisateur confirme explicitement
- `skills` extraites alimentent la table `user_skills` (ou la section skills de `user_profile` selon le schéma en place)

### CLI
- Commande `fastjobcrawler profile import-cv <file>` :
  - Affiche les champs extraits en preview
  - Demande confirmation avant d'écrire en DB
  - Option `--force` pour écraser sans confirmation

### API (optionnel dans cet item)
- `POST /api/v1/profile/import-cv` (multipart/form-data)
- Peut être différé à un item suivant si hors scope

## Acceptance criteria
- [ ] `markitdown` installé et importable dans le venv
- [ ] `cv_importer.py` implémenté avec les 3 fonctions principales
- [ ] Tests unitaires : conversion, extraction (mock LLM), import complet (mock LLM + DB in-memory)
- [ ] CLI `fastjobcrawler profile import-cv` fonctionnelle avec preview + confirmation
- [ ] Dégradation gracieuse sur format inconnu (warning, pas crash)
- [ ] `python dev.py validate` passe

## Work log
(en attente d'exécution)
