# EVO-0042 - Onboarding universel

## Metadata
- Status: DONE
- Phase: 10
- Branch: feature/init-0042-universal-onboarding
- Related docs: docs/evolution/00_vision.md, docs/evolution/02_target_architecture.md, docs/evolution/03_ui_specification.md, docs/evolution/04_api_layer.md, docs/evolution/05_implementation_roadmap.md, docs/evolution/07_execution_system.md, docs/evolution/08_prompt_catalog.md
- Depends on: EVO-0024 (profil utilisateur existant), EVO-0028 (page UI profil existante)

## Scope
- Creer un wizard d'onboarding universel accessible a tout type d'utilisateur (developpeur, junior, senior, career-changer).
- Poser des questions en langage naturel, sans jargon technique.
- Utiliser le LLM pour construire un profil complet a partir de reponses brutes.
- Support multilingue : FR, EN, ES minimum.
- API : `POST /api/v1/onboarding/step/:n` pour chaque etape du wizard.
- Frontend : page React `/onboarding` integree au shell desktop existant.

## Out of scope
- Pas de migration SQLite vers PostgreSQL (cela releve de EVO-0043).
- Pas d'authentification JWT/OAuth2 (cela releve de EVO-0043).
- Pas de publication mobile (cela releve de EVO-0040/EVO-0041).
- Pas de monetisation (cela releve de EVO-0044).

## Acceptance criteria
- [x] Un endpoint `POST /api/v1/onboarding/step/:n` existe et persiste les champs de prospection compatibles dans `user_profile`.
- [x] Le LLM reformule les reponses brutes en champs structures du profil via un reformulateur injectable.
- [x] Le wizard frontend `/onboarding` guide l'utilisateur etape par etape.
- [x] Le multilingue FR/EN/ES est supporte cote API et UI.
- [x] Les tests unitaires couvrent la reformulation LLM, la persistance backend, et le multilingue API.
- [x] `python dev.py validate` est vert sur l'etat actuel du repository.
- [x] Le travail est committe et pousse.

## Prompt slices
- A: inspecter le profil utilisateur existant (EVO-0024/EVO-0028), creer le tracker, definir le scope borne des etapes d'onboarding.
- B1: reparer et borner l'API onboarding backend, la reformulation LLM injectable, la persistance et les tests.
- B2: implementer la page UI React `/onboarding` sur le contrat backend existant.
- C: valider, commit, push, confirmer CI.

## Work log

### Session 2026-04-29
- Started `EVO-0042` on `feature/init-0042-universal-onboarding`.
- Created dedicated tracker file.
- Inspected existing `user_profile` schema (EVO-0024) and UI profile page (EVO-0028).
- Locked scope to onboarding wizard API + UI + LLM reformulation + multilingual support.
- Next: define bounded onboarding steps and create tracker slices.

### Session 2026-04-30
- Resumed interrupted generated work and moved it onto `feature/init-0042-universal-onboarding`.
- Rejected the unsafe progress-storage approach that reused `user_profile.blacklisted_keywords`.
- Added a backend onboarding API foundation under `/api/v1/onboarding/*`.
- Stored raw onboarding answers and progress in `cv_profile.guided_answers["onboarding"]`, while persisting only compatible qualification fields into `user_profile`.
- Added `unittest` coverage for JSON parsing, injected LLM reformulation, real API routing, backend persistence, progress tracking, and FR/EN/ES API language flow.
- Backend foundation commit: `6db67c8`.
- Frontend `/onboarding` remains pending as the next bounded slice.

### Session 2026-05-03
- Added the React `/onboarding` route to the existing shell navigation.
- Added `ui/src/app/onboarding.tsx` as a 5-step wizard bound to `/api/v1/onboarding/progress`, `/api/v1/onboarding/step/{step}`, and `/api/v1/onboarding/complete`.
- Added FR/EN/ES language selection in the UI and surfaced saved structured fields plus current persisted profile state.
- Kept backend unchanged; the UI consumes the existing EVO-0042 backend contract.
- Closed EVO-0042 as the onboarding route, backend API, LLM reformulation, persistence, and multilingual flow are present and validated.

## Verification notes
- `.\.venv\Scripts\python.exe -m unittest tests.test_onboarding_reformulator tests.test_server_onboarding -v`: OK, 14 tests on the resumed backend foundation.
- `.\.venv\Scripts\python.exe dev.py test`: OK, 2023 tests on current repository state.
- `.\.venv\Scripts\python.exe dev.py validate`: OK, 2023 tests, UI bundle build, and validation bootstrap smoke check on current repository state.
- `.\.tmp\nodeenv\Scripts\npm.cmd --prefix ui run build` with `.tmp/nodeenv/Scripts` on PATH: OK, frontend bundle includes onboarding chunk.
- `.\.venv\Scripts\python.exe -m unittest tests.test_onboarding_reformulator tests.test_server_onboarding -v`: OK, 14 tests.
- `.\.venv\Scripts\python.exe dev.py validate`: OK, 2173 tests, UI bundle build, and validation bootstrap smoke check on current repository state.

## Follow-up notes
- EVO-0043 (multi-user) depends on EVO-0042 for user data model.
- EVO-0046 (desktop control room) can reference the onboarding wizard as a baseline operator entrypoint.
- Historical note: this file previously pointed to `INIT-0086-B` as the next support slice. The authoritative next step now lives only in `tracking/items/EVO-MASTER.md`. Concrete Godot implementation remains frozen until the real-send evidence gate is satisfied.
