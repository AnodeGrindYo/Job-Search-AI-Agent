# EVO-0024 - Profile and opening qualification

## Metadata
- Status: DONE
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
- This branch implements the backend foundation, workflow integration, and richer read endpoints for `EVO-0024`
- It still does not include the future UI page, which belongs to `EVO-0028`

## Acceptance criteria
- [x] `user_profile` exists in the DB bootstrap contract
- [x] Profile CRUD helpers exist and round-trip against SQLite
- [x] Qualification filters exist for geography, salary, and blacklist keywords
- [x] The first API endpoints exist for `GET/PUT /api/v1/profile` and bounded qualification execution
- [x] Targeted `unittest` coverage exists for profile CRUD, filters, orchestrator, and API routes
- [x] `.\.venv\Scripts\python.exe dev.py validate` passes on the current repository state
- [x] Continuous worker includes the `qualification` step after `crawl_openings`
- [x] Workflow control/UI step lists include the new step
- [x] The richer qualification read endpoints (`queue`, `matched`, `rejected`, `stats`) exist
- [x] Work committed and pushed before status changes to `DONE`
- [x] GitHub Actions CI green for the final branch HEAD before status changes to `DONE`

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
- Added `GET /api/v1/qualification/queue`, `GET /api/v1/qualification/matched`, `GET /api/v1/qualification/rejected`, and `GET /api/v1/qualification/stats`
- Extended `tests/test_server_profile.py` with queue/matched/rejected/stats coverage and pagination assertions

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
- `.\.venv\Scripts\python.exe -m unittest tests.test_server_profile -v`: OK after adding qualification read endpoints
- `.\.venv\Scripts\python.exe dev.py validate`: OK after adding qualification read endpoints
- Implementation commit: `8850326` on `feature/evo-0024-profile-qualification`
- GitHub Actions CI run `24246890293`: success on branch HEAD `88503262c204943182715418cf1e10a0fcdddacb`

## Follow-up notes
- `EVO-0028` should add the UI page for editing and inspecting this profile/qualification contract
- `INIT-0070` solved baseline opening-description persistence, but it did not create a guaranteed per-opening full-detail fetch architecture
