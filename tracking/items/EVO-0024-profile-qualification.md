# EVO-0024 - Profile and opening qualification

## Metadata
- Status: IN PROGRESS
- Phase: 6
- Branch: feature/evo-0024-profile-qualification
- Related docs: docs/evolution/02_target_architecture.md, docs/evolution/04_api_layer.md, docs/evolution/05_implementation_roadmap.md
- Depends on: INIT-0070

## Scope
- Add singleton `user_profile` storage in the local SQLite schema
- Add backend profile CRUD helpers under `src/app/qualification/`
- Add bounded qualification filters and orchestrator logic for openings
- Expose the first profile and qualification API endpoints under `/api/v1/profile` and `/api/v1/qualification/*`
- Cover the backend foundation with `unittest`

## Scope arbitration
- This branch currently implements the backend foundation plus workflow integration for `EVO-0024`
- It does not yet expose the full read contract described in `docs/evolution/04_api_layer.md`
- It does not yet include the future UI page, which belongs to `EVO-0028`

## Acceptance criteria
- [x] `user_profile` exists in the DB bootstrap contract
- [x] Profile CRUD helpers exist and round-trip against SQLite
- [x] Qualification filters exist for geography, salary, and blacklist keywords
- [x] The first API endpoints exist for `GET/PUT /api/v1/profile` and bounded qualification execution
- [x] Targeted `unittest` coverage exists for profile CRUD, filters, orchestrator, and API routes
- [x] `.\.venv\Scripts\python.exe dev.py validate` passes on the current repository state
- [x] Continuous worker includes the `qualification` step after `crawl_openings`
- [x] Workflow control/UI step lists include the new step
- [ ] The richer qualification read endpoints (`queue`, `matched`, `rejected`, `stats`) exist
- [ ] Work committed and pushed before status changes to `DONE`
- [ ] GitHub Actions CI green for the final branch HEAD before status changes to `DONE`

## Prompt slices
- A: schema + qualification backend foundation + first API routes + tests
- B: worker integration + workflow tests + machine UI step list alignment
- C: richer qualification read endpoints + tracking close + CI confirmation

## Work log
- Started `EVO-0024` on `feature/evo-0024-profile-qualification`
- Added additive `user_profile` table to `schema.sql`
- Extended `bootstrap.py` so `user_profile` is part of the required schema contract
- Added `src/app/qualification/profile.py` for singleton profile persistence
- Added `src/app/qualification/qualifier.py` with geography, salary, and blacklist filters plus `qualify_openings()`
- Added `src/app/server/routes/profile.py` with `GET/PUT /api/v1/profile`, `GET /api/v1/qualification/summary`, and `POST /api/v1/qualification/run`
- Registered the profile router in the FastAPI API tree
- Added `tests/test_qualification.py`
- Added `tests/test_server_profile.py`
- Repaired validate regressions left by the interrupted work (`tests/test_llm_job_extractor.py`, `tests/test_workflow_run_ledger.py`)
- Integrated `qualification` into the continuous worker directly after `crawl_openings`
- Updated live console step labels and result formatting for the new workflow step
- Updated workflow/autopilot test suites to assert the 10-step worker order
- Updated `ui/src/app/machine.tsx` so the machine page exposes the new step and tracked-step count

## Verification notes
- `.\.venv\Scripts\python.exe -m unittest tests.test_llm_job_extractor tests.test_workflow_run_ledger tests.test_qualification tests.test_server_profile -v`: OK
- `.\.venv\Scripts\python.exe dev.py validate`: OK
- Implementation commit: `99077a2` on `feature/evo-0024-profile-qualification`
- Pushed to remote: `feature/evo-0024-profile-qualification`
- GitHub Actions CI run `24241952310`: success on branch HEAD `99077a20b30dbacce4436f3b784003dee10a4011`
- `.\.venv\Scripts\python.exe -m unittest tests.test_workflow_autopilot tests.test_workflow_run_continuously tests.test_qualification tests.test_server_profile tests.test_server_workflow -v`: OK
- `.\.venv\Scripts\python.exe dev.py validate`: OK after workflow integration
- Implementation commit: `2e04940` on `feature/evo-0024-profile-qualification`
- GitHub Actions CI run `24243657305`: success on branch HEAD `2e049406f95220d5e865e07a8aeb7fafdaa5d212`

## Follow-up notes
- `EVO-0024-C` should add the richer qualification read endpoints (`queue`, `matched`, `rejected`, `stats`) before this item can be closed
- `INIT-0070` solved baseline opening-description persistence, but it did not create a guaranteed per-opening full-detail fetch architecture
