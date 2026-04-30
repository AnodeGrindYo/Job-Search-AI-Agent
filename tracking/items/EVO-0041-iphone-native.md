# EVO-0041 - iPhone native application

## Metadata
- Status: DONE
- Phase: 10
- Branch: feature/evo-0041-iphone-native
- Related docs: docs/evolution/00_vision.md, docs/evolution/02_target_architecture.md, docs/evolution/03_ui_specification.md, docs/evolution/04_api_layer.md, docs/evolution/05_implementation_roadmap.md, docs/evolution/07_execution_system.md, docs/evolution/08_prompt_catalog.md

## Scope
- Start the iPhone native application track without weakening the local-first backend or CLI workflow.
- Establish the bounded React Native direction for iPhone as a client of the existing FastAPI REST and WebSocket APIs.
- Preserve the target architecture distinction between the web app, Android native app, iPhone native app, and CLI.
- Define the first iOS slices before adding a mobile toolchain, generated iOS project files, CocoaPods files, or App Store publishing artifacts.
- Keep iPhone work aligned with the already validated Android contract baseline where shared mobile behavior is appropriate.

## Out of scope
- No Android or Google Play implementation in this item; that belongs to `EVO-0040`.
- No PWA implementation; native iPhone remains the target for this item.
- No generated React Native project, `ios/` native project, CocoaPods file, Expo config, lockfile, or third-party dependency changes in slice A.
- No APNs push notification backend, Apple developer account setup, provisioning profile, device token storage, or App Store publishing in slice A.
- No multi-user, cloud backend, authentication, subscriptions, or PostgreSQL migration; those belong to later phase 10/11 items.
- No claim that the iPhone app can run until a validated mobile toolchain exists in the repository workflow.

## Acceptance criteria
- [x] `EVO-0041` has a dedicated tracker with explicit iPhone scope, exclusions, and validation expectations.
- [x] `EVO-MASTER.md` marks `EVO-0041` as the active item on `feature/evo-0041-iphone-native`.
- [x] `memories/session/evo-progress.md` records `EVO-0041-A` as the current slice and `EVO-0041-B` as the next implementation slice after validation.
- [x] Slice A adds no React Native dependency, generated native project, iOS directory, CocoaPods file, Expo config, mobile lockfile, APNs integration, or App Store publishing artifact.
- [x] Existing repository validation remains green on the `EVO-0041-A` tracking state.
- [x] Work is committed and pushed before the slice is reported complete.
- [x] GitHub Actions CI is green for the branch HEAD before moving to `EVO-0041-B`.
- [x] Slice B adds a declarative iPhone scaffold contract at `mobile/iphone-scaffold-contract.json` only, with no generated React Native project, `ios/` tree, CocoaPods file, Xcode project, Expo config, or mobile lockfile.
- [x] Slice B keeps iPhone as a client of the existing FastAPI REST and WebSocket contracts and does not claim mobile source-of-truth, business scoring, APNs integration, or App Store readiness.
- [x] Slice B adds `unittest` coverage for the iPhone scaffold contract and keeps repository validation green on the current state.
- [x] Slice C adds a declarative iPhone shell at `mobile/iphone-shell.json` only, with no generated React Native project, `ios/` tree, CocoaPods file, Xcode project, Expo config, or mobile lockfile.
- [x] Slice C keeps runtime claims limited to the validated scaffold: no runnable iPhone app, no installed React Native dependencies, no generated native project, and no APNs enablement claim.
- [x] Slice C adds `unittest` coverage for iPhone shell navigation, backend contract reuse, and forbidden mobile capabilities while keeping repository validation green on the current state.
- [x] Slice D adds a declarative iPhone APNs notification planning contract only, with no APNs enablement, no backend push gateway, no token storage, no permission flow, and no production readiness claim.
- [x] Slice D notification candidates are bounded to existing backend WebSocket event types and use opaque-reference payload policy only.
- [x] Slice D keeps repository validation green on the current state.

## Prompt slices
- A: inspect the mobile target architecture, create this tracker, lock iPhone-only scope and exclusions, update master/session tracking, validate, commit, push, and confirm CI.
- B: add a bounded iPhone scaffold contract that can be validated repo-locally without relying on global Node, CocoaPods, Xcode, or untracked generated native artifacts.
- C: define the first iPhone shell screens against existing API contracts only, keeping runtime claims limited to the validated scaffold.
- D: add bounded APNs notification planning or stubs only after the iPhone scaffold has a validated command path.

