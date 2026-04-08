# Evolution Progress Memory

## Current state
- Current branch: feature/evo-0006-api-sources-candidates-read
- Current implementation item: EVO-0006 IN_REVIEW
- Current evolution item: WAITING FOR CI -> EVO-0006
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
- GitHub Actions confirmed green for `EVO-0004` implementation commit `40738e3`
- Read-only applications API added with pagination, filters, detail endpoint, and company/opening metadata
- Targeted applications API tests and full `dev.py validate` rerun successfully
- GitHub Actions confirmed green for `EVO-0005` implementation commit `db80068`
- Read-only sources API added with pagination, filters, detail endpoint, counts, and planning override data
- Read-only candidates API added with pagination, filters, detail endpoint, and promoted-source metadata
- Targeted sources/candidates API tests and full `dev.py validate` rerun successfully

## What remains
- Push `EVO-0006`, wait for GitHub Actions CI, then record the final green status

## Blockers
- None right now; waiting for commit, push, and CI on `EVO-0006`

## Next prompt
- If CI is green, close `EVO-0006` and move to `EVO-0007-A`

## Validation snapshot
- `.\.venv\Scripts\python.exe -m unittest tests.test_server_sources_candidates -v`: OK
- `.\.venv\Scripts\python.exe -m unittest tests.test_server_applications -v`: OK
- `.\.venv\Scripts\python.exe -m unittest tests.test_server_openings -v`: OK
- `.\.venv\Scripts\python.exe dev.py validate`: OK
