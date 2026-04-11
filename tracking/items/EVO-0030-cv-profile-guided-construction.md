# EVO-0030 - CV profile and guided construction

## Metadata
- Status: DONE
- Phase: 7
- Branch: feature/evo-0030-cv-profile-guided-construction
- Related docs: docs/evolution/02_target_architecture.md, docs/evolution/03_ui_specification.md, docs/evolution/04_api_layer.md, docs/evolution/05_implementation_roadmap.md
- Depends on: EVO-0024, EVO-0028

## Scope
- Add a dedicated persisted CV profile surface separate from the existing qualification-only `user_profile`
- Support guided question/answer collection for experiences, education, languages, certifications, and CV-facing skills
- Expose a bounded `GET/PUT /api/v1/cv/profile` backend contract for later CV generation work
- Keep this item focused on profile construction and persistence only; generated CV documents belong to `EVO-0031+`

## Scope arbitration
- This item must not overload `/api/v1/profile`, which remains the qualification/prospecting profile contract from `EVO-0024`
- It must introduce an additive CV profile persistence/API contract instead of silently widening the existing singleton `user_profile` table
- It must stay backend-first; no CV Builder UI page is in scope here
- It must not claim full autonomous application generation, which still depends on `EVO-0031`, `EVO-0032`, and the documented application gaps

## Acceptance criteria
- [x] A dedicated persisted CV profile contract exists in SQLite
- [x] The backend exposes bounded `GET /api/v1/cv/profile` and `PUT /api/v1/cv/profile`
- [x] The stored CV profile supports guided raw-answer capture plus normalized professionalized fields
- [x] Automated `unittest` coverage exists for persistence and API behavior
- [x] `.\.venv\Scripts\python.exe dev.py validate` passes on the current repository state
- [x] Work is committed and pushed before the item is marked `DONE`

## Prompt slices
- A: inspect seams, lock additive contracts, open tracking and branch
- B: implement bounded CV profile persistence and API foundation
- C: add tests, validate, close tracking, commit, and push

## Work log
- Session 2026-04-11 20:10
- Started `EVO-0030-A` on `feature/evo-0030-cv-profile-guided-construction`
- Inspected the current `user_profile` singleton, `/api/v1/profile`, and the CV target contracts in the evolution docs
- Locked the item to an additive `/api/v1/cv/profile` backend surface so the qualification profile remains stable
- Reran `.\.venv\Scripts\python.exe dev.py validate` on the branch state after opening the tracking item
- Session 2026-04-11 20:45
- Added a dedicated `cv_profile` singleton table and persistence module for normalized CV data plus guided raw answers
- Added bounded `GET /api/v1/cv/profile` and `PUT /api/v1/cv/profile` routes without widening `/api/v1/profile`
- Added `unittest` coverage for CV profile persistence, CV profile API behavior, and schema bootstrap expectations
- Reran targeted scope tests and full repository validation on the current branch state
- Session 2026-04-12 09:05
- Confirmed from the user-provided GitHub Actions screenshot that CI runs `#173` and `#174` were green for commits `82ac6b4` and `56f3df8`
- Closed `EVO-0030` after updating the trackers for the completed backend foundation

## Verification notes
- `.\.venv\Scripts\python.exe dev.py validate`: OK on the `EVO-0030-A` tracking state
- `.\.venv\Scripts\python.exe -m unittest tests.test_cv_profile tests.test_server_cv_profile tests.test_server_profile tests.test_workflow_run_ledger -v`: OK
- `.\.venv\Scripts\python.exe dev.py validate`: OK on the `EVO-0030-B` implementation state
- GitHub Actions CI: user-confirmed green via screenshot for workflow runs `#173` (`82ac6b4`) and `#174` (`56f3df8`)

## Follow-up notes
- `EVO-0031` should consume this CV profile contract instead of extending `/api/v1/profile`
- If guided Q&A later needs a richer conversational state machine, open it as a bounded follow-up instead of widening this item implicitly