## Work log
### Session 2026-04-23 15:20
- Started `EVO-0041-A` on `feature/evo-0041-iphone-native`.
- Confirmed the target docs require native iPhone via React Native and explicitly reject PWA as the mobile product compromise.
- Confirmed the iPhone app must consume the same FastAPI REST and WebSocket backend contracts as the web app and Android baseline.
- Locked slice A to tracking and scope definition only; no React Native dependencies, generated native files, CocoaPods files, APNs integration, App Store metadata, or lockfiles are added in this slice.
- Recorded that iPhone must remain an API client and must not become a persistence, scoring, Google Sheets sync, or model execution source of truth.
- Local validation is green on the `EVO-0041-A` tracking state.
- Commit `c00411d` pushed on `feature/evo-0041-iphone-native`.
- GitHub Actions CI run `24837488753`: success on `c00411d`; annotation only for future Node.js 20 action deprecation.

### Session 2026-04-23 15:55
- Started `EVO-0041-B` on `feature/evo-0041-iphone-native`.
- Added the contract-only iPhone scaffold manifest at `mobile/iphone-scaffold-contract.json`.
- Reused the Android baseline shape where mobile behavior is shared, while keeping iPhone-specific exclusions explicit: no Android scope, no PWA scope, no CocoaPods file, no Xcode project, and no APNs implementation claim.
- Bound the initial iPhone shell scope to the existing Dashboard, Applications, CV, Interview, and Profile surfaces backed by the current `/api/v1/*` and `/ws` contracts only.
- Extended `tests.test_mobile_scaffold_contract` with iPhone scaffold assertions covering platform scope, API-client-only behavior, screen/API binding, live update transport reuse, and absence of generated mobile artifacts.
- Local validation is green on the `EVO-0041-B` implementation state; CI is still pending on the future pushed commit.
- Commit `d6603fb` pushed on `feature/evo-0041-iphone-native`.
- GitHub Actions CI run `24853859233`: success on `d6603fb`; annotation only for future Node.js 20 action deprecation.

### Session 2026-04-23 20:05
- Started `EVO-0041-C` on `feature/evo-0041-iphone-native`.
- Added the declarative iPhone shell manifest at `mobile/iphone-shell.json`.
- Bound iPhone shell navigation to the validated scaffold route set only: Dashboard, Applications, CV, Interview, and Profile.
- Reused the existing FastAPI REST and WebSocket contracts only, with no mobile source-of-truth, no mobile scoring, no direct Sheets sync, and no APNs enablement claim.
- Extended `tests.test_mobile_scaffold_contract` with iPhone shell assertions covering runtime claims, navigation, backend path reuse, and forbidden capabilities.
- Local validation is green on the `EVO-0041-C` implementation state; CI is still pending on the future pushed commit.
- Commit `2806275` pushed on `feature/evo-0041-iphone-native`.
- GitHub Actions CI run `24857582714`: success on `2806275`; annotation only for future Node.js 20 action deprecation.

### Session 2026-04-29 10:00
- Started `EVO-0041-D` on `feature/evo-0041-iphone-native`.
- Added the declarative iPhone APNs notification contract at `mobile/iphone-notifications-contract.json`.
- Bound iPhone notification events to the same event candidates as Android (application.response, interview.scheduled, cv.generated, step.failed, cycle.completed, etc.).
- Reused the existing FastAPI REST and WebSocket contracts only, with no mobile source-of-truth, no mobile scoring, no direct Sheets sync, and no APNs enablement claim.
- Added targeted `unittest` coverage for iPhone notifications assertions covering platform scope, API-client-only behavior, event binding, payload policy, and forbidden mobile capabilities.
- Local validation is green on the `EVO-0041-D` implementation state; CI is still pending on the future pushed commit.
- Commit `11d442d` was created on `fix/init-0074-ui-asset-mime` before EVO-0042 resumed; `EVO-0041-D` follow-up fixes continue on `feature/init-0042-universal-onboarding`.
- GitHub Actions CI for `11d442d` was not confirmed in-session.

