# EVO-0007 - API Dashboard + Analytics (read)

## Meta
- ID: EVO-0007
- Phase: 1
- Status: DONE
- Branch: feature/evo-0007-api-dashboard-analytics-read
- Prompt source: `docs/evolution/08_prompt_catalog.md`

## Scope
- Add read-only dashboard and analytics API routes
- Reuse existing SQLite tables and workflow ledger data
- Add bounded integration tests with `unittest`

## Endpoints
- `GET /api/v1/dashboard`
- `GET /api/v1/analytics/discovery`
- `GET /api/v1/analytics/pipeline`
- `GET /api/v1/analytics/sources`
- `GET /api/v1/analytics/funnel`
- `GET /api/v1/analytics/machine`

## Acceptance criteria
- `dashboard` returns stable aggregate counts, machine metrics, deltas, last cycle, and worker status
- `analytics/discovery` returns daily discovery series and totals
- `analytics/pipeline` returns stable workflow step duration aggregates
- `analytics/sources` returns per-source yield metrics plus summary data
- `analytics/funnel` returns grouped application funnel counts and ratios
- `analytics/machine` returns machine metrics derived from current repository state
- Integration tests cover empty state and bounded happy paths
- `python dev.py validate` passes on the current repository state
- Work is committed and pushed before status changes to `DONE`
- GitHub Actions CI is green for the final branch HEAD before status changes to `DONE`

## Implementation notes
- Added `src/app/server/routes/dashboard.py`
- Registered the dashboard/analytics router in the FastAPI route assembly
- Reused `workflow_runs`, `workflow_run_steps`, `sources_registry`, `source_candidates`, `job_openings`, and `applications`
- Added `tests/test_server_dashboard_analytics.py`

## Verification notes
- `.\.venv\Scripts\python.exe -m unittest tests.test_server_dashboard_analytics -v` -> OK
- `.\.venv\Scripts\python.exe dev.py validate` -> OK
- `gh run watch 24134024741 --interval 15` -> OK

## Delivery
- Implementation commit: `25eaf92`
- GitHub Actions CI run: `24134024741`
- Final status: DONE

## Follow-up
- Next item after completion: `EVO-0008-A`
