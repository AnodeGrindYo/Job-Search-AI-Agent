# EVO-0036 - Interview coaching UI page

## Metadata
- Status: IN PROGRESS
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
- [ ] A `/interview` navigation entry and lazy route exist in the React shell.
- [ ] The page subscribes to the existing `interview` WebSocket channel without removing existing subscriptions.
- [ ] The page loads upcoming sessions and handles empty/error/loading states truthfully.
- [ ] Selecting a session exposes session detail, company brief, salary preparation, techniques, simulation state, and feedback using existing endpoints.
- [ ] Simulation controls can start a simulation and submit answers through existing API contracts.
- [ ] The UI displays evidence warnings and local-only/no-external-research indicators where returned by the backend.
- [ ] SPA route fallback coverage includes `/interview`.
- [ ] Frontend bundle build passes on the current repository state.
- [ ] `.\.venv\Scripts\python.exe dev.py validate` passes on the current repository state.
- [ ] Work is committed and pushed before the item is reported as complete.
- [ ] GitHub Actions CI is green for the final branch HEAD before the item is marked `DONE`.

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

## Verification notes
- `.\.venv\Scripts\python.exe -m unittest tests.test_master_tracker tests.test_server_ui -v`: OK, 58 tests on `EVO-0036-A` tracking state.
- `git diff --check`: OK on `EVO-0036-A` tracking state; CRLF warnings only for edited Markdown files.
- `.\.venv\Scripts\python.exe dev.py validate`: OK, 1929 tests plus UI bundle build and validation smoke check on `EVO-0036-A` tracking state.

## Follow-up notes
- `EVO-0036-B` should start with route wiring and page scaffold only before the richer session workspace.
- The shell should add `interview` to subscribed channels when the route is wired.
- The UI must surface backend evidence warnings instead of hiding partial company/opening/salary context.
- Simulation copy must state that current feedback is deterministic and based on stored local evidence.
