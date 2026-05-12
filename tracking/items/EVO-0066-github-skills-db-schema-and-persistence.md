# EVO-0066 — DB schema github_skills + github_repos + persistence

## Metadata
- Status: PLANNED
- Phase: 12
- Branch: feature/evo-0066-github-skills-db (à créer depuis main après merge fix/init-0100)
- Related docs: docs/github_skills_integration_report.md

## Scope

Créer le schéma de persistance pour le module GitHub skills :
- Nouvelle table `github_skills` : `skill_name TEXT`, `confidence REAL`, `evidence_count INTEGER`, `last_updated TEXT`, `channel_hits TEXT` (JSON)
- Nouvelle table `github_repos` : `repo_name TEXT`, `language TEXT`, `stars INTEGER`, `topics TEXT` (JSON), `readme_excerpt TEXT`, `last_crawled TEXT`
- Migration `user_profile` : ajouter colonnes `github_username TEXT` et `github_token TEXT`
- Créer `src/app/github_skills/` comme nouveau package Python
- Créer `src/app/github_skills/persistence.py` : fonctions `upsert_skill()`, `get_skills()`, `upsert_repo()`, `get_repos()`, `get_user_github_token()`

## Acceptance criteria
- [ ] Tables `github_skills` et `github_repos` créées via migration Alembic ou script SQL versionné
- [ ] `user_profile` contient `github_username` et `github_token` après migration
- [ ] `src/app/github_skills/__init__.py` présent (package vide)
- [ ] `src/app/github_skills/persistence.py` implémenté et testé
- [ ] Tests unitaires couvrant upsert + get pour les deux tables
- [ ] `python dev.py validate` passe (tests existants + nouveaux)

## Work log
(en attente d'exécution)
