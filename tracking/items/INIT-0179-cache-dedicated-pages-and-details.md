# INIT-0179 - Cache dedicated pages and details

## Status

DONE

## Scope

Reduce repeated visible loading on the dedicated pages called out by the UX
audit: applications, analytics, companies, opening details, and application
details.

## Changes

- Added stable query cache keys to the dedicated applications list.
- Added stable query cache keys to the dedicated companies list.
- Added stable query cache keys to all main analytics panels.
- Added stable query cache keys to opening and application detail pages.
- Cleaned visible analytics labels to ASCII customer-facing text.
- Extended static commercial fast-path tests for these cache keys and labels.

## Verification

- `python -m unittest tests.test_ui_commercial_fast_path -v`
- UI production build through repo-local Node.
- `python scripts\validate_tracking_governance.py`
- `git diff --check`

## Commit

- This tracking item is committed in the same changeset as
  `INIT-0179 cache dedicated pages and details`.

## Follow-up

- Run a browser timing smoke on the audit scenario to verify repeated navigation
  no longer shows long blocking spinners.
