# EVO-0036 - Interview coaching UI page

## Metadata
- Status: DONE
- Phase: 8
- Branch: feature/evo-0036-interview-coaching-page
- Related docs: docs/evolution/03_ui_specification.md, docs/evolution/04_api_layer.md, docs/evolution/05_implementation_roadmap.md, docs/evolution/08_prompt_catalog.md
- Depends on: EVO-0034, EVO-0035

## Current inspected baseline
- `EVO-0034` added deterministic interview sessions, simulation start/response/feedback, and interview API routes.
- `EVO-0035` added deterministic company briefs, techniques, and salary preparation.
- Existing backend contracts are:
  - `GET /api/v1/interview/upcoming`
  - `POST /api/v1/interview/schedule`
  - `GET /api/v1/interview/{id}`
  - `GET /api/v1/interview/{id}/company-brief`
  - `POST /api/v1/interview/{id}/simulate`
  - `POST /api/v1/interview/{id}/simulate/respond`
  - `GET /api/v1/interview/{id}/simulate/feedback`
  - `GET /api/v1/interview/techniques`
  - `GET /api/v1/interview/techniques/{id}`
  - `POST /api/v1/interview/{id}/salary-prep`
- The React shell has lazy routes in `ui/src/app/router.tsx` and navigation entries in `ui/src/app/App.tsx`.
- No `/interview` navigation entry or UI module exists yet.
- The shared API client in `ui/src/app/api.ts` already unwraps plain `{data: ...}` responses and preserves paginated envelopes with metadata.
- The WebSocket type union already includes the `interview` channel, but the shell subscription list does not currently subscribe to it.
- `tests/test_server_ui.py` covers SPA fallback for `/`, `/dashboard`, and `/cv`; `/interview` is not covered yet.

## Scope
- Add a bounded React Interview Prep page reachable at `/interview`.
- Show upcoming interview sessions from `GET /api/v1/interview/upcoming`.
- Allow selecting a session and loading detail from `GET /api/v1/interview/{id}`.
- Show company brief data from `GET /api/v1/interview/{id}/company-brief`.
- Show salary preparation from `POST /api/v1/interview/{id}/salary-prep`.
- Show deterministic techniques from `GET /api/v1/interview/techniques`.
- Allow starting and progressing an interview simulation through the existing simulation endpoints.
- Show feedback from `GET /api/v1/interview/{id}/simulate/feedback` when available.
- Keep UI state local to the page; do not add backend persistence, schema changes, or workflow integration.
- Keep the page truthful about local evidence, warnings, deterministic simulation, and absence of live research/model realism.

## Scope arbitration
- This item is frontend/UI-first and must consume existing backend contracts only.
- Do not add new interview backend endpoints in this item unless tracking is explicitly amended first.
- Do not add LLM calls, live research, hidden network calls, or external salary benchmarking.
- Do not change interview persistence schema.
- Do not add Google Sheets projections or workflow/autopilot integration.
- Do not claim the simulation is LLM-backed; the current backend is deterministic and local-evidence based.
- Do not build a general interview calendar; scheduling controls may be added only if they use the existing `POST /interview/schedule` contract and remain bounded.
- Do not depend on missing rich profile subsection APIs tracked by `INIT-0071`.

## Acceptance criteria
- [x] `EVO-0036-A` creates the item tracker, records inspected UI/API contracts, locks exclusions, updates master/session tracking, validates, commits, pushes, and confirms CI.
- [x] A `/interview` navigation entry and lazy route exist in the React shell.
- [x] The page subscribes to the existing `interview` WebSocket channel without removing existing subscriptions.
- [x] The page loads upcoming sessions and handles empty/error/loading states truthfully.
- [x] Selecting a session exposes session detail, company brief, salary preparation, techniques, simulation state, and feedback using existing endpoints.
- [x] Simulation controls can start a simulation and submit answers through existing API contracts.
- [x] The UI displays evidence warnings and local-only/no-external-research indicators where returned by the backend.
- [x] SPA route fallback coverage includes `/interview`.
- [x] Frontend bundle build passes on the current repository state.
- [x] `.\.venv\Scripts\python.exe dev.py validate` passes on the current repository state.
- [x] Work is committed and pushed before the item is reported as complete.
- [x] GitHub Actions CI is green for the final branch HEAD before the item is marked `DONE`.

