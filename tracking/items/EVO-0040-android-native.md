# EVO-0040 - Android native application

## Metadata
- Status: DONE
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
- [x] `mobile/android-scaffold-contract.json` records the bounded Android-native scaffold contract for `EVO-0040-B`.
- [x] The mobile scaffold contract is validated by `unittest` without relying on global Node.js.
- [x] Slice B adds no React Native dependency, generated native project, Android Gradle file, Expo config, or mobile lockfile.
- [x] GitHub Actions CI is green for the branch HEAD before moving to `EVO-0040-C`.
- [x] `mobile/android-shell.json` records the first Android shell screens for `EVO-0040-C`.
- [x] The Android shell screens are validated against the existing scaffold API paths.
- [x] Slice C adds no React Native dependency, generated native project, Android Gradle file, Expo config, mobile lockfile, mobile persistence, mobile scoring, direct Sheets sync, or Android push claim.
- [x] Existing repository validation remains green on the `EVO-0040-C` implementation state.
- [x] Work is committed and pushed before the slice is reported complete.
- [x] GitHub Actions CI is green for the branch HEAD before moving to `EVO-0040-D`.
- [x] `mobile/android-notifications-contract.json` records the bounded Android notification planning contract for `EVO-0040-D`.
- [x] Slice D explicitly avoids Android production push, FCM configuration, device token storage, background execution, and notification payload PII.
- [x] Existing repository validation remains green on the `EVO-0040-D` notification contract state.
- [x] Work is committed and pushed before the slice is reported complete.
- [x] GitHub Actions CI is green for the branch HEAD before closing `EVO-0040`.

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

### Session 2026-04-23 07:00
- Started `EVO-0040-B` on `feature/evo-0040-android-native`.
- Added a contract-only mobile scaffold manifest under `mobile/android-scaffold-contract.json`.
- Kept slice B independent of a mobile Node toolchain: no `mobile/package.json`, lockfile, Expo config, React Native dependency, Android Gradle file, or generated native project is added.
- Locked the first Android client contract to existing FastAPI REST and WebSocket surfaces, with the mobile client explicitly not owning persistence or scoring.
- Added `tests.test_mobile_scaffold_contract` to validate the Android-only scope, backend client role, initial screens, WebSocket live update path, and absence of generated mobile artifacts.
- Local validation is green on the `EVO-0040-B` scaffold contract state.
- Commit `fcf2de8` pushed on `feature/evo-0040-android-native`.
- GitHub Actions CI run `24818518519`: success on `fcf2de8`; annotation only for future Node.js 20 action deprecation.

### Session 2026-04-23 12:42
- Started `EVO-0040-C` on `feature/evo-0040-android-native`.
- Added a declarative Android shell manifest under `mobile/android-shell.json`.
- Bound the shell to the existing scaffold screens and FastAPI REST/WebSocket paths only: Dashboard, Applications, CV, Interview, and Profile.
- Kept slice C independent of a mobile Node toolchain: no `mobile/package.json`, lockfile, Expo config, React Native dependency, Android Gradle file, generated native project, mobile persistence, mobile scoring, direct Sheets sync, or Android push claim is added.
- Extended `tests.test_mobile_scaffold_contract` to validate the shell screen scope, Android bottom-tab navigation contract, existing backend path reuse, and explicit non-claims.
- Targeted local validation is green on the `EVO-0040-C` shell contract state.
- Full repository validation is green on the `EVO-0040-C` shell contract state.
- Commit `8987326` pushed on `feature/evo-0040-android-native`.
- GitHub Actions CI run `24831932277`: success on `8987326`; annotation only for future Node.js 20 action deprecation.

### Session 2026-04-23 13:52
- Started `EVO-0040-D` on `feature/evo-0040-android-native`.
- Added a planning-only Android notification contract under `mobile/android-notifications-contract.json`.
- Bound notification candidates to the existing `/ws` FastAPI event stream; no fallback polling, FCM configuration, backend push gateway, device token registration, Android background handler, or runtime permission flow is implemented in this slice.
- Locked the payload policy to opaque backend references only, with candidate PII, CV content, letter bodies, profile notes, raw LLM outputs, and Google Sheets rows explicitly forbidden from notification payloads.
- Extended `tests.test_mobile_scaffold_contract` to validate the notification contract, event source, candidate events, payload policy, and non-claims.
- Targeted local validation is green on the initial `EVO-0040-D` notification contract state.
- Full repository validation is green on the `EVO-0040-D` notification contract state.
- Commit `2a836cc` pushed on `feature/evo-0040-android-native`.
- GitHub Actions CI run `24834907110`: success on `2a836cc`; annotation only for future Node.js 20 action deprecation.
- `EVO-0040` is complete as a contract-only Android native baseline; runnable Android toolchain generation remains future work.

