# EVO-0034 - Interview simulation engine

## Metadata
- Status: DONE
- Phase: 8
- Branch: feature/evo-0034-interview-simulation
- Related docs: docs/evolution/02_target_architecture.md, docs/evolution/03_ui_specification.md, docs/evolution/04_api_layer.md, docs/evolution/05_implementation_roadmap.md, docs/evolution/07_execution_system.md, docs/evolution/08_prompt_catalog.md
- Depends on: EVO-0024, EVO-0030, EVO-0031, EVO-0032, EVO-0033, EVO-0029

## Current inspected baseline
- No dedicated `src/app/interview_coach/` package exists yet.
- No dedicated `src/app/server/routes/interview.py` route file exists yet.
- No `interview_sessions` or `simulation_responses` tables exist in `src/app/db/schema.sql`.
- Current schema version is `13`.
- Existing server route pattern is additive and thin: route modules call core/persistence helpers directly and are included from `src/app/server/routes/__init__.py`.
- Existing CV endpoints provide useful precedent for a bounded Phase 8 backend slice: persistence module, domain service, route module, API tests, and schema tests.
- Existing opening/company/application records can provide interview context, but opening descriptions remain a best-available baseline rather than guaranteed full job-detail fetches.

## Scope
- Add a bounded interview simulation backend foundation.
- Persist interview sessions and user simulation responses in the local SQLite database.
- Generate deterministic, inspectable interview questions from stored opening, company, CV/profile, and application context where available.
- Provide structured feedback and a numeric score for submitted answers.
- Keep API routes thin and persistence/domain logic separated.
- Keep the first implementation deterministic and testable without requiring a live LLM.
- Preserve local-first behavior; SQLite remains the source of truth.

## Scope arbitration
- Do not build the Interview Prep UI in this item; that belongs to `EVO-0036`.
- Do not implement company research briefs or techniques library in this item; that belongs to `EVO-0035`.
- Do not claim full LLM recruiter realism until a local-model prompt path is implemented and tested.
- Do not add cloud model dependencies or hidden network calls.
- Do not rely on Google Sheets as interview state.
- Do not implement workflow pipeline integration unless a later slice explicitly narrows it.
- Do not overclaim job-description precision: use stored opening evidence only, and record when context is partial.

## Acceptance criteria
- [x] `EVO-0034-A` creates the item tracker, records inspected contracts, locks exclusions, and updates master/session tracking.
- [x] `interview_sessions` persistence exists with additive schema coverage and migration discipline.
- [x] `simulation_responses` persistence exists with answer, feedback, score, and ordering semantics.
- [x] A deterministic simulation engine can start a session with at least 5 questions for an opening or application context.
- [x] A deterministic feedback engine scores submitted answers and returns structured improvement notes.
- [x] API endpoints for schedule/detail/start/respond/feedback are covered by `unittest`.
- [x] Existing CV, applications, workflow, and UI validations remain green in targeted validation.
- [x] `.\.venv\Scripts\python.exe dev.py validate` passes on the current repository state.
- [x] Work is committed and pushed before any slice is reported complete.

## Prompt slices
- A: inspect current API/DB/CV/application contracts, create this tracker, lock exclusions, update master/session tracking, validate, commit, push, and confirm CI.
- B: implement the backend foundation only: additive schema, persistence helpers, deterministic simulation/feedback service, API routes, and targeted tests.
- C: run full validation, update tracking, push, confirm CI, and leave `EVO-0035-A` as the next executable prompt.

## Work log
### Session 2026-04-19 23:54
- Started `EVO-0034-A` on `feature/evo-0034-interview-simulation`.
- Inspected durable execution docs, roadmap, target architecture, API layer, UI specification, database schema/bootstrap, server route wiring, CV route precedent, and relevant tests.
- Confirmed no existing interview backend package, route module, or persistence tables are present.
- Locked `EVO-0034` to backend simulation/session/response/feedback foundation only.
- Explicitly excluded Interview Prep UI, company briefs, techniques library, salary preparation, hidden network calls, and unverified LLM realism from this item.
- Created and pushed tracking commit `85b30c9`.
- Confirmed GitHub Actions CI run `24640492680` succeeded on commit `85b30c9`.

### Session 2026-04-20 00:55
- Started `EVO-0034-B` on `feature/evo-0034-interview-simulation`.
- Added schema version `14` with additive `interview_sessions` and `simulation_responses` tables.
- Added interview persistence helpers for scheduling, simulation start state, ordered responses, and summary completion state.
- Added deterministic local interview simulation service using stored company, opening, application, and CV profile evidence only.
- Added bounded `/api/v1/interview/*` backend routes for upcoming sessions, scheduling, detail, simulation start, response submission, and feedback.
- Added `unittest` coverage for persistence/service behavior and API flow.
- Kept company briefs, techniques, salary preparation, UI, workflow integration, live LLM calls, and hidden network calls out of scope.
- Created and pushed implementation commit `5df8d42`.
- Confirmed GitHub Actions CI run `24641716465` succeeded on commit `5df8d42`.
- Closed `EVO-0034`; next item is `EVO-0035-A`.

## Verification notes
- `git diff --check`: OK on `EVO-0034-A` tracking state; CRLF warnings only for edited Markdown files.
- `.\.venv\Scripts\python.exe -m unittest tests.test_master_tracker -v`: OK, 56 tests.
- `.\.venv\Scripts\python.exe dev.py validate`: OK, 1903 tests plus UI bundle build and validation smoke check on `EVO-0034-A` tracking state.
- GitHub Actions CI run `24640492680`: success on `feature/evo-0034-interview-simulation` commit `85b30c9`.
- `.\.venv\Scripts\python.exe -m unittest tests.test_db_schema tests.test_workflow_run_ledger tests.test_interview_simulation tests.test_server_interview -v`: OK, 47 tests on `EVO-0034-B` implementation state.
- `.\.venv\Scripts\python.exe -m unittest tests.test_db_schema tests.test_workflow_run_ledger tests.test_cv_documents tests.test_server_cv_generation tests.test_server_interview tests.test_interview_simulation tests.test_server_applications tests.test_server_workflow tests.test_server_ui -v`: OK, 92 tests on `EVO-0034-B` implementation state.
- `.\.venv\Scripts\python.exe dev.py validate`: OK, 1910 tests plus UI bundle build and validation smoke check on `EVO-0034-B` implementation state.
- GitHub Actions CI run `24641716465`: success on `feature/evo-0034-interview-simulation` commit `5df8d42`.

## Follow-up notes
- `EVO-0035-A` should start by creating the company research and techniques tracker while keeping it separate from the completed simulation backend.
- API docs describe a wider coaching surface than this item should implement; keep `EVO-0034-B` limited to simulation sessions, responses, feedback, and score.
- `EVO-0035` should handle company briefs and techniques.
- `EVO-0036` should handle the React Interview Prep page.
