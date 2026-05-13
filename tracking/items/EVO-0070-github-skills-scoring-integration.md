# EVO-0070 — Intégration scoring : signal chevauchement compétences

## Metadata
- Status: DONE
- Phase: 12
- Branch: feature/evo-0070-github-skills-scoring
- Dépend de: EVO-0067
- Related docs: docs/github_skills_integration_report.md
- Commit: 1136ab947c1ff02779a95b588534556b25412473

## Scope

Intégrer les compétences GitHub extraites comme signal de scoring dans le module de qualification des offres :
- Ajouter `_skill_overlap_score(opening, user_skills)` dans `src/app/scoring/scorer.py`
- Le signal compare les compétences requises dans l'offre (extraites ou inférées) avec `github_skills`
- Score additionnel : +0.15 max si overlap élevé, proportionnel à la confiance des skills matchées
- Signal optionnel : si `github_skills` est vide, le score est inchangé (dégradation gracieuse)
- Pas de régression sur les offres sans données GitHub

## Acceptance criteria
- [x] `_skill_overlap_score()` implémenté dans `scorer.py`
- [x] Si `github_skills` est vide → score inchangé (pas d'erreur)
- [x] Tests unitaires couvrant : overlap fort, overlap nul, skills vides
- [x] Aucune régression sur les tests de scoring existants
- [x] `python dev.py validate` passe

## Work log
- 2026-05-14 : Implémentation complète — `_skill_overlap_score()` helper ajouté dans `src/app/scoring/scorer.py` avec `_MAX_SKILL_OVERLAP_BONUS = 0.15`. Signal optionnel (graceful degradation si `user_skills` vide). `score_job_opening()` étendu avec paramètre `user_skills: list[dict] | None = None`. 16 nouveaux tests dans `tests/test_scorer_skill_overlap.py` (9 tests helper + 7 tests intégration). Full suite 2257 tests OK (skipped=2). Commit `1136ab9`, branche `feature/evo-0070-github-skills-scoring`, push OK.
