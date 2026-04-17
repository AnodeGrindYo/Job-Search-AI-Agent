# EVO-0031 - CV generation per opening

## Metadata
- Status: DONE
- Phase: 7
- Branch: feature/evo-0031-cv-generation-per-opening
- Related docs: docs/evolution/00_vision.md, docs/evolution/02_target_architecture.md, docs/evolution/04_api_layer.md, docs/evolution/05_implementation_roadmap.md
- Depends on: EVO-0024, EVO-0030, INIT-0070

## Scope
- Add an additive `cv_documents` persistence surface for generated CV variants linked to a job opening
- Generate a bounded CV payload per qualified opening from the stored `cv_profile` plus the opening evidence already persisted in `job_openings`
- Expose a backend-first `POST /api/v1/cv/generate` and `GET /api/v1/cv/documents` contract
- Compute and persist an explicit ATS-oriented score/explanation for each generated CV
- Add the bounded `cv_generation` workflow step before `candidate_generation`, without claiming end-to-end autonomous application delivery in the same item

## Scope arbitration
- This item must consume the existing `cv_profile` contract from `EVO-0030`; it must not widen `/api/v1/profile`
- This item must rely only on the currently persisted opening evidence, notably `job_openings.description_text`, and must not pretend a richer per-opening detail-fetch architecture already exists beyond `INIT-0070`
- PDF rendering/download stays in `EVO-0032`; this item should only prepare stored document content and metadata
- The CV Builder UI stays in `EVO-0033`; `EVO-0031` is backend and workflow only
- Cover-letter generation remains `EVO-0025`; if the worker step rename from `motivation_letters` to `candidate_generation` becomes necessary, it must be handled explicitly and truthfully

## Acceptance criteria
- [x] A persisted `cv_documents` contract exists in SQLite with opening linkage, template/language metadata, CV content payload, and ATS score fields
- [x] The backend exposes bounded `POST /api/v1/cv/generate` and `GET /api/v1/cv/documents` routes
- [x] Generating against two materially different openings can produce different stored CV variants from the same base profile
- [x] The worker exposes an additive `cv_generation` step without regressing the current CLI or workflow controls
- [x] Automated `unittest` coverage exists for persistence, API behavior, and variation/ATS scoring behavior
- [x] `.\.venv\Scripts\python.exe dev.py validate` passes on the current repository state
- [x] Work is committed and pushed before the item is marked `DONE`

## Prompt slices
- A: inspect current CV/opening/workflow seams, open dedicated tracking, and lock the bounded schema/API scope
- B: implement the bounded `cv_documents` persistence, generation service, ATS scoring, and backend/workflow surfaces
- C: add/finish tests, validate, close tracking, commit, and push

## Work log
- Session 2026-04-12 10:20
- Started `EVO-0031-A` on `feature/evo-0031-cv-generation-per-opening`
- Inspected the current `cv_profile` backend, opening detail contract, workflow step list, and target CV docs in the evolution specs
- Locked `EVO-0031` to an additive backend-first scope around `cv_documents`, `POST /api/v1/cv/generate`, `GET /api/v1/cv/documents`, ATS scoring metadata, and a bounded `cv_generation` workflow step
- Explicitly recorded that this item will consume only the currently persisted opening evidence baseline and will not claim PDF rendering or CV Builder UI work
- Reran `.\.venv\Scripts\python.exe dev.py validate` on the branch state after opening the tracking item and switching to the dedicated branch
- Session 2026-04-17 16:20
- Completed `EVO-0031-B` implementation on `feature/evo-0031-cv-generation-per-opening`
- Added SQLite schema version 13 with additive `cv_documents` persistence and JSON payload fields for profile snapshot, opening snapshot, generated content, ATS keywords, missing keywords, and generation notes
- Added deterministic local CV generation from the stored `cv_profile` plus persisted `job_openings` evidence, including explicit ATS scoring and per-opening variation behavior
- Added bounded backend routes `POST /api/v1/cv/generate` and `GET /api/v1/cv/documents`
- Added additive workflow integration through `cv_generation`, `max_cv_generations`, live reporter output, settings defaults, workflow API payloads, CLI flags, and planner fallback order
- Added persistence, service, API, schema, workflow, and regression coverage, including a date-stable analytics test fix required by the current date window

## Verification notes
- `.\.venv\Scripts\python.exe dev.py validate`: OK on the `EVO-0031-A` tracking state
- Commit: `c52142f` (`EVO-0031: start cv generation item`)
- `.\.venv\Scripts\python.exe -m unittest tests.test_cv_documents tests.test_server_cv_generation tests.test_server_cv_profile tests.test_workflow_autopilot tests.test_workflow_run_continuously tests.test_server_workflow tests.test_server_settings tests.test_workflow_run_ledger tests.test_db_schema tests.test_planner -v`: OK
- `.\.venv\Scripts\python.exe -m unittest tests.test_server_dashboard_analytics.ServerDashboardAnalyticsTests.test_discovery_analytics_returns_daily_series -v`: OK
- `.\.venv\Scripts\python.exe dev.py validate`: OK on the final `EVO-0031-B` tracking state
- Commit: `4789e89` (`EVO-0031: add cv generation backend`)
- Commit: `d6ab599` (`EVO-0031: record cv generation implementation`)
- GitHub Actions CI run `24576493152`: success on `feature/evo-0031-cv-generation-per-opening`
- Commit: `7b8defa` (`EVO-0031: close cv generation item`)
- GitHub Actions CI run `24582664154`: success on final `EVO-0031` branch HEAD

## Follow-up notes
- `EVO-0032` should consume stored `cv_documents` records for PDF rendering instead of regenerating CV content from scratch
- If richer opening-detail persistence becomes mandatory for ATS quality, open a bounded follow-up item instead of widening `EVO-0031` implicitly
- `EVO-0031` is closed; downstream PDF rendering begins in `EVO-0032`
