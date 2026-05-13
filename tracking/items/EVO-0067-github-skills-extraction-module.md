# EVO-0067 - Module d'extraction competences GitHub

## Metadata
- Status: DONE
- Phase: 12
- Branch: feature/evo-0067-github-skills-extraction
- Commit: f61f334
- Depend de: EVO-0066
- Related docs: docs/github_skills_integration_report.md

## Scope

Porter et adapter le code d'extraction competences des anciens projets vers `src/app/github_skills/` :
- `github_http.py` : client HTTP GitHub (urllib, sans dependances tierces), authentification par token Bearer, rate-limit handling, methodes `get_repos()`, `get_repo_readme()`, `get_repo_languages()`
- `evidence.py` : classes `Evidence` (skill_name, confidence, source, channel) et `SkillIndex` (merge evidence par skill, calcul confidence agregee)
- `rules.py` : taxonomie de ~400 competences techniques organisees par categorie (langages, frameworks, cloud, data, outils)
- `analyzer.py` : 8 canaux d'analyse asynchrones - `languages`, `file_hints`, `py_deps`, `js_deps`, `topics`, `name_desc`, `notebooks`, `readme`. Retourne `SkillIndex`, ne cree pas de fichiers.
- `miner.py` : orchestration - appelle `github_http`, fan-out vers les canaux de `analyzer`, persiste via `persistence.py`. Parametres : `username`, `token`, `max_repos` (defaut 50).

## Acceptance criteria
- [x] `src/app/github_skills/github_http.py` implemente (urllib uniquement)
- [x] `src/app/github_skills/evidence.py` implemente avec merge de confiance
- [x] `src/app/github_skills/rules.py` present avec la taxonomie complete
- [x] `src/app/github_skills/analyzer.py` implemente (8 canaux, async, sans I/O fichier)
- [x] `src/app/github_skills/miner.py` implemente (orchestration complete)
- [x] Tests unitaires pour chaque module (mock HTTP, taxonomie spot-check, analyzer canaux)
- [x] Test d'integration live GitHub opt-in execute avec acces reseau public reel
- [x] `python dev.py validate` passe

## Work log
- 2026-05-13 - Implementation complete. Commit `f61f334` sur `feature/evo-0067-github-skills-extraction`.
  - `github_http.py` : client GitHub API `urllib`, auth Bearer, fallback `/user/repos` vers `/users/{username}/repos`, gestion header rate-limit, repos/languages/tree/readme/file content.
  - `evidence.py` : `Evidence` + `SkillIndex`, deduplication `(skill, repo, source, channel)`, cap par repo et agregation ponderee.
  - `rules.py` : taxonomie portee depuis l'ancien extracteur avec categories, mappings Python/JS, topics, file hints, notebooks, README et co-occurrences.
  - `analyzer.py` : `RepoAnalyzer` async, 8 canaux `languages`, `file_hints`, `py_deps`, `js_deps`, `topics`, `name_desc`, `notebooks`, `readme`, sans I/O fichier.
  - `miner.py` : `PortfolioMiner` avec `username`, `token`, `max_repos`, fan-out concurrent, retour structure et upsert optionnel via `persistence.py`.
  - Tests : `tests/test_github_skills_extraction.py` ajoute (HTTP mocke, taxonomie spot-check, evidence, analyzer, miner + persistance).
  - Validation ciblee : `python -m unittest tests.test_github_skills_extraction tests.test_github_skills_persistence -v` - 17 tests OK.
  - Validation complete : `.\.venv\Scripts\python.exe dev.py validate` - 2222 tests OK + UI bundle build OK + smoke check OK.
- 2026-05-13 - Correctif validation live apres revue. Commit `9f324f7` sur `feature/evo-0067-github-skills-extraction`.
  - `tests/test_github_skills_live.py` ajoute comme test `unittest` opt-in via `FASTJOBCRAWLER_RUN_LIVE_GITHUB_TESTS=1`.
  - Le test live appelle reellement l'API GitHub publique sans token : `get_repos`, `get_repo_languages`, `get_repo_readme`, puis `PortfolioMiner` sur `fastapi/fastapi` avec persistance SQLite temporaire.
  - Validation live : `$env:FASTJOBCRAWLER_RUN_LIVE_GITHUB_TESTS='1'; .\.venv\Scripts\python.exe -m unittest tests.test_github_skills_live -v` - 2 tests OK.
  - Validation skipped par defaut : `.\.venv\Scripts\python.exe -m unittest tests.test_github_skills_live -v` - 2 tests skipped, OK.
