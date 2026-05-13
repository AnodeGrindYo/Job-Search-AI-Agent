# EVO-0072 - Resumes LLM par repo via Ollama (optionnel)

## Metadata
- Status: DONE
- Phase: 12
- Branch: feature/evo-0072-github-skills-llm-summaries
- Commit: 249d992
- Depend de: EVO-0067
- Related docs: docs/github_skills_integration_report.md
- Note: Item optionnel - valeur elevee si Ollama disponible, skip gracieux sinon

## Scope

Ajouter un canal LLM optionnel dans `analyzer.py` pour generer des resumes de repos via Ollama :
- Nouveau canal `llm_summary` dans `analyzer.py` : appelle Ollama local (`qwen3:latest` ou modele configure)
- Prompt : resumer le README du repo en 2-3 phrases, extraire les competences mentionnees implicitement
- Les skills extraites via LLM enrichissent le `SkillIndex` avec source `llm_summary`
- Canal desactivable via parametre `use_llm=False` (defaut = False pour ne pas forcer Ollama)
- Degradation gracieuse si Ollama non disponible (timeout -> retour vide, sans crash)

## Acceptance criteria
- [x] Canal `llm_summary` implemente dans `analyzer.py` (desactive par defaut)
- [x] Prompt structure retournant skills en JSON parseable
- [x] Timeout configurable (defaut : 10s) avec fallback gracieux
- [x] Tests unitaires : canal desactive -> inchange ; canal active mock Ollama -> skills enrichies
- [x] Aucune regression sur les tests existants quand `use_llm=False`
- [x] `python dev.py validate` passe

## Work log
- 2026-05-13 : Implementation `EVO-0072` dans `src/app/github_skills/analyzer.py` et `src/app/github_skills/miner.py`.
  - `RepoAnalyzer` accepte `use_llm=False`, `llm_generate_fn`, `llm_model`, `llm_base_url`, et `llm_timeout`.
  - Nouveau canal `llm_summary` optionnel : lit le README, appelle le generateur Ollama injecte ou `app.llm.ollama_client.generate`, parse un JSON structure, conserve seulement les skills connues de `SkillRules.CATEGORIES`.
  - Le resume LLM est expose via `RepoAnalyzer.llm_summary` et persiste dans `github_repos.summary` par `PortfolioMiner`.
  - Fallback gracieux sur erreur Ollama/timeout/JSON invalide : aucun crash, aucun skill ajoute.
  - Tests ajoutes dans `tests/test_github_skills_extraction.py` : canal desactive par defaut, canal active avec Ollama mocke, fallback timeout, persistance du resume par `PortfolioMiner`.
  - Validation ciblee : `.\.venv\Scripts\python.exe -m unittest tests.test_github_skills_extraction -v` - 11 tests OK.
  - Validation ciblee elargie : `.\.venv\Scripts\python.exe -m unittest tests.test_github_skills_extraction tests.test_github_skills_persistence tests.test_server_github_skills tests.test_cli_github_skills -v` - 38 tests OK.
  - Validation complete : `.\.venv\Scripts\python.exe dev.py validate` - 2265 tests OK (skipped=2) + UI bundle build OK + smoke check OK.
  - Commit implementation : `249d992`.
