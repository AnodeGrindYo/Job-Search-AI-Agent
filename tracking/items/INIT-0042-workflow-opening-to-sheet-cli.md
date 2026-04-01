# INIT-0042: workflow opening-to-sheet CLI command

- **ID**: INIT-0042
- **Title**: workflow opening-to-sheet CLI command
- **Scope**: Add `workflow opening-to-sheet` orchestration command that chains: opening lookup -> applications create-from-opening -> applications sync-sheet -> (optional) openings sync-sheet.
- **Status**: done
- **Depends on**: INIT-0039 (applications create-from-opening), INIT-0036 (applications sync-sheet), INIT-0037 (openings sync-sheet)

## Verification notes

- [x] `python -m unittest tests.test_workflow_opening_to_sheet -v` passes (18 tests)
- [x] `python -m unittest tests.test_applications_create_from_opening -v` passes (13 tests)
- [x] `python -m unittest tests.test_applications_sync_sheet -v` passes (16 tests)
- [x] `python -m unittest tests.test_openings_sync_sheet -v` passes
- [x] `python -m unittest tests.test_workflow_company_to_sheet -v` passes
- [x] `python -m unittest tests.test_workflow_refresh_to_sheets -v` passes
- [x] `python -m unittest tests.test_cli -v` passes
- [x] `python dev.py test` passes (exit code 0)
- [x] `python dev.py validate` passes (exit code 0)

## Files changed

- `src/app/cli/workflow_opening_to_sheet.py` (new)
- `src/app/cli/main.py` (register subcommand)
- `tests/test_workflow_opening_to_sheet.py` (new)
- `tracking/items/INIT-0042-workflow-opening-to-sheet-cli.md` (this file)

## Follow-up

- None identified yet.
