# EVO-0025 — Génération de candidatures sur mesure

## Metadata
- Status: DONE
- Phase: 6
- Branch: feature/init-0042-universal-onboarding
- Related docs: docs/evolution/00_vision.md, docs/evolution/02_target_architecture.md

## Scope
- Module `src/app/applier/letter_engine.py` : génération LLM de lettre de motivation personnalisée (profil + offre + intelligence entreprise)
- Module `src/app/applier/portfolio.py` : injection automatique du projet FastJobCrawler comme preuve de compétence
- Prompt engineering : le LLM génère une candidature adaptée au contexte (langue, ton, contenu technique)
- Étape pipeline `candidate_generation` (remplace l'ancien `motivation_letters`)
- Tests unitaires avec mock LLM

## Acceptance criteria
- [x] `src/app/applier/letter_engine.py` existe avec generate_and_persist_letter, build_user_context_from_db
- [x] La lettre est persistee dans `applications.cover_letter_body` via _upsert_application_letter
- [x] Le projet FastJobCrawler est injecte comme preuve de competence (_FASTJOBCRAWLER_EVIDENCE)
- [x] La lettre est adaptee a la langue de l'offre (detect_language depuis motivation_writer)
- [x] 11 tests unitaires passent avec mock LLM (mock app.llm.ollama_client.generate)
- [x] `python dev.py validate` vert (2041 tests OK)
- [x] `query_openings_pending_letters` : retourne les opening_id avec relevance_score > 0 sans lettre existante
- [x] `_run_step_candidate_generation` wire dans pipeline autopilot (remplace motivation_letters)
- [x] "candidate_generation" dans _STEP_NAMES et _CYCLE_STEP_NAMES (continuous.py)
- [x] 10 tests unitaires pour le step (dry_run, budget limit, erreurs par opening, happy path)

## Prerequis historiques au moment de l'ouverture (audit 2026-05-02)

- **INIT-0098 schema identite (BLOQUANT)** : la table `user_profile` ne contient pas de champs d'identite (first_name, last_name, email, phone, address). Ces donnees sont dans `user_data/` JSON hors DB. Le module `src/app/applier/letter_engine.py` (cible de cet item) aura besoin de ces champs pour personnaliser les lettres et les envoyer via EVO-0026. Prerequis strict avant toute implementation de EVO-0025. Voir tracking/items/INIT-0098-user-profile-identity-schema-migration.md.
- **INIT-0067 corps lettre (BLOQUANT)** : la table `applications` ne stocke pas de corps complet de lettre editable (confirme audit 2026-05-02 : `cover_letter_body_not_persisted` dans `src/app/form_filler/mapper.py`). EVO-0025 remplace l'etape `motivation_letters` : le resultat genere doit etre persiste en DB pour etre accessible a EVO-0026 (envoi). Prerequis strict.

## Note de contexte

- **src/app/applier/ absent** : ce module n'existe pas encore dans le code. C'est precisement le perimetre de cet item (EVO-0025) qui le cree from scratch. Il ne s'agit pas d'un prerequis externe a resoudre avant de commencer : c'est le travail lui-meme.

## Work log

- EVO-0025-A DONE (commit 68c64b9, 2026-05-03) :
  - src/app/applier/__init__.py cree
  - src/app/applier/letter_engine.py cree : build_user_context_from_db, _fetch_opening_data, _fetch_company_data, _upsert_application_letter, generate_and_persist_letter
  - tests/test_applier_letter_engine.py cree : 11 tests, mock app.llm.ollama_client.generate
  - Prerequis fermes : INIT-0098 (SCHEMA_VERSION 17, identite user_profile) + INIT-0067 (SCHEMA_VERSION 18, cover_letter_body)
  - python dev.py validate : 2041 tests OK

- EVO-0025-B DONE (2026-05-03) :
  - letter_engine.query_openings_pending_letters ajoutee (SQL : relevance_score > 0 sans lettre existante)
  - continuous._run_step_candidate_generation cree (remplace motivation_letters dans pipeline)
  - "motivation_letters" remplace par "candidate_generation" dans _STEP_NAMES et _CYCLE_STEP_NAMES
  - Legacy _run_step_motivation_letters conserve (non appelé) pour reference
  - tests/test_applier_candidate_generation_step.py cree : 10 tests (dry_run, budget, erreurs, happy path)
  - test_workflow_run_continuously.py et test_workflow_autopilot.py mis a jour (5+4 sites)
  - python dev.py validate : 2041+ tests OK (0 FAILED)

## Verification notes
- Status repaired during INIT-0100 governance patch: this item is DONE in code and in `EVO-MASTER.md`; its tracker must not remain `IN PROGRESS`.

## Follow-up notes
- Historical blockers `INIT-0098` and `INIT-0067` are closed. Do not reopen them here without a concrete regression.