## Prompt slices
- A: inspect Interview Prep UI/API seams, create dedicated tracking, lock bounded UI scope, update master/session tracking, validate, commit, push, and confirm CI.
- B: wire `/interview` navigation, lazy route, shell `interview` channel subscription, page module skeleton, upcoming sessions load, and SPA route test.
- C: implement selected-session workspace with company brief, salary prep, techniques library, and truthful evidence/warning states.
- D: implement simulation start/respond/feedback UI on existing endpoints with local answer state and deterministic feedback display.
- E: run full validation, close tracking, push, confirm CI, and leave `EVO-0037-A` as the next executable prompt.

## Work log
### Session 2026-04-21 12:49
- Started `EVO-0036-A` on `feature/evo-0036-interview-coaching-page`.
- Inspected durable repository instructions, master/session tracking, execution docs, UI specification, API layer, roadmap, prompt catalog, React shell, lazy router, shared API client, realtime channel types, CV page implementation pattern, and server UI fallback tests.
- Confirmed current backend interview contracts exist for upcoming sessions, schedule, detail, company brief, techniques, salary prep, simulation start/respond, and feedback.
- Confirmed no `/interview` navigation entry, lazy route, page module, or SPA fallback test exists yet.
- Locked `EVO-0036` to frontend consumption of existing interview contracts only.
- Explicitly excluded new backend endpoints, schema changes, workflow integration, Google Sheets changes, live research, hidden network calls, LLM realism claims, and external salary benchmarks.
- Commit `99307c1` pushed on `feature/evo-0036-interview-coaching-page`.
- GitHub Actions CI run `24719368658`: success on `EVO-0036-A`; annotation only for future Node.js 20 action deprecation.

### Session 2026-04-21 13:31
- Executed `EVO-0036-B` on `feature/evo-0036-interview-coaching-page`.
- Added `/interview` navigation and lazy route wiring.
- Added `interview` to the shell WebSocket subscription list without removing existing channels.
- Added `ui/src/app/interview.tsx` as a bounded Interview Prep page that loads `GET /api/v1/interview/upcoming`, displays loading/error/empty states, selects local sessions, and surfaces local-only/no-hidden-research constraints.
- Added `/interview` SPA fallback coverage in `tests/test_server_ui.py`.
- Kept the slice frontend-only: no backend endpoints, schema changes, LLM calls, external research, Google Sheets projection, or workflow integration.
- Commit `b0143a6` pushed on `feature/evo-0036-interview-coaching-page`.
- GitHub Actions CI run `24721001487`: success on `EVO-0036-B`; annotation only for future Node.js 20 action deprecation.

### Session 2026-04-21 15:17
- Executed `EVO-0036-C` on `feature/evo-0036-interview-coaching-page`.
- Extended `ui/src/app/interview.tsx` so selecting a session loads existing endpoints for detail, company brief, salary preparation, techniques, and read-only simulation feedback.
- Added resource-level error states so an unavailable brief, salary prep, techniques list, or feedback endpoint does not collapse the whole Interview Prep page.
- Surfaced evidence sources, warnings, LLM usage, external research usage, and market benchmark usage where returned by the backend.
- Kept the slice frontend-only: no backend endpoints, schema changes, simulation response controls, workflow integration, Google Sheets projection, live research, hidden network calls, or LLM calls.
- `.\.venv\Scripts\python.exe dev.py validate`: OK, 1929 tests plus UI bundle build and validation smoke check on the `EVO-0036-C` implementation state.
- Commit `79d9e29` pushed on `feature/evo-0036-interview-coaching-page`.
- GitHub Actions CI run `24725206375`: success on `EVO-0036-C`; annotation only for future Node.js 20 action deprecation.

### Session 2026-04-21 17:50
- Executed `EVO-0036-D` on `feature/evo-0036-interview-coaching-page`.
- Added simulation controls to the selected-session workspace using only `POST /api/v1/interview/{id}/simulate`, `POST /api/v1/interview/{id}/simulate/respond`, and `GET /api/v1/interview/{id}/simulate/feedback`.
- Added local answer draft state, deterministic/local-evidence scope copy, start and submit busy states, action success/error messages, current question display, last-answer score display, and refreshed feedback after each simulation action.
- Kept the slice frontend-only: no backend endpoints, schema changes, workflow integration, Google Sheets projection, live research, hidden network calls, or LLM calls.
- Commit `eeae471` pushed on `feature/evo-0036-interview-coaching-page`.
- GitHub Actions CI run `24734103506`: success on `EVO-0036-D`; annotation only for future Node.js 20 action deprecation.

