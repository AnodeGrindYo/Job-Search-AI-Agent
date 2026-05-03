# EVO-0027 — Relance automatique + détection réponse

## Metadata
- Status: DONE (EVO-0027-A DONE, EVO-0027-B DONE, EVO-0027-C DONE, EVO-0027-D DONE, EVO-0027-E DONE)
- Phase: 6
- Branch: feature/init-0042-universal-onboarding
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
- [x] Relances planifiées automatiquement après envoi
- [x] Messages de relance générés par LLM
- [x] Détection basique de réponse (email)
- [x] Escalade vers l'utilisateur si entretien proposé
- [x] Tests unitaires passent
- [x] `python dev.py validate` vert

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
- EVO-0027-B (2026-05-03) : SCHEMA_VERSION 20 + POST /api/v1/applications/:id/followup + scheduler.py + tests
  - SCHEMA_VERSION bumped to 20 (chain: INIT-0098=17, INIT-0067=18, EVO-0026-B=19, EVO-0027-B=20)
  - applications table: followup_count INTEGER DEFAULT 0, last_followup_at TEXT, response_detected_at TEXT, response_channel TEXT
  - new table: application_followup_attempts (id, application_id, followup_number, channel, message_body, status, provider_message_id, attempted_at)
  - src/app/followup/__init__.py + scheduler.py (MAX_FOLLOWUPS=2, FOLLOWUP_INTERVALS_DAYS=[7,14], FollowupCandidate, list_applications_due_for_followup)
  - src/app/server/routes/followup.py: POST /api/v1/applications/{id}/followup (200/404/409)
  - src/app/applier/adapters/email.py: _mark_application_sent sets next_followup_at = datetime(applied_at, '+7 days')
  - persistence: followup_attempts.py (FollowupAttemptRecord, create_followup_attempt, list_followup_attempts_for_application) + updated applications.py + __init__.py
  - tests/test_followup_scheduler.py: 11 tests OK
  - tests/test_followup_api.py: 8 tests OK
  - tests/test_workflow_run_ledger.py: schema version assertion updated to 20
  - commit: dbb89ab — `python dev.py validate`: 2095 tests OK + UI bundle build OK + smoke check OK
- EVO-0027-C (2026-05-03) : generator.py LLM Qwen3.5 + tests
  - prompt de relance structure autour du contexte candidat/offre/entreprise
  - parsing JSON strict avec fallback contrôlé
  - génération via client LLM injectable pour tests unitaires sans appel réseau
  - tests/test_followup_generator.py: 24 tests OK
  - commit: 64c0038 — `python dev.py validate`: 2118 tests OK + UI bundle build OK
- EVO-0027-D (2026-05-03) : response_detector.py IMAP + escalator.py + settings + tests
  - src/app/followup/response_detector.py ajouté : chargement passif `user_data/imap_settings.json`, IMAPS par défaut, matching In-Reply-To/References vers `application_send_attempts.provider_message_id`
  - réponse détectée : application marquée `responded`, `response_detected_at` et `response_channel='email'` renseignés
  - contrainte email respectée : pas de suppression IMAP, uniquement marquage `\Seen` après match
  - src/app/followup/escalator.py ajouté : classification déterministe par mots-clés `interview` / `rejection` / `unknown`, sans ML et sans bruit stdout
  - tests/test_response_detector.py + tests/test_escalator.py: 55 tests OK
  - `python dev.py validate`: 2173 tests OK + UI bundle build OK + smoke check OK
  - commit: 03c9584
- EVO-0027-E (2026-05-03) : wire followup_dispatch + response_detection into autopilot continuous worker
  - src/app/workers/continuous.py : _STEP_NAMES étendu à 14 entrées (followup_dispatch + response_detection ajoutés avant master_tracker_refresh), _CYCLE_STEP_NAMES à 13, CycleBudget.max_followup_dispatches ajouté, _run_step_followup_dispatch + _run_step_response_detection implémentés
  - tests/test_workflow_followup_steps.py créé : 13 tests OK (TestRunStepFollowupDispatch x9, TestRunStepResponseDetection x4)
  - tests/test_workflow_autopilot.py mis à jour : _all_steps_patches() → 14 patches, test_11_steps_recorded_in_ledger → assertEqual(14), test_steps_executed_in_order corrigé avec 2 nouveaux patches
  - tests/test_workflow_run_continuously.py mis à jour : _all_steps_patches() → 14 patches, test_step_functions_called_in_order corrigé, len(steps)==14 en 2 endroits
  - `python dev.py validate`: 2197 tests OK + UI bundle build OK + smoke check OK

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
- EVO-0027-C : generator.py LLM Qwen3.5 + tests — DONE (commit 64c0038, 24 tests, validate 2118 OK)
- EVO-0027-D : response_detector.py IMAP + escalator.py + config settings + tests — DONE (commit 03c9584, 55 targeted tests, validate 2173 OK)
- EVO-0027-E : wire followup_dispatch + response_detection into autopilot cycle (continuous.py) — DONE (13 new tests, validate 2197 OK)
- INIT-0067 API gap fermé dans EVO-0027-B (pas besoin d'item séparé : même scope)
