# Evolution Progress Memory

## Current state
- Current branch: feature/evo-0003-api-companies-read
- Current implementation item: EVO-0003 IN REVIEW
- Current evolution item: WAITING FOR COMMIT/PUSH/CI -> EVO-0003
- Current phase: 1

## What is done
- Persistent execution system added to the repository
- Execution protocol written in `docs/evolution/07_execution_system.md`
- Prompt catalog written in `docs/evolution/08_prompt_catalog.md`
- `docs/evolution/README.md` updated to index the new docs
- Validation baseline confirmed green in the required repository `.venv`
- Local fix implemented for the Linux CI PDF unicode fallback issue
- Targeted `tests.test_letter_pdf` and full `dev.py validate` rerun successfully
- FastAPI skeleton added with app factory, health route, and `serve` CLI
- FastAPI/uvicorn dependencies installed in the repository `.venv`
- Targeted server tests and full `dev.py validate` rerun successfully
- Internal event bus added with explicit event taxonomy, channel mapping, and FastAPI app-state wiring
- Targeted event bus tests and full `dev.py validate` rerun successfully
- Read-only companies API added with pagination, filters, nested intelligence/openings/applications endpoints, and DB request dependency
- Targeted companies API tests and full `dev.py validate` rerun successfully

## What remains
- Commit, push, and confirm GitHub Actions CI for `EVO-0003`

## Blockers
- None at the moment

## Next prompt
- Push `feature/evo-0003-api-companies-read`, wait for CI on the current `HEAD`, then close `EVO-0003` and advance to `EVO-0004-A`

## Validation snapshot
- `.\.venv\Scripts\python.exe -m unittest tests.test_server_companies -v`: OK
- `.\.venv\Scripts\python.exe -m unittest tests.test_server_health -v`: OK
- `.\.venv\Scripts\python.exe dev.py validate`: OK
- Current repo state includes the read-only companies API and remains validation-green locally
