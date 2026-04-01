# INIT-0037: openings sync-sheet CLI command

- **Status**: done
- **Branch**: feature/init-0037-openings-sync-sheet
- **Scope**: Add `openings sync-sheet` subcommand for canonical full-refresh synchronization of openings data to a Google Sheets worksheet.
- **Verification**: `python dev.py validate` — 298 tests green, exit code 0
- **Follow-up**: PR review and CI pass required before merge

## Files changed

- `src/app/cli/openings_sync_sheet.py` — new handler
- `src/app/cli/main.py` — register `sync-sheet` subcommand under `openings`
- `tests/test_openings_sync_sheet.py` — 17 tests (2 CLI subprocess + 15 unit)
- `tests/test_openings_inspect.py` — fix leaked `FASTJOBCRAWLER_DB_PATH` env var in tearDown
- `tracking/items/INIT-0037-openings-sync-sheet-cli.md` — this tracking item
