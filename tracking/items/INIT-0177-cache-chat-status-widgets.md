# INIT-0177 - Cache chat status widgets

## Status

DONE

## Scope

Reduce repeated visible waits when the user asks the assistant for offers,
applications, statistics, companies, or autopilot status multiple times during
the same session.

## Changes

- Added stable `useQuery` cache keys to assistant openings, applications,
  analytics, companies, and workflow status widgets.
- Kept the existing empty-account prerequisite guards; no hidden offer,
  company, or application fetch is introduced for blank accounts.
- Extended static UX tests so these cache keys remain part of the commercial
  fast path.

## Verification

- `python -m unittest tests.test_ui_commercial_fast_path -v`
- UI production build through repo-local Node.
- `python scripts\validate_tracking_governance.py`
- `git diff --check`

## Commit

- This tracking item is committed in the same changeset as
  `INIT-0177 cache chat status widgets`.

## Follow-up

- Measure the no-CV chat command timings again after the next browser smoke run.
