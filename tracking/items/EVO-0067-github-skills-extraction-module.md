# EVO-0067 — Module d'extraction compétences GitHub

## Metadata
- Status: PLANNED
- Phase: 12
- Branch: feature/evo-0067-github-skills-extraction (à créer)
- Dépend de: EVO-0066
- Related docs: docs/github_skills_integration_report.md

## Scope

Porter et adapter le code d'extraction compétences des anciens projets vers `src/app/github_skills/` :
- `github_http.py` : client HTTP GitHub (urllib, sans dépendances tierces), authentification par token Bearer, rate-limit handling, méthodes `get_repos()`, `get_repo_readme()`, `get_repo_languages()`
- `evidence.py` : classes `Evidence` (skill_name, confidence, source, channel) et `SkillIndex` (merge evidence par skill, calcul confidence agrégée)
- `rules.py` : taxonomie de ~400 compétences techniques organisées par catégorie (langages, frameworks, cloud, data, outils)
- `analyzer.py` : 8 canaux d'analyse asynchrones — `languages`, `file_hints`, `py_deps`, `js_deps`, `topics`, `name_desc`, `notebooks`, `readme`. Retourne `SkillIndex`, ne crée pas de fichiers.
- `miner.py` : orchestration — appelle `github_http`, fan-out vers les canaux de `analyzer`, persiste via `persistence.py`. Paramètres : `username`, `token`, `max_repos` (défaut 50).

## Acceptance criteria
- [ ] `src/app/github_skills/github_http.py` implémenté (urllib uniquement)
- [ ] `src/app/github_skills/evidence.py` implémenté avec merge de confiance
- [ ] `src/app/github_skills/rules.py` présent avec la taxonomie complète
- [ ] `src/app/github_skills/analyzer.py` implémenté (8 canaux, async, sans I/O fichier)
- [ ] `src/app/github_skills/miner.py` implémenté (orchestration complète)
- [ ] Tests unitaires pour chaque module (mock HTTP, taxonomie spot-check, analyzer canaux)
- [ ] `python dev.py validate` passe

## Work log
(en attente d'exécution)