### Session 2026-04-21 18:42
- Executed `EVO-0036-E` on `feature/evo-0036-interview-coaching-page`.
- Closed `EVO-0036` after final local validation, pushed implementation state, and confirmed GitHub Actions success for the branch HEAD.
- Left `EVO-0037-A` as the next executable prompt.

## Verification notes
- `.\.venv\Scripts\python.exe -m unittest tests.test_master_tracker tests.test_server_ui -v`: OK, 58 tests on `EVO-0036-A` tracking state.
- `git diff --check`: OK on `EVO-0036-A` tracking state; CRLF warnings only for edited Markdown files.
- `.\.venv\Scripts\python.exe dev.py validate`: OK, 1929 tests plus UI bundle build and validation smoke check on `EVO-0036-A` tracking state.
- `.\.venv\Scripts\python.exe -m unittest tests.test_server_ui -v`: OK, 2 tests on `EVO-0036-B` implementation state.
- `.\.tmp\nodeenv\Scripts\npm.cmd --prefix ui run build` with `.tmp\nodeenv\Scripts` prepended to `PATH`: OK on `EVO-0036-B` implementation state.
- `git diff --check`: OK on `EVO-0036-B` implementation state; CRLF warnings only for edited text files.
- `.\.venv\Scripts\python.exe -m unittest tests.test_master_tracker tests.test_server_ui -v`: OK, 58 tests on `EVO-0036-B` implementation state.
- `.\.venv\Scripts\python.exe dev.py validate`: OK, 1929 tests plus UI bundle build and validation smoke check on `EVO-0036-B` implementation state.
- GitHub Actions CI run `24721001487`: success on `EVO-0036-B` implementation commit `b0143a6`.
- `.\.tmp\nodeenv\Scripts\npm.cmd --prefix ui run build` with `.tmp\nodeenv\Scripts` prepended to `PATH`: OK on `EVO-0036-C` implementation state.
- `.\.venv\Scripts\python.exe -m unittest tests.test_server_ui tests.test_server_interview tests.test_interview_company_brief tests.test_interview_salary_preparation tests.test_interview_techniques -v`: OK, 25 tests on `EVO-0036-C` implementation state.
- `git diff --check`: OK on `EVO-0036-C` implementation state; CRLF warnings only for edited text files.
- `.\.venv\Scripts\python.exe -m unittest tests.test_master_tracker tests.test_server_ui tests.test_server_interview tests.test_interview_company_brief tests.test_interview_salary_preparation tests.test_interview_techniques -v`: OK, 81 tests on `EVO-0036-C` implementation state.
- `.\.venv\Scripts\python.exe dev.py validate`: OK, 1929 tests plus UI bundle build and validation smoke check on `EVO-0036-C` implementation state.
- GitHub Actions CI run `24725206375`: success on `EVO-0036-C` implementation commit `79d9e29`.
- `.\.tmp\nodeenv\Scripts\npm.cmd --prefix ui run build` with `.tmp\nodeenv\Scripts` prepended to `PATH`: OK on `EVO-0036-D` implementation state.
- `git diff --check`: OK on `EVO-0036-D` implementation state; CRLF warnings only for edited text files.
- `.\.venv\Scripts\python.exe -m unittest tests.test_server_ui tests.test_server_interview tests.test_interview_simulation -v`: OK, 17 tests on `EVO-0036-D` implementation state.
- `.\.venv\Scripts\python.exe dev.py validate`: OK, 1929 tests plus UI bundle build and validation smoke check on `EVO-0036-D` implementation state.
- GitHub Actions CI run `24734103506`: success on `EVO-0036-D` implementation commit `eeae471`.
- `.\.venv\Scripts\python.exe dev.py validate`: OK, 1929 tests plus UI bundle build and validation smoke check on `EVO-0036-E` tracking-close state.

## Follow-up notes
- `EVO-0037-A` should start the bounded feedback-learning item on a dedicated feature branch.
