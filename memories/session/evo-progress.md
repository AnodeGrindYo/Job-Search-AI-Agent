# Evolution Progress Memory

## Current state
- Current branch: feature/evo-0007-api-dashboard-analytics-read
- Current implementation item: EVO-0007 DONE
- Current evolution item: READY TO START -> EVO-0008-A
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
- Read-only dashboard API added with aggregate counts, machine metrics, last cycle detail, and worker status
- Read-only analytics endpoints added for discovery, pipeline, sources, funnel, and machine metrics
- Targeted dashboard/analytics API tests and full `dev.py validate` rerun successfully
- GitHub Actions confirmed green for `EVO-0007` implementation commit `25eaf92`

## What remains
- Start `EVO-0008-A`

## Blockers
- None at the moment

## Next prompt
- Run `EVO-0008-A` from `docs/evolution/08_prompt_catalog.md`

## Validation snapshot
- `.\.venv\Scripts\python.exe -m unittest tests.test_server_dashboard_analytics -v`: OK
- `.\.venv\Scripts\python.exe dev.py validate`: OK
- `gh run watch 24134024741 --interval 15`: OK
