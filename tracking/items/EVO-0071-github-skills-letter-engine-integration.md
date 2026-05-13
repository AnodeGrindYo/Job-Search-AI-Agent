# EVO-0071 - Integration lettre de motivation : contexte repos GitHub

## Metadata
- Status: DONE
- Phase: 12
- Branch: feature/evo-0071-github-skills-letter-engine
- Commit: da81df0
- Depend de: EVO-0067
- Related docs: docs/github_skills_integration_report.md

## Scope

Enrichir le contexte LLM de generation de lettres de motivation avec les repos GitHub de l'utilisateur :
- Modifier `_build_profile_text()` dans `src/app/letter_engine/letter_engine.py`
- Injecter les 3 repos les plus pertinents (stars + topics matchant l'offre) dans le texte de profil
- Format : section "Projets GitHub notables" avec nom, description courte, langage principal
- Optionnel : si `github_repos` est vide, la section est omise (degradation gracieuse)
- Pas de modification du format de prompt ni des tests existants

## Acceptance criteria
- [x] `_build_profile_text()` modifie pour inclure les repos si disponibles
- [x] Si `github_repos` est vide -> section omise, pas d'erreur
- [x] Tests unitaires : avec repos, sans repos, repos filtres par pertinence
- [x] Aucune regression sur les tests de generation de lettre existants
- [x] `python dev.py validate` passe

## Work log
- 2026-05-13 : Implementation `EVO-0071` dans `src/app/applier/letter_engine.py`.
  - Ajout d'une section optionnelle "Projets GitHub notables" dans le contexte utilisateur.
  - Les repos sont lus depuis `github_repos`, limites a 3, classes par correspondance avec le texte d'offre (topics/skills/langage) puis par etoiles.
  - Si aucun repo GitHub n'est disponible, aucune section n'est injectee.
  - Tests ajoutes dans `tests/test_applier_letter_engine.py` : repos absents, repos presents, priorisation par pertinence, limite a 3.
  - Validation ciblee : `.\.venv\Scripts\python.exe -m unittest tests.test_applier_letter_engine -v` - 15 tests OK.
  - Validation ciblee elargie : `.\.venv\Scripts\python.exe -m unittest tests.test_applier_letter_engine tests.test_github_skills_persistence -v` - 25 tests OK.
  - Validation complete : `.\.venv\Scripts\python.exe dev.py validate` - 2261 tests OK (skipped=2) + UI bundle build OK + smoke check OK.
  - Commit implementation : `da81df0`.
