# EVO-0026 - Envoi automatise de candidatures

## Metadata
- Status: IN PROGRESS
- Phase: 6
- Branch: feature/init-0042-universal-onboarding
- Related docs: docs/evolution/02_target_architecture.md, docs/evolution/04_api_layer.md

## Scope
- Module `src/app/applier/adapters/email.py` : envoi par SMTP
- Module `src/app/applier/adapters/webform.py` : remplissage formulaire web via Crawl4AI
- Module `src/app/applier/adapters/api.py` : API plateformes quand disponible
- Module `src/app/applier/dispatcher.py` : selection du canal optimal par offre
- Module `src/app/applier/queue.py` : file d'envoi avec rate limiting
- Module `src/app/applier/tracker.py` : suivi envoi + mise a jour DB
- Etape pipeline `auto_apply`
- API : `GET/POST /api/v1/machine/*`
- Tests unitaires pour chaque adapter (mock SMTP, mock form)

## Acceptance criteria
- [ ] Au moins un canal d'envoi operationnel (email SMTP)
- [ ] Rate limiting pour eviter le spam
- [ ] Chaque envoi est trace en DB (horodatage, canal, statut)
- [ ] Dispatcher selectionne le meilleur canal disponible
- [ ] Etape integree dans l'autopilot comme step pipeline
- [ ] Tests unitaires passent
- [ ] `python dev.py validate` vert

## Prompt slices
- A: email-channel preflight contract only; select existing draft applications that have enough local DB data to become email drafts; no SMTP, no mutation, no autopilot step.
- B: first bounded email sender with injected transport/mock SMTP, idempotence guard, and DB status/contact tracking.
- C: queue/rate-limit integration and `auto_apply` pipeline step with validation, tracking, commit, and push.

## Prerequis moteur
- **INIT-0098 DONE** : `user_profile` expose maintenant `first_name`, `last_name`, `email`, `phone`, `address`.
- **INIT-0067 DONE** : `applications.cover_letter_body` existe et les lettres generees par EVO-0025 peuvent etre persistees.
- **EVO-0025 DONE** : `src/app/applier/letter_engine.py` existe et la step `candidate_generation` persiste les lettres.
- **INIT-0066 DONE** : pause/resume workflow existe comme controle gracieux avant d'elargir l'autopilot.
- **Encore ouvert** : aucun canal d'envoi SMTP reel, aucun tracking d'envoi, aucune queue/rate-limit et aucune step `auto_apply`.

## Work log
- 2026-05-03 EVO-0026-A DONE:
  - `src/app/applier/adapters/email.py` cree comme contrat de preflight email read-only.
  - `build_email_send_preflight()` retourne un draft email pret a envoyer ou des issues bloquantes explicites.
  - Selection destinataire bornee : `applications.contact_used` si email, sinon `application_targets.contact_email`, sinon `companies.spontaneous_application_email`.
  - Preflight bloque sans mutation si candidature absente, status non draft, lettre manquante, email expediteur manquant, ou destinataire email manquant.
  - Aucun SMTP, aucun effet reseau, aucune integration autopilot dans cette tranche.

## Verification notes
- 2026-05-03 EVO-0026-A:
  - `.\.venv\Scripts\python.exe -m unittest tests.test_applier_email_preflight -v`: 5 tests OK.
  - `.\.venv\Scripts\python.exe dev.py validate`: 2060 tests OK + UI bundle build OK.
