# Evolution Progress Memory

## Current state
- Current branch: feature/evo-0004-api-openings-read
- Current implementation item: EVO-0004 DONE
- Current evolution item: READY TO START -> EVO-0005-A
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

## What remains
- Start `EVO-0005-A`

## Blockers
- None at the moment

## Next prompt
- Run `EVO-0005-A` from `docs/evolution/08_prompt_catalog.md`

## Validation snapshot
- `.\.venv\Scripts\python.exe -m unittest tests.test_server_openings -v`: OK
- `.\.venv\Scripts\python.exe -m unittest tests.test_server_companies -v`: OK
- `.\.venv\Scripts\python.exe -m unittest tests.test_server_health -v`: OK
- `.\.venv\Scripts\python.exe dev.py validate`: OK
- `gh run watch 24111056948 --interval 15`: OK
