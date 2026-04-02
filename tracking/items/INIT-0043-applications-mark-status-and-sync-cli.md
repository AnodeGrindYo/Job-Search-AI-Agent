# INIT-0043: applications mark-status-and-sync CLI

- **ID**: INIT-0043
- **Title**: applications mark-status-and-sync CLI command
- **Scope**: New orchestration subcommand under `applications`
- **Status**: in-progress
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

- [ ] New test suite green
- [ ] Existing applications update tests green
- [ ] Existing applications sync-sheet tests green
- [ ] Existing workflow tests green
- [ ] test_cli green
- [ ] Full `python dev.py validate` green
