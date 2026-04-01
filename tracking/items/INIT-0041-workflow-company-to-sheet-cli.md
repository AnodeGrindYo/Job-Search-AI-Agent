# INIT-0041: Workflow company-to-sheet CLI command

## Status: done

## Scope
Add `workflow company-to-sheet` CLI command that chains:
1. Company lookup (pre-check)
2. `applications create-from-company`
3. `applications sync-sheet`
4. (optional) `openings sync-sheet`

Fail-fast orchestration with deterministic JSON summary on stdout.

## Files changed
- `src/app/cli/workflow_company_to_sheet.py` — new handler
- `src/app/cli/main.py` — register `company-to-sheet` subcommand
- `tests/test_workflow_company_to_sheet.py` — unit tests

## Verification
- [x] `python -m unittest tests.test_workflow_company_to_sheet -v` — 18 tests OK
- [x] `python -m unittest tests.test_applications_create_from_company -v` — 14 tests OK
- [x] `python -m unittest tests.test_applications_sync_sheet -v` — 16 tests OK
- [x] `python -m unittest tests.test_openings_sync_sheet -v` — 17 tests OK
- [x] `python -m unittest tests.test_workflow_refresh_to_sheets -v` — 14 tests OK
- [x] `python -m unittest tests.test_cli -v` — 19 tests OK
- [x] `python dev.py test` — 357 tests OK
- [x] `python dev.py validate` — 357 tests OK, smoke check completed

## Follow-up
- None yet
