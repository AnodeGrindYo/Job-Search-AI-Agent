# INIT-0036: Applications sync-sheet CLI

## Identifier
INIT-0036

## Title
Applications sync-sheet CLI command (Google Sheets full refresh)

## Scope
Add `applications sync-sheet` CLI command that synchronizes enriched application
data to a canonical Google Sheets worksheet via full refresh.  Reuses the shared
query/conversion logic from `_export_common.py`.  Semantically identical data
pipeline as `applications export-sheets` but with explicit synchronization
intent: clear + rewrite.

## Status
done

## Verification
- [x] `python -m unittest tests.test_applications_sync_sheet -v` — 16/16 OK
- [x] `python -m unittest tests.test_applications_export_sheets -v` — 16/16 OK
- [x] `python -m unittest tests.test_applications_export -v` — 15/15 OK
- [x] `python dev.py test` — 281 tests OK
- [x] `python dev.py validate` — 281 tests OK, exit 0
- [x] `python .\launch_tests.py` — exit 0

## Follow-up
- PR review and CI pass required before merge.
