# EVO-0069 — Commandes CLI github-skills

## Metadata
- Status: DONE
- Phase: 12
- Branch: feature/evo-0069-github-skills-cli
- Commit: 1be303e
- Dépend de: EVO-0067
- Related docs: docs/github_skills_integration_report.md

## Scope

Exposer le module GitHub skills via le CLI `fastjobcrawler` :
- `fastjobcrawler github-skills extract [--username USER] [--max-repos N]` : lance l'extraction et affiche la progression
- `fastjobcrawler github-skills show [--format table|json]` : affiche les compétences extraites
- `fastjobcrawler github-skills sync-profile` : synchronise `github_username` vers `user_profile` (lecture depuis `user_data/` si nécessaire)

Les commandes restent thin (délèguent à `miner.py`). Pas de logique métier dans le CLI.

## Acceptance criteria
- [x] Groupe de commandes `github-skills` enregistré dans l'entrypoint CLI
- [x] Les 3 commandes documentées ci-dessus fonctionnent
- [x] `--help` est disponible sur chaque commande
- [x] Aucune sortie debug parasite (`print`, `logging` non contrôlé)
- [x] Tests CLI (au moins smoke tests)
- [x] `python dev.py validate` passe

## Work log
- Implemented `src/app/cli/github_skills.py` — 3 handlers: `handle_github_skills_extract`, `handle_github_skills_show`, `handle_github_skills_sync_profile`
- Registered `github-skills` command group in `src/app/cli/main.py` via `build_parser()`
- Created `tests/test_cli_github_skills.py` — 10 smoke tests, all passing
- `python dev.py validate` → 2241 tests OK (skipped=2), EXIT:0
- Files changed: `src/app/cli/github_skills.py` (new), `src/app/cli/main.py` (modified), `tests/test_cli_github_skills.py` (new)