## Verification notes
- `git diff --check`: OK on `EVO-0040-A` tracking state; CRLF warnings only for edited Markdown files.
- `.\.venv\Scripts\python.exe -m unittest tests.test_master_tracker -v`: OK, 56 tests on `EVO-0040-A` tracking state.
- `.\.venv\Scripts\python.exe dev.py validate`: OK, 1977 tests plus UI bundle build and validation smoke check on `EVO-0040-A` tracking state.
- EVO-0040-A tracking commit `add3d23` pushed on `feature/evo-0040-android-native`.
- GitHub Actions CI run `24815346433`: success on EVO-0040-A tracking commit `add3d23`.
- EVO-0040-A CI tracking commit `bf93359` pushed on `feature/evo-0040-android-native`.
- GitHub Actions CI run `24816105640`: success on EVO-0040-A CI tracking commit `bf93359`.
- `.\.venv\Scripts\python.exe -m unittest tests.test_mobile_scaffold_contract -v`: OK, 6 tests on the initial `EVO-0040-B` scaffold contract state.
- `git diff --check`: OK on `EVO-0040-B` scaffold contract state; CRLF warnings only for edited Markdown files.
- `.\.venv\Scripts\python.exe -m unittest tests.test_mobile_scaffold_contract tests.test_master_tracker -v`: OK, 62 tests on `EVO-0040-B` scaffold contract state.
- `.\.venv\Scripts\python.exe dev.py validate`: OK, 1983 tests plus UI bundle build and validation smoke check on `EVO-0040-B` scaffold contract state.
- EVO-0040-B implementation commit `fcf2de8` pushed on `feature/evo-0040-android-native`.
- GitHub Actions CI run `24818518519`: success on EVO-0040-B implementation commit `fcf2de8`.
- `.\.venv\Scripts\python.exe -m unittest tests.test_mobile_scaffold_contract -v`: OK, 10 tests on the initial `EVO-0040-C` shell contract state.
- `git diff --check`: OK on `EVO-0040-C` shell contract state; CRLF warnings only for edited text files.
- `.\.venv\Scripts\python.exe -m unittest tests.test_mobile_scaffold_contract tests.test_master_tracker -v`: OK, 66 tests on `EVO-0040-C` shell contract state.
- `.\.venv\Scripts\python.exe dev.py validate`: OK, 1987 tests plus UI bundle build and validation smoke check on `EVO-0040-C` shell contract state.
- EVO-0040-C implementation commit `8987326` pushed on `feature/evo-0040-android-native`.
- GitHub Actions CI run `24831932277`: success on EVO-0040-C implementation commit `8987326`.
- `.\.venv\Scripts\python.exe -m unittest tests.test_mobile_scaffold_contract -v`: OK, 15 tests on the initial `EVO-0040-D` notification contract state.
- `git diff --check`: OK on `EVO-0040-D` notification contract state; CRLF warnings only for edited text files.
- `.\.venv\Scripts\python.exe -m unittest tests.test_mobile_scaffold_contract tests.test_master_tracker -v`: OK, 71 tests on `EVO-0040-D` notification contract state.
- `.\.venv\Scripts\python.exe dev.py validate`: OK, 1992 tests plus UI bundle build and validation smoke check on `EVO-0040-D` notification contract state.
- EVO-0040-D implementation commit `2a836cc` pushed on `feature/evo-0040-android-native`.
- GitHub Actions CI run `24834907110`: success on EVO-0040-D implementation commit `2a836cc`.

## Follow-up notes
- `EVO-0040-B` keeps mobile validation independent through `tests.test_mobile_scaffold_contract`; `dev.py validate` includes it through repository-wide `unittest` discovery.
- `EVO-0040-C` can add the first Android shell implementation against the validated contract, without claiming a runnable native app until a real mobile toolchain exists.
- `EVO-0040-C` currently provides a declarative shell contract only; a runnable React Native app still requires a later validated mobile toolchain slice.
- `EVO-0040-D` can add bounded Android notification planning or stubs only; production push support remains out of scope until an explicit backend/mobile push contract exists.
- Push notifications must stay planned until there is an explicit backend/mobile contract; do not imply production Android push support from stubs alone.