### Session 2026-04-30
- Reviewed the interrupted `EVO-0041-D` commit from the current EVO-0042 branch base.
- Fixed tracking drift where `EVO-MASTER.md` still listed `EVO-0041` as `IN PROGRESS`.
- Tightened the iPhone notification contract to match backend event identifiers and Android notification policy shape: workflow events use `workflow_run_id`, opaque payloads include event metadata only, and Google Sheets/profile notes remain forbidden payload content.
- Updated tests so notification event candidates are checked against `app.server.websocket.events.EventType` instead of a hardcoded local list.
- Follow-up commit: `7f5e2d9`.

## Verification notes
- `git diff --check`: OK on `EVO-0041-A` tracking state; CRLF warnings only for edited Markdown files.
- `.\.venv\Scripts\python.exe -m unittest tests.test_master_tracker -v`: OK, 56 tests on `EVO-0041-A` tracking state.
- `.\.venv\Scripts\python.exe dev.py validate`: OK, 1992 tests plus UI bundle build and validation smoke check on `EVO-0041-A` tracking state.
- EVO-0041-A tracking commit `c00411d` pushed on `feature/evo-0041-iphone-native`.
- GitHub Actions CI run `24837488753`: success on EVO-0041-A tracking commit `c00411d`.
- `git diff --check`: OK on `EVO-0041-B` implementation state; CRLF warnings only for edited text files.
- `.\.venv\Scripts\python.exe -m unittest tests.test_mobile_scaffold_contract tests.test_master_tracker -v`: OK, 77 tests on `EVO-0041-B` implementation state.
- `.\.venv\Scripts\python.exe dev.py validate`: OK, 1998 tests plus UI bundle build and validation smoke check on `EVO-0041-B` implementation state.
- EVO-0041-B implementation commit `d6603fb` pushed on `feature/evo-0041-iphone-native`.
- GitHub Actions CI run `24853859233`: success on EVO-0041-B implementation commit `d6603fb`.
- `git diff --check`: OK on final `EVO-0041-B` tracking-close state; CRLF warnings only for edited text files.
- `.\.venv\Scripts\python.exe -m unittest tests.test_mobile_scaffold_contract tests.test_master_tracker -v`: OK, 77 tests on final `EVO-0041-B` tracking-close state.
- `.\.venv\Scripts\python.exe dev.py validate`: OK, 1998 tests plus UI bundle build and validation smoke check on final `EVO-0041-B` tracking-close state.
- `git diff --check`: OK on `EVO-0041-C` implementation state; CRLF warnings only for edited text files.
- `.\.venv\Scripts\python.exe -m unittest tests.test_mobile_scaffold_contract tests.test_master_tracker -v`: OK, 81 tests on `EVO-0041-C` implementation state.
- `.\.venv\Scripts\python.exe dev.py validate`: OK, 2002 tests plus UI bundle build and validation smoke check on `EVO-0041-C` implementation state.
- EVO-0041-C implementation commit `2806275` pushed on `feature/evo-0041-iphone-native`.
- GitHub Actions CI run `24857582714`: success on EVO-0041-C implementation commit `2806275`.
- `EVO-0041-D` original commit `11d442d` added the iPhone APNs planning contract, but its tracking references were corrected in the later EVO-0042 branch follow-up.
- `.\.venv\Scripts\python.exe -m unittest tests.test_mobile_scaffold_contract tests.test_master_tracker -v`: OK, 86 tests on the `EVO-0041-D` follow-up state.
- `.\.venv\Scripts\python.exe dev.py validate`: OK, 2023 tests plus UI bundle build and validation smoke check on the `EVO-0041-D` follow-up state.

## Follow-up notes
- `EVO-0041-D` can add bounded APNs planning only; it must not claim a runnable iOS app, APNs integration, token registration, or Apple provisioning until a validated mobile toolchain and explicit backend push contract exist.
- APNs push support remains out of scope until an explicit backend/mobile push contract, token storage policy, permission flow, and Apple provisioning path exist.
- Shared mobile behavior should reuse the Android contract shape where possible, but iOS-specific navigation, permission, APNs, and App Store concerns must stay explicit.
