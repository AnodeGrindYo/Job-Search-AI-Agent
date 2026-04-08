# Evolution Progress Memory

## Current state
- Current branch: feature/evo-0004-api-openings-read
- Current implementation item: EVO-0004 IN_REVIEW
- Current evolution item: WAITING FOR CI -> EVO-0004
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
- Read-only openings API added with pagination, filters, search, detail endpoint, and source/company metadata
- Targeted openings API tests and full `dev.py validate` rerun successfully

## What remains
- Wait for GitHub Actions on the current `EVO-0004` head
- If green, mark `EVO-0004` done and move to `EVO-0005-A`

## Blockers
- None at the moment

## Next prompt
- Record the CI result for `EVO-0004`, then continue to `EVO-0005-A`

## Validation snapshot
- `.\.venv\Scripts\python.exe -m unittest tests.test_server_openings -v`: OK
- `.\.venv\Scripts\python.exe -m unittest tests.test_server_companies -v`: OK
- `.\.venv\Scripts\python.exe -m unittest tests.test_server_health -v`: OK
- `.\.venv\Scripts\python.exe dev.py validate`: OK
- GitHub Actions pending for the current `EVO-0004` branch head
