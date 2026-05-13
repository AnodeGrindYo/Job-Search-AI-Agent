# EVO-0068 — Routes API GitHub skills

## Metadata
- Status: DONE
- Phase: 12
- Branch: feature/evo-0068-github-skills-api
- Dépend de: EVO-0067
- Related docs: docs/github_skills_integration_report.md

## Scope

Exposer le module d'extraction GitHub via l'API FastAPI existante sous `/api/v1/github/` :
- `POST /api/v1/github/extract` : déclenche l'extraction (background task), retourne job_id
- `GET /api/v1/github/skills` : retourne la liste des compétences extraites depuis `github_skills`
- `GET /api/v1/github/repos` : retourne la liste des repos analysés depuis `github_repos`
- `GET /api/v1/github/status` : retourne l'état de la dernière extraction (last_updated, skill_count, repo_count)
- `PUT /api/v1/github/token` : enregistre ou met à jour le token GitHub dans `user_profile`

## Acceptance criteria
- [x] Router `src/app/server/routes/github_skills.py` créé et inclus via le routeur API central
- [x] Les 5 endpoints documentés ci-dessus sont implémentés
- [x] `POST /api/v1/github/extract` lance la tâche en background sans bloquer
- [x] `PUT /api/v1/github/token` stocke le token sans le renvoyer ni le logger
- [x] Tests d'intégration pour chaque endpoint (mock miner)
- [x] `python dev.py validate` passe

## Work log
- 2026-05-13 commit `7f4a5e0` :
  - routeur FastAPI `src/app/server/routes/github_skills.py` ajouté sous `/api/v1/github`
  - endpoints ajoutés : `PUT /token`, `POST /extract`, `GET /skills`, `GET /repos`, `GET /status`
  - extraction lancée dans un thread de fond avec connexion SQLite dédiée
  - sérialisation API des champs JSON `evidence`, `languages`, `topics`, `skills`
  - token GitHub écrit dans `user_profile` sans exposition dans les réponses
  - tests API ajoutés dans `tests/test_server_github_skills.py`
- Validation :
  - `.\.venv\Scripts\python.exe -m unittest tests.test_server_github_skills` : 7 tests OK
  - smoke manuel réseau réel via `POST /api/v1/github/extract` sur `octocat` avec `max_repos=1` : job `succeeded`, DB temporaire avec 1 repo et 2 skills
  - `.\.venv\Scripts\python.exe dev.py test` : 2231 tests OK, 2 skipped
  - `.\.venv\Scripts\python.exe dev.py validate` : 2231 tests OK, 2 skipped + UI bundle build OK + smoke check OK
