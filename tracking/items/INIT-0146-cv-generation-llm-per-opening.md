# INIT-0146 - CV generation LLM-driven per opening

## Metadata
- Status: PLANNED
- Phase: commercial quality / candidature excellence
- Branch: dev

## Context
Le CV généré actuellement est déterministe avec des termes ATS hardcodés Python/Cloud/AI.
Pour un vrai taux d'entretien élevé, chaque CV doit être reformulé par le LLM pour
maximiser le match avec CETTE offre spécifique (réordonner les expériences, renforcer
les mots-clés manquants, adapter le ton).

## Scope
- Prompt LLM pour adapter le CV à chaque offre
- Extraction des mots-clés de l'offre et injection dans le CV généré
- Score ATS calculé avant/après pour prouver l'amélioration
