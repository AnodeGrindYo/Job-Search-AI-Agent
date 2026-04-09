# EVO-0025 — Génération de candidatures sur mesure

## Metadata
- Status: PLANNED
- Phase: 6
- Branch: —
- Related docs: docs/evolution/00_vision.md, docs/evolution/02_target_architecture.md

## Scope
- Module `src/app/applier/letter_engine.py` : génération LLM de lettre de motivation personnalisée (profil + offre + intelligence entreprise)
- Module `src/app/applier/portfolio.py` : injection automatique du projet FastJobCrawler comme preuve de compétence
- Prompt engineering : le LLM génère une candidature adaptée au contexte (langue, ton, contenu technique)
- Étape pipeline `candidate_generation` (remplace l'ancien `motivation_letters`)
- Tests unitaires avec mock LLM

## Acceptance criteria
- [ ] Lettre générée automatiquement pour chaque offre qualifiée
- [ ] Le projet FastJobCrawler est intégré comme preuve de compétence quand pertinent
- [ ] La lettre est adaptée à la langue de l'offre
- [ ] Tests unitaires passent avec mock LLM
- [ ] `python dev.py validate` vert

## Work log

## Verification notes

## Follow-up notes
- Before claiming persisted editable cover-letter content, treat the `INIT-0067` gap for full letter-body persistence
