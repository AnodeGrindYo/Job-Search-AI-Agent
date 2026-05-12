# EVO-0070 — Intégration scoring : signal chevauchement compétences

## Metadata
- Status: PLANNED
- Phase: 12
- Branch: feature/evo-0070-github-skills-scoring (à créer)
- Dépend de: EVO-0067
- Related docs: docs/github_skills_integration_report.md

## Scope

Intégrer les compétences GitHub extraites comme signal de scoring dans le module de qualification des offres :
- Ajouter `_skill_overlap_score(opening, user_skills)` dans `src/app/scoring/scorer.py`
- Le signal compare les compétences requises dans l'offre (extraites ou inférées) avec `github_skills`
- Score additionnel : +0.15 max si overlap élevé, proportionnel à la confiance des skills matchées
- Signal optionnel : si `github_skills` est vide, le score est inchangé (dégradation gracieuse)
- Pas de régression sur les offres sans données GitHub

## Acceptance criteria
- [ ] `_skill_overlap_score()` implémenté dans `scorer.py`
- [ ] Si `github_skills` est vide → score inchangé (pas d'erreur)
- [ ] Tests unitaires couvrant : overlap fort, overlap nul, skills vides
- [ ] Aucune régression sur les tests de scoring existants
- [ ] `python dev.py validate` passe

## Work log
(en attente d'exécution)
