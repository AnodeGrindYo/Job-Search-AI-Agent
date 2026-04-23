# EVO-0040 - Android native application

## Metadata
- Status: IN PROGRESS
- Phase: 10
- Branch: feature/evo-0040-android-native
- Related docs: docs/evolution/00_vision.md, docs/evolution/02_target_architecture.md, docs/evolution/03_ui_specification.md, docs/evolution/05_implementation_roadmap.md, docs/evolution/07_execution_system.md, docs/evolution/08_prompt_catalog.md

## Scope
- Start the Android native application track without weakening the local-first backend or CLI workflow.
- Establish the bounded React Native direction for Android as a client of the existing FastAPI REST and WebSocket APIs.
- Preserve the target architecture distinction between the full web app, Android native app, iPhone native app, and CLI.
- Define the first mobile slices before adding a mobile toolchain or generated native project files.

## Out of scope
- No iOS/APNs implementation in this item; that belongs to `EVO-0041`.
- No multi-user, cloud backend, authentication, subscriptions, or PostgreSQL migration; those belong to later phase 10/11 items.
- No Google Play publishing in slice A.
- No generated React Native project, Android Gradle files, Expo config, lockfile, or third-party dependency changes in slice A.
- No push notification backend or external push provider integration in slice A.
- No claim that the mobile app can run until a validated mobile toolchain exists in the repo workflow.

## Acceptance criteria
- [x] `EVO-0040` has a dedicated tracker with explicit Android scope, exclusions, and validation expectations.
- [x] `EVO-MASTER.md` marks `EVO-0040` as the active item on `feature/evo-0040-android-native`.
- [x] `memories/session/evo-progress.md` records `EVO-0040-A` as the current slice and `EVO-0040-B` as the next implementation slice after validation.
- [x] Existing repository validation remains green.
- [x] Work is committed and pushed before the slice is reported complete.
- [x] GitHub Actions CI is green for the branch HEAD before moving to `EVO-0040-B`.

## Prompt slices
- A: inspect the mobile target architecture, create this tracker, lock Android-only scope and exclusions, update master/session tracking, validate, commit, push, and confirm CI.
- B: add a bounded mobile scaffold contract that can be validated repo-locally without relying on global Node or untracked generated native artifacts.
- C: implement the first Android shell screens against existing API contracts only, keeping runtime claims limited to the validated scaffold.
- D: add bounded Android notification planning or stubs only after the mobile scaffold has a validated command path.

## Work log
### Session 2026-04-23 05:00
- Started `EVO-0040-A` on `feature/evo-0040-android-native`.
- Confirmed the target docs require native Android via React Native and explicitly reject PWA as the mobile product compromise.
- Confirmed no `mobile/` directory exists yet and no mobile validation command is currently defined in the repo workflow.
- Locked slice A to tracking and scope definition only; no React Native dependencies, generated native files, or lockfiles are added in this slice.
- Recorded that Android must consume the existing FastAPI REST and WebSocket contracts instead of becoming a new source of truth.
- Commit `add3d23` pushed on `feature/evo-0040-android-native`.
- GitHub Actions CI run `24815346433`: success on `add3d23`; annotation only for future Node.js 20 action deprecation.
- Commit `bf93359` pushed on `feature/evo-0040-android-native` to record the `EVO-0040-A` CI result.
- GitHub Actions CI run `24816105640`: success on `bf93359`; annotation only for future Node.js 20 action deprecation.

## Verification notes
- `git diff --check`: OK on `EVO-0040-A` tracking state; CRLF warnings only for edited Markdown files.
- `.\.venv\Scripts\python.exe -m unittest tests.test_master_tracker -v`: OK, 56 tests on `EVO-0040-A` tracking state.
- `.\.venv\Scripts\python.exe dev.py validate`: OK, 1977 tests plus UI bundle build and validation smoke check on `EVO-0040-A` tracking state.
- EVO-0040-A tracking commit `add3d23` pushed on `feature/evo-0040-android-native`.
- GitHub Actions CI run `24815346433`: success on EVO-0040-A tracking commit `add3d23`.
- EVO-0040-A CI tracking commit `bf93359` pushed on `feature/evo-0040-android-native`.
- GitHub Actions CI run `24816105640`: success on EVO-0040-A CI tracking commit `bf93359`.

## Follow-up notes
- `EVO-0040-B` should decide the minimal repo-native mobile validation command before adding any mobile scaffold.
- If `ui/package.json` remains the only frontend toolchain bootstrap path, `EVO-0040-B` must either extend `dev.py install/validate` deliberately or keep mobile validation independent and documented.
- Push notifications must stay planned until there is an explicit backend/mobile contract; do not imply production Android push support from stubs alone.
