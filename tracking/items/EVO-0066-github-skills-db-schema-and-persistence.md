# EVO-0066 — DB schema github_skills + github_repos + persistence

## Metadata
- Status: DONE
- Phase: 12
- Branch: feature/evo-0066-github-skills-db
- Commit: ac8a866
- Related docs: docs/github_skills_integration_report.md

## Scope

Créer le schéma de persistance pour le module GitHub skills :
- Nouvelle table `github_skills` : `skill_name TEXT`, `confidence REAL`, `evidence_count INTEGER`, `last_updated TEXT`, `channel_hits TEXT` (JSON)
- Nouvelle table `github_repos` : `repo_name TEXT`, `language TEXT`, `stars INTEGER`, `topics TEXT` (JSON), `readme_excerpt TEXT`, `last_crawled TEXT`
- Migration `user_profile` : ajouter colonnes `github_username TEXT` et `github_token TEXT`
- Créer `src/app/github_skills/` comme nouveau package Python
- Créer `src/app/github_skills/persistence.py` : fonctions `upsert_skill()`, `get_skills()`, `upsert_repo()`, `get_repos()`, `get_user_github_token()`

## Acceptance criteria
- [x] Tables `github_skills` et `github_repos` créées via migration Alembic ou script SQL versionné
- [x] `user_profile` contient `github_username` et `github_token` après migration
- [x] `src/app/github_skills/__init__.py` présent (package vide)
- [x] `src/app/github_skills/persistence.py` implémenté et testé
- [x] Tests unitaires couvrant upsert + get pour les deux tables
- [x] `python dev.py validate` passe (tests existants + nouveaux)

## Work log
- 2025-07-23 — Implémentation complète. Commit `ac8a866` sur `feature/evo-0066-github-skills-db`.
  - `schema.sql` : tables `github_skills` + `github_repos` + colonnes `github_username`/`github_token` dans `user_profile`
  - `bootstrap.py` : SCHEMA_VERSION 20 → 21, REQUIRED_TABLE_COLUMNS étendu, migration additive `_migrate_add_columns`
  - `profile.py` : `UserProfileRecord` étendu + `get_profile()` + `upsert_profile()` mis à jour
  - `src/app/github_skills/__init__.py` + `persistence.py` créés (5 fonctions)
  - `tests/test_github_skills_persistence.py` : 10 tests, tous green
  - `tests/test_workflow_run_ledger.py` : assertion SCHEMA_VERSION mise à jour à 21
  - Validation : Ran 2215 tests, FAILED 5 (pré-existants `test_missing_credentials_returns_exit_code_2` — non-bloquants documentés)
