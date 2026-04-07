# Rebuild Guide — AI Job Prospecting Agent

Ce dossier contient toute la documentation nécessaire pour reconstruire un agent IA de prospection d'emploi local-first, similaire à FastJobCrawler.

## Contenu

| Document | Description |
|----------|-------------|
| [01_architecture.md](01_architecture.md) | Architecture complète : couches, flux de données, choix techniques |
| [02_roadmap.md](02_roadmap.md) | Plan d'implémentation étape par étape, de zéro au système fonctionnel |
| [03_prompts.md](03_prompts.md) | Catalogue complet des prompts LLM avec explications et bonnes pratiques |
| [04_cv_integration.md](04_cv_integration.md) | Guide d'intégration CV (PDF, DOCX, etc.) via markitdown |
| [05_quickstart.md](05_quickstart.md) | Guide de démarrage rapide : setup, dépendances, premier lancement |

## Prérequis

- Python 3.11+
- Ollama en local avec un modèle 7-8B (Qwen3:8b recommandé)
- SQLite (inclus avec Python)
- Optionnel : compte Google pour la synchronisation Sheets

## Philosophie

- **Local-first** : la base SQLite locale est la source de vérité
- **Heuristiques d'abord, LLM ensuite** : les règles métier déterministes restent dans le code, le LLM enrichit et contextualise
- **Inclusion large avant filtrage** : ratisser large, puis scorer/trier
- **CV comme source de profil** : le profil utilisateur est extrait automatiquement du CV via markitdown
