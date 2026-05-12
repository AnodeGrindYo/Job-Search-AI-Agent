# EVO-0071 — Intégration lettre de motivation : contexte repos GitHub

## Metadata
- Status: PLANNED
- Phase: 12
- Branch: feature/evo-0071-github-skills-letter-engine (à créer)
- Dépend de: EVO-0067
- Related docs: docs/github_skills_integration_report.md

## Scope

Enrichir le contexte LLM de génération de lettres de motivation avec les repos GitHub de l'utilisateur :
- Modifier `_build_profile_text()` dans `src/app/letter_engine/letter_engine.py`
- Injecter les 3 repos les plus pertinents (stars + topics matchant l'offre) dans le texte de profil
- Format : section "Projets GitHub notables" avec nom, description courte, langage principal
- Optionnel : si `github_repos` est vide, la section est omise (dégradation gracieuse)
- Pas de modification du format de prompt ni des tests existants

## Acceptance criteria
- [ ] `_build_profile_text()` modifié pour inclure les repos si disponibles
- [ ] Si `github_repos` est vide → section omise, pas d'erreur
- [ ] Tests unitaires : avec repos, sans repos, repos filtrés par pertinence
- [ ] Aucune régression sur les tests de génération de lettre existants
- [ ] `python dev.py validate` passe

## Work log
(en attente d'exécution)
