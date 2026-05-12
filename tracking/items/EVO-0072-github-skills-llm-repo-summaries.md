# EVO-0072 — Résumés LLM par repo via Ollama (optionnel)

## Metadata
- Status: PLANNED
- Phase: 12
- Branch: feature/evo-0072-github-skills-llm-summaries (à créer)
- Dépend de: EVO-0067
- Related docs: docs/github_skills_integration_report.md
- Note: Item optionnel — valeur élevée si Ollama disponible, skip gracieux sinon

## Scope

Ajouter un canal LLM optionnel dans `analyzer.py` pour générer des résumés de repos via Ollama :
- Nouveau canal `llm_summary` dans `analyzer.py` : appelle Ollama local (`qwen3:latest` ou modèle configuré)
- Prompt : résumer le README du repo en 2-3 phrases, extraire les compétences mentionnées implicitement
- Les skills extraites via LLM enrichissent le `SkillIndex` avec source `llm_summary`
- Canal désactivable via paramètre `use_llm=False` (défaut = False pour ne pas forcer Ollama)
- Dégradation gracieuse si Ollama non disponible (timeout → log warning → retour vide)

## Acceptance criteria
- [ ] Canal `llm_summary` implémenté dans `analyzer.py` (désactivé par défaut)
- [ ] Prompt structuré retournant skills en JSON parseable
- [ ] Timeout configurable (défaut : 10s) avec fallback gracieux
- [ ] Tests unitaires : canal désactivé → inchangé ; canal activé mock Ollama → skills enrichies
- [ ] Aucune régression sur les tests existants quand `use_llm=False`
- [ ] `python dev.py validate` passe

## Work log
(en attente d'exécution)
