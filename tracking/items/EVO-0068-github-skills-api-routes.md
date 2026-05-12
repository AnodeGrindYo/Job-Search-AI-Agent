# EVO-0068 — Routes API GitHub skills

## Metadata
- Status: PLANNED
- Phase: 12
- Branch: feature/evo-0068-github-skills-api (à créer)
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
- [ ] Router `src/app/server/routes/github_skills.py` créé et inclus dans `src/app/server/app.py`
- [ ] Les 5 endpoints documentés ci-dessus sont implémentés
- [ ] `POST /api/v1/github/extract` lance la tâche en background sans bloquer
- [ ] `PUT /api/v1/github/token` stocke le token de façon sécurisée (pas de log)
- [ ] Tests d'intégration pour chaque endpoint (mock miner)
- [ ] `python dev.py validate` passe

## Work log
(en attente d'exécution)
