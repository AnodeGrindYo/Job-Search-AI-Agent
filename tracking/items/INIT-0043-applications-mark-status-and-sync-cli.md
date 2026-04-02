# INIT-0043: applications mark-status-and-sync CLI

- **ID**: INIT-0043
- **Title**: applications mark-status-and-sync CLI command
- **Scope**: New orchestration subcommand under `applications`
- **Status**: done
- **Branch**: feature/init-0043-applications-mark-status-and-sync

## Intent

One-command workflow to move an existing application to a new status and
immediately reflect that change in Google Sheets.

## Design

- Reuses `applications update` handler for status change
- Reuses `applications sync-sheet` handler for sheet sync
- Fail-fast: update failure skips sync, returns exit code 2
- Captures downstream stdout, produces single deterministic JSON summary

## Files

- `src/app/cli/applications/mark_status_and_sync.py` — handler
- `src/app/cli/main.py` — registration
- `tests/test_applications_mark_status_and_sync.py` — tests

## Verification

- [x] New test suite green (16/16 OK)
- [x] Existing applications update tests green (5 OK)
- [x] Existing applications sync-sheet tests green (16 OK)
- [x] Existing workflow tests green (all OK)
- [x] test_cli green (all OK)
- [x] Full `python dev.py validate` green (exit 0)

## Commit

- **Commit**: 26c6c18
- **Pushed**: yes
