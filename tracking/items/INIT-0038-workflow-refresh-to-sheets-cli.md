# INIT-0038: workflow refresh-to-sheets CLI command

## Status
done

## Scope
Add `workflow refresh-to-sheets` orchestration command that chains:
1. `crawl run`
2. `openings sync-sheet`
3. `applications sync-sheet`

Single production-usable command producing one deterministic JSON summary.

## Files
- `src/app/cli/workflow_refresh_to_sheets.py` — handler
- `src/app/cli/main.py` — registration
- `tests/test_workflow_refresh_to_sheets.py` — 14 tests
- `tracking/items/INIT-0038-workflow-refresh-to-sheets-cli.md` — this file

## Verification
- [x] `python -m unittest tests.test_workflow_refresh_to_sheets -v` — 14 tests OK
- [x] `python dev.py test` — 312 tests OK
- [x] `python dev.py validate` — 312 tests OK
- [x] `python launch_tests.py` — 312 tests OK

## Follow-up
None identified yet.
