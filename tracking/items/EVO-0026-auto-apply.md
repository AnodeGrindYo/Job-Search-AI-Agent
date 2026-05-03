# EVO-0026 - Envoi automatise de candidatures

## Metadata
- Status: DONE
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
- D: dispatcher/channel close gate; email-only accepted for this phase-6 close, with webform/api adapters explicitly deferred until real bounded adapters are scoped.

## Prerequis moteur
- **INIT-0098 DONE** : `user_profile` expose maintenant `first_name`, `last_name`, `email`, `phone`, `address`.
- **INIT-0067 DONE** : `applications.cover_letter_body` existe et les lettres generees par EVO-0025 peuvent etre persistees.
- **EVO-0025 DONE** : `src/app/applier/letter_engine.py` existe et la step `candidate_generation` persiste les lettres.
- **INIT-0066 DONE** : pause/resume workflow existe comme controle gracieux avant d'elargir l'autopilot.
- **Decision de cloture EVO-0026-D** : le canal email est le seul canal operationnel requis pour fermer EVO-0026. Webform/API et endpoint UI/API d'envoi restent des extensions futures, pas des criteres de cloture de ce slice moteur.

## Work log
- 2026-05-03 EVO-0026-A DONE:
  - `src/app/applier/adapters/email.py` cree comme contrat de preflight email read-only.
  - `build_email_send_preflight()` retourne un draft email pret a envoyer ou des issues bloquantes explicites.
  - Selection destinataire bornee : `applications.contact_used` si email, sinon `application_targets.contact_email`, sinon `companies.spontaneous_application_email`.
  - Preflight bloque sans mutation si candidature absente, status non draft, lettre manquante, email expediteur manquant, ou destinataire email manquant.
  - Aucun SMTP, aucun effet reseau, aucune integration autopilot dans cette tranche.
- 2026-05-03 EVO-0026-B DONE:
  - `application_send_attempts` ajoute comme table de tracking DB append-only pour le canal email.
  - `send_email_application()` envoie une seule candidature via transport injecte, trace succes/echec, et met `applications.status = sent` uniquement apres succes transport.
  - Garde d'idempotence : une tentative email deja `sent` provoque `skipped` et ne rappelle pas le transport.
  - `SmtpEmailTransport` existe comme transport explicite, mais les tests utilisent un transport factice; aucun envoi reseau reel n'a ete lance.
  - Queue, rate-limit, dispatcher, webform/api adapter, autopilot et API d'envoi restent hors scope.
- 2026-05-03 EVO-0026-C DONE:
  - `src/app/applier/queue.py` ajoute une file email bornee selectionnant uniquement les candidatures draft preflight-ready, avec `cover_letter_body`, destinataire email valide, et aucune tentative email deja `sent`.
  - `run_email_auto_apply_queue()` applique une limite par cycle, supporte le dry-run sans mutation, skippe explicitement sans transport SMTP configure, et delegue l'envoi au transport injecte.
  - La step worker `auto_apply` est integree entre `candidate_generation` et `master_tracker_refresh` dans `workflow autopilot` et `workflow run-continuously`.
  - Les commandes workflow exposent `--max-auto-applications` comme budget d'envoi par cycle.
  - Aucun envoi reseau reel n'a ete lance; aucun dispatcher multi-canal, webform/api adapter, ni endpoint UI/API d'envoi n'a ete implemente dans cette tranche.
- 2026-05-03 EVO-0026-D DONE:
  - `src/app/applier/dispatcher.py` ajoute une decision de canal deterministe et explicite.
  - Le dispatcher selectionne `email` uniquement quand le preflight email est pret.
  - Quand aucun canal supporte n'est pret, le dispatcher bloque avec les issues de preflight et expose `webform`/`api` comme canaux differes, sans faux adapter.
  - La queue `auto_apply` passe par le dispatcher avant d'envoyer.
  - Cloture phase 6 acceptee en email-only : aucun webform/API fake, aucun endpoint UI/API d'envoi, aucun envoi SMTP reel lance dans les tests.

## Verification notes
- 2026-05-03 EVO-0026-A:
  - `.\.venv\Scripts\python.exe -m unittest tests.test_applier_email_preflight -v`: 5 tests OK.
  - `.\.venv\Scripts\python.exe dev.py validate`: 2060 tests OK + UI bundle build OK.
- 2026-05-03 EVO-0026-B:
  - `.\.venv\Scripts\python.exe -m unittest tests.test_applier_email_preflight -v`: 9 tests OK.
  - `.\.venv\Scripts\python.exe -m unittest tests.test_workflow_run_ledger.TestSchemaBootstrap -v`: 12 tests OK.
  - `.\.venv\Scripts\python.exe dev.py validate`: 2064 tests OK + UI bundle build OK.
- 2026-05-03 EVO-0026-C:
  - `.\.venv\Scripts\python.exe -m unittest tests.test_applier_auto_apply_queue -v`: 5 tests OK.
  - `.\.venv\Scripts\python.exe -m unittest tests.test_applier_auto_apply_queue tests.test_applier_email_preflight -v`: 14 tests OK.
  - `.\.venv\Scripts\python.exe -m unittest tests.test_workflow_autopilot tests.test_workflow_run_continuously -v`: 74 tests OK.
  - `.\.venv\Scripts\python.exe dev.py validate`: 2071 tests OK + UI bundle build OK.
- 2026-05-03 EVO-0026-D:
  - `.\.venv\Scripts\python.exe -m unittest tests.test_applier_dispatcher tests.test_applier_auto_apply_queue tests.test_applier_email_preflight -v`: 16 tests OK.
  - `.\.venv\Scripts\python.exe dev.py validate`: 2073 tests OK + UI bundle build OK.
