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

## Prerequis a traiter avant de commencer ce travail (audit 2026-05-02)

- **EVO-0026 DONE (BLOQUANT)** : EVO-0027 planifie des relances pour des candidatures qui ont ete envoyees. Si EVO-0026 n'est pas operationnel et ne trace pas les envois en DB, il n'y a rien a relancer. Prerequis strict.
- **EVO-0025 DONE (BLOQUANT)** : les candidatures a relancer doivent exister (generees et persistees par EVO-0025).
- **INIT-0067 API followup (BLOQUANT)** : `POST /api/v1/applications/:id/followup` n'existe pas encore dans le backend. Documenter et implementer avant d'ouvrir EVO-0027.
- **src/app/followup/ absent (CONSTAT)** : ce module est inexistant dans le code a ce jour (confirme audit 2026-05-02 : 0 match grep `followup` dans `src/app/`). EVO-0027 doit le creer from scratch.
- **Infrastructure email reception (a evaluer)** : la detection de reponse email presuppose un acces IMAP ou un webhook entrant. Ce point est a specifier explicitement avant d'ouvrir EVO-0027 (option minimale : polling IMAP, option robuste : webhook).

## Work log

## Verification notes

## Follow-up notes
- Before claiming application-level follow-up planning from the existing Applications detail surface, treat the `INIT-0067` gap for `POST /api/v1/applications/:id/followup`
