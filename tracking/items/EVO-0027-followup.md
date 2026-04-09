# EVO-0027 — Relance automatique + détection réponse

## Metadata
- Status: PLANNED
- Phase: 6
- Branch: —
- Related docs: docs/evolution/02_target_architecture.md, docs/evolution/04_api_layer.md

## Scope
- Module `src/app/followup/scheduler.py` : planification des relances (J+7, J+14, etc.)
- Module `src/app/followup/generator.py` : génération LLM de messages de relance
- Module `src/app/followup/response_detector.py` : détection de réponse (email, plateforme)
- Module `src/app/followup/escalator.py` : notification utilisateur si entretien proposé
- Étape pipeline `follow_up`
- API : `GET/POST /api/v1/followup/*`
- Tests unitaires

## Acceptance criteria
- [ ] Relances planifiées automatiquement après envoi
- [ ] Messages de relance générés par LLM
- [ ] Détection basique de réponse (email)
- [ ] Escalade vers l'utilisateur si entretien proposé
- [ ] Tests unitaires passent
- [ ] `python dev.py validate` vert

## Work log

## Verification notes

## Follow-up notes
- Before claiming application-level follow-up planning from the existing Applications detail surface, treat the `INIT-0067` gap for `POST /api/v1/applications/:id/followup`
