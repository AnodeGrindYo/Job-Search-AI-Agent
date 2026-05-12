# EVO-0069 — Commandes CLI github-skills

## Metadata
- Status: PLANNED
- Phase: 12
- Branch: feature/evo-0069-github-skills-cli (à créer)
- Dépend de: EVO-0067
- Related docs: docs/github_skills_integration_report.md

## Scope

Exposer le module GitHub skills via le CLI `fastjobcrawler` :
- `fastjobcrawler github-skills extract [--username USER] [--max-repos N]` : lance l'extraction et affiche la progression
- `fastjobcrawler github-skills show [--format table|json]` : affiche les compétences extraites
- `fastjobcrawler github-skills sync-profile` : synchronise `github_username` vers `user_profile` (lecture depuis `user_data/` si nécessaire)

Les commandes restent thin (délèguent à `miner.py`). Pas de logique métier dans le CLI.

## Acceptance criteria
- [ ] Groupe de commandes `github-skills` enregistré dans l'entrypoint CLI
- [ ] Les 3 commandes documentées ci-dessus fonctionnent
- [ ] `--help` est disponible sur chaque commande
- [ ] Aucune sortie debug parasite (`print`, `logging` non contrôlé)
- [ ] Tests CLI (au moins smoke tests)
- [ ] `python dev.py validate` passe

## Work log
(en attente d'exécution)
