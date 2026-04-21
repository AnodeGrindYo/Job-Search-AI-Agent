# EVO-0035 - Company research and interview techniques

## Metadata
- Status: DONE
- Phase: 8
- Branch: feature/evo-0035-company-research-techniques
- Related docs: docs/evolution/02_target_architecture.md, docs/evolution/03_ui_specification.md, docs/evolution/04_api_layer.md, docs/evolution/05_implementation_roadmap.md, docs/evolution/07_execution_system.md, docs/evolution/08_prompt_catalog.md
- Depends on: EVO-0034

## Current inspected baseline
- `EVO-0034` added the bounded interview simulation backend on `src/app/interview_simulation.py`.
- Existing interview API routes are in `src/app/server/routes/interview.py`.
- Existing interview routes cover upcoming sessions, scheduling, session detail, simulation start, simulation response submission, and simulation feedback.
- `company-brief`, `techniques`, `techniques/{id}`, and `salary-prep` routes now exist.
- Dedicated `src/app/interview_coach/` services now cover company briefs, techniques, and salary preparation.
- `interview_sessions` stores a local context snapshot and questions, which can be reused as evidence for company briefs and salary preparation.
- Opening descriptions remain best-available stored local evidence, not guaranteed exhaustive source detail.

## Scope
- Add backend-only interview preparation support on top of persisted local evidence.
- Generate inspectable company briefs for an interview session from stored company, opening, application, CV profile, and simulation context where available.
- Provide a deterministic techniques library for STAR, storytelling, mirroring, stress management, trap questions, and salary negotiation preparation.
- Provide bounded salary preparation for an interview session using stored salary/profile/opening evidence only.
- Keep API routes thin and keep reusable preparation logic outside route handlers.
- Preserve local-first behavior; SQLite remains the source of truth for sessions and stored evidence.
- Record context warnings when preparation is based on partial local evidence.

## Scope arbitration
- Do not build the Interview Prep UI in this item; that belongs to `EVO-0036`.
- Do not add live web research, cloud model calls, hidden network calls, or scraper/browser behavior.
- Do not claim external salary benchmarking unless a later item adds a verified salary dataset or source.
- Do not claim full company culture accuracy; company briefs must expose their evidence level and warnings.
- Do not add workflow/autopilot integration in this item.
- Do not alter Google Sheets projections; interview preparation state remains local-first.
- Do not expand profile subsection APIs; `INIT-0071` still tracks that missing rich profile backend.

## Acceptance criteria
- [x] `EVO-0035-A` creates the item tracker, records inspected contracts, locks exclusions, and updates master/session tracking.
- [x] A company brief backend service exists and is covered by `unittest`.
- [x] `GET /api/v1/interview/{id}/company-brief` returns a deterministic evidence-based brief or a clear expected error.
- [x] A deterministic techniques library exists with stable IDs, categories, usage guidance, and example prompts.
- [x] `GET /api/v1/interview/techniques` and `GET /api/v1/interview/techniques/{id}` are covered by `unittest`.
- [x] Salary preparation returns constraints, talking points, risks, scripts, and warnings from stored local evidence only.
- [x] `POST /api/v1/interview/{id}/salary-prep` is covered by `unittest`.
- [x] Existing interview simulation, CV, applications, workflow, and UI validations remain green.
- [x] `.\.venv\Scripts\python.exe dev.py validate` passes on the current repository state.
- [x] Work is committed and pushed before any slice is reported complete.

## Prompt slices
- A: inspect existing interview/API/profile/contracts, create this tracker, split implementation into small endpoint-focused slices, update master/session tracking, validate, commit, push, and confirm CI.
- B: implement the company brief service and `GET /api/v1/interview/{id}/company-brief` with targeted tests only.
- C: implement the deterministic techniques library and `GET /api/v1/interview/techniques` plus `GET /api/v1/interview/techniques/{id}` with targeted tests only.
- D: implement salary preparation and `POST /api/v1/interview/{id}/salary-prep` with targeted tests only.
- E: run full validation, update tracking, push, confirm CI, and leave `EVO-0036-A` as the next executable prompt.

## Work log
### Session 2026-04-20 14:03
- Started `EVO-0035-A` on `feature/evo-0035-company-research-techniques`.
- Inspected durable execution docs, master tracker, session memory, roadmap, prompt catalog, target architecture, UI specification, API layer, and the completed `EVO-0034` interview simulation routes/service/tests.
- Confirmed no existing company brief, techniques, or salary prep backend endpoints exist.
- Split implementation into endpoint-focused slices because the generic item scope touches multiple API contracts.
- Locked `EVO-0035` to backend preparation only: company brief, techniques library, salary prep, deterministic local evidence, and tests.
- Explicitly excluded UI work, live research, hidden network calls, external salary benchmarks, workflow integration, Google Sheets projection changes, and rich profile subsection expansion.

### Session 2026-04-20 16:51
- Implemented `EVO-0035-B` as a bounded company brief backend slice.
- Added `app.interview_coach.company_research.build_company_brief` to assemble deterministic interview preparation from stored local company, opening, application, company intelligence, CV profile, and session snapshot evidence.
- Added `GET /api/v1/interview/{id}/company-brief` as a thin route returning the brief or `INTERVIEW_SESSION_NOT_FOUND`.
- Added `unittest` coverage for complete local evidence, partial company-only evidence, missing sessions, API success, and API 404 behavior.
- Kept live research, hidden network calls, model calls, workflow integration, UI changes, salary preparation, and techniques endpoints out of this slice.

