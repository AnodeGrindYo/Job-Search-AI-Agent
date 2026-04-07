# EVO-0026 — Envoi automatisé de candidatures

## Metadata
- Status: PLANNED
- Phase: 6
- Branch: —
- Related docs: docs/evolution/02_target_architecture.md, docs/evolution/04_api_layer.md

## Scope
- Module `src/app/applier/adapters/email.py` : envoi par SMTP
- Module `src/app/applier/adapters/webform.py` : remplissage formulaire web via Crawl4AI
- Module `src/app/applier/adapters/api.py` : API plateformes quand disponible
- Module `src/app/applier/dispatcher.py` : sélection du canal optimal par offre
- Module `src/app/applier/queue.py` : file d'envoi avec rate limiting
- Module `src/app/applier/tracker.py` : suivi envoi + mise à jour DB
- Étape pipeline `auto_apply`
- API : `GET/POST /api/v1/machine/*`
- Tests unitaires pour chaque adapter (mock SMTP, mock form)

## Acceptance criteria
- [ ] Au moins un canal d'envoi opérationnel (email SMTP)
- [ ] Rate limiting pour éviter le spam
- [ ] Chaque envoi est tracé en DB (horodatage, canal, statut)
- [ ] Dispatcher sélectionne le meilleur canal disponible
- [ ] Étape intégrée dans l'autopilot comme step pipeline
- [ ] Tests unitaires passent
- [ ] `python dev.py validate` vert

## Work log

## Verification notes
