# EVO-0027 — Relance automatique + détection réponse

## Metadata
- Status: IN PROGRESS (EVO-0027-A DONE)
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
- EVO-0027-A (2026-05-03) : contrat `docs/evolution/14a_evo0027_followup_api_and_email_reception_contract.md` produit
  - POST /api/v1/applications/:id/followup contract verrouillé
  - cadence J+7/J+14/J+21 verrouillée, MAX_FOLLOWUPS=2
  - SCHEMA_VERSION 18 défini (followup_count, last_followup_at, response_detected_at, response_channel, table application_followup_attempts)
  - IMAP polling retenu comme option minimale viable
  - structure module src/app/followup/ verrouillée (scheduler/generator/response_detector/escalator)
  - 4 sous-items EVO-0027-B à D définis

## Verification notes
- EVO-0027-A (2026-05-03) : contrat documentaire uniquement, aucun code produit. Grounded in code inspection :
  - applications.next_followup_at déjà présent en schema — confirmé
  - applications.status='sent' écrit par _mark_application_sent — confirmé
  - application_send_attempts.provider_message_id présent — confirmé (threading match possible)
  - POST /api/v1/applications/:id/followup absent — confirmé gap INIT-0067 non fermé
  - src/app/followup/ absent — confirmé
  - cover_letter_body persisté — confirmé (letter_engine.py)

## Follow-up notes
- EVO-0027-B : migration schema SCHEMA_VERSION 18 + POST /api/v1/applications/:id/followup + scheduler.py + tests
- EVO-0027-C : generator.py LLM Qwen3.5 + tests
- EVO-0027-D : response_detector.py IMAP + escalator.py + config settings + tests
- INIT-0067 API gap fermé dans EVO-0027-B (pas besoin d'item séparé : même scope)
