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

## Prerequis a traiter avant de commencer ce travail (audit 2026-05-02)

- **Migration schema identite (BLOQUANT)** : la table `user_profile` ne contient pas de champs d'identite (first_name, last_name, email, phone, address). Ces donnees sont dans `user_data/` JSON hors DB. Un envoi automatise SMTP ou remplissage de formulaire web ne peut pas se construire sans que ces champs soient en DB. Cette migration est un prerequis strict avant toute implementation de EVO-0026.
- **INIT-0067 corps lettre (BLOQUANT)** : le corps de lettre n'est pas persiste en DB (confirme par audit 2026-05-02 : `cover_letter_body_not_persisted` dans `src/app/form_filler/mapper.py`). Le dispatcher d'envoi a besoin du contenu reel de la lettre, pas d'un chemin de fichier markdown. Prerequis strict.
- **EVO-0025 complet (BLOQUANT)** : le module `src/app/applier/` est absent du code. EVO-0026 depend de EVO-0025 pour avoir une lettre generee a envoyer.

## Work log

## Verification notes
