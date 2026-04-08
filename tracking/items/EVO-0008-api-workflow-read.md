# EVO-0008 - API Workflow (read)

## Metadata
- Status: DONE
- Phase: 1
- Branch: feature/evo-0008-api-workflow-read
- Related docs: docs/evolution/04_api_layer.md
- Depends on: EVO-0001

## Scope
- `GET /api/v1/workflow/status` - current worker status
- `GET /api/v1/workflow/runs` - workflow cycle history
- `GET /api/v1/workflow/runs/:id` - workflow run detail with ordered steps
- `GET /api/v1/workflow/runs/latest` - latest workflow run detail
- Route file: `src/app/server/routes/workflow.py`
- Tests: `tests/test_server_workflow.py`

## Acceptance criteria
- [x] Status endpoint returns running/stopped + metadata
- [x] Runs list supports pagination and filtering
- [x] Run detail includes ordered steps
- [x] `tests.test_server_workflow` passes
- [x] `python dev.py validate` passes on the current repository state
- [x] Work committed and pushed before status changes to `DONE`
- [x] GitHub Actions CI green for the final branch HEAD before status changes to `DONE`

## Work log
- Added `src/app/server/routes/workflow.py`
- Registered the workflow router in the FastAPI route assembly
- Reused workflow ledger persistence and worker lock/stop helpers
- Added `tests/test_server_workflow.py`

## Verification notes
- `.\.venv\Scripts\python.exe -m unittest tests.test_server_workflow -v` -> OK
- `.\.venv\Scripts\python.exe dev.py validate` -> OK

## Delivery
- Implementation commit: `4e1238b` (`EVO-0008: add read-only workflow API`)
- GitHub Actions CI: run `24137423027` -> `success`
