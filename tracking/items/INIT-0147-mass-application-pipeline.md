# INIT-0147 - Mass application pipeline — 100+ candidatures en une session

## Metadata
- Status: PLANNED
- Phase: commercial quality / mass automation
- Branch: dev

## Context
L'utilisateur doit pouvoir déclencher une vague de candidatures massives (100+) en
une seule action. Chaque candidature doit être individuellement optimisée, pas une
copie-colle. C'est la promesse centrale du produit.

## Scope
- Pipeline : sélection d'offres → génération parallèle lettre+CV → dry-run preview → envoi batch
- Barre de progression en temps réel dans le demo
- Rate limiting respectueux des sources
- Rapport final : X candidatures envoyées, Y erreurs, Z à revoir manuellement