### Session 2026-04-20 18:09
- Implemented `EVO-0035-C` as a bounded deterministic techniques library slice.
- Added stable technique IDs for STAR, storytelling, mirroring, stress management, trap questions, and salary negotiation framing.
- Added `GET /api/v1/interview/techniques` with optional category filtering.
- Added `GET /api/v1/interview/techniques/{id}` with `INTERVIEW_TECHNIQUE_NOT_FOUND` handling.
- Added `unittest` coverage for library order, detail shape, category filtering, defensive copies, API success, API filtering, API detail, and API 404 behavior.
- Kept salary preparation, persistence, workflow integration, UI changes, live research, hidden network calls, and model calls out of this slice.

### Session 2026-04-21 06:10
- Implemented `EVO-0035-D` as a bounded salary preparation backend slice.
- Added `app.interview_coach.salary_preparation.build_salary_preparation` to return local-only compensation constraints, talking points, risks, scripts, questions, evidence sources, and context warnings.
- Added `POST /api/v1/interview/{id}/salary-prep` as a thin route returning preparation data or `INTERVIEW_SESSION_NOT_FOUND`.
- Used stored local evidence only: interview session, company, opening salary fields, application, CV profile, and user profile salary constraints.
- Explicitly returned `external_research_used: false`, `market_benchmark_used: false`, and `external_benchmark: null`.
- Added `unittest` coverage for complete salary evidence, partial/missing salary evidence, missing sessions, API success, and API 404 behavior.
- Kept UI, workflow integration, schema changes, persistence changes, Google Sheets changes, live research, hidden network calls, and model calls out of this slice.

## Verification notes
- `git diff --check`: OK on `EVO-0035-A` tracking state; CRLF warnings only for edited Markdown files.
- `.\.venv\Scripts\python.exe -m unittest tests.test_master_tracker -v`: OK, 56 tests on `EVO-0035-A` tracking state.
- `.\.venv\Scripts\python.exe dev.py validate`: OK, 1910 tests plus UI bundle build and validation smoke check on `EVO-0035-A` tracking state.
- GitHub Actions CI run `24666425925`: success on `feature/evo-0035-company-research-techniques` commit `4436ab7`.
- `.\.venv\Scripts\python.exe -m unittest tests.test_interview_company_brief tests.test_server_interview -v`: OK, 9 tests on `EVO-0035-B` implementation state.
- `.\.venv\Scripts\python.exe -m unittest tests.test_interview_company_brief tests.test_interview_simulation tests.test_server_interview tests.test_db_schema tests.test_workflow_run_ledger -v`: OK, 52 tests on `EVO-0035-B` implementation state.
- `git diff --check`: OK on `EVO-0035-B` implementation state; CRLF warnings only for edited text files.
- `.\.venv\Scripts\python.exe dev.py validate`: OK on `EVO-0035-B` implementation state.
- Implementation commit `6e19104` pushed on `feature/evo-0035-company-research-techniques`.
- GitHub Actions CI run `24673924283`: success on `EVO-0035-B` implementation commit `6e19104`.
- Tracking close commit `5dff1aa` pushed on `feature/evo-0035-company-research-techniques`.
- GitHub Actions CI run `24675058147`: success on `EVO-0035-B` tracking close commit `5dff1aa`.
- `.\.venv\Scripts\python.exe -m unittest tests.test_interview_techniques tests.test_server_interview -v`: OK, 15 tests on `EVO-0035-C` implementation state.
- `.\.venv\Scripts\python.exe -m unittest tests.test_interview_techniques tests.test_interview_company_brief tests.test_interview_simulation tests.test_server_interview tests.test_db_schema tests.test_workflow_run_ledger -v`: OK, 61 tests on `EVO-0035-C` implementation state.
- `git diff --check`: OK on `EVO-0035-C` implementation state; CRLF warnings only for edited text files.
- `.\.venv\Scripts\python.exe dev.py validate`: OK on `EVO-0035-C` implementation state.
- Implementation commit `a1260c0` pushed on `feature/evo-0035-company-research-techniques`.
- GitHub Actions CI run `24677665790`: success on `EVO-0035-C` implementation commit `a1260c0`.
- Tracking close commit `3a7332d` pushed on `feature/evo-0035-company-research-techniques`.
- GitHub Actions CI run `24678720592`: success on `EVO-0035-C` tracking close commit `3a7332d`.
- `.\.venv\Scripts\python.exe -m unittest tests.test_interview_salary_preparation tests.test_server_interview -v`: OK, 15 tests on `EVO-0035-D` implementation state.
- `.\.venv\Scripts\python.exe -m unittest tests.test_interview_salary_preparation tests.test_interview_techniques tests.test_interview_company_brief tests.test_interview_simulation tests.test_server_interview tests.test_db_schema tests.test_qualification tests.test_server_profile -v`: OK, 66 tests on `EVO-0035-D` implementation state.
- `git diff --check`: OK on `EVO-0035-D` implementation state; CRLF warnings only for edited text files.
- `.\.venv\Scripts\python.exe dev.py validate`: OK, 1929 tests plus UI bundle build and validation smoke check on `EVO-0035-D` implementation state.
- Implementation commit `72051da` pushed on `feature/evo-0035-company-research-techniques`.
- GitHub Actions CI run `24703208797`: success on `EVO-0035-D` implementation commit `72051da`.
- GitHub Actions CI annotation remains: Node.js 20 actions deprecation for `actions/checkout@v4` and `actions/setup-python@v5`; this is workflow maintenance, not an implementation failure.

## Follow-up notes
- Company briefs must expose evidence level and context warnings, especially when opening descriptions are partial.
- Salary preparation must not present market benchmarks as verified external truth without a dedicated salary dataset/source.
- `EVO-0036-A` should consume these backend contracts from the Interview Prep UI.
